from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sqlite3
from contextlib import closing
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import package_kits as kits
from package_runner import Reservations, SAMPLE, run_pc, run_vps


class KitTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def unpack(self, host):
        data = kits.kit(host)
        self.assertEqual(kits.kit(host), data)
        with ZipFile(BytesIO(data)) as archive:
            index = json.loads(archive.read("offline-manifest.json"))
            self.assertEqual(set(archive.namelist()), set(index) | {"offline-manifest.json"})
            for name, digest in index.items():
                self.assertEqual(sha256(archive.read(name)).hexdigest(), digest)
            archive.extractall(self.root)
        return self.root / kits.MAIL / "package_runner.py"

    def exercise(self, host):
        runner = self.unpack(host)
        result = subprocess.run([sys.executable, "-ISB", str(runner)], cwd=self.root,
                                capture_output=True, timeout=65, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_vps_zip(self):
        self.assertEqual(self.exercise("VPS"), dict(member="ACCEPTED", probe="ACCEPTED",
                                                   backupOwner="B2", reservations=3))

    def test_pc_zip(self):
        self.assertEqual(self.exercise("PC"), {d: dict(backup="UNKNOWN", alert="ACCEPTED")
                                              for d in ("2026-12-18", "2026-12-19")})

    def test_corrupt_worker(self):
        runner = self.unpack("VPS")
        (runner.parent / "dist/nhn-mail.jar").write_bytes(b"wrong")
        result = subprocess.run([sys.executable, "-ISB", str(runner)], cwd=self.root,
                                capture_output=True, timeout=25)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"CANDIDATE_HOLD", result.stderr)

    def test_wrong_worker_at_build(self):
        (self.root / "nhn-mail.jar").write_bytes(b"changed")
        with patch.object(kits, "DIST", self.root), self.assertRaisesRegex(ValueError, "PIN_MISMATCH"):
            kits.kit("PC")

    def test_runner_and_backup_pins_before_publication(self) -> None:
        for pins, source in ((kits.COMMON, "package_runner.py"),
                             (kits.FILES["VPS"], "vps_backup.py")):
            with patch.dict(pins, {kits.MAIL + source: "0" * 64}):
                with self.assertRaisesRegex(ValueError, "PIN_MISMATCH"):
                    kits.publish(self.root)
            self.assertFalse(list(self.root.glob("*.zip")))

    def test_timeout(self):
        for value in ("10000", "20000", "44999", None):
            with self.assertRaises(RuntimeError):
                run_vps(self.root, SAMPLE, value)

    def test_unreconciled_or_overcommitted(self):
        for update in (dict(other=None), dict(reconciled=1), dict(budget_milliwon=7999),
                       dict(other=2), dict(total=7), dict(unit_milliwon=0), dict(spent=(3, 0, 0, 0)),
                       dict(allocation=(0, 0, 0, 3)), dict(spent=(False, 0, 0, 0))):
            with self.assertRaises(RuntimeError):
                replace(SAMPLE, **update).validate()

    def test_concurrent_last_slot_and_restart(self):
        path = self.root / "book"
        plan = replace(SAMPLE, spent=(1, 0, 0, 0))
        book = Reservations.fixture(path, "VPS", plan)
        def attempt(i):
            try:
                return book.take("B2", str(i)*32, "2026-12-19")
            except RuntimeError:
                return 0
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(attempt, [1, 2])), 1)
        for route, event, day, change in (
            ("B2", "3"*32, "2026-12-19", plan), ("OPERATOR", "4"*32, "2027-01-01", plan),
            ("PC", "2026-12-19", "2026-12-19", plan), ("OPERATOR", "5"*32, "2026-12-19", SAMPLE)):
            with self.assertRaises(RuntimeError):
                Reservations(path, "VPS", change).take(route, event, day)
        with self.assertRaises(FileExistsError):
            Reservations.fixture(path, "VPS", plan)

    def test_no_quota_no_submit(self):
        with patch("offline_bridge._Offline.submit") as submit:
            with self.assertRaises(RuntimeError):
                run_vps(self.root, replace(SAMPLE, spent=(2, 0, 0, 0)), "45000")
            submit.assert_not_called()

    def test_pc_hold_and_continue(self):
        with patch.dict("os.environ"), patch("offline_bridge._Offline.submit", side_effect=TimeoutError) as submit:
            result = run_pc(self.root, SAMPLE)
            self.assertEqual(submit.call_count, 2)
        self.assertEqual(result, {d: dict(backup="UNKNOWN", alert="LOCAL_WARNING")
                                  for d in ("2026-12-18", "2026-12-19")})

    def test_pc_quota_preserves_observation(self):
        with patch.dict("os.environ"), patch("offline_bridge._Offline.submit") as submit:
            result = run_pc(self.root, replace(SAMPLE, spent=(0, 0, 2, 0)))
            submit.assert_not_called()
        self.assertEqual(result["2026-12-19"], dict(backup="UNKNOWN", alert="LOCAL_WARNING"))

    def test_pc_stale_budget_preserves_both_observations(self) -> None:
        with patch.dict("os.environ"), patch("offline_bridge._Offline.submit") as submit:
            result = run_pc(self.root, replace(SAMPLE, reconciled=False))
            submit.assert_not_called()
        self.assertEqual(result, {d: dict(backup="UNKNOWN", alert="LOCAL_WARNING")
                                  for d in ("2026-12-18", "2026-12-19")})

    def test_pc_verified_backups_use_no_capacity(self) -> None:
        from test_pc_candidate import PcTests
        case = PcTests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        book = Reservations.fixture(self.root / "quota.sqlite", "PC", SAMPLE)
        channel = case.receipt_channel()

        def reserve(event: str, day: str) -> int:
            return book.take("PC", event, day)

        for _ in range(2):
            result = case.client().observe(case.public, channel, reserve=reserve)
            self.assertEqual(result, "VERIFIED")
        with closing(sqlite3.connect(book.path)) as db:
            self.assertEqual(db.execute("SELECT reserved FROM usage").fetchall(), [(0,)])
        case.bridge.submit.assert_not_called()
