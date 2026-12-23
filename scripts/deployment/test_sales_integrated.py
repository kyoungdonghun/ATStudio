"""Offline route, package and origin contract tests. No web service or database."""
import json
import re
import shlex
import unittest
from zipfile import ZipFile

import sales_integrated as site
import sales_release as base
import test_sales_release as fixtures


class IntegratedTest(unittest.TestCase):
    def setUp(self):
        self.config = site.render({}).decode()
        self.rules = re.findall(
            r'location ~ "\^([^"]+)\$" \{\s+if \(\$request_method !~ "\^\(([^)]+)\)\$"\) '
            r'\{ return 405; \}\s+proxy_pass http://127[.]0[.]0[.]1:18083;', self.config)

    def allowed(self, method, path):
        for regex, methods in self.rules:
            if re.fullmatch(regex, path):
                return method in methods.split("|")
        return False

    def test_reviewed_inventory_with_method_collisions(self):
        matrix = site.policy(site.ROUTES.read_bytes())
        self.assertEqual(len(matrix), 171)
        for route, mode in {**matrix, **site.EXTRA_HOLDS}.items():
            method, path = route.split()
            example = re.sub(r"\{[A-Za-z]+\}", "12", path)
            self.assertEqual(self.allowed(method, example), mode == "proxy", route)
        for route in ("GET /api/tracks/7/download", "POST /api/payments/billing-agreements/confirm",
                      "POST /api/users", "PUT /api/users/2", "POST /api/admin/mail-campaigns/3/publish",
                      "GET /uploads/tracks/audio/name.wav", "GET /api/tracks/0/stream",
                      "DELETE /api/users/me", "POST /api/tracks/1/stream", "GET /api/settings/a.b"):
            self.assertFalse(self.allowed(*route.split()), route)

    def test_artwork_and_named_params(self):
        for path in ("/uploads/tracks/thumbnail/cover.jpg", "/uploads/albums/thumbnails/x.png",
                     "/uploads/playlists/thumbnails/abc-13.webp", "/api/settings/COMPANY_CERT_GUIDE",
                     "/api/payments/orders/abc_447-X/outcome", "/api/tracks/123/stream"):
            self.assertTrue(self.allowed("GET", path), path)
            self.assertFalse(self.allowed("DELETE", path))
        for name in ("../a.jpg", "demo.mp3", "image.svg", "x.jpeg.png", "a" * 129 + ".jpg"):
            self.assertFalse(self.allowed("GET", "/uploads/tracks/thumbnail/" + name))

    def test_all_explicit_spa_pages_and_admin_menu(self):
        src = base.ROOT / "frontend/src"
        router = (src / "router/index.tsx").read_text(encoding="utf-8")
        selling = router.split("const sellingRoutes:")[1].split("const listeningRoutes:")[0]
        pages = [p if p.startswith("/") else "/admin/" + p
                 for p in re.findall(r"path: '([^']+)'", selling) if p != "*"]
        self.assertCountEqual(site.PAGES, pages)
        admin = (src / "layouts/AdminLayout.tsx").read_text(encoding="utf-8")
        menu = set(re.findall(r"path: '(/admin/[^']+)'", admin))
        self.assertEqual(len(menu), 16)
        self.assertTrue(menu <= set(pages))
        for path in pages + ["/sales-lab"]:
            route = '~ "^' + site.pattern(path) + '$"' if ":" in path else "= " + path
            self.assertIn("location " + route + " {", self.config)
        self.assertIn("location / { return 404; }", self.config)

    def test_proxy_boundary(self):
        self.assertEqual(re.findall(r"listen (.*?);", self.config), ["127.0.0.1:18084"])
        self.assertEqual(set(re.findall(r"proxy_pass (.*?);", self.config)), {"http://127.0.0.1:18083"})
        for required in ("proxy_pass_request_headers off;", "if ($original_path != $uri)",
                         "if ($http_origin != $required_origin)", 'default "http://$http_host";',
                         "proxy_set_header Range $http_range;", "proxy_hide_header Set-Cookie;",
                         "proxy_hide_header X-ATStudio-App-Mode;", "access_log off;"):
            self.assertIn(required, self.config)
        with self.assertRaisesRegex(ValueError, "ROUTE_PIN"):
            site.policy(site.ROUTES.read_bytes() + b"POST /api/users\n")

    def test_only_attachment_writes_have_headroom_for_five_20_mib_parts(self):
        self.assertIn("client_max_body_size 12m;", self.config)
        raised = re.findall(r'location ~ "\^([^"]+)\$" \{[^\n]*\n(?:            .*\n)*?'
                            r'            client_max_body_size 120m;', self.config)
        self.assertCountEqual(raised, [site.pattern(p) for p in (
            "/api/questions", "/api/notices", "/api/notices/{noticeId}")])
        self.assertEqual(self.config.count("client_max_body_size "), 4)
        self.assertIn("if ($unexpected_body)", self.config)
        self.assertIn("~^(GET|HEAD|DELETE):", self.config)
        self.assertIn("proxy_request_buffering on;", self.config)

    def test_write_and_response_version_boundaries(self):
        self.assertIn('map "$request_method:$http_x_atstudio_app_mode" $write_mode', self.config)
        self.assertIn('"~^(POST|PUT|DELETE):INTEGRATED ' + site.ID + '$" $http_x_atstudio_app_mode;', self.config)
        self.assertIn('if ($write_mode = reject) { return 403; }', self.config)
        self.assertIn('proxy_set_header X-ATStudio-App-Mode $write_mode;', self.config)
        self.assertIn('map $upstream_http_x_atstudio_app_mode $verified_app_mode', self.config)
        self.assertIn('"~^INTEGRATED ' + site.ID + '$" $upstream_http_x_atstudio_app_mode;', self.config)
        self.assertIn('~^[0-9]+:/(api|uploads)/ $verified_app_mode;', self.config)
        self.assertIn('"~^(200|206|304):/" "INTEGRATED ' + site.ID + '";', self.config)
        self.assertEqual(re.findall(r'add_header X-ATStudio-Sales-Mode ([^;]+);', self.config),
                         ['$response_mode always'])

    def test_map_branches_offline(self):
        # Interpret the small regex/default subset used by these maps. Native parsing
        # and header-filter execution still need the Linux rehearsal.
        def branch(name, value):
            body = self.config.split(f' ${name} {{\n', 1)[1].split('\n    }', 1)[0]
            for directive in body.strip().splitlines():
                pattern, result = shlex.split(directive.strip().removesuffix(';'))
                if pattern == "default":
                    fallback = result
                elif pattern.startswith("~") and re.search(pattern[1:], value):
                    return result
            return fallback

        mode = "INTEGRATED " + site.ID
        for method in ("POST", "PUT", "DELETE"):
            self.assertEqual(branch("write_mode", method + ":" + mode), "$http_x_atstudio_app_mode")
            for stale in ("", mode + "-old", mode.lower(), "RESTRICTED " + site.ID):
                self.assertEqual(branch("write_mode", method + ":" + stale), "reject")
        for method in ("GET", "HEAD", "DELETE"):
            for suffix in ("::", ":0:"):
                self.assertEqual(branch("unexpected_body", method + suffix), "0")
            for suffix in (":1:", "::chunked"):
                self.assertEqual(branch("unexpected_body", method + suffix), "1")
        self.assertEqual(branch("unexpected_body", "POST:13631488:"), "0")
        for status in ("200", "206", "401", "403", "502"):
            for path in ("/api/users/me", "/uploads/tracks/thumbnail/demo.jpg"):
                self.assertEqual(branch("response_mode", status + ":" + path), "$verified_app_mode")
        self.assertEqual(branch("verified_app_mode", mode), "$upstream_http_x_atstudio_app_mode")
        for stale in ("", mode + "-old", "INTEGRATED ats-local-13-20261220"):
            self.assertEqual(branch("verified_app_mode", stale), "")
        self.assertEqual(branch("response_mode", "200:/index.html"), mode)
        self.assertEqual(branch("response_mode", "404:/unknown"), "")

    def fixture(self):
        f = fixtures.ReleaseTest()
        f.setUp()
        self.addCleanup(f.doCleanups)
        jar = f.root / "integrated.jar"
        with ZipFile(f.jar) as src, ZipFile(jar, "w") as out:
            for entry in src.namelist():
                out.writestr(entry, site.ID if entry.endswith("release-id") else src.read(entry))
            out.writestr(base.CLASSES + "integrated-routes.txt", site.ROUTES.read_bytes())
            out.writestr(base.PACKAGE + "config/IntegratedRoutes.class", "fixture")
            out.writestr(base.PACKAGE + "config/IntegratedAttachmentPolicy.class", "fixture")
        (f.web / "release-id.txt").write_text(site.ID)
        (f.web / "assets/b.js").write_text(
            f'"{site.ID} INTEGRATED /sales-lab X-ATStudio-App-Mode";import("./page.module-A.js")')
        (f.web / "assets/page.module-A.js").write_text(json.dumps(
            site.ROUTES.read_text().splitlines(), separators=(",", ":")))
        return f, jar

    def test_assembly_rejects_stale_client_and_dirty_runtime(self):
        f, jar = self.fixture()
        folder = f.out / site.assemble(f.out, jar, f.web)
        (folder / "logs/nginx.pid").write_text("1234")
        with self.assertRaisesRegex(ValueError, "DIRTY_RUNTIME"):
            site.verify(folder)
        entry = f.web / "assets/b.js"
        entry.write_text(entry.read_text().replace("X-ATStudio-App-Mode", "old"))
        with self.assertRaisesRegex(ValueError, "WEB_MODE"):
            site.read_web(f.web)

    def test_assembly_repeat_and_drift(self):
        f, jar = self.fixture()
        digest = site.assemble(f.out, jar, f.web)
        self.assertEqual(digest, site.assemble(f.out, jar, f.web))
        folder = f.out / digest
        self.assertEqual(site.verify(folder), digest)
        (folder / "nginx.conf").write_text("wrong")
        with self.assertRaisesRegex(ValueError, "PROXY_DRIFT"):
            site.verify(folder)

    def test_mixed_or_incomplete_web(self):
        f, jar = self.fixture()
        chunk = f.web / "assets/page.module-A.js"
        chunk.write_text("[]")
        with self.assertRaisesRegex(ValueError, "WEB_ROUTE_DRIFT"):
            site.assemble(f.out, jar, f.web)
        chunk.unlink()
        with self.assertRaisesRegex(ValueError, "MISSING_CHUNK"):
            site.read_web(f.web)
        (f.web / "release-id.txt").write_text("wrong")
        with self.assertRaisesRegex(ValueError, "MIXED_RELEASE"):
            site.read_web(f.web)


if __name__ == "__main__":
    unittest.main()
