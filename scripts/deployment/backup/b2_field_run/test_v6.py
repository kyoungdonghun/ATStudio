"""Offline v6 app-only passwd view, assignment and JVM verification tests."""
from pathlib import Path
import signal
import stat
import sys
import types
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v6 as builder
from test_v5 import Guard, JavaCodes, Mask, OfflineV2, old


class Accounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Mask.setUpClass()
        cls.db, cls.phase = Mask.db, Mask.phase

    def setUp(self):
        p = self.phase
        p.o.trial_role = lambda unit: unit.role
        host = Mock(passwd_pin=(2, 3))
        self.dbunit = Mock(role="db", host=host, user=(61186, 61186))
        self.dbunit.running.return_value = {"0100007F:4B6A"}
        self.app = Mock(role="app", host=host, trial="a"*32, user=(61185, 61185), invocation="b"*32,
                        body=b"[Service]\nUser=atsaaaaaaaaa\n", worker="app.service")
        self.app.process.return_value = self.app.user
        self.app.base = Path("fixture")
        p.o.fields = Mock(return_value=dict(InvocationID=self.app.invocation, ControlPID="34", SubState="start-pre"))
        self.record = b"atsaaaaaaaaa:!:61185:61185:offline:/work:/usr/sbin/nologin\n"

    def test_record(self):
        self.assertEqual(self.phase.app_record(self.app), self.record)
        for item in ((0, 0), (61183, 61184), (65520, 61184)):
            self.app.user = item
            with self.assertRaises(ValueError):
                self.phase.app_record(self.app)

    def test_unit_binding(self):
        # The actual modules are compiled again in OfflineV2's real archive test.
        p = self.phase
        p.e.names = lambda _: ("/var/lib/trial", "mock.slice", "mock-probe.service")
        p.o.definitions = lambda _: {"mock-probe.service": (
            b"[Service]\nPrivateNetwork=yes\nIPAddressDeny=any\nNoNewPrivileges=yes\nDynamicUser=yes\n")}
        for role in ("app", "db"):
            _, unit = p.definition("a"*32, role, p.SHARED + p.TOOLS[role])
            self.assertEqual(unit.count(b"BindReadOnlyPaths=/var/lib/trial/app-passwd:/etc/passwd\n"),
                             int(role == "app"))
            self.assertNotIn(b"BindPaths=/var/lib/trial/app-passwd", unit)
            self.assertNotIn(b"user.name=", unit)

    def assignment(self, *, ino=3, mode=0o600, success=True):
        p = self.phase
        info = types.SimpleNamespace(st_dev=2, st_ino=ino, st_nlink=1, st_uid=0, st_size=len(p.ROOT_RECORD),
                                     st_mode=stat.S_IFREG | mode)
        with patch.object(p, "verify_view") as verify, patch.object(Path, "stat", return_value=info), \
                patch.object(p.os, "open", return_value=64), patch.object(p.os, "close"), \
                patch.object(p.os, "O_NOFOLLOW", 0x100, create=True), patch.object(p.os, "fsync"), \
                patch.object(p.os, "fchmod", create=True) as chmod, patch.object(p.os, "fstat", return_value=info), \
                patch.object(p.os, "write", return_value=len(self.record)) as write:
            if success:
                p.assign_account(self.app, 34, self.dbunit)
                write.assert_called_once_with(64, self.record)
                chmod.assert_called_once_with(64, 0o444)
                self.assertEqual(verify.call_count, 2)
            else:
                with self.assertRaises(ValueError):
                    p.assign_account(self.app, 34, self.dbunit)
                write.assert_not_called()
                chmod.assert_not_called()

    def test_assignment(self):
        self.assignment()
        self.assertEqual(self.app.process.call_count, 2)
        self.assertEqual(self.dbunit.running.call_count, 2)

    def test_drift(self):
        self.assignment(ino=5, success=False)
        self.assignment(mode=0o644, success=False)
        self.phase.o.fields.return_value["ControlPID"] = "87"
        self.assignment(success=False)
        self.phase.o.fields.return_value["ControlPID"] = "34"
        self.dbunit.user = self.app.user
        self.assignment(success=False)

    def test_account_mapping(self):
        db = self.db
        account = Mock(pw_name="atsaaaaaaaaa", pw_uid=61185, pw_gid=61185)
        pwd = Mock()
        pwd.getpwuid.return_value = account
        with patch.dict(sys.modules, {"pwd": pwd}), patch.object(db, "identity_probe"), \
                patch.object(db, "readonly"), patch.object(db, "os") as posix, \
                patch.object(Path, "stat", return_value=Mock(st_uid=61185, st_gid=61185)), \
                patch.object(Path, "read_bytes", return_value=self.phase.ROOT_RECORD + self.record):
            for func in ("getuid", "geteuid", "getgid", "getegid"):
                getattr(posix, func).return_value = 61185
            db.JAVA["identity"] = 1
            db.verify_account_mapping()
            db.JAVA["identity"] = 2
            with self.assertRaises(ValueError):
                db.verify_account_mapping()
            account.pw_uid = 0
            db.JAVA["identity"] = 1
            with self.assertRaises(ValueError):
                db.verify_account_mapping()


if __name__ == "__main__":
    sys.addaudithook(old.deny)
    entry = types.ModuleType("field_v6")
    raw = builder.OUT.read_bytes()
    builder.require(raw == builder.derive())
    exec(compile(raw, "field_v6.py", "exec"), vars(entry))
    old.f = entry
    with patch.object(signal, "SIGKILL", 9, create=True), patch.object(old.f.os, "WNOHANG", 1, create=True):
        unittest.main()
