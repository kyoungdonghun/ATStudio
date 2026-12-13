"""Windows tests simulate POSIX permission bits. No host collection or SSH."""
import base64
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare
import stage


class Field(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(dir=prepare.OUT)
        self.addCleanup(work.cleanup)
        self.directory = Path(work.name) / "input"
        self.files = prepare.inputs()
        self.status = {}
        # Windows does not implement the Linux umask/mode representation.
        if sys.platform == "win32":
            modes = patch.object(stage.stat, "S_IMODE", lambda mode:
                                 0o700 if stage.stat.S_ISDIR(mode) else 0o600)
            modes.start()
            self.addCleanup(modes.stop)

    def run_stage(self, answers):
        with patch.object(stage, "sample", side_effect=answers):
            stage.inspect(self.directory, "stage", self.files, self.status)

    def test_payload_inventory(self):
        for mode in ("observe", "stage"):
            scope = {"__name__": "check"}
            exec(prepare.render(mode), scope)
            self.assertEqual(scope["MODE"], mode)
            files = {key: base64.b64decode(value, validate=True)
                     for key, value in scope["PAYLOAD"].items()}
            self.assertEqual(files, self.files if mode == "stage"
                             else {stage.PROBE: self.files[stage.PROBE]})

    def test_readonly(self):
        with patch.object(stage, "sample", return_value=["ARCHIVE"]):
            stage.inspect(self.directory, "observe", {stage.PROBE: self.files[stage.PROBE]}, self.status)
        self.assertFalse(self.directory.exists())
        self.assertEqual(self.status, {"before": ["ARCHIVE"]})

    def test_success(self):
        self.run_stage([["ARCHIVE"], []])
        self.assertEqual(self.status["staged"], [])
        self.assertEqual(self.status["cleanup"], "VERIFIED")
        self.assertFalse(self.directory.exists())

    def test_missing_or_changed(self):
        for data in (None, b"bad"):
            files = self.files.copy()
            if data is None:
                del files[stage.WORKER]
            else:
                files[stage.WORKER] = data
            with self.assertRaises(ValueError):
                stage.inspect(self.directory, "stage", files, {})
        self.assertFalse(self.directory.exists())

    def test_conflict(self):
        self.directory.mkdir()
        with self.assertRaises(ValueError):
            self.run_stage([])
        self.assertTrue(self.directory.exists())

    def test_clock(self):
        self.run_stage([["ARCHIVE", "QUIET_WINDOW"]])
        self.assertNotIn("staged", self.status)
        self.assertFalse(self.directory.exists())

    def test_failed_child(self):
        with self.assertRaises(TimeoutError):
            self.run_stage([["ARCHIVE"], TimeoutError()])
        self.assertFalse(self.directory.exists())
        self.assertEqual(self.status["cleanup"], "VERIFIED")

    def test_conflict_preserved(self):
        extra = self.directory / "other"
        def sample(_):
            if not self.directory.exists():
                return ["ARCHIVE"]
            extra.write_bytes(b"x")
            return []
        with self.assertRaises(ValueError):
            self.run_stage(sample)
        self.assertEqual(extra.read_bytes(), b"x")
        self.assertEqual(self.status["cleanup"], "UNCONFIRMED")

    def test_protocol(self):
        raw = (json.dumps(dict(kind="B2_HOST_PREREQUISITES", ready=True, blockers=[]))+"\n").encode()
        for code, out, err in [(2, raw, b""), (0, raw, b"warn"), (0, raw+raw, b""),
                               (0, b"{}", b""), (0, raw, b"")]:
            result = subprocess.CompletedProcess([], code, out, err)
            with patch.object(stage.subprocess, "run", return_value=result):
                if (code, out, err) == (0, raw, b""):
                    self.assertEqual(stage.sample(self.files[stage.PROBE]), [])
                else:
                    with self.assertRaises((ValueError, KeyError)):
                        stage.sample(self.files[stage.PROBE])


if __name__ == "__main__":
    unittest.main()
