"""Synthetic B2 publisher, real PC poller and an in-memory SQLite journal only."""

from contextlib import closing
from datetime import date, datetime, timedelta, timezone
import hmac
import json
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import Mock, patch
import uuid

BACKUP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKUP))

from b2_rehearsal.calendar_check import ARCHIVE, _capsule
from b2_pc.adapter import Enrollment, Monitor
from backup_protocol import GateError, digest, encoded
import daily_receipt
import daily_windows

_capsule(ARCHIVE)
sys.path.insert(0, str(ARCHIVE))
try:
    import b2_receipt as publisher
finally:
    sys.path.pop(0)

FIRST = date(2026, 12, 29)
POLICY = "ats-pilot-20261229"
PREFIX = "/.well-known/atstudio-backup-pilot/" + POLICY + "/"
PROBE = (200, b"ATSMON2 ats-pilot-20261229\n")
KEY = bytes(range(1, 33))
KST = timezone(timedelta(hours=9))
START = datetime(2026, 12, 29, 3, tzinfo=KST).timestamp()
DUE = START + 2100


def stamp(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat()


def sign(payload: dict, key: bytes = KEY) -> bytes:
    return encoded(dict(payload=payload, mac=hmac.digest(key, encoded(payload), "sha256").hex()))


def packet(index: int, *, failed: bool = False) -> bytes:
    """Project only synthetic state through the reviewed WI031 publisher."""
    day = str(FIRST + timedelta(days=index))
    run = digest(encoded([POLICY, day, "daily-online-dispatch"]))[:32]
    start = START + index * 86400
    good = dict(version=1, protocol="ats-online-v1", status="VERIFIED", run_id=run,
                capture_id=str(uuid.UUID(run)), captured_at=stamp(start + 15),
                verified_at=stamp(start + 400), snapshot_id=digest(encoded(day)),
                repository_id="a" * 64, manifest_sha256="b" * 64, dump_sha256="c" * 64,
                content_manifest_sha256="d" * 64, restore_verified=False, helpers_ended=True,
                content_verified=True, inventory_verified=True)
    state = dict(version=1, stage="COMPLETE", updated_at=stamp(start + 401),
                 receipt_sha256=digest(encoded(good)), config_sha256="f" * 64, last_good=good,
                 **{k: good[k] for k in ("run_id", "capture_id", "snapshot_id",
                                         "manifest_sha256", "dump_sha256")})
    record = dict(state_sha256=digest(encoded(state)), config_sha256=state["config_sha256"])
    payload = publisher._payload(
        dict(repository_id=good["repository_id"]), dict(policy_id=POLICY), index + 1,
        run, start, stamp(start + 1800), None if failed else record, state, set(), start,
    )
    return sign(payload)


class AdapterTest(unittest.TestCase):
    def setUp(self) -> None:
        self.guards = []
        for target in ("socket.socket", "subprocess.Popen", "daily_windows.enrollment",
                       "daily_windows.prepare_message", "daily_windows.private_dir"):
            guard = patch(target, side_effect=AssertionError("EXTERNAL_EFFECT"))
            self.guards.append(guard.start())
            self.addCleanup(guard.stop)
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.answers = {PREFIX + "probe": PROBE}
        self.get = Mock(side_effect=lambda path: self.answers.get(path, (404, b"")))
        self.enrollment = Enrollment(POLICY, KEY)
        self.monitor = Monitor(FIRST, self.enrollment, self.db, self.get)

    def tearDown(self) -> None:
        for guard in self.guards:
            guard.assert_not_called()

    def put(self, index: int, raw: bytes) -> None:
        self.answers[PREFIX + str(FIRST + timedelta(days=index)) + ".json"] = (200, raw)

    def test_packaged_seven_dates_no_legacy_mutation(self) -> None:
        self.assertEqual(Path(publisher.__file__).parent, ARCHIVE)
        self.assertEqual(self.monitor._pc.poll.__code__, daily_windows.poll.__code__)
        for i in range(7):
            label = str(FIRST + timedelta(days=i))
            raw = packet(i)
            self.put(i, raw)
            due = DUE + 86400 * i
            self.assertEqual(self.monitor.poll(due - 1), [])
            self.assertEqual(self.monitor.poll(due), [(label, "VERIFIED")])
            self.assertEqual(self.monitor.verify_received(FIRST + timedelta(days=i), raw),
                             "VERIFIED")
            self.assertEqual(self.monitor.finished(), i == 6)
            saved = self.db.execute("SELECT record FROM receipts WHERE name=?",
                                    ("accepted-record-" + label,)).fetchone()
            self.assertEqual(saved, (raw,))
            self.assertEqual(self.get.call_count, 2 * (i + 1))
            self.assertEqual([c.args[0] for c in self.get.call_args_list[-2:]],
                             [PREFIX + "probe", PREFIX + label + ".json"])
        self.assertEqual(self.monitor.poll(DUE + 14 * 86400), [])
        self.assertEqual(self.get.call_count, 14)
        self.assertFalse(self.monitor.summary()["hold"])
        self.assertEqual(self.monitor.summary()["verified"], 7)
        self.assertEqual(self.monitor.summary()["alerts"], [])
        self.assertEqual(daily_windows.POLICY, "ats-pilot-20261205")
        self.assertEqual(daily_windows.DAYS, daily_receipt.DAYS)
        self.assertNotIn(KEY.hex(), repr(self.enrollment))
        self.assertNotIn(digest(encoded(str(FIRST))), repr(self.monitor.summary()))

    def test_reject_probe_variants_without_requesting_packet(self) -> None:
        for bad in ((200, b"ATSMON1\n"), (200, b"ATSMON2 ats-pilot-20261205\n"),
                    (200, PROBE[1].rstrip()), (200, PROBE[1] + b"\n"),
                    (200, bytearray(PROBE[1])), (401, b""), (302, PROBE[1]), None):
            with self.subTest(bad=bad), closing(sqlite3.connect(":memory:")) as db:
                get = Mock(return_value=bad)
                monitor = Monitor(FIRST, self.enrollment, db, get)
                self.assertEqual(monitor.poll(DUE), [(str(FIRST), "TRANSPORT_UNKNOWN")])
                get.assert_called_once_with(PREFIX + "probe")
        for path in ("../probe", "2026-12-05.json", "2027-01-05.json", "/probe", "probe?x"):
            with self.assertRaisesRegex(GateError, "B2_ROUTE"):
                self.monitor.get(path)
        self.get.assert_not_called()

    def test_packet_date_shape_and_authentication(self) -> None:
        raw = packet(0)
        payload = json.loads(raw)["payload"]
        wrong = [raw + b"\n", b"{" * 32769, sign(payload, bytes(32)), packet(1)]
        for changes in (dict(version=True), dict(target="elsewhere"), dict(sequence=2),
                        dict(source="ats-pilot-20261205"), dict(exported_at=stamp(START + 1801)),
                        dict(dispatch_code="DISPATCH_UNCERTAIN"), dict(dispatch_code="DISPATCH_FAILED")):
            wrong.append(sign(dict(payload, **changes)))
        for seconds in (-1, 1740):
            changed = json.loads(raw)["payload"]
            changed["state"]["last_good"]["captured_at"] = stamp(START + seconds)
            wrong.append(sign(changed))
        for i, invalid in enumerate(wrong):
            with self.subTest(case=i), closing(sqlite3.connect(":memory:")) as db:
                self.put(0, invalid)
                monitor = Monitor(FIRST, self.enrollment, db, self.get)
                self.assertEqual(monitor.poll(DUE), [(str(FIRST), "INVALID_RECEIPT")])
                self.assertEqual(db.execute("SELECT COUNT(*) FROM receipts").fetchone(), (0,))

    def test_power_gap_late_arrival_and_reopened_journal(self) -> None:
        now = DUE + 86400
        self.put(1, packet(1))
        self.assertEqual(self.monitor.poll(now),
                         [(str(FIRST), "MISSING_RECEIPT"), ("2026-12-30", "VERIFIED")])
        self.put(0, packet(0))
        with closing(sqlite3.connect(":memory:")) as restarted:
            self.db.backup(restarted)
            monitor = Monitor(FIRST, self.enrollment, restarted, self.get)
            self.assertEqual(monitor.poll(now + 3599), [])
            self.assertEqual(monitor.poll(now + 3600), [(str(FIRST), "VERIFIED")])
            self.assertEqual(monitor.summary()["verified"], 2)
            self.assertEqual(monitor.summary()["alerts"],
                             [(str(FIRST), "LOCAL_ONLY", "MISSING_RECEIPT")])
            records = dict(restarted.execute("SELECT name,record FROM receipts"))
            self.assertEqual(records["accepted-record-2026-12-30"], packet(1))

    def test_failed_receipt_is_terminal_and_distinct(self) -> None:
        self.put(0, packet(0, failed=True))
        self.assertEqual(self.monitor.poll(DUE), [(str(FIRST), "BACKUP_FAILED")])
        self.assertEqual(self.monitor.verify_received(FIRST, packet(0, failed=True)),
                         "BACKUP_FAILED")
        self.put(0, packet(0))
        self.assertEqual(self.monitor.poll(DUE + 3600), [])
        self.assertEqual(self.db.execute("SELECT record FROM receipts").fetchone(),
                         (packet(0, failed=True),))
        self.assertTrue(self.monitor.summary()["hold"])
        self.assertFalse(self.monitor.finished())

    def test_repeated_snapshot_does_not_overwrite_date(self) -> None:
        self.put(0, packet(0))
        repeated = json.loads(packet(1))["payload"]
        repeated["state"]["last_good"]["snapshot_id"] = digest(encoded(str(FIRST)))
        self.put(1, sign(repeated))
        self.assertEqual(self.monitor.poll(DUE + 86400),
                         [(str(FIRST), "VERIFIED"), ("2026-12-30", "INVALID_RECEIPT")])
        self.assertEqual(self.db.execute("SELECT record FROM receipts").fetchall(), [(packet(0),)])

    def test_exhaustion_has_seven_local_claims_not_success(self) -> None:
        now = DUE + 6 * 86400
        for i in range(8):
            rows = self.monitor.poll(now + i * 3600)
            self.assertEqual([s for _, s in rows], ["MISSING_RECEIPT"] * 7)
            self.assertEqual(self.monitor.finished(), i == 7)
        self.assertEqual(self.monitor.poll(now + 86400), [])
        self.assertEqual(len(self.monitor.summary()["alerts"]), 7)
        self.assertTrue(self.monitor.summary()["hold"])
        self.assertEqual(self.monitor.summary()["verified"], 0)
        self.assertEqual(self.get.call_count, 64)

    def test_uncertain_attempt_redacted_never_repeated(self) -> None:
        send = Mock(side_effect=TimeoutError("PRIVATE_MESSAGE"))
        self.get.side_effect = RuntimeError("PRIVATE_ENDPOINT")
        monitor = Monitor(FIRST, self.enrollment, self.db, self.get, submit=send)
        monitor.poll(DUE)
        restarted = Monitor(FIRST, self.enrollment, self.db, self.get, submit=send)
        restarted.poll(DUE + 3600)
        send.assert_called_once_with(POLICY, str(FIRST), "TRANSPORT_UNKNOWN")
        self.assertEqual(restarted.summary()["alerts"],
                         [(str(FIRST), "SUBMISSION_UNCERTAIN", "TRANSPORT_UNKNOWN")])
        self.assertNotIn("PRIVATE_", repr(restarted.summary()))

    def test_explicit_acceptance_one_claim_only(self) -> None:
        send = Mock(return_value=True)
        monitor = Monitor(FIRST, self.enrollment, self.db, self.get, submit=send)
        monitor.poll(DUE)
        monitor.poll(DUE + 3600)
        send.assert_called_once_with(POLICY, str(FIRST), "MISSING_RECEIPT")
        self.assertEqual(monitor.summary()["alerts"],
                         [(str(FIRST), "ACCEPTED", "MISSING_RECEIPT")])

    def test_refuse_foreign_binding_key_pilot_store_or_implicit_calendar(self) -> None:
        for day, enrollment in ((None, self.enrollment), (date(2026, 12, 5), self.enrollment),
                                (FIRST, Enrollment(POLICY, KEY[:-1])),
                                (FIRST, Enrollment("ats-pilot-20261205", KEY)),
                                (FIRST, Enrollment(POLICY, KEY[::-1])),
                                (date(2026, 12, 30), Enrollment("ats-pilot-20261230", KEY))):
            with self.assertRaises(GateError):
                Monitor(day, enrollment, self.db, self.get)
        with closing(sqlite3.connect(":memory:")) as pilot:
            daily_windows.schema(pilot)
            original = list(pilot.iterdump())
            with self.assertRaisesRegex(GateError, "B2_FOREIGN_STORE"):
                Monitor(FIRST, self.enrollment, pilot, self.get)
            self.assertEqual(list(pilot.iterdump()), original)
        self.get.assert_not_called()

    def test_conflict_in_stored_receipt_or_clock_stops_reads(self) -> None:
        self.put(0, packet(0))
        self.monitor.poll(DUE)
        self.get.reset_mock()
        with self.assertRaisesRegex(GateError, "B2_OBSERVATION"):
            self.monitor.poll(DUE - 1)
        with self.db:
            self.db.execute("UPDATE receipts SET record=?", (packet(0, failed=True),))
        with self.assertRaisesRegex(GateError, "B2_SIGNED_RECORD"):
            self.monitor.poll(DUE + 86400)
        with self.assertRaises(GateError):
            self.monitor.finished()
        self.get.assert_not_called()

    def test_compare_signed_conflicting_bytes_without_new_writes(self) -> None:
        raw = packet(0)
        self.put(0, raw)
        self.monitor.poll(DUE)
        self.get.reset_mock()
        changed = json.loads(raw)["payload"]
        changed["state"]["last_good"]["snapshot_id"] = "f" * 64
        before = self.db.total_changes
        with self.assertRaisesRegex(GateError, "B2_RECEIPT_CONFLICT"):
            self.monitor.verify_received(FIRST, sign(changed))
        with self.assertRaisesRegex(GateError, "B2_NO_RECEIPT"):
            self.monitor.verify_received(FIRST + timedelta(days=1), raw)
        self.assertEqual(self.monitor.verify_received(FIRST, raw), "VERIFIED")
        self.assertEqual(self.db.total_changes, before)
        self.get.assert_not_called()

    def test_orphan_record_prevents_implicit_recovery(self) -> None:
        with self.db:
            self.db.execute("INSERT INTO receipts VALUES(?,?)",
                            ("accepted-record-" + str(FIRST), packet(0)))
        with self.assertRaisesRegex(GateError, "B2_ORPHAN_RECEIPT"):
            self.monitor.poll(DUE)
        self.get.assert_not_called()

    def test_connection_mode_and_attached_db_refused_before_poll(self) -> None:
        if hasattr(sqlite3.Connection, "autocommit"):
            with closing(sqlite3.connect(":memory:", autocommit=True)) as db:
                with self.assertRaisesRegex(GateError, "B2_TRANSACTION_MODE"):
                    Monitor(FIRST, self.enrollment, db, self.get)
                self.assertEqual(db.execute("SELECT name FROM sqlite_master").fetchall(), [])
        self.db.execute("ATTACH DATABASE ':memory:' AS foreign_store")
        with self.assertRaisesRegex(GateError, "B2_PRIVATE_DB"):
            self.monitor.poll(DUE)
        self.get.assert_not_called()

    def test_parallel_calendars_are_independent(self) -> None:
        leap = date(2028, 2, 26)
        policy = "ats-pilot-20280226"
        due = datetime(2028, 2, 29, 3, 35, tzinfo=KST).timestamp()
        with closing(sqlite3.connect(":memory:")) as db:
            get = Mock(side_effect=lambda path: (200, b"ATSMON2 ats-pilot-20280226\n")
                       if path.endswith("/probe") else (404, b""))
            other = Monitor(leap, Enrollment(policy, KEY[::-1]), db, get)
            self.assertEqual(other.poll(due)[-1], ("2028-02-29", "MISSING_RECEIPT"))
            self.assertTrue(all(policy in c.args[0] for c in get.call_args_list))
            self.put(0, packet(0))
            self.assertEqual(self.monitor.poll(DUE), [(str(FIRST), "VERIFIED")])
            self.assertEqual(other.summary()["verified"], 0)
            self.assertEqual(self.monitor.summary()["verified"], 1)
