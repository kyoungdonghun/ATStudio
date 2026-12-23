"""Independent offline checks. Never run the operator, contact a sender or load real inputs."""
from datetime import datetime
from hashlib import sha256
from http.client import HTTPConnection
import os
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from scripts.validation.sales_pc import edge, pc_database as db, pc_mail, pc_operator as op, rehearse as app


def offline_archive(case):
    """Verify the independently pinned fixture without authorizing the operator."""
    from scripts.nhn_mail.trial import BROWSER, JAR

    jar, actual = app.package()
    case.assertEqual(actual, JAR)
    case.assertEqual(sha256((app.HERE / "browser.cjs").read_bytes()).hexdigest(), BROWSER)
    case.assertTrue(edge.assets())
    case.enterContext(patch.object(op, "run", side_effect=AssertionError("offline only")))
    return jar, JAR


@skipUnless(os.environ.get("ATS_PC15_LOCAL_SYNTHETIC") == "1", "dedicated offline fixture")
class PcReviewTest(TestCase):
    def setUp(self):
        self.assertFalse(any(app._listeners(port) for port in op.PORTS))
        self.jar, self.offline_digest = offline_archive(self)
        self.root = Path(self.enterContext(TemporaryDirectory(prefix="ats-review139-"))).resolve()
        self.enterContext(patch.object(op, "private_root", return_value=self.root))
        self.state = op.run_state()
        self.data = self.state/"database"
        self.enterContext(patch.object(db, "location", return_value=self.data))

    def test_historical_operator_review_refuses_offline_package(self):
        self.assertNotEqual(op.JAR, self.offline_digest)
        with self.assertRaises((RuntimeError, FileNotFoundError)):
            op.reviewed()

    def test_standalone_pc_jar_readiness_only(self):
        # No SMTP listener, browser or payment order. The only HTTP operation
        # is a loopback capabilities GET on the child verified by application().
        op.reserve(self.state, db)
        keys = {}
        for role, key in (("CLIENT","test_ck_offline_stub"), ("SECRET","test_sk_offline_stub")):
            keys["ATS_PC_"+role+"_KEY"] = key
            keys["ATS_PC_"+role+"_SHA256"] = op.digest(key)
        # Only this test child uses the offline pin for the copied JAR. No review
        # file is written and the operator entry point remains disabled.
        with db.trial_database(self.data) as fx, patch.object(op, "JAR", self.offline_digest):
            day = datetime.now(pc_mail.KST).date().isoformat()
            with op.application(app, fx, secrets.token_urlsafe(32), app.GMAIL, keys, self.jar, self.data, day) as child:
                conn = HTTPConnection(edge.IP, 19412, timeout=10)
                try:
                    self.assertTrue(edge._capabilities(conn, edge.OFFLINE))
                finally:
                    conn.close()
                self.assertIsNone(child.poll())
                self.assertFalse(app._listeners(19125) or app._listeners(19413))
            self.assertTrue(Path(fx["RECEIPT"]).with_name("pc-started").is_file())
            self.assertFalse(Path(fx["RECEIPT"]).with_name("pc-verification").exists())
            self.assertEqual(fx["sql"]("SELECT COUNT(*) FROM users"), "2")
            for table in ("payment_orders", "email_verification_tokens", "billing_mail_notices", "billing_agreements"):
                self.assertEqual(fx["sql"]("SELECT COUNT(*) FROM "+table), "0")
            with self.assertRaises(FileExistsError), op.application(
                    app, fx, secrets.token_urlsafe(32), app.GMAIL, keys, self.jar, self.data, day):
                self.fail("a second launch must not replace the reserved archive")
        self.assertTrue((self.data/"closed").is_file())
        self.assertEqual(op.status(self.state), "CONSUMED_REVIEW_REQUIRED")
        with self.assertRaises(FileNotFoundError):
            db.cleanup_database(self.data)
        self.assertTrue(self.data.is_dir())
        self.assertFalse(any(app._listeners(port) for port in op.PORTS))

    def test_conflicting_ledger_stays_on_hold(self):
        # run() always creates its own disposable, synthetic MySQL. Mutate
        # one fact at a time after the offline Chrome checkout has finished.
        verify = app.verify_ledger

        def check(sql, gmail):
            self.assertEqual(gmail, app.GMAIL)
            order = verify(sql, gmail)
            cases = (
                ("user_subscriptions", "status='CANCELLED'", "status='ACTIVE'"),
                ("sales_order_quote", "order_id=LOWER(order_id)", "order_id=UPPER(order_id)"),
                ("subscription_payments", "pg_transaction_id=UPPER(pg_transaction_id)",
                 "pg_transaction_id=LOWER(pg_transaction_id)"),
                ("billing_mail_notices", "event_key=LOWER(event_key)", "event_key=UPPER(event_key)"),
                ("user_consents", "policy_version=UPPER(policy_version)", "policy_version=LOWER(policy_version)"),
                ("billing_agreements", "billing_key_cleanup_status='PENDING_PROVIDER_CONFIRMATION'",
                 "billing_key_cleanup_status='NONE'"),
                ("sales_payment_period", "amount=1", "amount=9900"),
            )
            for table, change, restore in cases:
                with self.subTest(table=table):
                    sql("UPDATE "+table+" SET "+change)
                    try:
                        with self.assertRaises(RuntimeError):
                            verify(sql, gmail)
                    finally:
                        sql("UPDATE "+table+" SET "+restore)
                    self.assertEqual(verify(sql, gmail), order)
            return order

        with patch.object(app, "verify_ledger", side_effect=check):
            app.run()
