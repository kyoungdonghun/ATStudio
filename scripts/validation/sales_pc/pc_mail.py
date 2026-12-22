"""One private PC verification and one matching paid TEST receipt. No command line entry."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from email import policy
from email.parser import BytesParser
from pathlib import Path
from threading import Thread
import hashlib
import importlib.util
import json
import os
import re
import secrets
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[3]
ORIGIN = "http://127.0.0.1:19413/"
KST = timezone(timedelta(hours=9))
VERIFY_HASH = "1e816409b06f7c9dd486640a04db2e330cffe7e524f96b5a6bad67a15ec5989d"
RELAY_HASH = "312a757eb4f4a115bbf5504c2383c0a671ac06da83ff4fdc4f134a6ac3706918"
SOURCES = {
    "SensTrialSubmit": "b74015034f6cea7ec197049392e4c96f7c0c198e9c98efcb64b7618089c07fcb",
    "SalesMailSubmit": "2b25545fc7157ba1a1db0b16581d1d2c9b3d8bc45b929a636f3851dbd058273f",
}
SUCCESS = "[AT.M] 결제가 완료되었습니다"


def require(ok):
    if not ok:
        raise RuntimeError("PC mail held for review")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def protocol():
    path = ROOT / "deploy/single-vps/restricted-mail/relay.py"
    require(hashlib.sha256(path.read_bytes()).hexdigest() == RELAY_HASH)
    spec = importlib.util.spec_from_file_location("pc_restricted_protocol", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def record(path):
    with path.open("xb") as target:
        target.write(b"1")
        target.flush()
        os.fsync(target.fileno())


def paid(sql, gmail, order, fingerprint):
    # Synchronous send after WI130 has committed the locked proof and CLAIMED row.
    # Return one bit only. Never export a transaction key or provider payload.
    require(re.fullmatch(r"ATS-BILL-[0-9]{8}-[A-F0-9]{8}", order))
    require(fingerprint == digest("3|PAYMENT_SUCCEEDED|" + order))
    result = sql(f"""
        SELECT COUNT(*) FROM billing_mail_notices n
        JOIN users u ON u.id=n.user_id AND u.is_verified AND NOT u.is_deleted AND u.role='USER'
          AND u.user_type='INDIVIDUAL' AND BINARY u.nickname='Maildeadbeef'
        JOIN payment_orders o ON BINARY o.order_id=BINARY n.event_key AND o.user_id=u.id
        JOIN subscriptions s ON s.id=o.subscription_id AND BINARY s.name='STANDARD'
        JOIN subscription_payments b ON b.payment_order_id=o.id AND b.payment_status='DONE'
          AND b.user_id=u.id AND b.subscription_id=s.id AND b.billing_cycle=o.billing_cycle
          AND b.amount=o.amount AND b.provider=o.provider AND BINARY b.pg_transaction_id=BINARY o.pg_transaction_id
          AND b.user_subscription_id=o.user_subscription_id AND b.billing_agreement_id=o.billing_agreement_id
        JOIN sales_order_quote q ON BINARY q.order_id=BINARY o.order_id AND q.user_id=u.id AND q.subscription_id=s.id
          AND q.amount=o.amount AND q.next_amount=o.amount AND q.billing_cycle=o.billing_cycle
        JOIN sales_order_consent c ON BINARY c.quote_id=BINARY q.quote_id AND c.confirmation_mask=31
          AND c.renewal_accepted AND q.quoted_at<=c.accepted_at AND c.accepted_at<q.expires_at
        JOIN sales_payment_period p ON BINARY p.order_id=BINARY o.order_id AND p.user_id=u.id
          AND p.subscription_id=s.id AND p.amount=o.amount AND p.billing_cycle=o.billing_cycle
          AND p.ends_on=q.next_date AND p.ends_on=DATE_ADD(p.starts_on, INTERVAL 1 MONTH)
          AND p.starts_on=DATE(p.confirmed_kst) AND p.starts_on=DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR)
        WHERE BINARY n.fingerprint='{fingerprint}' AND n.status='CLAIMED' AND n.kind='PAYMENT_SUCCEEDED'
          AND u.id=3 AND BINARY SHA2(u.email,256)='{digest(gmail)}'
          AND BINARY o.order_id='{order}' AND o.status='DONE' AND o.purpose='SUBSCRIBE' AND o.provider='TOSS'
          AND o.provider_attempt=1 AND o.confirmed_at IS NOT NULL AND o.amount=9900 AND s.id=1
          AND BINARY o.currency='KRW' AND o.billing_cycle='MONTHLY'
          AND (SELECT COUNT(*) FROM payment_orders)=1 AND (SELECT COUNT(*) FROM subscription_payments)=1
          AND EXISTS (SELECT 1 FROM ats11b_control.launch WHERE id=1 AND BINARY server_uuid=@@server_uuid
            AND BINARY release_id='ats-pc-15-20261220' AND DATABASE()='ats11b_sales');
    """)
    require(result == "1")


class PcRelay:
    def __init__(self, smtp, state, gmail, sql, submit):
        require(re.fullmatch(r"[a-z0-9._%+-]{1,64}@gmail\.com", gmail))
        self.smtp, self.state, self.gmail, self.sql, self.submit = smtp, state, gmail, sql, submit
        self.verified = False

    def accepts(self, address):
        return address == self.gmail

    def event(self, reason):
        pass  # No SMTP inputs or exception bodies in the record.

    def deliver(self, raw, recipient):
        require(self.accepts(recipient))
        fields = self.smtp.parse_message(raw, recipient, ORIGIN, billing=True)
        _, subject, html, key = fields
        msg = BytesParser(policy=policy.default).parsebytes(raw)
        require(not msg.defects and all(not part.defects and not part.get_filename() and
                part.get_content_type() in {"multipart/mixed", "multipart/related", "text/html"}
                for part in msg.walk()))
        require(str(msg["From"]) == self.smtp.SENDER and str(msg["To"]) == recipient)
        if subject == self.smtp.VERIFY:
            kind = "verification"
            require(not self.verified and msg["X-ATStudio-Billing-Event"] is None)
            nick = "<strong>Maildeadbeef</strong>"
            require(html.count(nick) == 1 and html.count(key) == 2 and "LINK" not in html)
            normal = html.replace(nick, "<strong>NICK</strong>").replace(key, "LINK").replace("\r\n", "\n").strip()
            require(digest(normal) == VERIFY_HASH)
        else:
            kind = "receipt"
            require(subject == SUCCESS and self.verified and (self.state/"verification.accepted").is_file())
            order = re.search(r"주문번호 (ATS-BILL-[0-9]{8}-[A-F0-9]{8})</p>", html)
            require(order and html == (
                "<div><h2>결제가 완료되었습니다</h2><p>[TEST] 시험 결제이며 실제 청구나 자동 갱신은 발생하지 않습니다."
                f"<br>개인 STANDARD 월간 9,900원<br>주문번호 {order[1]}</p><p>결제 문의 및 권리행사 접수처: {recipient}</p></div>"))
            paid(self.sql, recipient, order[1], key)
        record(self.state / (kind + ".claim"))
        self.submit(kind, fields)
        record(self.state / (kind + ".accepted"))
        if kind == "verification":
            self.verified = True


@contextmanager
def serve(smtp, state, gmail, sql, submit):
    state.mkdir(exist_ok=True)
    require(not any(state.iterdir()))
    record(state / "started")
    password = secrets.token_urlsafe(32)

    class ExclusiveServer(smtp.SMTPServer):
        allow_reuse_address = False

    with ExclusiveServer(("127.0.0.1", 19125), smtp.SMTP) as server:
        server.password = password.encode("ascii")
        server.relay = PcRelay(smtp, state, gmail, sql, submit)
        thread = Thread(target=server.serve_forever, daemon=False)
        thread.start()
        try:
            yield password
        finally:
            server.shutdown()
            thread.join()


@contextmanager
def offline_mail(*, gmail, state, sql, capture=None):
    # The legacy protocol loads routing pins on import. Aim those reads at an empty test directory.
    from unittest.mock import patch
    require(gmail.startswith("offline.") and os.name == "nt")
    with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"LOCALAPPDATA":folder}):
        smtp = protocol()

    def accept(kind, fields):
        if capture:
            capture(kind, fields[1], fields[2])

    with serve(smtp, Path(state), gmail, sql, accept) as password:
        yield password


def check_budget(usage_date, month_used):
    today = datetime.now(KST).date().isoformat()
    require(usage_date == today and today.startswith("2026-12-")
            and type(month_used) is int and 0 <= month_used <= 998)


def environment():
    return {key:os.environ[key] for key in ("SystemRoot", "TEMP", "TMP", "LOCALAPPDATA")}


def sender_keys():
    script = """
