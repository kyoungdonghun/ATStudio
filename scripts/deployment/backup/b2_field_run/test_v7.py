"""WI035-v7 fixed codes and strict time boundaries, plus predecessor checks."""
from pathlib import Path
import signal
import subprocess
import sys
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v7 as builder
import test_v6 as prior
from test_v6 import Accounts, Guard, JavaCodes, OfflineV2, old


class Mask(prior.Mask):
    def test_init_codes(self):
        error = subprocess.CalledProcessError(1, ["private command"], stderr=(
            b"[ERROR] [MY-010119] sensitive text secure-file-priv\nERROR 1045 (denied)\n"))
        with patch.object(self.db.subprocess, "run", side_effect=error) as run:
            try:
                self.db.linux_db("fake", None)
            except subprocess.CalledProcessError as problem:
                diagnostic = self.db.failed_details(problem)
            self.assertIn("--secure-file-priv=NULL", run.call_args.args[0])
        self.assertRegex(diagnostic, r"^HOLD\|C\|24[12]\|1\|0\|10119\|1045\|13$")
        self.capture(diagnostic)

    def test_signal_boundary(self):
        marker = b"FIXTURE_SOCKET_DENIAL tomcat_pause\n"
        for offset, before in ((None, "NO_BOUNDARY"), (1, "AFTER_SIGNAL"),
                               (2, "AFTER_SIGNAL"), (3, "BEFORE_SIGNAL")):
            self.assertEqual(self.db.socket_report(b"x\n" + marker, offset, True),
                             [before, "TOMCAT_PAUSE", "CLEAN_OTHERWISE"])
        self.assertEqual(self.db.socket_report(b"clean", None, False), [])

    def test_critical_unknown_or_mixed(self):
        wake = b"x\nFIXTURE_SOCKET_DENIAL tomcat_pause\n"
        for bad in (b"FIXTURE_SOCKET_DENIAL token\n", b"FIXTURE_SOCKET_DENIAL", b"FIXTURE_SOCKET_DENIAL a1\n"):
            self.assertEqual(self.db.socket_report(wake + bad, 2, True), ["MALFORMED"])
        changed = wake + b"FIXTURE_SOCKET_DENIAL connect\n"
        self.assertEqual(self.db.socket_report(changed, 2, False), ["AFTER_SIGNAL", "MIXED", "OTHER_ERROR"])

    def test_closed_diagnostics(self):
        raw = b"user private strings\nFIXTURE_SOCKET_DENIAL tomcat_wake\n"
        self.db.SOCKET_TRACE[:] = self.db.socket_report(raw, 8, True)
        self.db.classify_java(raw)
        data = (self.db.java_failure(ValueError()) + "\n").encode()
        result = self.phase.decode_java(data)
        self.assertEqual(result["issues"], ["AFTER_SIGNAL", "TOMCAT_WAKE", "CLEAN_OTHERWISE"])
        self.assertNotIn("private", str(result))
        self.db.SOCKET_TRACE.clear()

    def test_guard_pin(self):
        with self.assertRaises(ValueError):
            old.f.successor(builder.GUARD_NAME, b"wrong")
        self.assertEqual(self.db.GUARD, builder.NEW_GUARD)


if __name__ == "__main__":
    sys.addaudithook(old.deny)
    entry = types.ModuleType("field_v7")
    raw = builder.OUT.read_bytes()
    builder.require(raw == builder.derive())
    exec(compile(raw, "field_v7.py", "exec"), vars(entry))
    old.f = entry
    with patch.object(signal, "SIGKILL", 9, create=True), patch.object(old.f.os, "WNOHANG", 1, create=True):
        unittest.main()
