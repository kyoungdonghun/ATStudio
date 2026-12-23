"""Offline tests with synthetic release fixtures."""
import json
import unittest
from unittest.mock import patch

import sales_release_restricted as restricted
import test_sales_release as fixtures


class RestrictedTest(unittest.TestCase):
    def setUp(self):
        f = fixtures.ReleaseTest()
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.fixture = f
        self.digest = f.assemble()
        self.target = f.out / 'restricted-local' / f.identity

    def stage(self):
        return restricted.stage(self.fixture.out, self.fixture.identity)

    def test_restricted_config_separate(self):
        self.assertEqual(self.stage(), self.stage())
        self.assertEqual(self.digest, self.fixture.check())
        manifest = json.loads((self.target / "manifest.json").read_bytes())
        self.assertEqual(manifest["holdManifest"], self.digest)
        self.assertEqual(len(manifest["routes"]), 11)
        for route in restricted.hold.SALES_POSTS | {restricted.RECORDING}:
            self.assertIn(route, manifest["routes"])

    def test_routes(self):
        self.stage()
        text = (self.target / "nginx.conf").read_text()
        self.assertIn(f'add_header X-ATStudio-Sales-Mode "RESTRICTED {self.fixture.identity}" always;', text)
        self.assertIn('proxy_hide_header X-ATStudio-Sales-Mode;', text)
        self.assertIn('proxy_hide_header Set-Cookie;', text)
        self.assertNotIn('proxy_set_header Cookie', text)
        self.assertEqual(text.count('proxy_pass http://127.0.0.1:18083;'), 11)
        self.assertEqual(text.count('if ($http_origin != "http://$http_host")'), 6)
        self.assertEqual(text.count('if ($request_method != POST)'), 6)
        self.assertEqual(text.count('if ($request_method != GET)'), 5)
        for token in ['/download', '/confirm', '/signup', '/trial-consent', '/refunds', '/refresh']:
            self.assertNotIn(token, text)
        for token in ['proxy_pass_request_headers off', 'listen 127.0.0.1:18084;',
                      'if ($request_uri != $uri)', 'proxy_set_header Range $http_range;',
                      'location / { return 404; }', '/tracks/[1-9][0-9]*/stream$',
                      '/refund-preview/[1-9][0-9]*/annual$', 'billing-agreements/consent']:
            self.assertIn(token, text)

    def test_recording_requires_controller(self):
        routes = restricted.hold.inventory()
        routes.pop(restricted.RECORDING)
        with patch.object(restricted.hold, "inventory", return_value=routes):
            with self.assertRaisesRegex(ValueError, "UNKNOWN_ROUTE"):
                restricted.render({})

    def test_stop_on_drift(self):
        self.stage()
        (self.target / "nginx.conf").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "RESTRICTED_DRIFT"):
            self.stage()
        self.assertEqual(self.digest, self.fixture.check())

    def test_fail_closed_on_mixed_web(self):
        (self.fixture.bundle / 'web' / 'release-id.txt').write_bytes(b'other-release')
        with self.assertRaises(ValueError):
            self.stage()
        self.assertFalse(self.target.exists())


if __name__ == "__main__":
    unittest.main()
