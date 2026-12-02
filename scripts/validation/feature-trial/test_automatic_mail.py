"""Checks with synthetic messages and no provider credentials or cloud requests."""
import hashlib
import os
import re
import smtplib
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from email.message import EmailMessage
from pathlib import Path
from textwrap import dedent
from unittest import TestCase, main

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "deploy/single-vps/restricted-mail"), str(ROOT / "deploy/single-vps/mail-trial"), str(HERE)]
import app
import relay
import runtime


ADDRESS = "fixture@example.invalid"
JAR = ROOT / "build/libs/ATStudio-0.0.1-SNAPSHOT.jar"
PINNED_APP_JAR = ROOT / "build/WI-20261124-ATS-009/gradle/libs/ATStudio-0.0.1-SNAPSHOT.jar"
CLASSES = ROOT / "build/wi004-sender-classes"


def rendered(reset, origin=relay.PREFIX, nickname="Mail1234abcd"):
    java = ROOT / "src/main/java/com/atstudio/atstudio/service/EmailService.java"
    source = java.read_text(encoding="utf-8")
    method = "buildResetEmailBody" if reset else "buildVerificationEmailBody"
    template = dedent(re.search(r'private String ' + method + r'.*?return """\n(.*?)\s*"""\.formatted',
                                source, re.S)[1])
    link = origin + ("password-reset" if reset else "email-verify") + "?token=" + str(uuid.uuid4())
    body = template % ((nickname, link) if reset else (nickname, link, link))
    message = EmailMessage()
    message["From"], message["To"] = relay.SENDER, ADDRESS
    message["Subject"] = relay.RESET if reset else relay.VERIFY
    message.set_content(body, subtype="html", charset="utf-8")
    return message.as_bytes(), link


class FakeProvider:
    def __init__(self, sales=False, jar=JAR):
        self.calls = []
        self.sales = sales
        self.jar = jar
        self.fail = False

    def validate(self, stage, fields):
        cmd = ["java", "-Xmx96m", "-Dloader.path=" + str(CLASSES),
               "-Dloader.main=" + ("SalesMailSubmit" if self.sales else "DomainTrialSend"),
               "-cp", str(self.jar), runtime.LOADER, "dry", str(stage)]
        raw = [x.encode() for x in fields + ["dummy", "dummy", "ncp:mail:kr:fixture:atstudio-mail"]]
        result = subprocess.run(cmd, input=b"".join(struct.pack(">I", len(x)) + x for x in raw),
                                capture_output=True, timeout=15)
        relay.require(result.returncode == 0, "TEMPLATE_REFUSED")

    def submit(self, stage, fields):
        self.calls.append(stage)
        if self.fail:
            raise OSError("synthetic unknown")


class PolicyTests(TestCase):
    @classmethod
    def setUpClass(cls):
        global CLASSES
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.addClassCleanup(setattr, sys.modules[__name__], "CLASSES", CLASSES)
        CLASSES = Path(tmp.name)
        subprocess.run(["javac", "--release", "17", "-encoding", "UTF-8", "-d", str(CLASSES),
                        *(str(HERE / source) for source in
                          ("SensTrialSubmit.java", "DomainTrialSend.java", "SalesMailSubmit.java"))], check=True)

    def test_restart_duplicate_and_unknown(self):
        with tempfile.TemporaryDirectory() as t:
            db, worker = Path(t) / "ledger", FakeProvider()
            sender = relay.Relay(db, relay.sha(ADDRESS), worker, clock=lambda: 10)
            raw, _ = rendered(False)
            sender.deliver(raw, ADDRESS)
            worker.fail = True
            sender = relay.Relay(db, relay.sha(ADDRESS), worker, clock=lambda: 72)
            sender.deliver(raw, ADDRESS)
            self.assertEqual(worker.calls, [1])
            fresh, _ = rendered(False)
            with self.assertRaisesRegex(relay.Refusal, "PROVIDER_UNCONFIRMED"):
                sender.deliver(fresh, ADDRESS)
            with self.assertRaisesRegex(relay.Refusal, "RECONCILIATION_REQUIRED"):
                sender.deliver(fresh, ADDRESS)
            self.assertEqual(worker.calls, [1, 2])
            self.assertEqual([r["status"] for r in relay.report(db)["stages"]], ["accepted", "unknown"])

    def test_sales_independent_types_nickname_and_budget(self):
        origin = "https://atmusic.co.kr/"
        with tempfile.TemporaryDirectory() as t:
            db, worker = Path(t) / "ledger", FakeProvider(True)
            policy = {"activation": "SALES_MAIL_APPROVED", "recipientPolicy": "allowlist",
                      "recipientHashes": [relay.sha(ADDRESS)], "monthlyLimit": 3,
                      "recipientDailyLimit": 2, "minimumIntervalSeconds": 60}
            sender = relay.SalesRelay(db, policy, worker, clock=lambda: 100)
            self.assertFalse(sender.accepts("other@example.invalid"))
            raw, _ = rendered(True, origin, "가수 &amp; LINK")
            sender.deliver(raw, ADDRESS)
            sender = relay.SalesRelay(db, policy, worker, clock=lambda: 101)
            sender.deliver(raw, ADDRESS)
            with self.assertRaisesRegex(relay.Refusal, "RECIPIENT_COOLDOWN"):
                sender.deliver(rendered(True, origin, "이어듣기")[0], ADDRESS)
            sender.deliver(rendered(False, origin, "뮤직 &lt;팀&gt;")[0], ADDRESS)
            with self.assertRaisesRegex(relay.Refusal, "RECIPIENT_DAILY_LIMIT"):
                sender.deliver(rendered(True, origin, "일반회원")[0], ADDRESS)
            with self.assertRaisesRegex(relay.Refusal, "TEMPLATE_REFUSED"):
                sender.deliver(rendered(False, origin, "<script>")[0], ADDRESS)
            self.assertEqual(worker.calls, [3, 1])
            sender.clock = lambda: 100 + 86400
            sender.deliver(rendered(True, origin, "새날")[0], ADDRESS)
            with self.assertRaisesRegex(relay.Refusal, "MONTHLY_LIMIT"):
                sender.deliver(rendered(False, origin, "새날")[0], ADDRESS)

    def test_smtp_requires_hop_authentication(self):
        with tempfile.TemporaryDirectory() as t, relay.SMTPServer(("127.0.0.1", 0), relay.SMTP) as server:
            server.password = b"test-local-password"
            server.relay = relay.Relay(Path(t) / "ledger", relay.sha(ADDRESS), FakeProvider())
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with smtplib.SMTP("127.0.0.1", server.server_address[1]) as smtp:
                    smtp.ehlo()
                    self.assertEqual(smtp.mail(relay.SENDER)[0], 530)
                    smtp.login("atstudio-app", "test-local-password")
                    self.assertEqual(smtp.mail(relay.SENDER)[0], 250)
                    self.assertEqual(smtp.rcpt("wrong@example.invalid")[0], 550)
            finally:
                server.shutdown()
                thread.join()


