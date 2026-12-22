"""Offline boundary cases for the synthetic KST allocation and relay."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from datetime import datetime
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import Mock, patch

from package_runner import KST, Metered, Reservations, SAMPLE
import test_vps as vps

DAY = "2026-12-31"
RELEASE = "ats-pc-15-20261220"
LAST = datetime(2026, 12, 31, 23, 59, 59, tzinfo=KST).timestamp()
SUBMIT = (10, vps.USER, "title", "body", "a" * 32, "b" * 32)


class AllocationTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.path = self.root / "quota.sqlite"

    def test_plan_year(self) -> None:
        with self.assertRaises(RuntimeError):
            replace(SAMPLE, month="0000-12").validate()

    def test_replacement_under_active_book(self) -> None:
        plan = replace(SAMPLE, spent=(1, 0, 0, 0))
        book = Reservations.fixture(self.path, "VPS", plan)
        book.take("B2", "a" * 32, DAY)
        self.path.rename(self.root / "prior.sqlite")
        Reservations.fixture(self.path, "VPS", plan)
        with self.assertRaises(RuntimeError):
            book.take("B2", "b" * 32, DAY)

    def test_partial_history_after_restart(self) -> None:
        book = Reservations.fixture(self.path, "VPS", SAMPLE)
        book.take("B2", "a" * 32, DAY)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DELETE FROM holds")
        with self.assertRaises(RuntimeError):
            Reservations(self.path, "VPS", SAMPLE).take("B2", "a" * 32, DAY)

    def test_month_changes_after_reservation(self) -> None:
        book = Reservations.fixture(self.path, "VPS", SAMPLE)
        bridge = vps.Fake()
        clock = Mock(side_effect=[LAST, LAST + 1])
        result = Metered(bridge, book, clock).submit(*SUBMIT)
        self.assertEqual(result, {"status": "REFUSED"})
        self.assertFalse(bridge.calls)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT event FROM holds").fetchall(), [(SUBMIT[-2],)])

    def test_kst_midnight_and_worker_window(self) -> None:
        for month_end in (LAST + 1, LAST + 1 - 86400):
            for left in (1, 20, 21):
                path = self.root / f"{month_end}-{left}"
                book = Reservations.fixture(path, "VPS", SAMPLE)
                bridge = vps.Fake()
                result = Metered(bridge, book, lambda: month_end - left).submit(*SUBMIT)
                self.assertEqual(result["status"], "ACCEPTED" if left > 20 else "REFUSED")
                self.assertEqual(len(bridge.calls), int(left > 20))

    def test_expiration_before_and_during_sqlite_reservation(self) -> None:
        for before, ticks in ((True, (10,)), (False, (9, 10))):
            book = Reservations.fixture(self.root / str(before), "VPS", SAMPLE)
            bridge = vps.Fake()
            with patch("package_runner.monotonic", side_effect=ticks):
                result = Metered(bridge, book, lambda: LAST - 60).submit_claim(
                    *SUBMIT, day=DAY, deadline=10)
            self.assertEqual(result, {"status": "REFUSED"})
            self.assertFalse(bridge.calls)
            with closing(sqlite3.connect(book.path)) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM holds").fetchone(), (int(not before),))

    def test_last_unit_concurrent_relay_and_restart(self) -> None:
        plan = replace(SAMPLE, spent=(1, 0, 0, 0))
        for same in (True, False):
            for lost in (True, False):
                with self.subTest(same_event=same, response_lost=lost):
                    case = vps.Tests()
                    case.setUp()
                    self.addCleanup(case.doCleanups)
                    case.now -= 3600
                    if lost:
                        case.fake.reply = TimeoutError()
                    path = self.root / f"{same}-{lost}"
                    book = Reservations.fixture(path, "VPS", plan)
                    relay = case.open(Metered(case.fake, book, lambda: case.now))
                    gate = Barrier(8, timeout=5)

                    def request(i: int, *, concurrent: bool = False) -> bool:
                        user = vps.USER if same else str(i) + vps.USER
                        raw = vps.mime(10, user, "shared" if same else str(i))
                        if concurrent:
                            gate.wait()
                        try:
                            relay.deliver(raw, user)
                            return True
                        except vps.Refusal:
                            return False

                    with ThreadPoolExecutor(8) as pool:
                        results = list(pool.map(lambda i: request(i, concurrent=True), range(8)))
                    self.assertEqual(any(results), not lost)
                    self.assertEqual(len(case.fake.calls), 1)
                    book = Reservations(path, "VPS", plan)
                    relay = case.open(Metered(case.fake, book, lambda: case.now))
                    replays = sum(request(i) for i in range(8))
                    self.assertEqual(replays, 0 if lost else (8 if same else 1))
                    self.assertEqual(len(case.fake.calls), 1)
                    with closing(sqlite3.connect(path)) as db:
                        self.assertEqual(db.execute("SELECT route,units FROM holds").fetchall(),
                                         [("B2", 1)])
                    rows = case.query("SELECT submission FROM nhn_attempt")
                    self.assertEqual(rows.count(("unknown" if lost else "accepted",)), 1)
                    self.assertEqual(rows.count(("refused",)), 0 if same else 7)

    def test_refusal_and_authorized_replacement_after_new_month(self) -> None:
        case = vps.Tests()
        case.setUp()
        case.now -= 60
        self.addCleanup(case.doCleanups)
        clock = lambda: case.now
        book = Reservations.fixture(self.path, "VPS", replace(SAMPLE, spent=(2, 0, 0, 0)))
        relay = case.open(Metered(case.fake, book, clock))
        with self.assertRaises(vps.Refusal):
            relay.deliver(vps.mime(), vps.USER)
        self.assertFalse(case.fake.calls)
        self.assertEqual(case.query("SELECT submission FROM nhn_attempt"), [("refused",)])
        case.now += 120
        book = Reservations.fixture(self.root / "jan", "VPS", replace(SAMPLE, month="2027-01"))
        relay = case.open(Metered(case.fake, book, clock))
        for event in ("one", "two"):
            with self.assertRaises(vps.Refusal):
                relay.deliver(vps.mime(event=event), vps.USER)
        self.assertFalse(case.fake.calls)
        relay.review_refusal(vps.key(), vps.USER, vps.key("two"), approved=True)
        relay.deliver(vps.mime(event="two"), vps.USER)
        relay.deliver(vps.mime(event="two"), vps.USER)
        with self.assertRaises(vps.Refusal):
            relay.deliver(vps.mime(), vps.USER)
        self.assertEqual(len(case.fake.calls), 1)

    def test_worker_loss_stays_unknown_across_restart(self) -> None:
        case = vps.Tests()
        case.setUp()
        case.now -= 60
        self.addCleanup(case.doCleanups)
        case.fake.reply = TimeoutError()
        book = Reservations.fixture(self.path, "VPS", SAMPLE)
        for _ in range(2):
            relay = case.open(Metered(case.fake, book, lambda: case.now))
            with self.assertRaises(vps.Refusal):
                relay.deliver(vps.mime(), vps.USER)
            with self.assertRaises(vps.Refusal):
                relay.review_refusal(vps.key(), vps.USER, vps.key("new"), approved=True)
            book = Reservations(self.path, "VPS", SAMPLE)
        self.assertEqual(case.query("SELECT submission FROM nhn_attempt"), [("unknown",)])
        self.assertEqual(len(case.fake.calls), 1)

    def test_trial_requires_both_units_on_one_release(self) -> None:
        insufficient = replace(SAMPLE, spent=(0, 0, 0, 1))
        short = Reservations.fixture(self.root / "short", "TRIAL", insufficient)
        with self.assertRaises(RuntimeError):
            short.take("TRIAL", RELEASE, DAY)
        with closing(sqlite3.connect(short.path)) as db:
            self.assertFalse(db.execute("SELECT 1 FROM holds").fetchall())
        trial = Reservations.fixture(self.path, "TRIAL", SAMPLE)
        for args in (("PC", DAY, DAY), ("TRIAL", "other", DAY),
                     ("TRIAL", RELEASE, "2027-01-01")):
            with self.assertRaises(RuntimeError):
                trial.take(*args)

        def claim(_: int) -> int:
            try:
                return Reservations(self.path, "TRIAL", SAMPLE).take("TRIAL", RELEASE, DAY)
            except RuntimeError:
                return 0

        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(sorted(pool.map(claim, range(4))), [0, 0, 0, 2])
        self.assertEqual(claim(0), 0)

    def test_partition_across_all_routes(self) -> None:
        bookings = []
        for host, route, events in (("VPS", "B2", ("a" * 32, "b" * 32)),
                                    ("VPS", "OPERATOR", ("c" * 32,)),
                                    ("PC", "PC", ("2026-12-18", "2026-12-19")),
                                    ("TRIAL", "TRIAL", (RELEASE,))):
            path = self.root / host
            if not path.exists():
                Reservations.fixture(path, host, SAMPLE)
            book = Reservations(path, host, SAMPLE)
            for event in events:
                bookings.append(book.take(route, event, event if route == "PC" else DAY))
            with self.assertRaises(RuntimeError):
                book.take(route, DAY if route == "PC" else (
                    RELEASE if route == "TRIAL" else "d" * 32), DAY)
        self.assertEqual(sum(bookings) + SAMPLE.other, SAMPLE.total)
        self.assertEqual(SAMPLE.total * SAMPLE.unit_milliwon, SAMPLE.budget_milliwon)


if __name__ == "__main__":
    unittest.main()
