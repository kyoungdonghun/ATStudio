"""Local synthetic site and controller checks. No nginx process or host inputs."""
from hashlib import sha256
import re
import unittest
from unittest.mock import patch

import b2_download_hold as hold
from b2_cutover_host import services_render
from b2_evening_live import route, route_handler
from b2_recovery import fallback
from b2_release_check import assemble, public_routes
import sales_candidate_nginx as sales
import test_b2_nginx as b2


def fixture():
    # Derive source bytes independently of the sales renderer. Use the historical
    # policy renderer and monitor installer with synthetic peer digests only.
    code = public_routes.extend(assemble.renderer())
    if sha256(code).hexdigest() != services_render.PINS["render_with_policy_v2.py"]:
        raise AssertionError("Unexpected B2 policy renderer")
    renderer = assemble.load(assemble.HERE / "render_with_policy_v2.py", code)
    pilot = b2.fixture()
    with patch.object(renderer, "PILOT_SHA", sha256(pilot).hexdigest()):
        baseline = renderer.render_candidate(pilot, b2.HTTP, b2.UPSTREAM)
    with patch.object(route, "OLD", sha256(baseline).hexdigest()):
        evening = route.render(baseline, route_handler)
    previous = fallback.OLD.as_posix().encode()
    prior_ui = evening.replace(renderer.B2.encode(), previous)
    with patch.object(hold, "SITE_SHA", sha256(prior_ui).hexdigest()):
        held = hold.render_candidate(prior_ui, b2.HTTP, b2.UPSTREAM)
    return held.replace(previous, fallback.CUR.as_posix().encode())


def blocks(site):
    return [(re.compile(pattern), set(methods.split()), body)
            for pattern, methods, body in re.findall(
                r'^    location ~ "([^"]+)" \{\n        limit_except ([A-Z ]+) \{ deny all; \}\n(.*?)^    }$',
                site.decode(), re.M | re.S)]


