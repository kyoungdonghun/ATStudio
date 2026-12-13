"""Local WI012 fixture checks. Never print ACL or private site bytes."""
from datetime import date, datetime, timedelta
from hashlib import sha256
import re
import sys
import unittest
from unittest.mock import patch

import b2_transition_nginx as trial
import test_b2_nginx as old


FIRST = date(2026, 12, 13)
POLICY = "ats-b2e-20261213"
RAW = old.fixture()


def render(first=FIRST, policy=POLICY, monitor=POLICY, raw=RAW, http=old.HTTP, proxy=old.UPSTREAM):
    return trial.render_candidate(raw, http, proxy, first=first, worker_policy=policy,
                                  monitor_policy=monitor)


class Transition(unittest.TestCase):
    def test_production_input_required(self):
        with self.assertRaisesRegex(ValueError, "PILOT_DRIFT"):
            render()

    def test_http_proxy_drift(self):
        with patch.object(trial.site, "PILOT_SHA", sha256(RAW).hexdigest()):
            with self.assertRaisesRegex(ValueError, "HTTP_DRIFT"):
                render(http=old.HTTP + b"\n")
            with self.assertRaisesRegex(ValueError, "PROXY_DRIFT"):
                render(proxy=old.UPSTREAM + b"\n")

    def test_mismatched_schedules(self):
        for args in ((FIRST, "other", POLICY), (FIRST, POLICY, "ats-pilot-20261205"),
                     (FIRST + timedelta(days=1), POLICY, POLICY),
                     (date(2026, 12, 12), "ats-b2e-20261212", "ats-b2e-20261212"),
                     (datetime(2026, 12, 13), POLICY, POLICY), (date.max, POLICY, POLICY)):
            with self.assertRaises(ValueError):
                render(*args)

    def test_only_exact_new_blocks(self):
        with patch.object(trial.site, "PILOT_SHA", sha256(RAW).hexdigest()):
            base = trial.site.render_candidate(RAW, old.HTTP, old.UPSTREAM).decode()
            for day in (FIRST, date(2026, 12, 29), date(2028, 2, 27)):
                policy = f"ats-b2e-{day:%Y%m%d}"
                result = render(day, policy, policy).decode()
                draft = trial.preview(day)
                legacy = trial.site._monitor_fragment(RAW.decode())
                self.assertEqual(result.count(legacy), 1)
                peer = re.search(r"allow ([0-9.]+);", legacy)[1]
                fragment = draft["nginx_draft"].replace(trial.PLACEHOLDER, peer)
                self.assertTrue(result.replace(fragment, "", 1) == base)
                wanted = ["probe"] + [str(day + timedelta(days=i)) + ".json" for i in range(7)]
                paths = [trial.PREFIX + policy + "/" + name for name in wanted]
                self.assertTrue(re.findall(r"^    location = (\S+) \{$", fragment, re.M) == paths)
                for literal in ("limit_except GET { deny all; }", "satisfy all;", f"allow {peer};",
                                "\n        deny all;", 'auth_basic "ATStudio backup monitor";',
                                f"auth_basic_user_file {trial.site.RECEIPTS}/{policy}.passwd;",
                                'add_header Cache-Control "private, no-store" always;'):
                    self.assertEqual(fragment.count(literal), 8)
                for name in wanted:
                    self.assertEqual(fragment.count(f"alias {trial.site.RECEIPTS}/{policy}/{name};"), 1)
                self.assertFalse(any(s in fragment for s in ("proxy_pass", "sign", "witness", "include ",
                                                            trial.PLACEHOLDER, "http.passwd", "location ~")))
                self.assertEqual(result.count("    location / { return 404; }"), 1)

    def test_acl_and_route_drift(self):
        draft = trial.preview(FIRST)
        with patch.object(trial.site, "PILOT_SHA", sha256(RAW).hexdigest()):
            for before, after in (("satisfy all;", "satisfy any;"), ("probe", "sign"),
                                  (trial.PLACEHOLDER, "all"), ("deny all;", "allow all;"),
                                  ("GET", "GET POST"), ("private, no-store", "public"),
                                  ("probe {", "probe { include /other;"), ("12-19.json", "12-20.json"),
                                  (".passwd;", "/http.passwd;")):
                edit = draft["nginx_draft"].replace(before, after, 1)
                with patch.object(trial, "preview", return_value=dict(draft, nginx_draft=edit)):
                    with self.assertRaises(ValueError):
                        render()
            with patch.object(trial, "preview", return_value=dict(draft, routes=draft["routes"][:-1])):
                with self.assertRaises(ValueError):
                    render()

    def test_rebound_legacy_acl_rejected(self):
        raw = RAW.replace(b"satisfy all;", b"satisfy any;", 1)
        with patch.object(trial.site, "PILOT_SHA", sha256(raw).hexdigest()):
            with self.assertRaisesRegex(ValueError, "MONITOR_CONTRACT"):
                render(raw=raw)

    def test_version_drift(self):
        for key in trial.INPUTS:
            with patch.dict(trial.INPUTS, {key: "0" * 64}), self.assertRaises(ValueError):
                render()


if __name__ == "__main__":
    unittest.main()
