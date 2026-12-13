"""Offline only. No real authority, cgroups, native actions, mail, SSH or repository."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
OUT = BUILD / "WI-20261213-ATS-011"
ZIP = BUILD / "WI-20261212-ATS-045/b1-final.zip"
sys.path.insert(0, str(HERE))
import adapter as a


class Adapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        OUT.mkdir(exist_ok=True)
        a.need(OUT.resolve(strict=True) == OUT)
        cls.raw = a.regular(ZIP, a.SIZE)
        cls.contents = a.members(cls.raw)

    def setUp(self):
        for api in ("socket.socket", "subprocess.Popen"):
            self.enterContext(patch(api, side_effect=AssertionError("outside fixture")))
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=OUT)))
        for name, raw in self.contents.items():
            (self.base / name).write_bytes(raw)
        self.module = Mock()
        self.module.EXTERNAL = self.base
        self.module.record.return_value = {"custody_sha256": a.MANIFEST_SHA, "not_after": 0}
        self.module.timestamp.return_value = 2710
        self.module.run_once.return_value = dict(a.EXPECTED)
        self.module.encoded = lambda data: json.dumps(data, sort_keys=True)
        self.enterContext(patch.object(a.time, "time", return_value=1000))

    def imported(self, unit):
        names = {x[:-3] for x in self.contents if x.endswith(".py")}
        existing = names.intersection(sys.modules)
        def restore():
            for name in names - existing:
                sys.modules.pop(name, None)
        self.addCleanup(restore)
        self.enterContext(patch.object(sys, "path", list(sys.path)))
        return a.load(self.base, unit, native=False)

    def test_worker_source_import(self):
        job = self.imported(a.WORKER)
        self.assertTrue(callable(job.run_once))
        self.assertEqual(job.policy.WORKER, a.WORKER)

    def test_cache_source_import(self):
        watcher = self.imported(a.CACHE)
        self.assertTrue(callable(watcher.main))

    def test_injected_module(self):
        with patch.dict(sys.modules, {"daily_watch": Mock()}), self.assertRaises(a.Hold):
            self.imported(a.CACHE)

    def test_archive_changed(self):
        with self.assertRaises(a.Hold):
            a.members(b"!" + self.raw[1:])

    def test_tree_missing(self):
        (self.base / "final_scope.py").rename(self.base / "other.py")
        with self.assertRaises(a.Hold):
            self.imported(a.WORKER)

    def test_tree_extra_cache(self):
        (self.base / "__pycache__").mkdir()
        with self.assertRaises(a.Hold):
            self.imported(a.WORKER)

    def test_changed_other_role(self):
        (self.base / "daily_watch.py").write_bytes(b"pass")
        with self.assertRaises(a.Hold):
            self.imported(a.WORKER)

    def test_hardlink(self):
        with tempfile.TemporaryDirectory(dir=OUT) as sibling:
            (Path(sibling) / "copy").hardlink_to(self.base / "final_job.py")
            with self.assertRaises(a.Hold):
                self.imported(a.WORKER)

    def test_path_mismatch(self):
        with self.assertRaises(a.Hold):
            a.checked_tree(self.base)

    def test_no_native_on_wrong_unit(self):
        self.assertEqual(a.service("unrelated.service", python_sha256=""), "HOLD")

    def test_malformed_pin(self):
        for pin in (None, "", "A"*64):
            with self.assertRaises(a.Hold):
                a.dispatch(self.module, a.WORKER, pin)
        self.module.run_once.assert_not_called()

    def test_worker_redacted(self):
        self.assertEqual(a.dispatch(self.module, a.WORKER, "a"*64), "REVIEW_REQUIRED")
        self.module.run_once.assert_called_once_with("a"*64)

    def test_native_worker_missing_sdk(self):
        with patch.object(a.sys,"platform","linux"), patch.object(a.os,"geteuid",return_value=0,create=True), \
                patch.object(Path,"read_text",return_value="0::/system.slice/"+a.WORKER), \
                patch.dict(a.os.environ,INVOCATION_ID="a"*32), patch.object(a,"regular",return_value=b"py"), \
                patch.object(a, "load",return_value=self.module), patch.dict(a.sys.modules, {"boto3": None}):
            self.assertEqual(a.service(a.WORKER, python_sha256=a.digest(b"py"), external_pin="a"*64), "HOLD")
        self.module.run_once.assert_not_called()

    def test_cache_does_not_capture(self):
        self.module.main.return_value = None
        with self.assertRaises(a.Hold):
            a.dispatch(self.module, a.CACHE, "a"*64)
        self.assertEqual(a.dispatch(self.module, a.CACHE, None), "CACHE_EXITED")
        self.module.main.assert_called_once_with()
        self.module.run_once.assert_not_called()

    def test_expiring_window(self):
        self.module.timestamp.return_value = 2709
        with self.assertRaises(a.Hold):
            a.dispatch(self.module, a.WORKER, "a"*64)
        self.module.run_once.assert_not_called()

    def test_bad_manifest(self):
        self.module.record.return_value["custody_sha256"] = "a"*64
        with self.assertRaises(a.Hold):
            a.dispatch(self.module, a.WORKER, "a"*64)
        self.module.run_once.assert_not_called()

    def test_unconfirmed_result(self):
        self.module.run_once.return_value["restore_verified"] = 0
        with self.assertRaises(a.Hold):
            a.dispatch(self.module, a.WORKER, "a"*64)
        self.module.run_once.assert_called_once()

    def test_no_retry(self):
        self.module.run_once.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            a.dispatch(self.module, a.WORKER, "a"*64)
        self.module.run_once.assert_called_once()


if __name__ == "__main__":
    unittest.main()
