"""Offline B2 contract checks. No listener, server files, credentials or external calls."""
import hashlib
import re
import unittest
from pathlib import Path
from unittest.mock import patch

import b2_nginx as site


ROOT = Path(__file__).resolve().parents[2]
CONTROLLERS = ROOT / "src/main/java/com/atstudio/atstudio/controller"
PROXY = "        include /etc/atstudio/nginx/proxy.conf;"
HTTP = site._template("nginx").replace("__NGINX_USER__", "www-data").encode()
UPSTREAM = site._template("proxy").replace("__APP_FQDN__", site.HOST).replace(":8080;", ":18081;").encode()


def fixture():
    # Synthetic fixture only. The actual install.py also requires a globally routable source.
    names = ["probe"] + [f"2026-12-{d:02d}.json" for d in range(5, 12)]
    blocks = []
    for name in names:
        blocks.extend([
            "    location = /.well-known/atstudio-backup-pilot/ats-pilot-20261205/" + name + " {",
            "        limit_except GET { deny all; }",
            "        satisfy all;",
            "        allow 8.8.8.8;",
            "        deny all;",
            '        auth_basic "ATStudio backup monitor";',
            "        auth_basic_user_file /var/lib/atstudio-daily-receipts/http.passwd;",
            '        add_header Cache-Control "private, no-store" always;',
            "        default_type application/octet-stream;",
            "        alias /var/lib/atstudio-daily-receipts/ats-pilot-20261205/" + name + ";",
            "    }",
        ])
    return (site.MAPS + "    root " + site.PILOT + ";\n" + "\n".join(blocks) + "\n" + site.ANCHOR).encode()


