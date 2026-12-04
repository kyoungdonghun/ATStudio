import hashlib
import hmac
import sqlite3
import tempfile
import unittest
from pathlib import Path

from backup_protocol import GateError, digest, encoded, timestamp
from online_monitor_evidence import ReceiptJournal, elapsed_windows, released_capture


class OnlineMonitorEvidenceTests(unittest.TestCase):
    def setUp(self):
        run = "4f8b6c03-cd7a-43b6-b6a2-c02c91be23d6"
        self.good = dict(version=1, protocol="ats-online-v1", status="VERIFIED", capture_id=run,
                         run_id=run.replace("-", ""), captured_at="2026-12-03T00:00:00Z", verified_at="2026-12-03T01:00:00Z",
                         helpers_ended=True, inventory_verified=True, content_verified=True, restore_verified=False,
                         snapshot_id="a"*64, repository_id="b"*64, manifest_sha256="c"*64,
                         dump_sha256="d"*64, content_manifest_sha256="e"*64)
        self.state = {k: self.good[k] for k in ("run_id","capture_id","snapshot_id","manifest_sha256","dump_sha256")}
        self.state.update(version=1, stage="COMPLETE", updated_at="2026-12-03T01:01:00Z",
                          receipt_sha256=digest(encoded(self.good)), last_good=self.good)
        self.key = b"test-only-" * 5
        self.now = timestamp("2026-12-03T02:00:00Z")

    def packet(self, seq):
        p = dict(version=1, source="vps", target="pc", sequence=seq, exported_at="2026-12-03T01:02:00Z",
                 state=released_capture(self.state), dispatch_code=None)
        return encoded(dict(payload=p, mac=hmac.new(self.key,encoded(p),hashlib.sha256).hexdigest()))

    def test_normalization(self):
        self.assertEqual(released_capture(self.state)["last_good"],
                         {"snapshot_id":"a"*64,"captured_at":self.good["captured_at"]})

    def test_old_receipt_and_unreleased_states(self):
        for stage in ("HOLD","RECONCILED","VERIFY","RELEASE_REQUESTED"):
            with self.subTest(stage=stage), self.assertRaises(GateError):
                released_capture(dict(self.state,stage=stage))
        self.good.pop("captured_at")
        self.state["receipt_sha256"]=digest(encoded(self.good))
        with self.assertRaises(GateError): released_capture(self.state)

    def test_time_and_content_bindings(self):
        for field in ("run_id","capture_id","snapshot_id","manifest_sha256","dump_sha256","receipt_sha256"):
            with self.subTest(field=field), self.assertRaises(GateError):
                released_capture({**self.state,field:"f"*64})
        nonnative = dict(self.good, run_id=self.good["capture_id"])
        with self.assertRaises(GateError):
            released_capture(dict(self.state, run_id=nonnative["run_id"],
                                  last_good=nonnative, receipt_sha256=digest(encoded(nonnative))))
        self.good["captured_at"]="2026-12-03T01:00:01Z"
        self.state["receipt_sha256"]=digest(encoded(self.good))
        with self.assertRaises(GateError): released_capture(self.state)

    def test_persistent_replay_and_failed_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"state.sqlite"
            db=sqlite3.connect(f)
            try:
                j=ReceiptJournal(db,self.key)
                j.accept(self.packet(2),"vps","pc",self.now)
            finally: db.close()
            db=sqlite3.connect(f)
            try:
                j=ReceiptJournal(db,self.key)
                for data in (self.packet(1),self.packet(3)[:-1],b"{}",b""):
                    with self.assertRaises(GateError): j.accept(data,"vps","pc",self.now)
                with self.assertRaises(GateError): j.accept(self.packet(3),"vps","other",self.now)
                self.assertEqual(j.last("vps","pc",self.now)["sequence"],2)
                self.assertEqual(j.accept(self.packet(2),"vps","pc",self.now)["sequence"],2)
            finally: db.close()

    def test_windows_missed_while_off(self):
        prev=timestamp("2026-11-30T15:00:00Z")
        now=timestamp("2026-12-02T15:00:00Z")
        rows=elapsed_windows(prev,now,"23:50",600)
        self.assertEqual([r[0] for r in rows],["2026-12-01","2026-12-02"])
        self.assertEqual(elapsed_windows(now,now,"23:50",600),[])
        with self.assertRaises(GateError): elapsed_windows(now,prev,"23:50",600)
        with self.assertRaises(GateError): elapsed_windows(prev,prev+32*86400,"23:50",600)
