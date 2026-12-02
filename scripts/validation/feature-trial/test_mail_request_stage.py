"""No-network acceptance and fail-closed tests for the WI006 request driver."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "deploy/single-vps/mail-trial"))
import request_stage as driver

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "deploy/single-vps/restricted-mail"))
import relay


class DriverTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.calls = []
        self.accepted = 0
        self.time = 1000

    def post(self, method, path, body):
        self.assertEqual("POST", method)
        self.assertEqual("trial@example.invalid", body["email"])
        self.assertEqual(driver.PATHS[self.accepted], path)
        if not self.accepted:
            self.assertRegex(body["nickname"], r"^Mail[0-9a-f]{8}$")
        self.calls.append(path)
        self.accepted += 1
        return driver.EXPECTED[self.accepted - 1], b""

    def stage(self, action, post=None, invocation="first-fixture"):
        driver.run(action, "trial@example.invalid", self.folder, invocation,
                   lambda: self.accepted, post or self.post, lambda _: None, lambda: self.time)

    def test_lifecycle_and_cooldown(self):
        self.stage("signup")
        with self.assertRaisesRegex(RuntimeError, "cooldown"):
            self.stage("resend")
        self.time += 62
        self.stage("resend")
        self.stage("reset")
        self.assertEqual(list(driver.PATHS), self.calls)
        for receipt in self.folder.iterdir():
            self.assertLessEqual(json.loads(receipt.read_text()).keys(), {"invocation", "time"})
        with self.assertRaises(RuntimeError):
            self.stage("reset")

    def test_unconfirmed_request_cannot_retry(self):
        with self.assertRaisesRegex(RuntimeError, "unconfirmed"):
            self.stage("signup", lambda *_: (201, b""))
        with self.assertRaises(RuntimeError):
            self.stage("signup")
        with self.assertRaises(RuntimeError):
            self.stage("resend")
        self.assertFalse(self.calls)

    def test_reject_wrong_fixture_and_counter(self):
        self.accepted = 1
        with self.assertRaises(RuntimeError):
            self.stage("signup")
        self.accepted = 0
        self.stage("signup")
        self.time += 90
        with self.assertRaisesRegex(RuntimeError, "JVM changed"):
            self.stage("resend", invocation="other")

    def test_lost_http_response_cannot_retry(self):
        def fail(*args):
            raise TimeoutError()
        with self.assertRaises(TimeoutError):
            self.stage("signup", fail)
        with self.assertRaises(RuntimeError):
            self.stage("signup")

    def test_ledger_rejects_unknown_campaign_gap_or_unconfirmed(self):
        for campaign, rows in (("old", []), (driver.CAMPAIGN, [{"stage": 2, "status": "accepted"}]),
                               (driver.CAMPAIGN, [{"stage": 1, "status": "unknown"}])):
            with patch.object(driver, "output", return_value=json.dumps({"campaign": campaign, "stages": rows})):
                with self.assertRaises(RuntimeError):
                    driver.counters()

    def test_actual_relay_status_contract(self):
        from contextlib import closing
        import sqlite3
        ledger = self.folder / "synthetic.sqlite"
        relay.Relay(ledger, "synthetic", None)
        with patch.object(driver, "output", side_effect=lambda *_: json.dumps(relay.report(ledger))):
            self.assertEqual(driver.counters(), 0)
            with closing(sqlite3.connect(ledger)) as db:
                db.execute("INSERT INTO sends VALUES(1,'fixture','accepted',1)")
                db.commit()
            self.assertEqual(driver.counters(), 1)
            self.assertEqual(driver.runtime.RECIPIENT_HASH, relay.RECIPIENT_HASH)


if __name__ == "__main__":
    unittest.main()
