"""Local logic tests, no external targets."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import shutil

import preflight as p


class Probe(unittest.TestCase):
    table = "sl local_address rem_address st\n"
    memory = "MemAvailable:    3145728 kB\n"

    def test_loopback_and_caps(self):
        status = "CapEff:\t00000\nCapPrm:\t00000\nCapAmb:\t00000\n"
        lo = [(1,"lo")]
        p.check_isolation(status,lo,"0x9\n")
        for data in ((status,lo+[(2,"eth0")],"0x9"),(status,lo,"0x8"),
                     (status,lo,"0x1"),(status.replace("CapPrm:\t0","CapPrm:\t1"),lo,"0x9"),
                     (status.split("CapAmb")[0],lo,"0x9")):
            with self.assertRaises(ValueError):
                p.check_isolation(*data)

    def test_idle(self):
        p.check_tcp(self.table)
        self.assertEqual(p.capacity(self.memory, 3*p.GIB, [("max","17")]), 3*p.GIB)

    def test_occupied(self):
        for row in ("0: 0100007F:004D x 0A", "0: 0100007F:46A3 x 01",
                    "0: 00000000000000000000000000000000:46A4 x 06", "unknown"):
            with self.subTest(row=row), self.assertRaises(ValueError):
                p.check_tcp(self.table+row)

    def test_unreadable_tcp_fails_closed(self):
        p.check_tcp(self.table.replace("rem_address","remote_address")+"0: 0100007F:0050 x 06")
        for text in ("foo local_address\n",self.table+"0: bogus:007b x yy",
                     self.table+"0: 0100007F:0050 x 0a"):
            with self.assertRaises(ValueError):
                p.check_tcp(text)

    def test_capacity(self):
        for mem, disk, limits in [
            ("", 4, []), ("MemAvailable: 1024 kB", 4, []), (self.memory, 2, []),
            (self.memory, 4, [("max","0"), (str(2*p.GIB),"1")]),
        ]:
            with self.assertRaises(ValueError):
                p.capacity(mem,disk*p.GIB,limits)

    def test_cgroup_ancestry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            leaf = root/"user.slice"/"trial"
            leaf.mkdir(parents=True)
            for path in (leaf, leaf.parent):
                (path/"memory.max").write_text("max")
                (path/"memory.current").write_text("1")
                (path/"memory.high").write_text("max")
            line = "0::/user.slice/trial"
            self.assertEqual(p.capacity(self.memory, 3*p.GIB, p.cgroup_limits(root,line)), 3*p.GIB)
            (leaf.parent/"memory.high").write_text(str(2*p.GIB))
            with self.assertRaisesRegex(ValueError, "memory headroom"):
                p.capacity(self.memory, 3*p.GIB, p.cgroup_limits(root,line))
            for line in ("0:://absolute", "0::/../other", "0::/./trial", "1:cpu:/x"):
                with self.assertRaises(ValueError):
                    list(p.cgroup_limits(root,line))
            with self.assertRaises(ValueError):
                p.capacity(self.memory,3*p.GIB,[("max","-1")])

    def test_disk_backing(self):
        table = "31 1 0:30 / / rw - ext4 disk rw\n35 31 0:50 / /tmp rw - tmpfs tmp rw\n"
        p.disk_backing(table,"31")
        for ident in ("35","3","missing"):
            with self.assertRaises(ValueError):
                p.disk_backing(table,ident)

    def test_tools(self):
        for binary, good, bad in (
            ("java",'openjdk version "17.0.1"','openjdk version "21.0.1"'),
            ("mysql","mysql Ver 8.0.45","mysql Ver 8.4.1"),
            ("mysqld","mysqld Ver 8.0.39","mysqld 10.2"),
            ("nginx","nginx version: nginx/1.24.0","nginx/1.18.0"),
            ("ffmpeg","ffmpeg version 6","unavailable"),
        ):
            pattern = next(value[1] for key,value in p.TOOLS.items() if key.endswith("/"+binary))
            self.assertRegex(good,pattern)
            self.assertNotRegex(bad,pattern)

    def test_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/"file").write_bytes(b"fixture")
            (root/"SHA256SUMS").write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError,"bundle contents"):
                p.verify_files(root)
            (root/"SHA256SUMS").write_bytes((p.sha(root/"file")+"  file\n").encode())
            with self.assertRaisesRegex(ValueError, "unexpected 11C"):
                p.verify_files(root)

    def test_reject_changed_release_with_updated_inventory(self):
        # Use the original manifests to check 11C independently of the ZIP publisher.
        bundles = p.ROOT.parents[1]/"build/sales-bundles"
        release = "ats-local-11c-20261220"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sums = root/"SHA256SUMS"
            (root/"bundle/logs").mkdir(parents=True)
            (root/"restricted").mkdir()
            (root/"schema").mkdir()
            for name, source in (("bundle",bundles/release),("restricted",bundles/"restricted-local"/release)):
                for member in ("manifest.json","nginx.conf"):
                    shutil.copyfile(source/member, root/name/member)
            for member in ("app.jar","web/index.html","web/release-id.txt",
                           "web/assets/index-30z4ZorK.js","web/assets/index-B43lVMnO.css"):
                out = root/"bundle"/member
                out.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(bundles/release/member, out)
            with zipfile.ZipFile(root/"bundle/app.jar") as app:
                for member in app.namelist():
                    if member.startswith("BOOT-INF/classes/") and member.split("/")[-1] in {
                            "schema.sql","seed.sql","sales-order-evidence.sql",
                            "sales-license-evidence.sql","sales-refund.sql"}:
                        (root/"schema"/member.split("/")[-1]).write_bytes(app.read(member))
            for name in ("project.py","fixture.py","preflight.py","README.md"):
                (root/name).touch()
            def write_inventory():
                sums.write_bytes("".join(f"{digest}  {key}\n" for key,digest
                                         in sorted(p.inventory(root,root))).encode())
            write_inventory()
            p.verify_files(root)
            extra = root/"leftover"
            extra.mkdir()
            with self.assertRaisesRegex(ValueError,"unexpected directory"):
                p.verify_files(root)
            extra.rmdir()
            (root/"restricted/nginx.conf").write_bytes(b"# changed")
            write_inventory()
            with self.assertRaisesRegex(ValueError,"release asset drift"):
                p.verify_files(root)

    def test_mount_guard(self):
        from types import SimpleNamespace
        info=SimpleNamespace(st_dev=3,st_ino=50,st_uid=58123,st_mode=0o40700)
        line="56 1 0:30 /private/data /var/lib/mysql rw - ext4 disk rw"
        p.bind_identity(info,58123,"3:50",line)
        for uid,marker,data in [(0,"3:50",line),(58123,"3:51",line),
                                 (58123,"3:50",""),(58123,"3:50",line.replace("ext4","tmpfs"))]:
            with self.assertRaises(ValueError):
                p.bind_identity(info,uid,marker,data)

    def test_wrong_platform(self):
        with patch.object(p.sys,"platform","win32"),patch("builtins.print"):
            self.assertEqual(p.main(),1)


if __name__=="__main__":
    unittest.main()