$ErrorActionPreference='Stop'
$path=Join-Path $env:LOCALAPPDATA 'ATStudio/Private/sens-mail-sender.credential.xml'
$secure=Import-Clixml -LiteralPath $path
[Console]::Write([Net.NetworkCredential]::new('', $secure).Password)
"""
    args = [str(Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"),
            "-NoProfile","-NonInteractive","-Command",script]
    result = subprocess.run(args, env=environment(), capture_output=True, timeout=20)
    require(result.returncode == 0)
    keys = json.loads(result.stdout)
    require(isinstance(keys, list) and len(keys) == 2 and all(
        isinstance(k, str) and re.fullmatch("[!-~]{1,512}", k) for k in keys))
    return keys


def prepare(work, jar, jar_sha256):
    """Compile the pinned existing two submitters against an immutable reviewed JAR copy."""
    local = work/"pc.jar"
    shutil.copyfile(jar,local)
    require(hashlib.sha256(local.read_bytes()).hexdigest() == jar_sha256)
    with zipfile.ZipFile(local) as package:
        require(package.read("BOOT-INF/classes/atstudio-sales-release-id") == b"ats-pc-15-20261220")
        require("org/springframework/boot/loader/launch/PropertiesLauncher.class" in package.namelist())
    files = []
    for name, pin in SOURCES.items():
        content = (ROOT/"scripts/validation/feature-trial"/(name+".java")).read_bytes()
        require(hashlib.sha256(content).hexdigest() == pin)
        source = work/(name+".java")
        source.write_bytes(content)
        files.append(str(source))
    classes = work/"classes"
    classes.mkdir()
    javac = Path("C:/Program Files/Java/jdk-17/bin/javac.exe").resolve(strict=True)
    result = subprocess.run([str(javac), "-proc:none","-encoding","UTF-8","-d",str(classes),*files],
                            cwd=work, env=environment(), capture_output=True, timeout=30)
    require(result.returncode == 0)
    return [str(javac.with_name("java.exe")), "-Xmx96m", "-Dloader.path="+str(classes)]


def send(work, command, kind, fields, credentials):
    name, stage = {"verification": ("SensTrialSubmit","1"), "receipt": ("SalesMailSubmit","10")}[kind]
    frame = bytearray()
    for field in [*fields, *credentials]:
        data = field.encode()
        require(1 <= len(data) <= 8192)
        frame.extend(struct.pack(">I", len(data)) + data)
    args = [*command, "-Dloader.main="+name, "-cp",str(work/"pc.jar"),
            "org.springframework.boot.loader.launch.PropertiesLauncher","operator",stage]
    result = subprocess.run(args, input=frame, cwd=work, env=environment(),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=35)
    require(result.returncode == 0)


@contextmanager
def operator_mail(*, gmail, service, usage_date, month_used, state, jar, jar_sha256, sql):
    """Only called from the private operator wrapper. No bypass flag or unattended mode."""
    require(os.name == "nt" and sys.stdin.isatty() and sys.stdout.isatty())
    check_budget(usage_date, month_used)
    state = Path(state)
    required = Path(os.environ["LOCALAPPDATA"])/"ATStudio/Private/pc15-20261220/mail"
    require(state == required and state.parent.resolve(strict=True) == state.parent and not state.exists())
    require(re.fullmatch(r"[a-z0-9._%+-]{1,64}@gmail\.com", gmail))
    print("지정 성인 한 명의 가입 인증 1건과 TEST 성공 안내 1건만 발송합니다.")
    print(f"한국 시간 {usage_date} 기준 이번 달 {month_used}건 사용. 무료 한도 내 2건과 추가 비용 0원을 확인하세요.")
    require(input("무료 잔량과 발송을 확인했다면 SEND 2 입력 > ") == "SEND 2")
    check_budget(usage_date, month_used)  # The operator may have paused across KST midnight.
    smtp = protocol()
    require(digest(gmail) == smtp.RECIPIENT_HASH and digest(service) == smtp.SERVICE_HASH)
    with tempfile.TemporaryDirectory(dir=state.parent) as temp:
        work = Path(temp)
        command = prepare(work, jar, jar_sha256)
        check_budget(usage_date, month_used)
        credentials = [*sender_keys(),service]

        def submit(kind, fields):
            check_budget(usage_date, month_used)
            require(digest(fields[0]) == smtp.routing_pin("recipient")
                    and digest(service) == smtp.routing_pin("service"))
            send(work, command, kind, fields, credentials)

        check_budget(usage_date, month_used)
        with serve(smtp, state, gmail, sql, submit) as password:
            yield password
