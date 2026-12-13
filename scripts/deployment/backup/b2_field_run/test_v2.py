"""Offline WI035-v2 checks and unmodified earlier test suite on the successor."""
import io
from pathlib import Path
import re
import signal
import sys
import types
import unittest
from unittest.mock import MagicMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v2 as builder
import test_field_run as old


def load():
    raw = builder.OUT.read_bytes()
    builder.require(raw == builder.derive())
    entry = types.ModuleType("field_v2")
    exec(compile(raw, "field_v2.py", "exec"), vars(entry))
    return entry


class OfflineV2(old.Offline):
    def simulated(self, *args, **kwargs):
        # The new recovery receipt is an iterable, empty for the success fixture.
        with patch.object(old, "Mock", MagicMock):
            return super().simulated(*args, **kwargs)


class Guard(unittest.TestCase):
    def setUp(self):
        self.g = g = types.ModuleType("guard")
        g.sys, g.Path, g.re, g.need = sys, Path, re, builder.require
        g.e, g.time, g.fields, g.empty_group, g.command = (Mock() for _ in range(5))
        g.CG = Path("cg")
        g.time.monotonic.return_value = 1
        g.e.names.return_value = ("base", "sample.slice", "sample-probe.service")
        exec(compile((builder.HERE / "host_v2.py").read_bytes(), "owner.py", "exec"), vars(g))
        self.unit = Mock(role="db", trial="a"*32, group="sample.slice", started=True,
                         worker="sample-db.service", invocation="b"*32)
        self.unit.process.return_value = (61185, 61185)
        self.exe = self.enterContext(patch.object(Path, "samefile"))
        self.cmdline = self.enterContext(patch.object(Path, "open"))
        self.expected = dict(InvocationID=self.unit.invocation, ControlPID="123", SubState="start-pre")

    def test_prestart_and_main(self):
        for role in ("probe", "db", "app"):
            self.unit.role, self.unit.worker = role, "sample-" + role + ".service"
            for pre in (True, False):
                self.unit.process.reset_mock()
                self.g.time.sleep.reset_mock()
                self.exe.side_effect = [False, True, True]
                expected = self.expected if pre else dict(
                    InvocationID=self.unit.invocation, MainPID="123", SubState="running")
                self.g.fields.return_value = expected
                script = "wait_work.py" if pre else (
                    "roundtrip.py" if role == "probe" else "db_smoke.py\0" + role)
                self.cmdline.return_value = io.BytesIO(
                    ("/usr/bin/python3\0-I\0-B\0-S\0/opt/lab/" + script + "\0").encode())
                self.assertEqual(self.g.ready_process(self.unit, 123, pre, 10), (61185, 61185))
                self.g.time.sleep.assert_called_once_with(.05)
                self.unit.process.assert_called_once_with(123)

    def test_pid_change(self):
        self.exe.return_value = False
        self.g.fields.side_effect = [self.expected, dict(self.expected, ControlPID="456")]
        with self.assertRaises(ValueError):
            self.g.ready_process(self.unit, 123, True, 10)
        self.unit.process.assert_not_called()

    def test_wrong_command(self):
        self.exe.return_value = True
        self.g.fields.return_value = self.expected
        self.cmdline.return_value = io.BytesIO(b"other")
        with self.assertRaises(ValueError):
            self.g.ready_process(self.unit, 123, True, 10)
        self.unit.process.assert_not_called()

    def test_deadline(self):
        self.exe.return_value = False
        self.g.fields.return_value = self.expected
        self.g.time.monotonic.side_effect = [1, 1, 6]
        with self.assertRaises(TimeoutError):
            self.g.ready_process(self.unit, 123, True, 10)
        self.unit.process.assert_not_called()

    def test_namespace_rejection(self):
        self.exe.return_value = True
        self.g.fields.return_value = self.expected
        self.cmdline.return_value = io.BytesIO(b"/usr/bin/python3\0-I\0-B\0-S\0/opt/lab/wait_work.py\0")
        self.unit.process.side_effect = ValueError
        with self.assertRaises(ValueError):
            self.g.ready_process(self.unit, 123, True, 10)
        self.unit.process.assert_called_once()

    def stop(self, changed=None, empty=True):
        unit = self.unit
        self.g.command.reset_mock()
        data = dict(Id=unit.worker, InvocationID=unit.invocation, ActiveState="failed", SubState="failed",
                    Job="", MainPID="0", ControlPID="0", Result="signal")
        data.update(changed or {})
        self.g.fields.side_effect = [dict(ActiveState="failed"), dict(data), dict(data)]
        self.g.empty_group.return_value = empty
        try:
            raise RuntimeError("original failure")
        finally:
            self.g.stop_worker(unit, 27)

    def test_reset_preserves_failure(self):
        with self.assertRaisesRegex(RuntimeError, "original failure"):
            self.stop()
        self.assertEqual(self.g.RESETS, ["db-signal"])
        self.g.command.assert_called_with("systemctl", "reset-failed", self.unit.worker)

    def test_rejected_reset(self):
        for changed in (dict(ControlPID="23"), dict(InvocationID="a"*32), dict(Job="1"), dict(Id="foreign"),
                        dict(MainPID="23"), dict(Result="other"), {}):
            with self.assertRaises(ValueError):
                self.stop(changed, bool(changed))
            self.g.command.assert_called_once_with("systemctl", "stop", self.unit.worker, timeout=27)
        self.assertEqual(self.g.RESETS, [])

    def test_no_reset_on_success(self):
        self.g.stop_worker(self.unit, 27)
        self.g.command.assert_called_once_with("systemctl", "stop", self.unit.worker, timeout=27)

    def test_unrelated_name(self):
        self.unit.worker = "other.service"
        with self.assertRaises(ValueError):
            self.stop()
        self.g.command.assert_not_called()

    def test_chain(self):
        try:
            try:
                try:
                    raise OSError(5, "sensitive text")
                finally:
                    raise RuntimeError("secondary")
            finally:
                raise ValueError("tertiary")
        except Exception as exc:
            self.assertEqual(old.f.failure(exc), "ValueError_<-RuntimeError_<-OSError-5_")

    def test_module_drift(self):
        for name in ("owner.py", "phases.py"):
            with self.assertRaises(ValueError):
                old.f.successor(builder.HOST + name, b"wrong")


if __name__ == "__main__":
    sys.addaudithook(old.deny)
    old.f = load()
    with patch.object(signal, "SIGKILL", 9, create=True), patch.object(old.f.os, "WNOHANG", 1, create=True):
        unittest.main()
