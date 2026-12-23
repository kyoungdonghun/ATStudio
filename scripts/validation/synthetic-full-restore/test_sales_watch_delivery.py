"""All observations, interruptions and observer receipts are local fixtures."""
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from sales_watch import GateError, SLOTS, TICKS, encoded, fixture
from sales_watch_delivery import rehearse

WEEK = tuple((tick, encoded(fixture(slot))) for tick, slot in zip(TICKS, SLOTS))
LAST = "2000-01-07"


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name)

    def database(self):
        return closing(sqlite3.connect(self.directory / "synthetic.sqlite"))

    def test_clean_week(self):
        self.assertEqual(rehearse(self.directory, WEEK), dict(
            synthetic=True, verified=7, hold=False, restore_verified=False,
            alerts={}, reply={}, received={}))

    def test_gaps_no_report_damaged_observer_and_terminal_silence(self):
        bad = fixture(SLOTS[3])
        bad["observer"]["status"] = "PENDING"
        history = WEEK[1:2] + ((TICKS[2], None), (TICKS[3], encoded(bad))) + WEEK[4:-1]
        result = rehearse(self.directory, history)
        self.assertEqual(result["alerts"], {"2000-01-01": "MISSED_TICK", "2000-01-03": "NO_REPORT",
                                            "2000-01-04": "OBSERVER_MISMATCH", LAST: "MISSED_TICK"})
        self.assertEqual(result["verified"], 3)
        self.assertTrue(result["hold"])
        self.assertEqual(result["received"], dict.fromkeys(result["alerts"], True))
        self.assertEqual(result["reply"], dict.fromkeys(result["alerts"], "ACK"))

    def test_reopen_without_second_insert(self):
        result = rehearse(self.directory, ())
        self.assertEqual(len(result["alerts"]), 7)
        with self.database() as db:
            for table in ("week", "claim", "observer"):
                db.execute(f"""CREATE TRIGGER forbid_{table} BEFORE INSERT ON {table}
                               BEGIN SELECT RAISE(ABORT, 'duplicate attempt'); END""")
        self.assertEqual(rehearse(self.directory, ()), result)

    def test_interrupted_before_receiver(self):
        self.check_interruption("after_claim", False)

    def test_reply_lost_after_receipt(self):
        self.check_interruption("lost_reply", True)

    def check_interruption(self, fault, received):
        result = rehearse(self.directory, WEEK[:-1], interrupt=fault, day=LAST)
        self.assertEqual(result["reply"], {LAST: "UNKNOWN"})
        self.assertEqual(result["received"], {LAST: received})
        self.assertTrue(result["hold"])
        self.assertEqual(rehearse(self.directory, WEEK[:-1]), result)

    def test_wrong_receipt_never_counts_despite_ack(self):
        rehearse(self.directory, WEEK[:-1])
        with self.database() as db, db:
            db.execute("UPDATE observer SET event='wrong'")
        result = rehearse(self.directory, WEEK[:-1])
        self.assertEqual(result["reply"], {LAST: "ACK"})
        self.assertEqual(result["received"], {LAST: False})
        self.assertTrue(result["hold"])

    def test_changed_replay_blocked_even_with_same_alert_reason(self):
        history = WEEK[:-1] + ((TICKS[-1], b"{"),)
        rehearse(self.directory, history)
        with self.assertRaisesRegex(GateError, "CHANGED_WEEK"):
            rehearse(self.directory, WEEK[:-1] + ((TICKS[-1], b"["),))

    def test_missing_claim_blocks_replay(self):
        rehearse(self.directory, WEEK[:-1])
        with self.database() as db, db:
            db.execute("DELETE FROM claim")
        with self.assertRaisesRegex(GateError, "UNEXPECTED_EVENT"):
            rehearse(self.directory, WEEK[:-1])

    def test_missing_week_and_claim_cannot_rearm_interrupted_delivery(self):
        rehearse(self.directory, WEEK[:-1], interrupt="after_claim", day=LAST)
        with self.database() as db, db:
            db.execute("DELETE FROM week")
            db.execute("DELETE FROM claim")
        for history in (WEEK[:-1], WEEK, ()):
            with self.assertRaisesRegex(GateError, "CHANGED_WEEK"):
                rehearse(self.directory, history)
        with self.database() as db:
            for table in ("week", "claim", "observer"):
                self.assertEqual(db.execute(f"SELECT * FROM {table}").fetchall(), [])

    def test_empty_or_incomplete_database_is_not_a_new_week(self):
        path = self.directory / "synthetic.sqlite"
        path.touch()
        with self.assertRaisesRegex(GateError, "INVALID_JOURNAL"):
            rehearse(self.directory, ())
        self.assertEqual(path.stat().st_size, 0)
        with self.database() as db, db:
            db.execute("CREATE TABLE claim (day TEXT PRIMARY KEY, event TEXT, ack INTEGER)")
        with self.assertRaisesRegex(GateError, "INVALID_JOURNAL"):
            rehearse(self.directory, WEEK)

    def test_displaced_week_marker_cannot_validate_replay(self):
        rehearse(self.directory, WEEK)
        with self.database() as db, db:
            db.execute("UPDATE week SET id=2")
        with self.assertRaisesRegex(GateError, "CHANGED_WEEK"):
            rehearse(self.directory, WEEK)

    def test_duplicate_rows_cannot_be_collapsed_into_success(self):
        for table in ("claim", "observer"):
            with self.subTest(table=table), TemporaryDirectory() as directory:
                rehearse(directory, WEEK[:-1])
                with closing(sqlite3.connect(Path(directory) / "synthetic.sqlite")) as db, db:
                    db.execute(f"ALTER TABLE {table} RENAME TO original")
                    db.execute(f"CREATE TABLE {table} AS SELECT * FROM original UNION ALL SELECT * FROM original")
                    db.execute("DROP TABLE original")
                with self.assertRaisesRegex(GateError, "DUPLICATE_EVENT"):
                    rehearse(directory, WEEK[:-1])

    def test_deleted_receipt_keeps_original_ack_without_redelivery(self):
        rehearse(self.directory, WEEK[:-1])
        with self.database() as db, db:
            db.execute("DELETE FROM observer")
        result = rehearse(self.directory, WEEK[:-1])
        self.assertEqual(result["received"], {LAST: False})
        self.assertEqual(result["reply"], {LAST: "ACK"})
        self.assertTrue(result["hold"])

    def test_observer_write_failure_preserves_all_claims(self):
        connect = sqlite3.connect

        def failing_receiver(*args, **kwargs):
            db = connect(*args, **kwargs)
            db.set_authorizer(lambda op, table, *_: sqlite3.SQLITE_DENY
                              if op == sqlite3.SQLITE_INSERT and table == "observer" else sqlite3.SQLITE_OK)
            return db

        with patch.object(sqlite3, "connect", side_effect=failing_receiver), self.assertRaises(sqlite3.DatabaseError):
            rehearse(self.directory, ())
        result = rehearse(self.directory, ())
        self.assertEqual(len(result["alerts"]), 7)
        self.assertEqual(result["received"], dict.fromkeys(result["alerts"], False))
        self.assertEqual(result["reply"], dict.fromkeys(result["alerts"], "UNKNOWN"))
        self.assertTrue(result["hold"])
