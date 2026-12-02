"""Single-order wrapper tests. Local relay and synthetic application only."""
import contextlib
import datetime as dt
from email.message import EmailMessage
import io
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

import sales_order_trial as trial

ORDER = "ATS-BILL-20261202-13579BDF"
OTHER = "ATS-BILL-20261202-2468ACE0"
FP = "c" * 64
TO = "fixture@example.invalid"
CONTACT = "sample@gmail.com"
CUSTOMER = "ats_billing_" + "d" * 32
GRANTED = dict(status="GRANTED", order=ORDER, fingerprint=FP)
PREPARED = dict(status="PREPARED", customer=CUSTOMER, order=ORDER)


def mime(order=ORDER, recipient=TO, fingerprint=FP, refund=False, amount="1,000원"):
    msg = EmailMessage()
    title = "환불이 완료되었습니다" if refund else "결제가 완료되었습니다"
    msg["From"], msg["To"], msg["Subject"] = trial.relay.SENDER, recipient, "[AT.M] " + title
    msg["X-ATStudio-Billing-Event"] = fingerprint
    msg.set_content("<div><h2>" + title + "</h2><p>구독 결제 " + amount + "<br>주문번호 " + order
                    + "<br>현재 이용권 TEST 월간</p><p>결제 문의 및 권리행사 접수처: " + CONTACT + "</p></div>",
                    subtype="html", charset="utf-8")
    return msg.as_bytes()