class SalesCandidate(unittest.TestCase):
    def setUp(self):
        self.assertEqual(sales.SOURCE_SHA, fallback.ACTIVE)
        self.assertEqual(sha256(b2.HTTP).hexdigest(), fallback.MAIN)
        self.assertEqual(sha256(b2.UPSTREAM).hexdigest(), fallback.PX)
        self.active = fixture()
        self.inputs = self.active, b2.HTTP, b2.UPSTREAM
        self.enterContext(patch.object(sales, "SOURCE_SHA", sha256(self.active).hexdigest()))
        self.site, self.proxy = sales.render_candidate(*self.inputs)
        self.routes = blocks(self.site)

    def resolve(self, path):
        matches = [(methods, body) for regex, methods, body in self.routes if regex.fullmatch(path)]
        self.assertLessEqual(len(matches), 1, path)
        return matches[0] if matches else (set(), "")

    def test_preserve_monitor_stream_assets_and_separate_upstream(self):
        self.assertEqual(self.site.count(b"        allow 8.8.8.8;"), 18)
        self.assertEqual(self.active.split(b"    location ~ ", 1)[0].replace(
            sales.CURRENT_ROOT.encode(), sales.CANDIDATE_ROOT.encode()),
            self.site.split(b"    location ~ ", 1)[0])
        self.assertNotIn(sales.INCLUDE.encode(), self.site)
        self.assertEqual(self.proxy.replace(sales.SALES_UPSTREAM, sales.UPSTREAM), b2.UPSTREAM)
        self.assertIn(b"proxy_set_header Range $http_range;", self.proxy)
        for path in ("/api/tracks/12/stream", "/assets/main-12345678.js", "/profile", "/signup"):
            before = next(body for pattern, _, body in blocks(self.active) if pattern.fullmatch(path))
            self.assertEqual(self.resolve(path), ({"GET"}, before.replace(sales.INCLUDE, sales.CANDIDATE_INCLUDE)))
        for path in ("/trial/terms", "/trial/privacy", "/api/users/me/trial-consent",
                     "/uploads/tracks/audio/sample.wav", "/api/unknown"):
            self.assertFalse(self.resolve(path)[0])
        self.assertIn(public_routes.FALLBACK.encode(), self.site)

    def test_upstream_and_site_are_independent_of_the_running_release(self):
        root = b"root /opt/atstudio/releases/sales-candidate/frontend;"
        include = b"        include /etc/atstudio/nginx/proxy-sales-candidate.conf;\n"
        local = b"proxy_pass http://127.0.0.1:18082;"
        for enabled in (False, True):
            site, proxy = sales.render_candidate(*self.inputs, downloads_enabled=enabled)
            self.assertEqual(site.count(root), 1)
            self.assertNotIn(fallback.CUR.as_posix().encode(), site)
            self.assertNotIn(fallback.OLD.as_posix().encode(), site)
            self.assertEqual(site.count(b"        include "), site.count(include))
            self.assertGreater(site.count(include), 0)
            self.assertEqual(proxy.count(local), 1)
            self.assertEqual(proxy, b2.UPSTREAM.replace(b":18081;", b":18082;"))
            self.assertEqual(len(blocks(site)), site.count(b"    location ~ "))

    def test_all_spa_entry_points_still_serve_the_candidate_shell(self):
        router = (b2.ROOT / "frontend/src/router/index.tsx").read_text(encoding="utf8")
        routes = router.split("const sellingRoutes:", 1)[1].split("function pilotUser", 1)[0]
        paths = re.findall(r"path:\s*'([^']+)'", routes)
        self.assertEqual(len(paths), 59)
        for path in paths:
            if path == "*":
                continue
            if not path.startswith("/"):
                path = "/admin/" + path
            path = re.sub(r":\w+", "42", path.replace(":provider", "google"))
            with self.subTest(path=path):
                methods, body = self.resolve(path)
                self.assertEqual(methods, {"GET"})
                self.assertIn("try_files /index.html =404;", body)
                self.assertIn("add_header Cache-Control $ats_html_cache always;", body)
                self.assertNotIn("include ", body)

    def test_download_independent_of_every_other_route(self):
        hold.verify_hold(self.site)
        self.assertIn("return 405;", self.resolve("/api/tracks/12/download")[1])
        opened, proxy = sales.render_candidate(*self.inputs, downloads_enabled=True)
        self.assertEqual(proxy, self.proxy)
        start = opened.index(hold.ROUTE)
        end = opened.index(b"\n    }\n", start) + len(b"\n    }\n")
        self.assertIn(sales.CANDIDATE_INCLUDE.encode(), opened[start:end])
        self.assertEqual(opened[:start] + hold.DENIED + opened[end:], self.site)
        with self.assertRaises(ValueError):
            sales.verify_candidate(opened, proxy, *self.inputs)
        for value in ("true", "false", 1, None):
            with self.assertRaises(ValueError):
                sales.render_candidate(*self.inputs, downloads_enabled=value)

    def test_api_matrix(self):
        allowed_posts = {"/api/auth/login", "/api/auth/logout", "/api/auth/refresh", "/api/tracks/batch"}
        forbidden = ("/api/auth/verify-email", "/api/payments/", "/api/admin/payments/")
        skip = {"SpaForwardController", "ListeningCatalogController", "ListeningThumbnailController",
                "AdminStorageIntegrityController", "AdminTrackAudioAnalysisController"}
        pairs = set()
        for controller in b2.CONTROLLERS.glob("*Controller.java"):
            if controller.stem in skip:
                continue
            source = controller.read_text(encoding="utf8")
            prefix = re.search(r'@RequestMapping\("([^"]+)"\)', source)
            for method, suffix in re.findall(
                    r'@(Get|Post|Patch|Put|Delete)Mapping(?:\((?:\s*value\s*=\s*)?"([^"]+)")?', source):
                path = (prefix[1] if prefix else "") + suffix
                path = path.replace("{provider}", "NAVER").replace("{key}", "COMPANY_CERT_GUIDE")
                path = re.sub(r"\{\w+}", "42", path.replace("{orderID}", "ATS-BILL-20261212-ABCD1234"))
                pairs.add((method.upper(), path))
        self.assertEqual(len(pairs), 168)
        for method, path in pairs:
            methods, body = self.resolve(path)
            expected = (method == "POST" and path in allowed_posts or
                        method == "GET" and not path.startswith(forbidden) and not path.endswith("/download"))
            self.assertEqual(method in methods and sales.CANDIDATE_INCLUDE in body, expected, (method, path))

    def test_fail_closed_on_input_and_final_drift(self):
        sales.verify_candidate(self.site, self.proxy, *self.inputs)
        for index in range(3):
            args = list(self.inputs)
            args[index] += b" "
            with self.assertRaises(ValueError):
                sales.render_candidate(*args)
        for changed in (self.site + b" ", self.site.replace(b"return 403;", b"return 200;"),
                        self.site.replace(b"deny all;", b"allow all;"), self.active):
            with self.assertRaises(ValueError):
                sales.verify_candidate(changed, self.proxy, *self.inputs)
        with self.assertRaises(ValueError):
            sales.verify_candidate(self.site, b2.UPSTREAM, *self.inputs)


if __name__ == "__main__":
    unittest.main()
