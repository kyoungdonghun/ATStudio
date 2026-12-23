import tempfile
import unittest
from unittest.mock import patch
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

if __package__:
    from . import pack, preflight
else:
    import pack
    import preflight


class PortableArchive(unittest.TestCase):
    def test_nonportable_or_conflicting_paths(self):
        for name in ("../unsafe", "./name", "/absolute", "a//b", "a\\b", "a\x00b",
                     "NUL.txt", "com1", "tail.", "path:1", "SHA256SUMS", "sha256sums/x",
                     "bundle/logs/old", "BUNDLE/LOGS", "bundle", "bundle/logs/"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                pack.encode({name: b"x"})
        for a, b in (("dir", "dir/file"), ("dir/file", "dir"), ("File", "file")):
            with self.subTest(a=a, b=b), self.assertRaisesRegex(ValueError, "collision"):
                pack.encode({a: b"a", b: b"b"})

    def test_helpers_only_normalize_checkout_line_endings(self):
        with tempfile.TemporaryDirectory() as t:
            source = Path(t).resolve() / "fixture.py"
            expected = pack.digest(b"ok\n")
            source.write_bytes(b"ok\r\n")
            self.assertEqual(pack.checked(source, expected, lf=True), b"ok\n")
            with self.assertRaisesRegex(ValueError, "unreviewed"):
                pack.checked(source, expected)
            source.write_bytes(b"ok\r")
            with self.assertRaisesRegex(ValueError, "bare CR"):
                pack.checked(source, pack.digest(b"ok\r"), lf=True)
            source.write_bytes(b"changed\n")
            with self.assertRaisesRegex(ValueError, "unreviewed"):
                pack.checked(source, expected, lf=True)

    def test_deterministic(self):
        first = pack.encode({"second": b"2", "first": b"1"})
        self.assertEqual(first, pack.encode({"first": b"1", "second": b"2"}))
        with ZipFile(BytesIO(first)) as z:
            self.assertTrue(z.getinfo("bundle/logs/").is_dir())
            self.assertEqual(z.read("SHA256SUMS").decode().splitlines(),
                             [pack.digest(z.read(n))+"  "+n for n in ("first","second")])

    def test_immutable(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t).resolve() / "out" / "item.zip"
            original = pack.encode({"original": b"A"})
            self.assertEqual(pack.publish(path,original),pack.publish(path,original))
            for other in (pack.encode({"original":b"B"}),original+b"extra",original[:-1]):
                with self.assertRaises(ValueError):
                    pack.publish(path,other)
            self.assertEqual(path.read_bytes(),original)

    def test_unknown_member(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            (root/"logs").mkdir()
            pack.exact_tree(root,set(),{"logs"})
            (root/"logs"/".env").touch()
            with self.assertRaises(ValueError):
                pack.exact_tree(root,set(),{"logs"})

    def test_unreadable_logs_are_not_empty(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            logs = root / "logs"
            logs.mkdir()
            def restricted_list(folder):
                if folder == logs:
                    raise PermissionError("logs unreadable")
                return iter([logs])
            with patch.object(Path, "iterdir", restricted_list), self.assertRaises(PermissionError):
                pack.exact_tree(root, set(), {"logs"})

    def test_linked_member(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            (root / "file").touch()
            (root / "alias").hardlink_to(root / "file")
            with self.assertRaises(ValueError):
                pack.ordinary(root / "file")

    def test_pin_drift(self):
        with self.assertRaisesRegex(ValueError,"unreviewed"):
            pack.checked(Path(__file__).resolve(),"0"*64)

    def test_markers(self):
        for value in [b"-----BEGIN PRIVATE KEY-----",b"test_sk_"+b"X"*17]:
            with self.assertRaises(ValueError):
                pack.scan(value)

    def test_rehearsal_rejects_snapshot_drift(self):
        with tempfile.TemporaryDirectory() as t:
            changed = Path(t).resolve() / "project.py.12c1"
            changed.write_bytes(pack.PROJECT_SNAPSHOT.read_bytes().replace(b"\n", b"\r\n"))
            with patch.object(pack, "PROJECT_SNAPSHOT", changed), self.assertRaisesRegex(
                    ValueError, "unreviewed bytes: project[.]py[.]12c1"):
                pack.collect()

    def test_rehearsal_inventory(self):
        files = pack.collect()
        self.assertEqual(files["project.py"], pack.PROJECT_SNAPSHOT.read_bytes())
        self.assertEqual(pack.OUTPUT.name, "ats-local-11c-20261220-12c1.zip")
        self.assertIn(pack.OUTPUT.name.encode(), files["README.md"])
        self.assertIn(b"ATS_C_TRIAL_MOUNT", files["README.md"])
        for name in pack.LF_SOURCES:
            self.assertNotIn(b"\r", files[name])
        self.assertEqual(len(files),18)
        self.assertEqual({name for name in files if "/" not in name},
                         {"README.md","preflight.py","fixture.py","project.py"})
        self.assertEqual(sum(n.endswith(".sql") for n in files),5)
        self.assertEqual(pack.digest(files["bundle/app.jar"]), pack.PINS["bundle/app.jar"])
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            encoded = pack.encode(files)
            self.assertEqual(pack.digest(encoded), pack.ARCHIVE_SHA)
            with ZipFile(BytesIO(encoded)) as z:
                self.assertEqual(len(z.namelist()), len(files) + 2)
                for entry in z.infolist():
                    self.assertEqual(entry.create_system, 3)
                    self.assertEqual(entry.external_attr >> 16, 0o40700 if entry.is_dir() else 0o100600)
                z.extractall(root)
            preflight.verify_files(root)
            (root / "fixture.py").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                preflight.verify_files(root)


if __name__ == "__main__":
    unittest.main()