class OrderJourney(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.state = Path(folder.name)
        self.sender = trial.OneSuccess([], self.state, TO, CONTACT, ["synthetic"] * 3, False, None, None)
        policy = dict(activation="SALES_MAIL_APPROVED", recipientPolicy="allowlist", recipientHashes=[trial.relay.sha(TO)],
                      monthlyLimit=1, recipientDailyLimit=1, minimumIntervalSeconds=1, billingNotices=True)
        self.sales = trial.relay.SalesRelay(self.state / "mail.sqlite", policy, self.sender)
        native = patch.object(trial.shared, "worker")
        self.worker = native.start()
        self.addCleanup(native.stop)
        quiet = contextlib.redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        self.calls = []

    def app(self, op, **kwargs):
        self.calls.append(op)
        if op == "open":
            return PREPARED
        if op == "confirm":
            self.assertEqual(kwargs, {"auth": "auth"})
            self.assertTrue((self.state / "host-confirm.claim").exists())
            self.assertFalse((self.state / "confirm.claim").exists())
            return GRANTED
        if op == "dispatch":
            self.sales.deliver(mime(), TO)
            return dict(GRANTED, status="DISPATCHED")
        self.assertEqual(op, "cleanup")
        self.assertIsNone(self.sender.order)
        return dict(GRANTED, status="CLEANED")

    def journey(self, mode="dry", app=None, register=lambda customer: "auth"):
        trial.journey(mode, self.state, app or self.app, self.sender, {}, register, lambda order: None)

    def test_success_and_completed_restart(self):
        self.journey()
        self.assertEqual(self.calls, ["open", "confirm", "dispatch", "cleanup"])
        self.assertTrue(trial.verified_mail(self.state, FP, TO))
        saved = self.worker.call_count
        resumed = Mock(return_value=dict(GRANTED, status="CLEANED"))
        self.journey("recover", resumed)
        self.assertEqual(resumed.call_count, 1)
        self.assertEqual(saved, self.worker.call_count)

    def test_unrelated_order_kind_recipient_amount_and_event_blocked(self):
        self.sender.arm(ORDER, FP)
        for fields in (dict(order=OTHER), dict(fingerprint="a"*64), dict(recipient="other@example.invalid"),
                       dict(amount="2,000원"), dict(refund=True)):
            with self.subTest(fields=fields), self.assertRaises(trial.relay.Refusal):
                self.sales.deliver(mime(**fields), fields.get("recipient", TO))
        self.worker.assert_not_called()
        self.assertFalse((self.state / "mail.claim").exists())

    def test_duplicate_and_unknown_mail_never_submit_twice(self):
        self.sender.arm(ORDER, FP)
        def native(_, mode, *args):
            if mode == "operator":
                raise AssertionError("external mode")
            if (self.state / "mail.claim").exists():
                raise OSError("simulated lost response")
        self.worker.side_effect = native
        with self.assertRaises(trial.relay.Refusal):
            self.sales.deliver(mime(), TO)
        self.worker.reset_mock(side_effect=True)
        with self.assertRaises(trial.relay.Refusal):
            self.sales.deliver(mime(), TO)
        self.assertEqual(self.worker.call_count, 1)  # Validation only.
        self.assertFalse(trial.verified_mail(self.state, FP, TO))

    def test_missing_or_foreign_receipt_does_not_pass(self):
        self.journey()
        self.assertFalse(trial.verified_mail(self.state, "a"*64, TO))
        self.assertFalse(trial.verified_mail(self.state, FP, "other@example.invalid"))
        with contextlib.closing(sqlite3.connect(self.state / "mail.sqlite")) as db:
            db.execute("UPDATE requests SET kind=16")
            db.commit()
        self.assertFalse(trial.verified_mail(self.state, FP, TO))
        with self.assertRaises(trial.shared.Hold):
            self.journey("recover", Mock(return_value=dict(GRANTED, status="CLEANED")))

    def test_after_known_grant_mail_failure_still_closes_finance(self):
        def app(op, **kwargs):
            if op == "dispatch":
                self.calls.append(op)
                return dict(GRANTED, status="CLEANUP_PENDING")
            return self.app(op, **kwargs)
        with self.assertRaises(trial.shared.Hold):
            self.journey(app=app)
        self.assertEqual(self.calls, ["open", "confirm", "dispatch", "cleanup"])

    def test_cleanup_pending_never_sends(self):
        app = Mock(side_effect=[dict(GRANTED, status="CLEANUP_PENDING"), dict(GRANTED, status="CLEANED")])
        with self.assertRaisesRegex(trial.shared.Hold, "Financial cleanup confirmed"):
            self.journey("cleanup", app)
        self.assertEqual([call.args[0] for call in app.call_args_list], ["open", "cleanup"])
        self.worker.assert_not_called()

    def test_prepared_recovery_or_consumed_request_doesnt_authorize_charge(self):
        for mode in ("recover", "start"):
            if mode == "start":
                trial.shared.record(self.state / "host-confirm.claim", "RESERVED")
            register = Mock()
            with self.assertRaises(trial.shared.Hold):
                self.journey(mode, register=register)
            register.assert_not_called()
        self.assertEqual(self.calls, ["open", "open"])

    def test_failed_callback_leaves_consumable_order_without_financial_claim(self):
        register = Mock(side_effect=trial.shared.Hold("HOSTED_REGISTRATION_TIMEOUT"))
        with self.assertRaisesRegex(trial.shared.Hold, "HOSTED_REGISTRATION_TIMEOUT"):
            self.journey(register=register)
        self.assertFalse((self.state / "host-confirm.claim").exists())
        self.assertEqual(self.calls, ["open"])

    def test_order_cant_be_substituted_during_recovery(self):
        trial.bind_order(self.state, ORDER)
        for status in ("GRANTED", "CLEANED", "DISPATCHED", "CLEANUP_PENDING"):
            with self.subTest(status=status):
                app = Mock(return_value=dict(GRANTED, status=status, order=OTHER))
                with self.assertRaisesRegex(trial.shared.Hold, "different application order"):
                    self.journey("recover", app)
                self.assertEqual([call.args[0] for call in app.call_args_list], ["open"])

    def test_month_budget(self):
        fixed = dt.datetime(2026, 12, 2, 12, tzinfo=trial.shared.KST)
        with patch.object(trial.dt, "datetime", wraps=dt.datetime) as clock:
            clock.now.return_value = fixed
            trial.valid_budget("2026-12-02", 999)
            for date, used in (("2026-12-01", 0), ("2026-12-02", 1000), ("2026-12-02", True), ("2026-12-02", -1)):
                with self.assertRaises(trial.shared.Hold):
                    trial.valid_budget(date, used)


if __name__ == "__main__":
    unittest.main()
