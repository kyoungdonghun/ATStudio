"""Synthetic post-cutover B2 site only."""
from hashlib import sha256
import unittest
from unittest.mock import patch

import b2_download_hold as hold
import test_b2_nginx as base


class DownloadHold(unittest.TestCase):
    def setUp(self):
        self.site = base.site._candidate(base.fixture().decode())
        self.enterContext(patch.object(hold, "SITE_SHA", sha256(self.site).hexdigest()))

    def test_only_original_route_changes(self):
        after = hold.render_candidate(self.site, base.HTTP, base.UPSTREAM)
        before, block = self.site.split(hold.ROUTE)
        _, tail = block.split(b"\n    }\n", 1)
        self.assertEqual(after, before + hold.ROUTE + b"        limit_except GET { deny all; }\n"
                         b"        if ($request_method = HEAD) { return 405; }\n"
                         b"        return 403;\n    }\n" + tail)
        for marker in (b"*/stream", b"downloads/history", b"licenses/", b"auth_basic_user_file"):
            self.assertIn(marker, after)
        self.assertIn(b"proxy_set_header Range $http_range;", base.UPSTREAM)
        hold.verify_hold(after)
        for bad in (self.site, after + hold.ROUTE, after.replace(b"return 403;", b"return 200;")):
            with self.assertRaises(ValueError):
                hold.verify_hold(bad)

    def test_config_and_non_b2_rejected(self):
        for args in ((base.fixture(), base.HTTP, base.UPSTREAM),
                     (self.site + b" ", base.HTTP, base.UPSTREAM),
                     (self.site, base.HTTP + b" ", base.UPSTREAM),
                     (self.site, base.HTTP, base.UPSTREAM + b" ")):
            with self.assertRaisesRegex(ValueError, "CONFIG_DRIFT"):
                hold.render_candidate(*args)

    def test_unexpected_route_rejected_even_with_updated_site_pin(self):
        for bad in (self.site.replace(hold.ROUTE, b""), self.site + hold.ROUTE,
                    self.site.replace(hold.ROUTE, hold.ROUTE + b"        return 200;\n")):
            with patch.object(hold, "SITE_SHA", sha256(bad).hexdigest()), self.assertRaises(ValueError):
                hold.render_candidate(bad, base.HTTP, base.UPSTREAM)


if __name__ == "__main__":
    unittest.main()
