"""Disposable artifacts. Never open the deployed site, a real DB or an active proxy."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import sales_release as release


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.out = self.root / "output"
        self.identity = "hold-fixture-0001"
        self.bundle = self.out / self.identity
        self.web = self.root / "fixture"
        (self.web / "assets").mkdir(parents=True)
        (self.web / "release-id.txt").write_text(self.identity)
        (self.web / "index.html").write_text(
            '<link href="data:,"><link href="/assets/a.css"><script src="/assets/b.js"></script>')
        (self.web / "assets/a.css").write_text("body{}")
        (self.web / "assets/b.js").write_text(json.dumps(self.identity))
        self.jar = self.root / "unit.jar"
        with ZipFile(self.jar, "w") as z:
            z.writestr("META-INF/MANIFEST.MF", "Start-Class: com.atstudio.atstudio.config.SalesRelease\r\n")
            z.writestr(release.CLASSES + "atstudio-sales-release-id", self.identity)
            z.writestr(release.CLASSES + "atstudio-sales-release", "TEST HOLD\n")
            for name in release.REQUIRED:
                z.writestr(release.PACKAGE + name + ".class", b"fixture")
            for name in release.DDL:
                src = release.ROOT / ("src/main/resources" if name == "schema.sql"
                                      else "src/salesCandidate/resources")
                z.writestr(release.CLASSES + name, (src / name).read_bytes())

    def assemble(self):
        return release.assemble(self.out, self.identity, self.jar, self.web)

    def check(self):
        return release.verify(self.bundle, self.identity)

    def test_strict_id(self):
        for bad in ["", "too", "../outside", "a/../fixture", "a" * 65, "RELEASE-1", "-prefix123"]:
            with self.assertRaisesRegex(ValueError, "RELEASE_ID"):
                release.release_id(bad)

    def test_roundtrip(self):
        digest = self.assemble()
        self.assertEqual(self.check(), digest)
        self.assertEqual(self.assemble(), digest)
        manifest = json.loads((self.bundle / "manifest.json").read_bytes())
        self.assertEqual(manifest["phase"], "HOLD")
        self.assertEqual(manifest["environment"], "TEST")
        self.assertTrue(all(manifest[key] is False for key in
                            ("checkoutEnabled", "signupEnabled", "downloadsEnabled")))
        self.assertEqual(len(manifest["sql"]), 4)
        self.assertEqual(len(manifest["web"]), 4)
        self.assertEqual(len(manifest["inventory"]), 171)
        self.assertEqual(manifest["inventory"][release.RECORDING], "deny")
        self.assertEqual([k for k, v in manifest["inventory"].items() if v == "proxy"],
                         ["GET /api/utils/public-capabilities"])
        for route in ["POST /api/payments/billing-agreements/consent",
                      "POST /api/admin/payments/refund-preview/{paymentId}/annual"]:
            self.assertEqual(manifest["inventory"][route], "deny")

    def test_hold_only(self):
        self.assemble()
        text = (self.bundle / "nginx.conf").read_text(encoding="utf-8")
        self.assertEqual(text.count("listen "), 1)
        self.assertEqual(text.count("proxy_pass "), 1)
        self.assertIn(f'add_header X-ATStudio-Sales-Mode "HOLD {self.identity}" always;', text)
        self.assertIn('proxy_hide_header X-ATStudio-Sales-Mode;', text)
        self.assertIn('proxy_hide_header Set-Cookie;', text)
        self.assertIn('if ($request_uri != $uri)', text)
        for part in ("listen 127.0.0.1:18084;", "location / { return 404; }",
                     "proxy_pass http://127.0.0.1:18083/api/utils/public-capabilities;",
                     "location = /assets/a.css", "location = /assets/b.js",
                     "if ($request_method != GET) { return 405; }",
                     "proxy_pass_request_headers off;", "proxy_pass_request_body off;"):
            self.assertIn(part, text)
        self.assertNotIn("release-id.txt", text)
        self.assertNotIn("include ", text)

    def test_drift(self):
        digest = self.assemble()
        for path in self.bundle.rglob("*"):
            if path.is_file():
                with self.subTest(path=path.name):
                    data = path.read_bytes()
                    path.write_bytes(data + b" ")
                    with self.assertRaises(ValueError):
                        self.check()
                    path.write_bytes(data)
        self.assertEqual(self.check(), digest)

    def test_reused_id_protects_first_output(self):
        digest = self.assemble()
        (self.web / "assets/a.css").write_text("body{margin:0}")
        with self.assertRaisesRegex(ValueError, "RELEASE_ID_IN_USE"):
            self.assemble()
        self.assertEqual(self.check(), digest)

    def test_wrong_variant(self):
        with ZipFile(self.jar, "a") as z:
            z.writestr(release.CLASSES + "atstudio-b2-test", b"")
        with self.assertRaisesRegex(ValueError, "WRONG_VARIANT"):
            self.assemble()
        self.assertFalse(self.bundle.exists())

    def test_missing_restricted_classes(self):
        for missing in ["config/RestrictedSales", "service/SalesRecordingController"]:
            target = self.root / "incomplete.jar"
            with ZipFile(self.jar) as source, ZipFile(target, "w") as z:
                for entry in source.namelist():
                    if entry != release.PACKAGE + missing + ".class":
                        z.writestr(entry, source.read(entry))
            with self.assertRaisesRegex(ValueError, "MISSING_SALES_CODE"):
                release.verify_jar(target, self.identity)

    def test_wrong_marker_and_trailing_lf(self):
        for member, data, error in [("atstudio-sales-release", "TEST OPEN", "RELEASE_MODE"),
                                    ("atstudio-sales-release-id", self.identity + "\n", "MIXED_RELEASE")]:
            with ZipFile(self.jar) as source, ZipFile(self.root / "wrong.jar", "w") as target:
                for entry in source.namelist():
                    target.writestr(entry, data if entry == release.CLASSES + member else source.read(entry))
            with self.assertRaisesRegex(ValueError, error):
                release.verify_jar(self.root / "wrong.jar", self.identity)
        (self.web / "release-id.txt").write_bytes((self.identity + "\n").encode())
        with self.assertRaisesRegex(ValueError, "MIXED_RELEASE"):
            self.assemble()

    def test_mixed_web(self):
        (self.web / "release-id.txt").write_text("another-fixture")
        with self.assertRaisesRegex(ValueError, "MIXED_RELEASE"):
            self.assemble()
        (self.web / "release-id.txt").write_text(self.identity)
        (self.web / "assets/b.js").write_text('"another-fixture"')
        with self.assertRaisesRegex(ValueError, "WEB_ID"):
            self.assemble()

    def test_unexpected_web_file_or_reference(self):
        extra = self.web / "assets/info.txt"
        extra.write_text("unexpected")
        with self.assertRaisesRegex(ValueError, "WEB_MEMBER"):
            self.assemble()
        extra.unlink()
        (self.web / "index.html").write_text('<script src="/other.js"></script>')
        with self.assertRaisesRegex(ValueError, "WEB_LINKS"):
            self.assemble()


if __name__ == "__main__":
    unittest.main()
