"""Windows unit tests. No Linux commands or IPC. Only a fresh synthetic temporary tree."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import owner as o

TRIAL = "9"*32
BASE, GROUP, WORKER = o.e.names(TRIAL)
OUT = o.e.BUILD / "WI-20261213-ATS-009"


class Tests(unittest.TestCase):
    def setUp(self):
        self.command = self.mock(o, "command", return_value="")
        self.mock(o, "directory", return_value=(1, 2))
        self.regular = self.mock(o, "regular", return_value=(11, 17))
        real_fstat = os.fstat
        self.mock(os, "fstat", side_effect=lambda fd: SimpleNamespace(st_dev=11, st_ino=17, st_nlink=1)
                  if fd == 123 else real_fstat(fd))
        self.native = Mock()
        self.native.identities_absent.return_value = True
        self.manager = self.mock(o.PROBE, "manager", return_value="")
        self.mock(o.PROBE, "lab_unused", return_value=True)
        self.obj = o.Owner(TRIAL, 123, self.native)

    def mock(self, inst, key, **kw):
        patcher = patch.object(inst, key, **kw)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_partial_receipt(self):
        for kind, _ in self.obj.chain:
            self.obj.remember(kind, (11, 17))
        self.assertEqual(self.obj.receipt(), self.obj.chain)

    def test_wrong_order(self):
        with self.assertRaises(ValueError):
            self.obj.remember("loop", (11, 17))

    def test_improper_token(self):
        with self.assertRaises(ValueError):
            o.Owner("../other", 123, self.native)

    def test_lock_replaced(self):
        self.regular.return_value = 11, 18
        self.assertFalse(self.obj.same_lock())
        with self.assertRaises(ValueError):
            self.obj.reserve_and_stage(TRIAL)
        self.command.assert_not_called()

    def test_no_retry_during_uncertain_loop(self):
        self.obj.remember("mountpoint", (1, 2))
        self.obj.remember("image", (11, 17))
        self.obj.pending = True
        with self.assertRaises(ValueError):
            o.c.recover(TRIAL, self.obj)
        self.command.assert_not_called()

    def test_volume_replacement(self):
        self.obj.remember("mountpoint", (1, 3))
        with patch.object(Path, "is_mount", return_value=False):
            with self.assertRaises(ValueError):
                self.obj.owned(self.obj.receipt())

    def test_loop_backing_change(self):
        self.obj.loop = "/dev/loop27"
        self.command.return_value = "/other"
        self.assertFalse(self.obj.unique_loop())

    def test_loop_double_map(self):
        self.obj.loop = "/dev/loop27"
        self.command.side_effect = [str(self.obj.image), "/dev/loop27\n/dev/loop30"]
        self.assertFalse(self.obj.unique_loop())

    def test_source_override(self):
        self.manager.return_value = (f"Id={WORKER}\nFragmentPath={o.UNITS / WORKER}\n"
                                     "LoadState=loaded\nDropInPaths=unexpected\nNeedDaemonReload=no")
        with self.assertRaises(ValueError):
            self.obj.check_unit(WORKER)
        self.manager.return_value = self.manager.return_value.replace("unexpected", "")
        self.obj.check_unit(WORKER)

    def test_duplicate_property(self):
        self.manager.return_value = "Job=\nJob="
        with self.assertRaises(ValueError):
            o.fields(WORKER, "Job")

    def test_start_once_and_wait(self):
        self.mock(self.obj, "owned", return_value=True)
        self.mock(self.obj, "fence")
        self.mock(self.obj, "check_unit")
        self.mock(self.obj, "process", return_value=(61222, 61222))
        self.mock(o.time, "sleep")
        self.mock(o, "empty_group", return_value=True)
        self.mock(o, "fields", side_effect=[
            dict(ActiveState="inactive", Job=""),
            dict(SubState="start-pre", ControlPID="55", InvocationID=TRIAL),
            dict(SubState="running", ControlPID="0", InvocationID=TRIAL)])
        assign = self.mock(o.workspace, "assign_work")
        self.assertTrue(self.obj.start_once(TRIAL))
        assign.assert_called_once_with(TRIAL, 55, 61222, 61222, self.obj)
        with self.assertRaises(ValueError):
            self.obj.start_once(TRIAL)
        self.command.assert_called_once_with("systemctl", "start", "--no-block", WORKER)

    def test_wrong_invocation(self):
        self.obj.invocation = TRIAL
        self.manager.return_value = ("ActiveState=inactive\nSubState=dead\nResult=success\nInvocationID="+"1"*32)
        with self.assertRaises(ValueError):
            self.obj.state()

    def test_exit_held_until_cleanup(self):
        self.assertIn(b"RemainAfterExit=yes\n", self.obj.definitions[WORKER])
        self.obj.invocation = TRIAL
        self.manager.return_value = ("ActiveState=active\nSubState=exited\nResult=success\nInvocationID="+TRIAL)
        self.assertEqual(self.obj.state(), "exited")
        self.manager.return_value = ("ActiveState=inactive\nSubState=dead\nResult=success\nInvocationID="+TRIAL)
        with self.assertRaises(KeyError):
            self.obj.state()

    def test_failed_stop(self):
        self.obj.started = True
        self.obj.invocation = TRIAL
        self.obj.stack = list(self.obj.chain)
        self.mock(self.obj, "owned", return_value=True)
        self.mock(self.obj, "check_unit")
        self.mock(o, "fields", side_effect=[dict(InvocationID=TRIAL),dict(ActiveState="inactive", Job="")])
        self.mock(o, "empty_group", return_value=False)
        with self.assertRaises(ValueError):
            o.c.recover(TRIAL, self.obj)
        self.command.assert_called_once_with("systemctl", "stop", WORKER, timeout=25)
        self.assertEqual(self.obj.receipt(), self.obj.chain)

    def test_unclaimed_invocation_must_never_stop(self):
        self.obj.stack = list(self.obj.chain)
        self.mock(self.obj, "owned", return_value=True)
        self.mock(self.obj, "check_unit")
        self.mock(o, "fields", return_value=dict(ActiveState="active", Job="", InvocationID=TRIAL))
        self.mock(o, "empty_group", return_value=True)
        for started in (True, False):
            self.obj.started = started
            with self.assertRaises(ValueError):
                self.obj.stop_and_verify_empty(WORKER)
        self.command.assert_not_called()

    def test_no_slice_stop_with_live_tasks(self):
        self.obj.stack = list(self.obj.chain[:-1])
        self.mock(self.obj, "owned", return_value=True)
        self.mock(self.obj, "check_unit")
        self.mock(o, "empty_group", return_value=False)
        with self.assertRaises(ValueError):
            self.obj.stop_and_verify_empty(GROUP)
        self.command.assert_not_called()

    def test_no_unlink_when_attached(self):
        self.obj.stack = list(self.obj.chain[:2])
        self.mock(self.obj, "owned", return_value=True)
        self.mock(Path, "is_mount", return_value=False)
        unlink = self.mock(Path, "unlink")
        self.command.return_value = "loop"
        with self.assertRaises(ValueError):
            self.obj.release(*self.obj.chain[1])
        unlink.assert_not_called()


class FileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        OUT.mkdir(exist_ok=True)

    def test_reviewed_native_digest(self):
        path = o.e.PLAN.with_name("native_ops.py")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "066b472394668d034c6af2be526eac04e590a1246d6b6c731170a43b23aaae64")

    def test_handoff(self):
        with tempfile.TemporaryDirectory(dir=OUT) as root:
            base = Path(root).resolve()
            (base/"work").mkdir()
            seal = o.e.module(o.e.SRC / "seal.py")
            src = base/"work/restored"
            seal.inspect_zip(o.e.ZIP, src)
            def copy(path, data, mode):
                self.assertEqual(mode, 0o444)
                with path.open("xb") as stream:
                    stream.write(data)
            with patch.object(o, "write_new", side_effect=copy), patch.object(Path, "chmod"):
                out = o.handoff(base)
                seal.inventory(out)
                self.assertEqual(len(seal.FILES), 9)
                with self.assertRaises(FileExistsError):
                    o.handoff(base)
                (src / "database.sql").write_bytes(b"different")
                with self.assertRaises(ValueError):
                    o.handoff(base)

    def test_full_recovery(self):
        with tempfile.TemporaryDirectory(dir=OUT) as root:
            base = Path(root).resolve()
            with patch.object(o, "UNITS", base), patch.object(o, "regular", return_value=(1,2)), \
                    patch.object(o.Owner, "same_lock", return_value=True), patch.object(o.PROBE, "lab_unused", return_value=True), \
                    patch.object(o.Owner, "owned", return_value=True), patch.object(o, "directory", return_value=(1,2)), \
                    patch.object(o.Owner, "unique_loop", return_value=True), patch.object(o.Owner, "check_unit"), \
                    patch.object(o.PROBE, "manager", return_value=""), patch.object(o, "empty_group", return_value=True), \
                    patch.object(o, "fields", return_value=dict(ActiveState="inactive", Job="")), \
                    patch.object(o, "command", return_value="") as cmd:
                native = Mock()
                native.identities_absent.return_value = True
                obj = o.Owner(TRIAL, -1, native)
                obj.loop, obj.base, obj.image = "/dev/loop14", base/"mp", base/"img"
                obj.base.mkdir()
                obj.image.touch()
                for kind, name in obj.chain:
                    obj.remember(kind, (1,2))
                    if kind in ("slice","worker"):
                        (base/name).touch()
                # Direct release uses only the temporary paths installed above.
                with patch.object(obj, "gone", return_value=True):
                    o.c.recover(TRIAL, obj)
                self.assertEqual(list(base.iterdir()), [])
                self.assertEqual([item.args[:2] for item in cmd.call_args_list],
                                 [("systemctl","daemon-reload"),
                                  ("systemctl","stop"), ("systemctl","daemon-reload"),
                                  ("umount",obj.base), ("losetup","-d"), ("losetup","-j")])


if __name__ == "__main__":
    unittest.main()

