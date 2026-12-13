"""Offline WI007 tests. No host process, mount operations or external connection."""
import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import roundtrip as trial
import seal

OUT = HERE.parents[3] / "build/WI-20261213-ATS-007"
ZIP = OUT / "synthetic.zip"
STATUS = """NoNewPrivs: 1
Seccomp: 2
CapBnd: 0
CapEff: 0
CapAmb: 0
CapInh: 0
CapPrm: 0"""
MOUNTS = """1 2 7:7 /work /work rw,nosuid,nodev,noexec - ext4 /dev/loop7 rw
3 2 7:7 /tmp-probe /tmp rw,nosuid,nodev,noexec - ext4 /dev/loop7 rw
4 2 7:7 /vartmp-probe /var/tmp rw,nosuid,nodev,noexec - ext4 /dev/loop7 rw"""
ID = "a" * 64
SUMMARY = b'{"message_type":"summary","snapshot_id":"' + ID.encode() + b'"}'


class Payload(unittest.TestCase):
    def setUp(self):
        self.assertEqual(OUT.resolve(strict=True), OUT)
        tmp = tempfile.TemporaryDirectory(dir=OUT)
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def test_verified(self):
        seal.verify(ZIP)
        with zipfile.ZipFile(ZIP) as archive:
            dump = archive.read("database.sql")
            self.assertEqual(dump.count(b"CREATE TABLE "), 52)
            self.assertEqual(dump.count(b"INSERT INTO "), 8)
            self.assertNotIn(b"CREATE USER ", dump)
            self.assertNotIn(b"GRANT ", dump)
            with zipfile.ZipFile(io.BytesIO(archive.read("app.jar"))) as jar:
                self.assertIn("BOOT-INF/classes/atstudio-b2-test", jar.namelist())

    def test_missing(self):
        with self.assertRaises(FileNotFoundError):
            seal.verify(self.base / "absent")

    def test_conflict(self):
        with self.assertRaises(FileExistsError):
            seal.inspect_zip(ZIP, self.base)

    def test_same_size_different_bytes(self):
        with patch.object(seal, "SHA256", "0" * 64), self.assertRaises(ValueError):
            seal.verify(ZIP)

    def test_unexpected_name(self):
        with patch.dict(seal.FILES, {"../escape": (0, "")}), self.assertRaises(ValueError):
            seal.verify(ZIP)

    def test_member_hash(self):
        with patch.dict(seal.FILES, {"database.sql": (97355, "0" * 64)}), self.assertRaises(ValueError):
            seal.verify(ZIP)

    def test_mount_identity(self):
        trial.check_mounts(MOUNTS)
        for altered in (MOUNTS.replace("7:7", "7:6", 1), MOUNTS.replace("/work ", "/other ", 1),
                        MOUNTS.replace("noexec", "exec", 1), MOUNTS + "\n" + MOUNTS,
                        MOUNTS + "\n5 2 7:7 /foreign /work/sub rw - ext4 /dev/loop7 rw"):
            with self.assertRaises(ValueError):
                trial.check_mounts(altered)

    def test_capabilities(self):
        trial.check_status(STATUS)
        for value in ("NoNewPrivs: 1", "CapEff: 0", "CapBnd: 0", "Seccomp: 2"):
            with self.assertRaises(ValueError):
                trial.check_status(STATUS.replace(value, value[:-1] + "3"))

    def test_summary(self):
        self.assertEqual(trial.snapshot_id(SUMMARY), ID)
        for altered in (SUMMARY + b"\n" + SUMMARY, SUMMARY.replace(b"aaaa", b"a", 1),
                        SUMMARY.replace(b"{", b'{"error_count":1,'), b""):
            with self.assertRaises(ValueError):
                trial.snapshot_id(altered)

    def test_closed_cli(self):
        result = subprocess.run([sys.executable, "-I", "-S", "-B", HERE / "roundtrip.py", "unexpected"],
                                capture_output=True, timeout=10)
        self.assertEqual((result.returncode, result.stdout.strip(), result.stderr), (2, b"HOLD", b""))

    def test_restic_failure(self):
        with (patch.object(trial, "WORK", self.base), patch.object(trial, "INPUT", ZIP),
              patch.object(subprocess, "run", side_effect=subprocess.TimeoutExpired("restic", 1)) as run,
              self.assertRaises(subprocess.TimeoutExpired)):
            trial.exercise()
        run.assert_called_once()

    def test_roundtrip(self):
        def tool(argv, **kwargs):
            if "backup" in argv:
                data = SUMMARY
            elif "restore" in argv:
                self.assertIn(ID, argv)
                seal.inspect_zip(ZIP, self.base / "restored")
                data = b""
            else:
                self.assertIn("init", argv)
                data = b""
            return subprocess.CompletedProcess(argv, 0, data, b"")

        with (patch.object(trial, "WORK", self.base), patch.object(trial, "INPUT", ZIP),
              patch.object(subprocess, "run", side_effect=tool) as run):
            trial.exercise()
            self.assertEqual(run.call_count, 3)
        unexpected = self.base / "restored" / "extra"
        unexpected.touch()
        with self.assertRaises(ValueError):
            seal.inventory(self.base / "restored")


if __name__ == "__main__":
    unittest.main()
