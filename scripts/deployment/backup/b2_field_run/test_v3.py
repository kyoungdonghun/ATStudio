"""WI035-v3 diagnostics, regression and interruption tests. Offline only."""
import io
from pathlib import Path
import re
import signal
import subprocess
import sys
import types
import unittest
from unittest.mock import Mock, patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v3 as builder
from test_v2 import Guard, OfflineV2, old


class Diagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with zipfile.ZipFile(builder.BUILD / "WI-20261213-ATS-031/lab.zip") as archive:
            source = old.f.successor(builder.DB, archive.read(builder.DB))
            phases = old.f.successor(builder.PHASES, archive.read(builder.PHASES))
        cls.db = types.ModuleType("db")
        cls.db.__file__ = "db_smoke.py"
        exec(compile(source, cls.db.__file__, "exec"), vars(cls.db))
        cls.phase = types.ModuleType("phases3")
        owner = types.ModuleType("owner")
        owner.c, owner.e, owner.need, owner.Owner = Mock(), Mock(), builder.require, Mock()
        owner.e.HERE = Path("host")
        owner.e.BUILD = Path("build")
        with patch.dict(sys.modules, {"owner": owner}):
            exec(compile(phases, "phases.py", "exec"), vars(cls.phase))

    def setUp(self):
        self.db.DIAG = {"my": [], "rc": 0, "category": 0, "client": 0}
        self.phase.DIAGNOSTICS.clear()

    def test_preflight(self):
        with patch.object(self.db.sys, "platform", "win32"):
            try:
                self.db.main()
            except ValueError as error:
                diagnostic = self.db.failed_details(error)
            self.assertRegex(diagnostic, r"^HOLD\|V\|[0-9]{3},38\|0\|0\|0\|0\|0$")
        self.capture(diagnostic)

    def capture(self, diagnostic, prefix=b"", expected=None, mismatch=False):
        unit = Mock(started=True, invocation="a"*32, role="db")
        unit.output.return_value = prefix + diagnostic.encode() + b"\n"
        self.phase.o.fields = Mock(return_value={"InvocationID": "none" if mismatch else unit.invocation})
        self.phase.capture([unit])
        self.assertEqual(self.phase.DIAGNOSTICS, {"db": expected or diagnostic})

    def test_init_codes(self):
        error = subprocess.CalledProcessError(1, ["private command"], stderr=(
            b"[ERROR] [MY-010119] secret text secure-file-priv\n"
            b"[ERROR] [MY-010119] user secret\nERROR 1045 (denied)\n"))
        with patch.object(self.db.subprocess, "run", side_effect=error) as run:
            try:
                self.db.linux_db("fake", io.BytesIO())
            except subprocess.CalledProcessError as problem:
                diagnostic = self.db.failed_details(problem)
            self.assertIn("--secure-file-priv=NULL", run.call_args.args[0])
        self.assertRegex(diagnostic, r"^HOLD\|C\|23[78]\|1\|0\|10119\|1045\|13$")
        self.capture(diagnostic)

    def test_java_codes(self):
        self.db.classify(b"private message FIXTURE_SOCKET_DENIAL secret text")
        self.assertEqual(self.db.failed_details(OSError(13, "private filename")), "HOLD|O|0|0|13|0|0|1")

    def test_prefix_and_bound(self):
        value = "HOLD|CTX|999,999,999,999,999,999|-999|9999|999999,999999,999999|9999|99"
        self.assertEqual(len(self.phase.DB_READY + value.encode() + b"\n"), 96)
        self.capture(value, self.phase.DB_READY)

    def test_reject_raw_diagnostics(self):
        self.capture("user details", expected="UNCLASSIFIED")
        self.capture("HOLD|V|1|0|0|0|0|0\nextra", expected="UNCLASSIFIED")
        self.capture("HOLD|V|1|0|0|0|0|0", mismatch=True, expected="UNAVAILABLE")

    def test_detect_failed(self):
        unit = Mock(started=False, invocation="a"*32, group="trial.slice", worker="trial.service")
        self.phase.o.CG = Path("cg")
        self.phase.o.command = Mock()
        self.phase.o.empty_group = Mock(return_value=True)
        self.phase.o.fields = Mock(side_effect=[{"ActiveState": "inactive", "Job": ""},
                                                {"SubState": "failed", "InvocationID": unit.invocation}])
        with patch.object(self.phase.time, "sleep") as sleep:
            with self.assertRaisesRegex(RuntimeError, "ROLE_FAILED"):
                self.phase.Role.start(unit, Mock())
            sleep.assert_not_called()

    def test_capture_before_cleanup(self):
        phase = self.phase
        host = Mock(created=phase.time.monotonic(), group="trial.slice")
        calls = []
        with patch.object(phase, "runtime", return_value={"db": [], "app": []}), \
                patch.object(phase, "populate"), patch.object(phase, "Role"), \
                patch.object(phase, "smoke", side_effect=ValueError), \
                patch.object(phase, "capture", side_effect=lambda _: calls.append("capture")), \
                patch.object(phase, "cleanup", side_effect=lambda _: calls.append("cleanup")):
            phase.o.CG = Path("cg")
            phase.o.empty_group = Mock(return_value=True)
            phase.o.command = Mock()
            phase.o.PROBE = Mock()
            with self.assertRaises(ValueError):
                phase.launch(host, Mock(), {})
        self.assertEqual(calls, ["capture", "cleanup"])


if __name__ == "__main__":
    sys.addaudithook(old.deny)
    entry = types.ModuleType("field_v3")
    raw = builder.OUT.read_bytes()
    builder.require(raw == builder.derive())
    exec(compile(raw, "field_v3.py", "exec"), vars(entry))
    old.f = entry
    with patch.object(signal, "SIGKILL", 9, create=True), patch.object(old.f.os, "WNOHANG", 1, create=True):
        unittest.main()
