"""Dry native SENS validation plus SQLite policy checks, using reserved synthetic mailboxes."""
import sqlite3
import subprocess
import tempfile
import os
import sys
import threading
import zipfile
from contextlib import closing
from email.message import EmailMessage
from pathlib import Path
from unittest import TestCase, main

import test_automatic_mail as account_tests
from test_automatic_mail import ADDRESS, FakeProvider, HERE, relay


def message(subject, recipient=ADDRESS, key="a" * 64, body=None):
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = relay.SENDER, recipient, subject
    msg["X-ATStudio-Billing-Event"] = key
    kind = relay.BILLING_TYPES[subject]
    detail = ("관리자 결제 점검 화면에서 이슈 123번을 확인해 주세요." if kind == 17 else
              "결제 1,000원<br>월간 &lt;이용권&gt;</p><p>결제 문의 및 권리행사 접수처: test.operator@gmail.com")
    msg.set_content(body or ("<div><h2>" + subject.removeprefix("[AT.M] ") + "</h2><p>" + detail + "</p></div>"),
                    subtype="html", charset="utf-8")
    return msg.as_bytes()


class BillingRelayTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.classes = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.classes.cleanup)
        original = account_tests.CLASSES
        cls.addClassCleanup(setattr, account_tests, "CLASSES", original)
        account_tests.CLASSES = Path(cls.classes.name)
        subprocess.run(["javac", "--release", "17", "-encoding", "UTF-8", "-d", cls.classes.name,
                        str(HERE / "SensTrialSubmit.java"), str(HERE / "SalesMailSubmit.java")], check=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "relay.sqlite"
        self.worker = FakeProvider(True)
        self.operator = "test.operator@gmail.com"
        self.policy = dict(activation="SALES_MAIL_APPROVED", recipientPolicy="allowlist",
                           recipientHashes=[relay.sha(ADDRESS), relay.sha(self.operator)], monthlyLimit=8,
                           recipientDailyLimit=8, minimumIntervalSeconds=1, billingNotices=True,
                           operatorRecipientHash=relay.sha(self.operator))

    def sender(self):
        return relay.SalesRelay(self.db, self.policy, self.worker)

    def test_all_typed_templates_and_restart(self):
        original = {subject: kind for subject, kind in relay.BILLING_TYPES.items() if kind <= 17}
        for subject, kind in original.items():
            recipient = self.operator if kind == 17 else ADDRESS
            raw = message(subject, recipient, relay.sha(str(kind)))
            self.sender().deliver(raw, recipient)
            self.sender().deliver(raw, recipient)
        self.assertEqual(self.worker.calls, list(original.values()))
        self.assertEqual(relay.sales_report(self.db)["counts"], {"accepted": 8})

    def test_unknown_and_interrupted_claims_are_retained(self):
        subject = next(iter(relay.BILLING_TYPES))
        raw = message(subject)
        self.worker.fail = True
        with self.assertRaisesRegex(relay.Refusal, "PROVIDER_UNCONFIRMED"):
            self.sender().deliver(raw, ADDRESS)
        with self.assertRaisesRegex(relay.Refusal, "RECONCILIATION_REQUIRED"):
            self.sender().deliver(raw, ADDRESS)
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("update requests set status='attempting'")
            db.commit()
        with self.assertRaisesRegex(relay.Refusal, "RECONCILIATION_REQUIRED"):
            self.sender().deliver(raw, ADDRESS)
        self.assertEqual(self.worker.calls, [10])

    def test_policy_recipient_template_and_budget_guards(self):
        subject = next(iter(relay.BILLING_TYPES))
        with self.assertRaisesRegex(relay.Refusal, "RECIPIENT_REFUSED"):
            self.sender().deliver(message(subject), "other@example.invalid")
        raw = message(subject, body="<img src='invalid'>")
        with self.assertRaisesRegex(relay.Refusal, "TEMPLATE_REFUSED"):
            self.sender().deliver(raw, ADDRESS)
        op_subject = next(s for s, k in relay.BILLING_TYPES.items() if k == 17)
        with self.assertRaisesRegex(relay.Refusal, "OPERATOR_RECIPIENT_REFUSED"):
            self.sender().deliver(message(op_subject), ADDRESS)
        del self.policy["operatorRecipientHash"]
        self.policy["billingNotices"] = False
        with self.assertRaisesRegex(relay.Refusal, "TYPE_REFUSED"):
            self.sender().deliver(message(subject), ADDRESS)
        self.policy.update(billingNotices=True, monthlyLimit=1, recipientDailyLimit=1)
        self.sender().deliver(message(subject), ADDRESS)
        with self.assertRaisesRegex(relay.Refusal, "MONTHLY_LIMIT"):
            self.sender().deliver(message(subject, self.operator, "b" * 64), self.operator)
        self.assertEqual(self.worker.calls, [10])


def journey(*, b2=False):
    with tempfile.TemporaryDirectory() as tmp, relay.SMTPServer(("127.0.0.1", 0), relay.SMTP) as server:
        directory = Path(tmp)
        classes = directory / "classes"
        subprocess.run(["javac", "--release", "17", "-encoding", "UTF-8", "-d", str(classes),
                        str(HERE / "SensTrialSubmit.java"), str(HERE / "SalesMailSubmit.java")], check=True)
        account_tests.CLASSES = classes
        worker = FakeProvider(True)
        options = []
        if b2:
            jar = account_tests.ROOT / "build/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar"
            with zipfile.ZipFile(jar) as archive:
                marker = archive.read("BOOT-INF/classes/atstudio-b2-test")
            (classes / "atstudio-b2-test").write_bytes(marker)
            init = directory / "rehearsal.gradle"
            init.write_text("allprojects { afterEvaluate { tasks.named('test') { "
                            "classpath = project.files(System.getenv('B2_TEST_CLASSPATH')) + classpath "
                            "} } }", encoding="utf-8")
            options = ["-Pb2Test=true", "-I", str(init)]

            class RehearsalProvider(FakeProvider):
                def validate(self, stage, fields):
                    relay.require(stage == 15 and "[가오픈 시험 결제] 실제 청구나 환불은 발생하지 않습니다.<br>" in fields[2],
                                  "B2_DISCLAIMER_MISSING")
                    super().validate(stage, fields)

            worker = RehearsalProvider(True, jar=jar)
        ledger = directory / "relay.sqlite"
        policy = dict(activation="SALES_MAIL_APPROVED", recipientPolicy="allowlist", recipientHashes=[relay.sha(ADDRESS)],
                      monthlyLimit=1, recipientDailyLimit=1, minimumIntervalSeconds=60, billingNotices=True)
        server.relay = relay.SalesRelay(ledger, policy, worker)
        server.password = b"only-for-synthetic-loopback"
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            root = account_tests.ROOT
            wrapper = root / ("gradlew.bat" if os.name == "nt" else "gradlew")
            subprocess.run([str(wrapper), *options, "test", "--rerun", "--offline", "--tests", "*BillingMailRelayJourneyTest",
                            "--tests", "*BillingMailOutboxIntegrationTest", "--tests", "*RecurringRenewalCommandIntegrationTest",
                            "--tests", "*PaymentReconciliationIncidentServiceTest"], cwd=root,
                           env=dict(os.environ, ATSTUDIO_DRY_RELAY_PORT=str(server.server_address[1]),
                                    B2_TEST_CLASSPATH=str(classes)), check=True)
            assert worker.calls == [15]
            assert relay.sales_report(ledger)["counts"] == {"accepted": 1}
            print("PASS: committed cancellation -> outbox -> authenticated SMTP -> native validator -> dry acceptance")
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    if sys.argv[1:] == ["--journey"]:
        journey()
    elif sys.argv[1:] == ["--b2-journey"]:
        journey(b2=True)
    else:
        main()
