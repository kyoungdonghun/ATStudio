from datetime import datetime, timezone
import json
import sqlite3
import tempfile
import unittest
import uuid

from backup_protocol import GateError, digest, encoded
from daily_receipt import DAYS, daily_packet, run_id, window
from daily_windows import GRACE, deliver, finished, poll, schema

KEY = bytes(range(32))


def stamp(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat()


def fixture(day, **changes):
    run = run_id(day)
    cid = str(uuid.UUID(run))
    start, _ = window(day)
    good = dict(version=1, protocol="ats-online-v1", status="VERIFIED", run_id=run, capture_id=cid,
                captured_at=stamp(start + 15), verified_at=stamp(start + 400),
                snapshot_id=digest(day.isoformat().encode()), repository_id="a"*64, manifest_sha256="b"*64,
                dump_sha256="c"*64, content_manifest_sha256="d"*64, restore_verified=False,
                helpers_ended=True, content_verified=True, inventory_verified=True)
    state = dict(version=1, stage="COMPLETE", updated_at=stamp(start+401), receipt_sha256=digest(encoded(good)),
                 config_sha256="f"*64, last_good=good, **{k:good[k] for k in
                 ("run_id","capture_id","snapshot_id","manifest_sha256","dump_sha256")})
    scheduled = dict(status="COMPLETE", run_id=run, capture_id=cid, restore_verified=False)
    attach_claim = {"version": 2, "run_id": run}
    attached = dict(**scheduled, claim_sha256=digest(encoded(attach_claim)),
                    state_sha256=digest(encoded(state)), service_identity_unchanged=True)
    values = dict(day=day, state=state, original_raw=encoded(state), claim={"run_id":run,"config_sha256":"f"*64},
                  scheduled=scheduled, attached=attached, attachment_claim=attach_claim, hold=None, secret=KEY,
                  exported_at=stamp(start+405))
    return daily_packet(**{**values,**changes})


class Reader:
    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def get(self, name):
        self.calls.append(name)
        if name == "probe":
            return self.answers.get("probe", (200,b"ATSMON1\n"))
        return self.answers.get(name, (404,b""))


class MonitorTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.sent = []

    def send(self, db, day, reason, test):
        def prepare(*args):
            return tempfile.TemporaryDirectory(), lambda:self.sent.append((day,reason))
        return deliver(db,day,reason,test,prepare)

    def test_normal_then_repeated_poll_is_quiet(self):
        day = DAYS[0]
        now = window(day)[1] + GRACE
        reader = Reader({str(day)+".json":(200,fixture(day))})
        self.assertEqual(poll(self.db,reader,KEY,now-1,self.send),[])
        self.assertEqual(poll(self.db,reader,KEY,now,self.send),[(str(day),"VERIFIED")])
        self.assertEqual(poll(self.db,reader,KEY,now+7200,self.send),[])
        self.assertEqual(self.sent,[])
        self.assertFalse(finished(self.db))

    def test_power_gap_and_late_older_day(self):
        first, second, third = DAYS[:3]
        reader = Reader({str(third)+".json":(200,fixture(third))})
        now = window(third)[1] + GRACE
        rows = poll(self.db,reader,KEY,now,self.send)
        self.assertEqual([s for _,s in rows],["MISSING_RECEIPT","MISSING_RECEIPT","VERIFIED"])
        reader.answers[str(first)+".json"] = (200,fixture(first))
        rows = poll(self.db,reader,KEY,now+3700,self.send)
        self.assertIn((str(first),"VERIFIED"),rows)
        self.assertEqual(self.sent,[(str(first),"MISSING_RECEIPT"),(str(second),"MISSING_RECEIPT")])

    def test_rolled_receipt_and_route_outage(self):
        first, second = DAYS[:2]
        reader = Reader({"probe": (401,b"")})
        now = window(first)[1] + GRACE
        self.assertEqual(poll(self.db,reader,KEY,now,self.send)[0][1],"TRANSPORT_UNKNOWN")
        reader.answers = {str(first)+".json":(200,fixture(first)),str(second)+".json":(200,fixture(first))}
        rows = poll(self.db,reader,KEY,window(second)[1]+GRACE,self.send)
        self.assertEqual([s for _,s in rows],["VERIFIED","INVALID_RECEIPT"])

    def test_unconfirmed_delivery_never_resubmits(self):
        day = str(DAYS[0])
        schema(self.db)
        def fail():
            self.sent.append(day)
            raise TimeoutError()
        prepare = lambda *args:(tempfile.TemporaryDirectory(),fail)
        with self.assertRaises(TimeoutError):
            deliver(self.db,day,"MISSING_RECEIPT",prepare=prepare)
        self.assertEqual(deliver(self.db,day,"TRANSPORT_UNKNOWN",prepare=prepare),"SUBMISSION_UNCERTAIN")
        self.assertEqual(self.sent,[day])

    def test_dispatch_failure_separate_from_missing(self):
        day = DAYS[0]
        failure = fixture(day,scheduled=None,attached=None,hold={"status":"HOLD"})
        reader = Reader({str(day)+".json":(200,failure)})
        rows = poll(self.db,reader,KEY,window(day)[1]+GRACE,self.send)
        self.assertEqual(rows,[(str(day),"BACKUP_FAILED")])

    def test_bad_mac_and_wrong_policy(self):
        day = DAYS[0]
        pkt = json.loads(fixture(day)); pkt["mac"] = "0"*64
        reader = Reader({str(day)+".json":(200,encoded(pkt))})
        self.assertEqual(poll(self.db,reader,KEY,window(day)[1]+GRACE,self.send)[0][1],"INVALID_RECEIPT")
        with self.assertRaises(GateError):
            fixture(day, attached={})
        with self.assertRaises(GateError):
            fixture(day, claim={"run_id":run_id(DAYS[1])})

    def test_seven_day_bound_even_after_long_absence(self):
        now = window(DAYS[-1])[1]+180*86400
        reader = Reader({})
        self.assertEqual(len(poll(self.db,reader,KEY,now,self.send)),7)
        for n in range(1,10):
            poll(self.db,reader,KEY,now+3600*n,self.send)
        count = len(reader.calls)
        self.assertEqual(poll(self.db,reader,KEY,now+36000,self.send),[])
        self.assertEqual(len(reader.calls),count)
        self.assertEqual(len(self.sent),7)
        self.assertTrue(finished(self.db))


if __name__ == "__main__":
    unittest.main()