def app_journey(sales=False):
    """Launch the pinned real jar plus authenticated SMTP, using only a fake provider."""
    gradle = Path(os.environ.get("GRADLE_USER_HOME", str(Path.home() / ".gradle")))
    h2 = next((gradle / "caches/modules-2/files-2.1/com.h2database/h2/2.4.240").glob("*/*.jar"))
    assert hashlib.sha256(h2.read_bytes()).hexdigest() == runtime.H2_HASH
    assert hashlib.sha256(PINNED_APP_JAR.read_bytes()).hexdigest() == runtime.JAR_HASH
    with tempfile.TemporaryDirectory() as t, relay.SMTPServer(("127.0.0.1", 0), relay.SMTP) as server:
        root, worker = Path(t), FakeProvider(sales, jar=PINNED_APP_JAR)
        db = root / "ledger"
        server.password = b"internal-synthetic-hop-only"
        if sales:
            policy = {"activation": "SALES_MAIL_APPROVED", "recipientPolicy": "allowlist",
                      "recipientHashes": [relay.sha(ADDRESS)], "monthlyLimit": 3,
                      "recipientDailyLimit": 3, "minimumIntervalSeconds": 60}
            server.relay = relay.SalesRelay(db, policy, worker)
        else:
            server.relay = relay.Relay(db, relay.sha(ADDRESS), worker)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        with socket.socket() as lease:
            lease.bind(("127.0.0.1", 0))
            port = lease.getsockname()[1]
        runtime.API_PORT = port
        keys = {"db": "local-only", "jwt": runtime.isolated_app_environment()["JWT_SECRET"],
                "syntheticBilling": "Z" * 44}
        env = app.settings(root, keys, server.password.decode())
        env.update(SERVER_PORT=str(port), MAIL_PORT=str(server.server_address[1]))
        if sales:
            env["APP_BASE_URL"] = "https://atmusic.co.kr"
        for key in ("SystemRoot", "TEMP", "TMP"):
            if key in os.environ:
                env[key] = os.environ[key]
        # On Windows the PATH launcher can spawn another JVM and exit when
        # terminated, leaving the real temporary database process behind.
        java_settings = subprocess.run(["java", "-XshowSettings:properties", "-version"], capture_output=True,
                                       text=True, errors="replace", check=True).stderr
        java_home = Path(re.search(r"(?m)^\s*java\.home = (.+)$", java_settings)[1].strip())
        java = java_home / "bin" / ("java.exe" if os.name == "nt" else "java")
        args = [str(java), "-Xmx384m", "-Dloader.path=" + str(h2), "-cp", str(PINNED_APP_JAR), runtime.LOADER]
        with (root / "app.log").open("wb") as log:
            proc = subprocess.Popen(args, env=env, cwd=root, stdout=log, stderr=log)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("Synthetic JVM startup failed")
                try:
                    if runtime.api_request("GET", "/api/utils/public-capabilities")[0] == 200:
                        break
                except OSError:
                    pass
                time.sleep(1)
            else:
                raise RuntimeError("Timed out waiting for synthetic JVM")
            payload = {"email": ADDRESS, "nickname": "음악친구" if sales else "Mail12ab3456", "password": "Example-pw-1234",
                       "phonePersonal": "010-0000-0001", "userType": "INDIVIDUAL", "job": "ARTIST",
                       "termsAgreed": True, "privacyAgreed": True, "marketingAgreed": False}
            assert runtime.api_request("POST", "/api/users", payload)[0] == 201
            assert worker.calls == [1]
            if not sales:
                time.sleep(62)
                assert runtime.api_request("POST", "/api/auth/resend-verification", {"email": ADDRESS})[0] == 204
            assert runtime.api_request("POST", "/api/auth/forgot-password", {"email": ADDRESS})[0] == 200
            assert worker.calls == ([1, 3] if sales else [1, 2, 3])
            print("PASS: real Spring requests -> authenticated SMTP -> native checks -> fake receipts:", worker.calls)
        finally:
            proc.terminate()
            proc.wait(timeout=20)
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    if sys.argv[1:] in (["--app"], ["--sales-app"]):
        app_journey(sales=sys.argv[1:] == ["--sales-app"])
    else:
        main()