class B2Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = fixture()
        with patch.object(site, "PILOT_SHA", hashlib.sha256(raw).hexdigest()):
            cls.text = site.render_candidate(raw, HTTP, UPSTREAM).decode()
        cls.locations = []
        for regex, body in re.findall(r'^    location ~ "([^"]+)" \{\n(.*?)^    }$', cls.text, re.M | re.S):
            restriction = re.search(r"limit_except ([A-Z ]+) \{ deny all; }", body)
            if not restriction or not regex.startswith("^/") or not regex.endswith("$"):
                raise AssertionError("Unbounded location")
            cls.locations.append((re.compile(regex), set(restriction[1].split()), body))

    def matches(self, path):
        return [(methods, body) for regex, methods, body in self.locations if regex.fullmatch(path)]

    def resolve(self, path):
        entries = self.matches(path)
        self.assertEqual(len(entries), 1, path)
        return entries[0]

    def test_all_selling_deep_links(self):
        router = (ROOT / "frontend/src/router/index.tsx").read_text(encoding="utf8")
        routes = router.split("const sellingRoutes:", 1)[1].split("function pilotUser", 1)[0]
        paths = re.findall(r"path:\s*'([^']+)'", routes)
        self.assertEqual(len(paths), 59)
        for path in paths:
            if path == "*":
                continue
            if not path.startswith("/"):
                path = "/admin/" + path
            path = re.sub(r":\w+", "42", path.replace(":provider", "google"))
            methods, body = self.resolve(path)
            self.assertEqual(methods, {"GET"})
            self.assertIn("try_files /index.html =404;", body)
            self.assertIn("add_header Cache-Control $ats_html_cache always;", body)
            self.assertIn(site.SECURITY_HEADERS, body)
            self.assertNotIn(PROXY, body)

    def test_controller_contract(self):
        skipped = {"SpaForwardController", "ListeningCatalogController", "ListeningThumbnailController",
                   "AdminStorageIntegrityController", "AdminTrackAudioAnalysisController"}
        expected = {}
        for controller in CONTROLLERS.glob("*Controller.java"):
            if controller.stem in skipped:
                continue
            source = controller.read_text(encoding="utf8")
            base = re.search(r'@RequestMapping\("([^"]+)"\)', source)
            actions = re.findall(r'@(Get|Post|Patch|Put|Delete)Mapping(?:\((?:\s*value\s*=\s*)?"([^"]+)")?', source)
            self.assertTrue(actions, controller.name)
            for method, suffix in actions:
                path = (base[1] if base else "") + suffix
                path = path.replace("{provider}", "NAVER").replace("{key}", "COMPANY_CERT_GUIDE")
                path = path.replace("{orderID}", "ATS-BILL-20261212-ABCD1234")
                path = re.sub(r"\{\w+}", "42", path)
                expected.setdefault(path, set()).add(method.upper())
        for path, verbs in expected.items():
            with self.subTest(path=path):
                allowed, body = self.resolve(path)
                self.assertEqual(allowed, verbs)
                self.assertIn(PROXY, body)
                self.assertNotIn("try_files", body)
        self.assertEqual(self.resolve("/api/users/me/trial-consent")[0], {"POST"})
        self.assertEqual(len(expected), 132)
        self.assertEqual(sum(len(verbs) for verbs in expected.values()), 168)

    def test_media_and_upload_envelope(self):
        for action in ("stream", "download"):
            methods, body = self.resolve("/api/tracks/42/" + action)
            self.assertEqual(methods, {"GET"})
            self.assertEqual(body.count("        limit_conn "), 8)
            self.assertIn("limit_req zone=ats_media burst=8 nodelay;", body)
            self.assertIn("limit_rate $ats_media_rate;", body)
            self.assertIn("limit_conn ats_download_client 1;", body)
            self.assertIn("limit_conn ats_download_server 2;", body)
        for path in ("/api/auth/verify-email", "/api/tracks/42/download"):
            self.assertIn("if ($request_method = HEAD) { return 405; }", self.resolve(path)[1])
        self.assertIn("client_max_body_size 120m;", HTTP.decode())
        self.assertIn("limit_conn ats_multipart_client 1;", self.text)
        self.assertIn("limit_conn ats_multipart_server 2;", self.text)
        self.assertIn("proxy_set_header Range $http_range;", UPSTREAM.decode())
        self.assertIn("proxy_set_header Idempotency-Key $http_idempotency_key;", UPSTREAM.decode())
        for folder in ("tracks/thumbnail", "albums/thumbnails", "playlists/thumbnails"):
            methods, body = self.resolve("/uploads/" + folder + "/album_x-5.jpg")
            self.assertEqual(methods, {"GET"})
            self.assertIn(PROXY, body)
            self.assertNotIn("alias", body)

    def test_no_generic_proxy_or_spa_fallback(self):
        for path in ("/api", "/api/missing", "/api/tracks/1/download/extra",
                     "/api/tracks/1/download;other", "/api/tracks/admin/listening-catalog",
                     "/api/auth/test", "/api/utils/test-users", "/api/admin/storage-integrity",
                     "/api/admin/tracks/audio-analysis/dry-run", "/api/settings/PRIVATE",
                     "/_mail-trial/login", "/actuator", "/v3/api-docs", "/swagger-ui/",
                     "/.env", "/.git/config", "/uploads/.staging/x.jpg", "/uploads/questions/1",
                     "/uploads/company-docs/x", "/uploads/notices/attachment.jpg", "/uploads/tracks/audio/name.mp3",
                     "/uploads/tracks/thumbnail/private.txt", "/assets/old.js", "/assets/main-12345678.js.map",
                     "/random.html", "/subscriptions/checkout/other", "/index.html",
                     site.MONITOR + "2026-12-12.json", site.MONITOR + "probe/next"):
            self.assertEqual(self.matches(path), [], path)
        self.assertIn("    location / { return 404; }", self.text)
        self.assertNotIn("location /api", self.text)
        self.assertNotIn("location /uploads", self.text)
        self.assertEqual(self.text.count("try_files /index.html"), 1)

    def test_tls_alias_asset_boundaries(self):
        self.assertEqual(self.text.count("root /var/lib/atstudio-tls-quarantine/acme;"), 2)
        self.assertEqual(self.text.count("ssl_certificate /etc/letsencrypt/live/atmusic.co.kr/fullchain.pem;"), 2)
        self.assertTrue(self.text.endswith(site._template("www-alias")))
        self.assertIn("ssl_reject_handshake on;", self.text)
        self.assertIn("if ($host != atmusic.co.kr) { return 444; }", self.text)
        self.assertIn("root " + site.B2 + ";", self.text)
        self.assertNotIn(site.PILOT, self.text)
        self.assertEqual(self.text.count(site.MAPS), 1)
        methods, body = self.resolve("/assets/SubscriptionPaymentPage-a1_b-Cde.js")
        self.assertEqual(methods, {"GET"})
        self.assertIn("try_files $uri =404;", body)
        self.assertIn("add_header Cache-Control $ats_asset_cache always;", body)
        self.assertIn(site.SECURITY_HEADERS, body)

    def test_receipt_fragment_preserved(self):
        monitor = site._monitor_fragment(fixture().decode())
        self.assertEqual(self.text.count(monitor), 1)
        self.assertEqual(self.text.count("satisfy all;"), 8)
        self.assertEqual(self.text.count('auth_basic "ATStudio backup monitor";'), 8)
        self.assertEqual(self.text.count("private, no-store"), 8)

    def test_reject_monitor_drift_even_if_baseline_rebound(self):
        raw = fixture().decode()
        for old, new in (("satisfy all;", "satisfy any;"), ("allow 8.8.8.8;", "allow all;"),
                         ("8.8.8.8", "127.0.0.1"), ("8.8.8.8", "9.9.9.9"),
                         ("deny all;", ""), ("probe {", "probe/ {"), ("http.passwd", "other"),
                         ("2026-12-06.json", "2026-12-07.json"), ("private, no-store", "public"),
                         ("alias /var/lib", "alias /tmp"), (site.ANCHOR, site.ANCHOR * 2),
                         (site.MAPS, ""), (site.PILOT, site.B2),
                         (site.ANCHOR, "    include /tmp/bad;\n" + site.ANCHOR)):
            with self.subTest(change=old), self.assertRaises(ValueError):
                site._candidate(raw.replace(old, new, 1))

    def test_reject_unpinned_inputs(self):
        raw = fixture()
        with self.assertRaisesRegex(ValueError, "PILOT_DRIFT"):
            site.render_candidate(raw, HTTP, UPSTREAM)
        with patch.object(site, "PILOT_SHA", hashlib.sha256(raw).hexdigest()):
            with self.assertRaisesRegex(ValueError, "HTTP_DRIFT"):
                site.render_candidate(raw, HTTP + b"\n", UPSTREAM)
            with self.assertRaisesRegex(ValueError, "PROXY_DRIFT"):
                site.render_candidate(raw, HTTP, UPSTREAM.replace(b"18081", b"8080"))


if __name__ == "__main__":
    unittest.main()
