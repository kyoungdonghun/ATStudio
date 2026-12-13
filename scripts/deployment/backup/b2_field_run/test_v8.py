"""Offline exact terminal denial classification and regression checks."""
from pathlib import Path
import signal
import sys
import types
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v8 as builder
from test_v7 import Accounts, Guard, JavaCodes, Mask, OfflineV2, old
from unittest.mock import patch


class Terminal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Mask.setUpClass()
        cls.db, cls.phase = Mask.db, Mask.phase

    def setUp(self):
        self.db.BLOCK_DETAIL.clear()
        self.db.BLOCKED_WAKES.clear()
        self.phase.BLOCKED_WAKES.clear()
        self.prefix = b"before\n"
        self.pause = b"FIXTURE_SOCKET_DENIAL tomcat_pause\n"
        self.wake = b"FIXTURE_SOCKET_DENIAL tomcat_wake\n"
        self.signal = len(self.prefix)

    def test_exact_post_signal(self):
        raw = self.prefix + self.pause + self.wake * 2
        self.db.check_shutdown(raw, self.signal, True, 143)
        data = self.phase.FINAL["app"] + (self.db.wake_receipt() + "\n").encode()
        self.assertTrue(self.phase.confirmed_output("app", data))
        self.assertEqual(self.phase.BLOCKED_WAKES, {"tomcat_pause": 1, "tomcat_wake": 2})
        self.assertFalse(self.phase.confirmed_output("app", data))
        self.assertTrue(self.phase.confirmed_output("db", self.phase.FINAL["db"]))
        self.assertFalse(self.phase.confirmed_output("db", data))

    def test_zero(self):
        self.db.check_shutdown(self.prefix, None, True, 0)
        self.assertEqual(self.db.wake_receipt(), "BLOCKED_TOMCAT_LOOPBACK 0 0")

    def refused(self, raw, boundary, clean=True, rc=143):
        self.db.BLOCK_DETAIL.clear()
        with self.assertRaises(ValueError):
            self.db.check_shutdown(raw, boundary, clean, rc)
        data = (self.db.BLOCK_DETAIL[0] + "\n").encode()
        self.assertLessEqual(len(data), 96)
        self.assertEqual(self.db.BLOCKED_WAKES, {})
        return self.phase.decode_blocks(data)

    def test_order(self):
        stream = self.prefix + self.wake
        for boundary in (None, 0, self.signal + 1, len(stream) + 1):
            self.assertEqual(self.refused(stream, boundary)["prior_or_unproven"], {"tomcat_wake": 1})
        self.refused(stream, self.signal, rc=0)
        self.refused(stream, self.signal, clean=False)
        self.refused(self.prefix, None, clean=False)

    def test_other_and_mixed(self):
        for kind in ("self_other", "connect", "accept", "lookup", "policy", "listen", "exec", "multicast"):
            stream = self.prefix + self.pause + ("FIXTURE_SOCKET_DENIAL " + kind + "\n").encode() + self.wake
            self.assertEqual(self.refused(stream, self.signal)["after"],
                             {"tomcat_pause": 1, "tomcat_wake": 1, kind: 1})

    def test_unrecognized(self):
        for extra in (b"FIXTURE_SOCKET_DENIAL private\n", self.wake[:-1] + b"x?\n",
                      b"FIXTURE_SOCKET_DENIAL", b"early " + self.pause):
            report = self.refused(self.prefix + self.pause + extra, self.signal)
            self.assertNotIn("private", str(report))
            self.assertIn("unclassified", str(report))
        self.refused(self.prefix + self.wake * 999, self.signal)

    def test_bad_receipt(self):
        for change in (b"", b"0 1", b"00 1\n", b"1 2\nextra", b"-1 2\n", b"999 0\n"):
            self.assertFalse(self.phase.confirmed_output(
                "app", self.phase.FINAL["app"] + self.phase.WAKE_PREFIX + change))
        self.assertFalse(self.phase.confirmed_output("app", self.phase.FINAL["app"]))


if __name__ == "__main__":
    sys.addaudithook(old.deny)
    entry = types.ModuleType("field_v8")
    raw = builder.OUT.read_bytes()
    builder.require(raw == builder.derive())
    exec(compile(raw, "field_v8.py", "exec"), vars(entry))
    old.f = entry
    with patch.object(signal, "SIGKILL", 9, create=True), patch.object(old.f.os, "WNOHANG", 1, create=True):
        unittest.main()
