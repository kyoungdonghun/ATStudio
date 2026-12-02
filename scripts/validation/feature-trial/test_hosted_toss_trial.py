"""WI009 regressions. Synthetic payment provider, real Windows DPAPI, loopback browser only."""
import contextlib
from http.client import HTTPConnection
import io
import json
import os
from pathlib import Path
from queue import Queue
import re
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

import hosted_toss_trial as hosted

AUTH = "synthetic-auth"
KEY = "synthetic-cleanup-key"
TXN = "synthetic-payment"
PINS = ["client-fingerprint", "secret-fingerprint"]


class Provider:
    def __init__(self):
        self.calls = []
        self.status = None
        self.delete_failure = False

    def __call__(self, step, **fields):
        self.calls.append(step)
        if step == "issue" and fields == {"auth": AUTH}:
            return ["ISSUED", KEY]
        if step == "charge" and fields == {"key": KEY}:
            self.status = "DONE"
            return ["CHARGED", TXN]
        if step == "lookup" and self.status:
            return [self.status, TXN]
        if step == "refund" and fields == {"transaction": TXN} and self.status == "DONE":
            self.status = "CANCELED"
            return ["REFUNDED"]
        if step == "delete" and fields == {"key": KEY}:
            if self.delete_failure:
                raise hosted.shared.Hold("delete FAILED_INTERNAL_SYSTEM_PROCESSING")
            return ["DELETED"]
        raise AssertionError(step)


