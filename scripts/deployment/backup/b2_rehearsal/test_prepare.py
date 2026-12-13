"""Offline integration checks for WI034. Only use disposable destinations."""
from contextlib import redirect_stderr
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare
sys.path.pop(0)


class Preparation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.files = prepare.reproduce()

    def setUp(self) -> None:
        tmp = TemporaryDirectory(prefix="ats-wi034-test-")
        self.temp = Path(tmp.name)
        self.addCleanup(lambda: self.assertFalse(self.temp.exists()))
        self.addCleanup(tmp.cleanup)
        self.out = self.temp / "out"

    def test_isolated_rebuild_and_exact_inventory(self) -> None:
        self.assertEqual(self.files, prepare.reproduce())
        data = self.files[prepare.BUNDLE]
        self.assertEqual(sha256(data).hexdigest(),
                         "adba0f8b2b88a9daea6d8c6236ae94c6d2ad2ab99003058653de03165816053a")
        with ZipFile(BytesIO(data)) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(archive.namelist(), ["SHA256SUMS", "b2-daily.zip", "host_check.py"])
            expected = ""
            for path in (prepare.WORKER, prepare.HOST):
                self.assertEqual(archive.read(path.name), path.read_bytes())
                expected += f"{prepare.PINS[path]}  {path.name}\n"
            self.assertEqual(archive.read("SHA256SUMS").decode(), expected)
            self.assertTrue(all(info.external_attr >> 16 == 0o100644
                                for info in archive.infolist()))

    def test_bundled_cli_refuses_non_host_invocation(self) -> None:
        with ZipFile(BytesIO(self.files[prepare.BUNDLE])) as archive:
            script = self.temp / "host_check.py"
            script.write_bytes(archive.read(script.name))
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", str(script),
             "--archive", "/run/atstudio-b2-rehearsal-input/b2-daily.zip"],
            capture_output=True, stdin=subprocess.DEVNULL, timeout=10,
        )
        self.assertEqual((result.returncode, result.stderr), (2, b""))
        self.assertEqual(json.loads(result.stdout), {
            "kind": "B2_HOST_PREREQUISITES", "ready": False, "blockers": ["INVOCATION"],
        })

    def test_example_is_local_and_disabled(self) -> None:
        prepare.publish(self.out, self.files)
        example = self.out / prepare.EXAMPLE
        report = json.loads(example.read_bytes())
        self.assertEqual(report["status"], "SYNTHETIC_ONLY")
        for flag in ("armed", "installed", "runnable_timer", "pc_enrollment_created",
                     "historical_pc_direct_use"):
            self.assertIs(report[flag], False)
        self.assertIs(report["requires_new_pc_adapter"], True)
        self.assertEqual(report["archive_sha256"], prepare.PINS[prepare.WORKER])
        self.assertEqual([row["day"] for row in report["dates"]],
                         [f"2026-12-{d}" for d in range(13, 20)])
        self.assertEqual(report["limits"]["dump_bytes"], 16 * 1024**2)
        self.assertEqual(prepare.run(prepare.CALENDAR, "--first", prepare.FIRST,
                                     "--check", str(example)).strip(), b"SYNTHETIC_CALENDAR_MATCH")

    def test_collision_and_foreign_file_preserved(self) -> None:
        prepare.publish(self.out, self.files)
        with self.assertRaises(FileExistsError):
            prepare.publish(self.out, self.files)
        foreign = self.out / "unexpected.txt"
        foreign.write_bytes(b"untouched")
        with self.assertRaises(ValueError):
            prepare.verify(self.out, self.files)
        with self.assertRaises(FileExistsError):
            prepare.publish(self.out, self.files)
        self.assertEqual(foreign.read_bytes(), b"untouched")
        for name, data in self.files.items():
            self.assertEqual((self.out / name).read_bytes(), data)

    def test_missing_or_edited_output(self) -> None:
        for name, data in self.files.items():
            with self.subTest(name=name):
                out = self.temp / name
                prepare.publish(out, self.files)
                (out / name).write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
                with self.assertRaises(ValueError):
                    prepare.verify(out, self.files)
                (out / name).unlink()
                with self.assertRaises(ValueError):
                    prepare.verify(out, self.files)

    def test_changed_or_absent_inputs_block_before_subprocess(self) -> None:
        with patch.object(prepare, "run", side_effect=AssertionError("unexpected child")):
            for path, digest in prepare.PINS.items():
                with self.subTest(name=path.name):
                    copy = self.temp / path.name
                    with patch.dict(prepare.PINS, {copy: digest}, clear=True):
                        with self.assertRaises(FileNotFoundError):
                            prepare.reproduce()
                        raw = path.read_bytes()
                        copy.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
                        with self.assertRaises(ValueError):
                            prepare.reproduce()

    def test_wi020_inventory_required_before_validation(self) -> None:
        manifest = self.temp / "SHA256SUMS"
        original = (prepare.RELEASE / manifest.name).read_bytes()
        with patch.object(prepare, "RELEASE", self.temp), patch.object(prepare, "run") as run:
            manifest.write_bytes(original[:-1])
            with self.assertRaises(ValueError):
                prepare.check_release()
            manifest.write_bytes(original)
            candidate = self.temp / "candidate"
            candidate.mkdir()
            (candidate / "foreign").write_bytes(b"synthetic")
            with self.assertRaises(ValueError):
                prepare.check_release()
            run.assert_not_called()

    def test_rebuilt_worker_drift_and_temporary_cleanup(self) -> None:
        with patch.object(prepare, "check_release"), patch.object(prepare, "run") as run:
            def drift(script: Path, dest: str) -> bytes:
                self.assertEqual(script, prepare.PACKAGE)
                Path(dest).write_bytes(b"unexpected")
                return b""

            run.side_effect = drift
            with self.assertRaises(ValueError):
                prepare.reproduce()
            self.assertFalse(Path(run.call_args.args[1]).parent.exists())

    def test_cli_refuses_unexpected_args_and_redacts_errors(self) -> None:
        for args in (["--install"], ["--first", prepare.FIRST]):
            result = subprocess.run(
                [sys.executable, "-I", "-S", "-B", prepare.__file__, *args],
                capture_output=True, timeout=10, stdin=subprocess.DEVNULL,
            )
            self.assertEqual((result.returncode, result.stdout, result.stderr.strip()),
                             (2, b"", b"PREPARATION_HOLD"))
        with (patch.object(sys, "argv", ["prepare.py", "--check"]),
              patch.object(sys, "flags", isolated=True, no_site=True, optimize=False),
              patch.object(sys, "dont_write_bytecode", True),
              patch.object(prepare, "reproduce", side_effect=ValueError("private detail")) as run,
              redirect_stderr(StringIO()) as err):
            self.assertEqual(prepare.main(), 2)
            run.assert_called_once()
            self.assertEqual(err.getvalue(), "PREPARATION_HOLD\n")


if __name__ == "__main__":
    unittest.main()
