"""Offline checks for the exact WI036 host probe. Run with isolated unittest discovery."""
import ast
from contextlib import ExitStack
import hashlib
from pathlib import Path
import stat
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

import render as r


def module(raw: bytes) -> ModuleType:
    result = ModuleType("fixture_probe")
    exec(compile(raw, "host_check.py", "exec"), result.__dict__)
    return result


class HostDerivative(unittest.TestCase):
    def setUp(self) -> None:
        self.stack = self.enterContext(ExitStack())
        self.stack.enter_context(patch("socket.socket", side_effect=AssertionError("network")))
        self.stack.enter_context(patch("subprocess.Popen", side_effect=AssertionError("process")))
        self.data = r.render()
        self.probe = module(self.data)
        temp = tempfile.TemporaryDirectory(dir=r.OUTPUT.parent)
        self.tmp = Path(temp.name)
        self.addCleanup(lambda: self.assertFalse(self.tmp.exists()))
        self.enterContext(temp)

    def test_repeat_and_archive_rejection(self) -> None:
        self.assertEqual(r.render(), self.data)
        self.assertTrue(self.probe.check_archive(r.ARCHIVE))
        self.assertFalse(self.probe.check_archive(r.BUILD / "WI-20261212-ATS-031/b2-daily.zip"))
        path = self.tmp / "b2-daily.zip"
        raw = r.ARCHIVE.read_bytes()
        for bad in (raw[:-1], raw + b"\x00", bytes([raw[0] ^ 1]) + raw[1:]):
            path.write_bytes(bad)
            self.assertFalse(self.probe.check_archive(path))
            with patch.object(r, "ARCHIVE", path), self.assertRaises(ValueError):
                r.render()

    def test_changed_or_missing_source_is_never_trusted(self) -> None:
        sample = self.tmp / "host_check.py"
        with patch.object(r, "BASE", sample):
            with self.assertRaises(FileNotFoundError):
                r.render()
            sample.write_bytes(b"unsupported")
            with self.assertRaisesRegex(ValueError, "WI032_DRIFT"):
                r.render()

    def test_inherited_functions_and_mandatory_archive(self) -> None:
        def functions(raw: bytes) -> dict:
            return {node.name: ast.dump(node) for node in ast.parse(raw).body
                    if isinstance(node, ast.FunctionDef)}
        old, new = functions(r.BASE.read_bytes()), functions(self.data)
        self.assertEqual(set(new) - set(old), {"pinned_restic"})
        self.assertEqual([name for name in old if old[name] != new[name]], ["tools"])
        self.assertIn("archive", self.probe.REQUIRED)
        facts = dict.fromkeys(self.probe.REQUIRED, True)
        self.assertEqual(self.probe.assess(facts), [])
        self.assertEqual(self.probe.assess(dict(facts, archive=False)), ["ARCHIVE"])
        self.assertEqual(self.probe.assess(dict(facts, tools=False)), ["TOOLS"])
        self.assertNotIn("/usr/bin/restic", self.data.decode())

    def test_exact_versioned_path_and_trusted_parents(self) -> None:
        self.assertEqual(self.probe.RESTIC, "/opt/atstudio-backup/bin/restic-0.19.1-wi069")
        self.assertEqual(self.probe.RESTIC_SHA,
                         "20d4142678d0d95ec11a4759def1b73fd9190abc9ca19e4b62d067c0b387e639")
        with patch.object(self.probe, "trusted", return_value=False) as trusted:
            self.assertFalse(self.probe.pinned_restic())
            trusted.assert_called_once_with(Path(self.probe.RESTIC), executable=True)

    def test_executable_digest_and_missing_file(self) -> None:
        sample = self.tmp / "fixture"
        sample.write_bytes(b"trusted")
        with (patch.object(self.probe, "RESTIC", str(sample)),
              patch.object(self.probe, "RESTIC_SHA", hashlib.sha256(b"trusted").hexdigest()),
              patch.object(self.probe, "trusted", return_value=True)):
            self.assertTrue(self.probe.pinned_restic())
            sample.write_bytes(b"altered")
            self.assertFalse(self.probe.pinned_restic())
            with patch.object(Path, "lstat", side_effect=FileNotFoundError):
                with self.assertRaises(FileNotFoundError):
                    self.probe.pinned_restic()

    def test_reject_multilink_nonregular_and_replacement(self) -> None:
        sample = self.tmp / "sample"
        sample.write_bytes(b"fixture")
        with (patch.object(self.probe, "RESTIC", str(sample)),
              patch.object(self.probe, "trusted", return_value=True)):
            for mode, links in ((stat.S_IFREG, 2), (stat.S_IFLNK, 1), (stat.S_IFDIR, 1)):
                info = SimpleNamespace(st_mode=mode, st_nlink=links)
                with patch.object(Path, "lstat", return_value=info):
                    self.assertFalse(self.probe.pinned_restic())
            with patch.object(r.os.path, "samestat", return_value=False):
                self.assertFalse(self.probe.pinned_restic())

    def test_existing_output_preserved(self) -> None:
        sample = self.tmp / "host_check.py"
        sample.write_bytes(b"prior output")
        with patch.object(r, "OUTPUT", sample), patch.object(sys, "argv", ["render.py"]):
            with self.assertRaises(FileExistsError):
                r.main()
            with patch.object(sys, "argv", ["render.py", "--check"]):
                with self.assertRaises(ValueError):
                    r.main()
        self.assertEqual(sample.read_bytes(), b"prior output")
