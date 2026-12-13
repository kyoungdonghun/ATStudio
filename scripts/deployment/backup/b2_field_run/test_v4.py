"""WI035-v4 isolated mask checks, reproduction of the prior EACCES, and regression."""
import errno
from pathlib import Path
import signal
import stat
import sys
import types
import unittest
from unittest.mock import Mock, patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v4 as builder
import test_v3 as earlier
from test_v3 import Guard, OfflineV2, old


class Mask(earlier.Diagnostics):
    def test_detect_failed(self):
        with patch.object(self.phase, "underlying_home") as check:
            super().test_detect_failed()
            check.assert_called_once()

    def mask(self, mode=0, uid=0, gid=0, access=False, flag="ro", extra="", error=errno.EACCES):
        text = "1 2 0:1 /systemd/inaccessible/dir /root " + flag + ",nodev - tmpfs tmpfs rw\n" + extra
        def metadata(path):
            if path == Path("/root"):
                return types.SimpleNamespace(st_mode=stat.S_IFDIR | mode, st_uid=uid, st_gid=gid)
            self.assertEqual(path, Path("/root/.ssh"))
            if error is not None:
                raise OSError(error, "fixture")
            return object()
        with patch.object(Path, "read_text", return_value=text), patch.object(Path, "lstat", metadata), \
                patch.object(self.db.os, "access", return_value=access):
            return self.db.protected_home()

    def test_protected(self):
        for mode in ("ro", "rw"):
            self.assertTrue(self.mask(flag=mode))

    def test_denials(self):
        for change in (dict(mode=0o755), dict(uid=1), dict(gid=1), dict(access=True), dict(flag="ro,rw"),
                       dict(extra="2 1 0:1 / /root/.ssh ro - ext4 data rw"), dict(error=None),
                       dict(error=errno.EPERM), dict(error=errno.ENOENT)):
            with self.assertRaises((ValueError, FileNotFoundError)):
                self.mask(**change)

    def test_underlying(self):
        role = self.phase
        base = Mock()
        home = Mock()
        base.__truediv__ = Mock(return_value=home)
        role.o.directory = Mock(return_value=(1, 2))
        base.stat.return_value.st_dev = 1
        home.lstat.return_value = types.SimpleNamespace(st_dev=1, st_gid=0, st_mode=stat.S_IFDIR | 0o755)
        home.is_mount.return_value = False
        home.iterdir.return_value = []
        role.underlying_home(base)
        home.iterdir.return_value = [".ssh"]
        with self.assertRaises(ValueError):
            role.underlying_home(base)
        home.iterdir.return_value = []
        home.is_mount.return_value = True
        with self.assertRaises(ValueError):
            role.underlying_home(base)

    def test_original_eacces(self):
        raw = builder.OUT.with_name("field_v3.py").read_bytes()
        self.assertEqual(builder.sha(raw), builder.BASE)
        v3 = types.ModuleType("field_v3")
        exec(compile(raw, "field_v3.py", "exec"), vars(v3))
        with zipfile.ZipFile(builder.BUILD / "WI-20261213-ATS-031/lab.zip") as archive:
            db = v3.successor(builder.DB, archive.read(builder.DB))
        legacy = types.ModuleType("db_v3")
        legacy.__file__ = "db_smoke.py"
        exec(compile(db, legacy.__file__, "exec"), vars(legacy))
        legacy.sys = types.SimpleNamespace(platform="linux", version_info=(3, 12),
            flags=types.SimpleNamespace(isolated=True, no_site=True, optimize=0), dont_write_bytecode=True,
            argv=["/opt/lab/db_smoke.py", "db"])
        legacy.os = Mock()
        legacy.os.getuid.return_value = legacy.os.geteuid.return_value = 61234
        legacy.require_loopback = Mock()
        def exists(path):
            if path == Path("/root/.ssh"):
                raise PermissionError(errno.EACCES, "fixture")
            return False
        proc = "NoNewPrivs:1\nSeccomp:2\nCapEff:0\nCapBnd:0\nCapInh:0\nCapPrm:0\nCapAmb:0"
        with patch.object(Path, "read_text", return_value=proc), patch.object(Path, "exists", exists), \
                patch.object(Path, "is_symlink", return_value=False):
            try:
                legacy.main()
            except PermissionError as problem:
                self.assertEqual(legacy.failed_details(problem), "HOLD|O|346,346|0|13|0|0|0")
            else:
                self.fail("Missing EACCES")


if __name__ == "__main__":
    sys.addaudithook(old.deny)
    entry = types.ModuleType("field_v4")
    raw = builder.OUT.read_bytes()
    builder.require(raw == builder.derive())
    exec(compile(raw, "field_v4.py", "exec"), vars(entry))
    old.f = entry
    with patch.object(signal, "SIGKILL", 9, create=True), patch.object(old.f.os, "WNOHANG", 1, create=True):
        unittest.main()
