"""WI046 offline regressions. Exercise only the pinned PC ZIP and synthetic input."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
import hmac
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest.mock import Mock

import test_evening as fixture
from test_evening import (AlertRoute, DAY, DUE, Enrollment, FIRST, GateError, KEY, Monitor,
                          NAME, OUT, PREFIX, PROBE, digest, encoded, transfer)


def packet(i=0, *, failed=False, snapshot=None):
    """Build a valid PC packet without signing tools or the server publisher."""
    start = FIRST + timedelta(days=i)
    state = dict(attempt=dict(stage="FAILED" if failed else "COMPLETE", maintenance=False))
    if not failed:
        state["last_good"] = dict(snapshot_id=snapshot or digest(encoded(i)),
                                  captured_at=start.astimezone(timezone.utc).isoformat())
    data = dict(version=1, source=NAME, target="windows-pilot", sequence=i + 1,
                exported_at=(start + timedelta(minutes=30)).astimezone(timezone.utc).isoformat(),
                state=state, dispatch_code="DISPATCH_FAILED" if failed else None)
    return encoded(dict(payload=data, mac=hmac.digest(KEY, encoded(data), "sha256").hex()))


class Review(fixture.LocalCase):
    def test_interruption_after_receipt_and_before_observation(self):
        raw = packet()
        self.reply[PREFIX + f"{DAY}.json"] = (200, raw)
        self.interrupt_insert("observations")
        recovered = Monitor(DAY, Enrollment(NAME, KEY), self.db, self.reader)
        self.assertEqual(recovered.poll(DUE), [(str(DAY), "VERIFIED")])
        self.assertEqual(recovered.verify_received(DAY, raw), "VERIFIED")

    def test_interruption_before_claim(self):
        self.interrupt_insert("alerts")
        send = Mock(return_value=True)
        recovered = Monitor(DAY, Enrollment(NAME, KEY), self.db, self.reader, submit=send)
        self.assertEqual(recovered.poll(DUE), [(str(DAY), "MISSING_RECEIPT")])
        send.assert_called_once_with(NAME, str(DAY), "MISSING_RECEIPT")

    def interrupt_insert(self, table):
        def deny_insert(action, name, *args):
            if action == sqlite3.SQLITE_INSERT and name == table:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        self.db.set_authorizer(deny_insert)
        try:
            with self.assertRaises(sqlite3.DatabaseError):
                self.monitor.poll(DUE)
        finally:
            self.db.set_authorizer(None)

    def test_month_change_during_authorization(self):
        midnight = datetime(2027, 1, 1, tzinfo=FIRST.tzinfo).timestamp()
        send = Mock(return_value=True)
        authority = Mock(return_value=True)
        route = AlertRoute(DAY, clock=Mock(side_effect=[midnight - 1, midnight]),
                           authorized=authority, send=send)
        monitor = Monitor(DAY, Enrollment(NAME, KEY), self.db, self.reader, submit=route)
        monitor.poll(DUE)
        authority.assert_called_once_with(NAME, "2026-12")
        send.assert_not_called()
        self.assertEqual(monitor.summary()["alerts"],
                         [(str(DAY), "SUBMISSION_UNCERTAIN", "MISSING_RECEIPT")])

    def test_invalid_or_preparatory_approval(self):
        for ref in ("REQ-20261212-ATS-010/WI-20261212-ATS-046",
                    "REQ-20261213-ATS-000/WI-20261213-ATS-999",
                    "REQ-20261213-ATS-999/WI-20261214-ATS-000",
                    "REQ-20261213-ATS-999/WI-20261232-ATS-999",
                    "REQ-20261214-ATS-999/WI-20261213-ATS-999",
                    "REQ-20261213-ATS-999/WI-20261230-ATS-999"):
            with self.subTest(ref=ref), self.assertRaisesRegex(GateError, "B2E_REFERENCE"):
                transfer.Policy(DAY, ref, "a" * 64, "b" * 64, "c" * 64)

    def test_replaced_empty_disk_store_cannot_reclaim(self):
        with TemporaryDirectory(dir=OUT) as temp:
            directory = Path(temp) / self.monitor.private_folder
            directory.mkdir()
            send = Mock(return_value=True)
            with closing(sqlite3.connect(directory / "monitor.sqlite")) as db:
                with self.assertRaisesRegex(GateError, "B2E_ENROLLMENT"):
                    Monitor(DAY, Enrollment(NAME, KEY), db, self.reader, submit=send).poll(DUE)
                send.assert_not_called()
                self.assertEqual(db.execute("SELECT count(*) FROM sqlite_master").fetchone(), (0,))

    def test_claim_survives_lost_acceptance_and_disk_reopen(self):
        with TemporaryDirectory(dir=OUT) as temp:
            directory = Path(temp) / self.monitor.private_folder
            directory.mkdir()
            path = directory / "monitor.sqlite"
            with closing(sqlite3.connect(path)) as db:
                def lose_acknowledgement(*_args):
                    self.assertFalse(db.in_transaction)
                    db.set_authorizer(lambda action, name, *_: sqlite3.SQLITE_DENY
                                      if action == sqlite3.SQLITE_UPDATE and name == "alerts"
                                      else sqlite3.SQLITE_OK)
                    return True

                send = Mock(side_effect=lose_acknowledgement)
                monitor = Monitor(DAY, Enrollment(NAME, KEY), db, self.reader, submit=send,
                                  initialize=True)
                with self.assertRaises(sqlite3.DatabaseError):
                    monitor.poll(DUE)
            with closing(sqlite3.connect(path)) as reopened:
                with self.assertRaisesRegex(GateError, "B2E_ENROLLMENT"):
                    Monitor(DAY, Enrollment(NAME, KEY), reopened, self.reader, initialize=True)
                monitor = Monitor(DAY, Enrollment(NAME, KEY), reopened, self.reader, submit=send)
                self.assertEqual(monitor.poll(DUE + 3600), [(str(DAY), "MISSING_RECEIPT")])
                self.assertEqual(monitor.summary()["alerts"],
                                 [(str(DAY), "SUBMISSION_UNCERTAIN", "MISSING_RECEIPT")])
                send.assert_called_once_with(NAME, str(DAY), "MISSING_RECEIPT")
                with reopened:
                    reopened.execute("UPDATE alerts SET status='ACCEPTED'")
                with self.assertRaisesRegex(GateError, "B2_BINDING"):
                    monitor.summary()

    def test_handoff_rejects_empty_disk_and_wrong_identity(self):
        with TemporaryDirectory(dir=OUT) as temp:
            directory = Path(temp) / self.monitor.private_folder
            directory.mkdir()
            path = directory / "handoff.sqlite"
            policy = transfer.Policy(DAY, fixture.APPROVAL, "a" * 64, "b" * 64, "c" * 64)
            issue = Mock(side_effect=TimeoutError("PRIVATE"))
            callbacks = dict(clock=lambda: FIRST.timestamp() - 540, issue=issue,
                             verify=Mock(), deposit=Mock(), readback=lambda _day: None)
            with closing(sqlite3.connect(path)) as db:
                with self.assertRaisesRegex(GateError, "B2E_ENROLLMENT"):
                    transfer.Handoff(policy, db, **callbacks)
                handoff = transfer.Handoff(policy, db, **callbacks, initialize=True)
                with self.assertRaisesRegex(GateError, "B2E_HANDOFF_HOLD"):
                    handoff.deliver(DAY)
            with closing(sqlite3.connect(path)) as db:
                other = transfer.Policy(DAY, fixture.APPROVAL, "d" * 64, "b" * 64, "c" * 64)
                with self.assertRaisesRegex(GateError, "B2E_IDENTITY"):
                    transfer.Handoff(other, db, **callbacks)
                with self.assertRaisesRegex(GateError, "B2E_HISTORY"):
                    transfer.Handoff(policy, db, **callbacks).deliver(DAY)
                issue.assert_called_once_with(DAY)
                callbacks["deposit"].assert_not_called()

    def test_overlapping_callback_does_not_replace_a_verified_day(self):
        def overlap(path):
            if path.endswith(".json"):
                self.reply[path] = (200, packet())
                self.assertEqual(self.monitor.poll(DUE), [(str(DAY), "VERIFIED")])
                return 404, b""
            return 200, PROBE

        send = Mock()
        other = Monitor(DAY, Enrollment(NAME, KEY), self.db, overlap, submit=send)
        with self.assertRaisesRegex(GateError, "B2E_JOURNAL_CHANGED"):
            other.poll(DUE)
        send.assert_not_called()
        self.assertEqual(self.monitor.verify_received(DAY, packet()), "VERIFIED")

    def test_signed_failure_after_miss_keeps_first_alert(self):
        send = Mock(return_value=True)
        monitor = Monitor(DAY, Enrollment(NAME, KEY), self.db, self.reader, submit=send)
        self.assertEqual(monitor.poll(DUE), [(str(DAY), "MISSING_RECEIPT")])
        self.reply[PREFIX + f"{DAY}.json"] = (200, packet(failed=True))
        self.assertEqual(monitor.poll(DUE + 3600), [(str(DAY), "BACKUP_FAILED")])
        self.assertEqual(monitor.poll(DUE + 7200), [])
        self.assertEqual(monitor.summary()["alerts"], [(str(DAY), "ACCEPTED", "MISSING_RECEIPT")])
        self.assertTrue(monitor.summary()["hold"])
        send.assert_called_once_with(NAME, str(DAY), "MISSING_RECEIPT")

    def test_power_gap_and_exhaustion_retain_first_alert(self):
        last = DUE + 6 * 86400
        self.reply[PREFIX + "probe"] = (503, b"")
        send = Mock(return_value=False)
        monitor = Monitor(DAY, Enrollment(NAME, KEY), self.db, self.reader, submit=send)
        self.assertEqual(len(monitor.poll(last)), 7)
        self.reply[PREFIX + "probe"] = (200, PROBE)
        for i in range(1, 8):
            self.assertEqual(monitor.poll(last + 3600 * i - 1), [])
            self.assertEqual(len(monitor.poll(last + 3600 * i)), 7)
        report = monitor.summary()
        self.assertTrue(report["finished"] and report["hold"])
        self.assertEqual({(s, n) for _, s, n in report["days"]}, {("MISSING_RECEIPT", 8)})
        self.assertEqual({(s, r) for _, s, r in report["alerts"]},
                         {("SUBMISSION_UNCERTAIN", "TRANSPORT_UNKNOWN")})
        self.assertEqual(monitor.poll(last + 8 * 3600), [])
        self.assertEqual(send.call_count, 7)

    def test_replay_conflict_and_late_older_day(self):
        next_day = DAY + timedelta(days=1)
        path = PREFIX + f"{DAY}.json"
        self.reply[path] = self.reply[PREFIX + f"{next_day}.json"] = (200, packet(1))
        due = DUE + 86400
        self.assertEqual(self.monitor.poll(due), [(str(DAY), "INVALID_RECEIPT"),
                                                  (str(next_day), "VERIFIED")])
        self.reply[path] = (200, packet(snapshot=digest(encoded(1))))
        self.assertEqual(self.monitor.poll(due + 3600), [(str(DAY), "INVALID_RECEIPT")])
        self.reply[path] = (200, packet())
        self.assertEqual(self.monitor.poll(due + 7200), [(str(DAY), "VERIFIED")])
        self.assertEqual(self.monitor.verify_received(next_day, packet(1)), "VERIFIED")
        with self.assertRaisesRegex(GateError, "B2_RECEIPT_CONFLICT"):
            self.monitor.verify_received(DAY, packet(failed=True))
        self.assertEqual(self.monitor.verify_received(DAY, packet()), "VERIFIED")