class HostedPayment(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.trial = hosted.Trial(self.root, PINS, True)
        self.provider = Provider()
        quiet = contextlib.redirect_stdout(io.StringIO())
        self.output = quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def test_complete_once_and_replay(self):
        self.trial.start(self.provider, AUTH)
        self.assertTrue(self.trial.completed())
        self.assertEqual(self.provider.calls, ["issue", "charge", "lookup", "refund", "lookup", "delete"])
        again = hosted.Trial(self.root, PINS, False)
        with self.assertRaises(hosted.shared.Hold):
            again.start(self.provider, AUTH)
        again.recover(self.provider)
        self.assertEqual(self.provider.calls[-2:], ["delete", "lookup"])
        self.assertFalse(again.vault.exists())
        self.assertEqual(self.provider.calls.count("refund"), 1)
        for sensitive in (AUTH, KEY, TXN):
            self.assertNotIn(sensitive, self.output.getvalue() + self.trial.path.read_text())

    def test_charge_and_refund_reply_lost_authoritative_outcome(self):
        def lose_reply(step, **fields):
            response = self.provider(step, **fields)
            if step in ("charge", "refund"):
                raise hosted.shared.Hold("Adapter outcome unknown")
            return response
        self.trial.start(lose_reply, AUTH)
        self.assertTrue(self.trial.completed())
        self.assertTrue(self.trial.has("CHARGE_RESPONSE_UNCONFIRMED"))
        self.assertTrue(self.trial.has("REFUND_RESPONSE_UNCONFIRMED"))
        self.assertFalse(self.trial.has("REFUND_ACCEPTED"))

    def test_decline_and_unknown_lookup_dont_refund_or_retry(self):
        def denied(step, **fields):
            if step in ("charge", "lookup"):
                self.provider.calls.append(step)
                code = "NOT_SUPPORTED_CARD_TYPE" if step == "charge" else "NOT_FOUND_PAYMENT"
                raise hosted.shared.Hold(step + " " + code)
            return self.provider(step, **fields)
        with self.assertRaises(hosted.shared.Hold):
            self.trial.start(denied, AUTH)
        with self.assertRaises(hosted.shared.Hold):
            self.trial.recover(denied)
        self.assertEqual(self.provider.calls, ["issue", "charge", "lookup", "delete", "lookup"])
        self.assertTrue(self.trial.has("CHARGE_RESPONSE_NOT_SUPPORTED_CARD_TYPE"))
        self.assertFalse(self.trial.completed())

    def test_unknown_refund_stays_consumed(self):
        def uncertain(step, **fields):
            if step == "refund":
                self.provider.calls.append(step)
                raise hosted.shared.Hold("refund OUTCOME_UNKNOWN")
            return self.provider(step, **fields)
        with self.assertRaises(hosted.shared.Hold):
            self.trial.start(uncertain, AUTH)
        with self.assertRaises(hosted.shared.Hold):
            self.trial.recover(uncertain)
        self.assertEqual(self.provider.calls.count("refund"), 1)
        self.assertEqual(self.provider.calls[-1], "lookup")
        self.assertTrue(self.trial.has("KEY_DELETED"))
        self.assertFalse(self.trial.has("LOOKUP_CANCELED"))

    def test_crash_after_charge_reservation_reconciles_without_recharging(self):
        for mark in ("ISSUE_CLAIMED", "KEY_ISSUED", "CHARGE_CLAIMED"):
            self.trial.mark(mark)
        self.trial.seal_key(KEY)
        self.provider.status = "DONE"
        hosted.Trial(self.root, PINS, False).recover(self.provider)
        self.assertEqual(self.provider.calls, ["lookup", "refund", "lookup", "delete"])
        self.assertTrue(hosted.Trial(self.root, PINS, False).completed())

    def test_issued_key_without_charge_is_cleanup_only(self):
        self.trial.mark("ISSUE_CLAIMED")
        self.trial.seal_key(KEY)
        self.trial.recover(self.provider)
        self.assertEqual(self.provider.calls, ["delete"])
        self.assertFalse(self.trial.completed())

    def test_delete_error_retains_bound_current_user_key_and_explicit_retry(self):
        self.provider.delete_failure = True
        with self.assertRaises(hosted.shared.Hold):
            self.trial.start(self.provider, AUTH)
        self.assertNotIn(KEY.encode(), self.trial.vault.read_bytes())
        self.assertEqual(self.trial.cleanup_key(), KEY)
        with self.assertRaises(hosted.shared.Hold):
            self.trial.recover(self.provider)
        self.assertEqual(self.provider.calls.count("delete"), 1)
        self.provider.delete_failure = False
        self.trial.cleanup(self.provider, verified_active=True)
        self.assertTrue(self.trial.completed())
        self.assertFalse(self.trial.vault.exists())

    def test_wrong_vault_owner_or_merchant_blocks_before_delete(self):
        self.trial.seal_key(KEY)
        with self.assertRaises(hosted.shared.Hold):
            hosted.Trial(self.root, ["other", "merchant"], False)
        self.trial.data["customer"] = "other"
        with self.assertRaises(hosted.shared.Hold):
            self.trial.cleanup(self.provider)
        self.assertFalse(self.trial.has("DELETE_CLAIMED"))
        self.assertEqual(self.provider.calls, [])

    def test_recovery_blocks_transaction_mismatch(self):
        self.trial.mark("CHARGE_CLAIMED")
        self.trial.data["transaction"] = hosted.digest("other")
        self.provider.status = "DONE"
        with self.assertRaises(hosted.shared.Hold):
            self.trial.recover(self.provider)
        self.assertEqual(self.provider.calls, ["lookup"])

    def test_campaign_lock_excludes_second_run(self):
        with hosted.locked(self.root):
            with self.assertRaises(hosted.shared.Hold), hosted.locked(self.root):
                self.fail("A second campaign acquired the lock")


class Callback(unittest.TestCase):
    def exercise(self, fail_query=None, expected_failure=None):
        entry = Queue()
        result = Queue()
        def serve():
            try:
                result.put(hosted.callback("test_ck_synthetic", "test_customer", open_browser=True))
            except hosted.shared.Hold as error:
                result.put(str(error))
        with patch.object(hosted.webbrowser, "open", entry.put), contextlib.redirect_stdout(io.StringIO()) as output:
            thread = threading.Thread(target=serve, daemon=True)
            thread.start()
            where = urlsplit(entry.get(timeout=10))
            self.assertEqual(where.hostname, "127.0.0.1")
            def request(path, headers=None):
                connection = HTTPConnection(where.hostname, where.port, timeout=3)
                try:
                    connection.request("GET", path, headers=headers or {})
                    reply = connection.getresponse()
                    return reply.status, dict(reply.getheaders()), reply.read().decode()
                finally:
                    connection.close()
            self.assertEqual(request(where.path, {"Host": "another.invalid"})[0], 400)
            status, headers, page = request(where.path)
            self.assertEqual(status, 200)
            self.assertIn(hosted.SDK, page)
            self.assertNotIn("<input", page)
            self.assertEqual(headers["Referrer-Policy"], "no-referrer")
            opts = json.loads(re.search(r'requestBillingAuth\((\{[^}]+\})\)', page).group(1))
            path = urlsplit(opts["successUrl"]).path
            fail = urlsplit(opts["failUrl"]).path
            self.assertEqual(request(path + "?authKey=x&authKey=y&customerKey=test_customer")[0], 409)
            self.assertEqual(request(path + "?authKey=x&customerKey=other")[0], 400)
            valid = path + "?authKey=" + AUTH + "&customerKey=test_customer" if fail_query is None else fail + fail_query
            status, headers, _ = request(valid)
            self.assertEqual(status, 303)
            self.assertNotIn("?", headers["Location"])
            self.assertNotIn(AUTH, headers["Location"])
            status, _, body = request(headers["Location"])
            self.assertEqual(status, 200)
            self.assertIn("인증 응답" if fail_query is None else "등록 실패 응답", body)
            thread.join(timeout=3)
            self.assertFalse(thread.is_alive())
            received = result.get_nowait()
            self.assertEqual(received, AUTH if fail_query is None else expected_failure)
            self.assertEqual("HOSTED_REGISTRATION_AUTH_RETURNED" in output.getvalue(), fail_query is None)
            for value in (AUTH, "PRIVATE_UNKNOWN_CODE", "untrusted-message", "0000111122223333", "test_customer"):
                self.assertNotIn(value, output.getvalue() + body + (received if fail_query is not None else ""))

    def test_success_callback(self):
        self.exercise()

    def test_canceled_callback(self):
        self.exercise("?code=USER_CANCEL", "HOSTED_REGISTRATION_FAILED USER_CANCEL")

    def test_invalid_card_callback_shows_only_allowlisted_code(self):
        self.exercise("?code=INVALID_CARD_NUMBER&message=untrusted-message&authKey=" + AUTH,
                      "HOSTED_REGISTRATION_FAILED INVALID_CARD_NUMBER")

    def test_documented_card_company_rejection_and_payment_process_errors(self):
        for code in ("REJECT_CARD_COMPANY", "PAY_PROCESS_ABORTED", "PAY_PROCESS_CANCELED"):
            with self.subTest(code=code):
                self.exercise("?code=" + code + "&message=untrusted-message&authKey=" + AUTH,
                              "HOSTED_REGISTRATION_FAILED " + code)

    def test_unknown_callback_fields_never_enter_diagnostic(self):
        self.exercise("?code=PRIVATE_UNKNOWN_CODE&message=0000111122223333&authKey=" + AUTH,
                      "HOSTED_REGISTRATION_FAILED UNCLASSIFIED")

    def test_missing_callback_code(self):
        self.exercise("?message=untrusted-message", "HOSTED_REGISTRATION_FAILED UNCLASSIFIED")

    def test_timeout_is_distinct_from_provider_callback_failure(self):
        with patch.object(hosted, "CALLBACK_TIMEOUT_SECONDS", 0), contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaisesRegex(hosted.shared.Hold, "^HOSTED_REGISTRATION_TIMEOUT$"):
                hosted.callback("test_ck_synthetic", "test_customer", open_browser=False)
        self.assertNotIn("HOSTED_REGISTRATION_AUTH_RETURNED", output.getvalue())

    def test_callback_failure_and_timeout_keep_financial_claims_empty(self):
        for diagnostic in ("HOSTED_REGISTRATION_FAILED UNCLASSIFIED", "HOSTED_REGISTRATION_TIMEOUT"):
            with self.subTest(diagnostic=diagnostic), tempfile.TemporaryDirectory() as folder, contextlib.ExitStack() as stack:
                stack.enter_context(patch.dict(os.environ, LOCALAPPDATA=folder))
                stack.enter_context(patch.object(hosted.sys, "argv", ["runner", "start", "--no-browser", "--review-sha256", "0" * 64]))
                stack.enter_context(patch.object(hosted, "merchant", return_value=("client", "secret", PINS)))
                stack.enter_context(patch.object(hosted, "prepare", return_value=[]))
                stack.enter_context(patch.object(hosted.shared, "toss_read", return_value=(404, "NOT_FOUND_PAYMENT")))
                stack.enter_context(patch.object(hosted, "callback", side_effect=hosted.shared.Hold(diagnostic)))
                worker = stack.enter_context(patch.object(hosted, "adapter")).return_value
                with self.assertRaisesRegex(hosted.shared.Hold, "^" + diagnostic + "$"):
                    hosted.main()
                record, = Path(folder).rglob("trial.json")
                self.assertEqual(json.loads(record.read_text())["events"], [])
                worker.assert_not_called()


if __name__ == "__main__":
    unittest.main()
