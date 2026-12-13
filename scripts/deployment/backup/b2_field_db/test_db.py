"""Local unit tests. No service actions."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "b2_field_payload")]
import db_smoke as s
import seal

OUT = HERE.parents[3] / "build/WI-20261213-ATS-010"
ZIP = OUT.parent / "WI-20261213-ATS-007/synthetic.zip"


def mount_data(role="db"):
    dirs = [("work-" + role, "work"), ("tmp-" + role, "tmp"), ("vartmp-" + role, "var/tmp")]
    if role == "db":
        dirs += [("mysql", "var/lib/mysql"), ("mysql-run", "run/mysqld")]
    return "\n".join(f"1 2 7:1 /{k} /{v} rw,nosuid,nodev,noexec - ext4 /dev/loop0 rw" for k, v in dirs)


class Checks(unittest.TestCase):
    def test_private_proc_interfaces(self):
        header = "Inter-|   Receive | Transmit\n face |bytes   packets\n"
        local = "    lo:" + "   0" * 16 + "\n"
        with patch.object(s.socket, "if_nameindex", side_effect=OSError), \
                patch.object(s.Path, "read_text", autospec=True, return_value=header + local) as read:
            s.require_loopback()
            read.assert_called_once_with(Path("/proc/self/net/dev"), encoding="ascii")
            for value in ("", header, header + local + local.replace("lo:", "eth0:"),
                          header + local.replace("lo:", "eth0:"), header + local[:-2]):
                read.return_value = value
                with self.assertRaises(ValueError):
                    s.require_loopback()
            read.side_effect = PermissionError()
            with self.assertRaises(PermissionError):
                s.require_loopback()

    def test_roles(self):
        for role, count in (("db", 5), ("app", 3)):
            self.assertEqual(len(s.mounts(role, mount_data(role))), count)

    def test_mount_rejections(self):
        text = mount_data()
        for data in (text.replace("noexec", "exec"), text + "\n" + text, mount_data("app"),
                     text.replace("7:1", "7:2", 1), text.replace("/mysql-run", "/mysqldata"),
                     text + "\n1 2 7:1 /x /work/x rw - ext4 /dev/loop0 rw"):
            with self.assertRaises(ValueError):
                s.mounts("db", data)

    def test_db_tree_pin(self):
        with tempfile.TemporaryDirectory(dir=OUT) as tmp, patch.object(s, "DEST", Path(tmp).resolve()):
            with self.assertRaises(ValueError):
                s.allowed("db", seal)
            path = s.DEST / "database.sql"
            with zipfile.ZipFile(ZIP) as archive:
                path.write_bytes(archive.read("database.sql"))
            self.assertEqual(s.allowed("db", seal), {path})
            with self.assertRaises(ValueError):
                s.allowed("app", seal)
            path.write_bytes(b"mismatch")
            with self.assertRaises(ValueError):
                s.allowed("db", seal)

    def test_app_tree_pin(self):
        with tempfile.TemporaryDirectory(dir=OUT) as tmp, patch.object(s, "DEST", Path(tmp).resolve()):
            with zipfile.ZipFile(ZIP) as archive:
                for name in seal.FILES.keys() - {"database.sql", "b2-daily.zip"}:
                    target = s.DEST / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.read(name))
            marker = s.DEST / "private/.continuity-owner"
            with self.assertRaises(ValueError):
                s.allowed("app", seal)
            marker.write_bytes(s.MARKER)
            self.assertEqual(len(s.allowed("app", seal)), 8)
            (s.DEST / "database.sql").touch()
            with self.assertRaises(ValueError):
                s.allowed("app", seal)

    def test_password_reject_before_subprocess(self):
        with patch.object(s.subprocess, "run") as run:
            with self.assertRaises(ValueError):
                s.load(None, None, None, None, "wrong")
            run.assert_not_called()

    def test_existing_db_reject(self):
        with patch.object(s.subprocess, "run", return_value=Mock(stdout=b"atstudio_restore")) as run:
            with self.assertRaises(ValueError):
                s.load(None, None, None, None, "a" * 48)
            self.assertEqual(run.call_count, 1)

    def test_read_write_user_reject(self):
        with patch.object(s.subprocess, "run", return_value=Mock(returncode=0)):
            with self.assertRaises(ValueError):
                s.check_reader(None, None, None, None)

    def test_row_drift(self):
        names = [b"t" + str(i).encode() for i in range(52)]
        dump = b"\n".join(b"CREATE TABLE " + b"\x60" + name + b"\x60 (" for name in names)
        with self.assertRaises(ValueError):
            s.inspect_rows(dump, Mock(side_effect=[b"\n".join(names), b"1\n" * 52]))
        with self.assertRaises(ValueError):
            s.inspect_rows(dump, Mock(return_value=b""))

    def test_guard_and_seal(self):
        self.assertEqual(seal.sha(OUT / "FixtureSockets.class"), s.GUARD)
        self.assertEqual(seal.sha(Path(seal.__file__)), s.SEAL)

    def test_same_counts_modified_values(self):
        with zipfile.ZipFile(ZIP) as archive:
            dump = archive.read("database.sql")
        import re
        names = sorted(re.findall(rb"(?m)^CREATE TABLE `([a-z_0-9]+)` \(", dump))
        counts = [str(s.ROWS.get(key.decode(), 0)).encode() for key in names]
        query = Mock(side_effect=[b"\n".join(names), b"\n".join(counts)]
                     + [b"different data"] * len(s.ROWS))
        with self.assertRaises(ValueError):
            s.inspect_rows(dump, query)
        self.assertEqual(query.call_count, 2 + len(s.ROWS))

    def test_linux_only(self):
        with patch.object(sys, "platform", "win32"), self.assertRaises(ValueError):
            s.main()


if __name__ == "__main__":
    unittest.main()
