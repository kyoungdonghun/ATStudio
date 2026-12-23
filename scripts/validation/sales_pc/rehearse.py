"""Disposable Windows PC checkout acceptance. No operator inputs or external delivery."""
from contextlib import contextmanager, ExitStack
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from threading import Thread, Timer
import time
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from scripts.sales_migration import rehearse as migration

RELEASE = "ats-pc-15-20261220"
HOST = "127.0.0.1"
GMAIL = "offline.test.141@gmail.com"
JDK = Path("C:/Program Files/Java/jdk-17/bin")
JAVA_PACKAGE = "com.atstudio.atstudio.config"
ENTRY = "SalesPcRehearsal"


def require(condition, stage):
    if not condition:
        raise RuntimeError("PC rehearsal refused at " + stage)


@contextmanager
def fixture():
    """Synthetic only. The disposable database is deleted on context exit."""
    prior = migration.p.RELEASE
    migration.p.RELEASE = RELEASE
    try:
        with migration.fixture() as fx:
            yield fx
    finally:
        migration.p.RELEASE = prior


def db_env(fx):
    return {"ATS_11B_" + k: str(fx[k]) for k in ("PORT", "USER", "PASSWORD", "PUBLIC", "PRIVATE", "RECEIPT")}


def package():
    jar, = (ROOT / "build/sales-pc-java/libs").glob("*-sales-release.jar")
    with ZipFile(jar) as archive:
        base = "BOOT-INF/classes/"
        require(archive.read(base + "atstudio-sales-release-id").decode("ascii") == RELEASE
                and archive.read(base + "atstudio-sales-release").strip() == b"TEST HOLD"
                and base + "com/atstudio/atstudio/config/SalesPcOrders.class" in archive.namelist()
                and not any(ENTRY in path or "atstudio-b2-test" in path or "atstudio-sales-candidate" in path
                            for path in archive.namelist()), "PC archive identity")
    return jar, sha256(jar.read_bytes()).hexdigest()


def verify_ledger(sql, gmail):
    """Return only the unique order ID after checking the local receipt and purchase proof."""
    from scripts.validation.sales_pc.edge import POLICIES
    require(sql("SELECT COUNT(*) FROM ats11b_control.launch WHERE id=1 AND BINARY server_uuid=@@server_uuid"
                " AND BINARY release_id='ats-pc-15-20261220' AND DATABASE()='ats11b_sales'") == "1",
            "review database identity")
    for table in ("email_verification_tokens", "payment_orders", "billing_agreements", "sales_order_quote",
                  "sales_order_consent", "sales_order_period", "sales_payment_period", "subscription_payments",
                  "user_subscriptions", "billing_mail_notices"):
        require(sql("SELECT COUNT(*) FROM " + table) == "1", table)
    require(sql("SELECT COUNT(*) FROM users") == "3"
            and sql("SELECT COUNT(*) FROM users WHERE id IN (1,2) AND refresh_token IS NULL") == "2"
            and sql("SELECT COUNT(*) FROM user_consents") == "2"
            and sql("SELECT COUNT(*) FROM email_verification_tokens WHERE user_id=3 AND used=1") == "1"
            and sql("SELECT COUNT(*) FROM users WHERE id=3 AND is_verified=1 AND role='USER' AND user_type='INDIVIDUAL'"
                    f" AND is_deleted=0 AND BINARY SHA2(email,256)='{sha256(gmail.encode()).hexdigest()}'") == "1",
            "verified designated owner")
    for kind, name in (("TERMS_OF_SERVICE", "terms"), ("PRIVACY_COLLECTION_AND_USE", "privacy")):
        require(sql(f"SELECT COUNT(*) FROM user_consents WHERE user_id=3 AND consent_type='{kind}'"
                    f" AND BINARY policy_version='pc15-20261220@{POLICIES[name]}'") == "1", "signup consent")
    for table in ("track_downloads", "licenses", "payment_refunds", "payment_reconciliation_incidents"):
        require(sql("SELECT COUNT(*) FROM " + table) == "0", table)
    # Use exact identifiers even with the case-insensitive MySQL default. A matching
    # count alone cannot establish that the active period belongs to this charge.
    order = sql("""
        SELECT o.order_id FROM payment_orders o
        JOIN billing_agreements a ON a.id=o.billing_agreement_id AND a.user_id=o.user_id
            AND a.status='ACTIVE' AND a.provider=o.provider
            AND a.billing_key_cleanup_status='NONE' AND a.billing_key_cleanup_started_at IS NULL
            AND a.renewal_retry_at IS NULL AND a.failure_count=0 AND a.cancelled_at IS NULL
        JOIN sales_order_quote q ON BINARY q.order_id=BINARY o.order_id AND q.user_id=o.user_id
            AND q.subscription_id=o.subscription_id AND q.amount=o.amount AND q.next_amount=o.amount
            AND BINARY q.plan_name='STANDARD' AND BINARY q.billing_cycle='MONTHLY' AND BINARY q.user_type='INDIVIDUAL'
            AND BINARY q.currency='KRW' AND q.next_date=a.next_billing_at AND q.monthly_list_price=o.amount
            AND q.expires_at=o.expires_at
        JOIN sales_order_consent c ON BINARY c.quote_id=BINARY q.quote_id AND c.confirmation_mask=31 AND c.renewal_accepted=1
            AND c.accepted_at>=q.quoted_at AND c.accepted_at<q.expires_at
        JOIN sales_order_period p ON BINARY p.quote_id=BINARY q.quote_id AND p.user_subscription_id=o.user_subscription_id
            AND p.ends_on=DATE_ADD(p.starts_on,INTERVAL 1 MONTH) AND p.ends_on=q.next_date
        JOIN user_subscriptions s ON s.id=o.user_subscription_id AND s.user_id=o.user_id
            AND s.subscription_id=o.subscription_id AND s.billing_cycle=o.billing_cycle AND s.status='ACTIVE'
            AND s.started_at=p.starts_on AND s.expires_at=p.ends_on
            AND s.pending_subscription_id IS NULL AND s.pending_billing_cycle IS NULL
        JOIN sales_payment_period r ON BINARY r.order_id=BINARY o.order_id AND r.user_id=o.user_id
            AND r.user_subscription_id=s.id AND BINARY r.purpose='SUBSCRIBE' AND BINARY r.plan_name='STANDARD'
            AND BINARY r.billing_cycle='MONTHLY' AND BINARY r.user_type='INDIVIDUAL' AND BINARY r.currency='KRW'
            AND r.monthly_list_price=q.monthly_list_price AND DATE(r.confirmed_kst)=p.starts_on
            AND r.subscription_id=o.subscription_id AND r.amount=o.amount
            AND r.starts_on=p.starts_on AND r.ends_on=p.ends_on AND r.approved_at IS NOT NULL
        JOIN subscription_payments b ON b.payment_order_id=o.id AND b.user_id=o.user_id
            AND b.payment_status='DONE' AND b.amount=o.amount AND BINARY b.pg_transaction_id=BINARY o.pg_transaction_id
            AND b.user_subscription_id=s.id AND b.subscription_id=s.subscription_id AND b.billing_agreement_id=a.id
            AND b.billing_cycle=s.billing_cycle AND b.provider=a.provider
        JOIN billing_mail_notices n ON n.user_id=o.user_id AND BINARY n.event_key=BINARY o.order_id
            AND n.kind='PAYMENT_SUCCEEDED' AND n.status='ACCEPTED'
            AND BINARY n.fingerprint=SHA2(CONCAT('3|PAYMENT_SUCCEEDED|',o.order_id),256)
        WHERE o.user_id=3 AND o.subscription_id=1 AND o.provider='TOSS' AND o.purpose='SUBSCRIBE'
          AND o.amount=9900 AND o.billing_cycle='MONTHLY' AND BINARY o.currency='KRW' AND o.status='DONE'
          AND o.provider_attempt=1 AND o.confirmed_at IS NOT NULL
          AND BINARY o.provider_idempotency_key=CONCAT('billing-initial-',o.order_id,'-attempt-1')
          AND BINARY JSON_UNQUOTE(JSON_EXTRACT(o.provider_payload, '$.orderId'))=BINARY o.order_id
          AND BINARY JSON_UNQUOTE(JSON_EXTRACT(o.provider_payload, '$.paymentKey'))=BINARY o.pg_transaction_id
          AND BINARY JSON_UNQUOTE(JSON_EXTRACT(o.provider_payload, '$.status'))='DONE'
          AND JSON_EXTRACT(o.provider_payload, '$.totalAmount')=9900
        """)
    require(re.fullmatch(r"ATS-BILL-[0-9]{8}-[A-F0-9]{8}", order), "order and receipt binding")
    return order


def _classpath(jar, root):
    with ZipFile(jar) as archive:
        for path in archive.namelist():
            if path.startswith(("BOOT-INF/classes/", "BOOT-INF/lib/")):
                require((root / path).resolve().is_relative_to(root), "archive paths")
                archive.extract(path, root)
    cp = os.pathsep.join(str(root / p) for p in ("launcher", "BOOT-INF/classes", "BOOT-INF/lib/*"))
    launcher = ROOT / "src/salesReleaseTest/java" / JAVA_PACKAGE.replace(".", "/") / (ENTRY + ".java")
    subprocess.run([JDK / "javac.exe", "-proc:none", "-encoding", "UTF-8", "-cp", cp,
                    "-d", root / "launcher", launcher], check=True, cwd=root, timeout=60)
    return cp


def _listeners(port):
    rows = subprocess.check_output(["netstat", "-ano", "-p", "tcp"], timeout=10).decode(errors="replace").splitlines()
    return [(a[1], a[-1]) for row in rows if len(a := row.split()) >= 5
            and a[1].endswith(":" + str(port)) and a[2].endswith(":0")]


def _forbidden(path):
    conn = http.client.HTTPConnection(HOST, 19412, timeout=10)
    try:
        conn.request("GET", path, headers={"X-ATStudio-App-Mode": "PC-TEST " + RELEASE})
        require(conn.getresponse().status == 403, "excluded route")
    finally:
        conn.close()


@contextmanager
def synthetic(fx, password):
    root = Path(fx["RECEIPT"]).parent
    jar, digest = package()
    cp = _classpath(jar, root)
    require(sha256(jar.read_bytes()).hexdigest() == digest, "unchanged archive")
    env = {k: os.environ[k] for k in ("SystemRoot", "TEMP", "TMP")}
    env.update(db_env(fx))
    env.update(ATS_PC_GMAIL=GMAIL, ATS_PC_ADULT_ATTESTED="1", ATS_PC_SMTP_PASSWORD=password,
               ATS_PC_USAGE_DATE=datetime.now(timezone(timedelta(hours=9))).date().isoformat())
    for name, key in (("CLIENT", "test_ck_offline_stub"), ("SECRET", "test_sk_offline_stub")):
        env["ATS_PC_" + name + "_KEY"] = key
        env["ATS_PC_" + name + "_SHA256"] = sha256(key.encode("ascii")).hexdigest()
    log = root / "offline-java.log"
    require(not _listeners(19412), "application port")
    with log.open("wb") as output, subprocess.Popen([
            JDK / "java.exe", "-Xmx448m", "-Djava.net.preferIPv4Stack=true", "-Djava.io.tmpdir=" + str(root.parent),
            "-Dfile.encoding=UTF-8", "-cp", cp, JAVA_PACKAGE + "." + ENTRY], env=env, cwd=root,
            stdout=output, stderr=subprocess.STDOUT, stdin=subprocess.PIPE) as child:
        try:
            for _ in range(200):
                if child.poll() is not None or b"WI141_OFFLINE_READY" in log.read_bytes():
                    break
                time.sleep(.5)
            if child.poll() is not None or b"WI141_OFFLINE_READY" not in log.read_bytes():
                print("Startup", re.findall(rb"WI141_(?:CAUSE|FRAME) [A-Za-z0-9_. ]+", log.read_bytes())[-10:])
                raise RuntimeError("Synthetic PC application startup failed")
            require(_listeners(19412) == [(HOST + ":19412", str(child.pid))], "application owner")
            _forbidden("/api/admin/payments/reconciliation")
            _forbidden("/api/tracks/1/download")
            yield log
        finally:
            if child.poll() is None:
                child.stdin.close()
                try:
                    child.wait(20)
                except subprocess.TimeoutExpired:
                    child.kill()
    require(not _listeners(19412), "application shutdown")


class Inbox:
    """Only the synthetic capture receives unredacted fixture messages."""
    def __init__(self):
        self.token = None
        self.order = None

    def capture(self, kind, subject, html):
        if kind == "verification":
            tokens = re.findall(r"http://127[.]0[.]0[.]1:19413/email-verify[?]token=([a-f0-9-]{36})", html)
            require(self.token is None and subject == "[AT.M] 이메일 인증을 완료해주세요"
                    and len(tokens) == 2 and tokens[0] == tokens[1], "one synthetic verification")
            self.token = tokens[0]
        else:
            orders = re.findall(r"ATS-BILL-[0-9]{8}-[A-F0-9]{8}", html)
            require(kind == "receipt" and subject == "[AT.M] 결제가 완료되었습니다"
                    and self.token is not None and self.order is None and len(orders) == 1
                    and "[TEST]" in html and "개인 STANDARD 월간 9,900원" in html, "one synthetic receipt")
            self.order = orders[0]


def _browser(inbox):
    env = {k: os.environ[k] for k in ("SystemRoot", "TEMP", "TMP", "PATH", "USERPROFILE",
           "LOCALAPPDATA", "APPDATA", "ProgramFiles", "ProgramFiles(x86)", "PLAYWRIGHT_MODULE")
           if k in os.environ}
    require(Path(env.get("PLAYWRIGHT_MODULE", "")).is_absolute(), "local browser library")
    with subprocess.Popen(["node", str(HERE / "browser.cjs")], cwd=HERE, env=env, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="ascii") as child:
        def exchange(payload, stage):
            child.stdin.write(json.dumps(payload) + "\n")
            child.stdin.flush()
            item = json.loads(child.stdout.readline(2048) or "{}")
            if item.get("stage") != stage:
                step = item.get("step", "")
                if isinstance(step, str) and re.fullmatch("[a-z-]{1,24}", step):
                    print("Browser step", step)
                raise RuntimeError("Browser did not reach " + stage)

        watchdog = Timer(180, child.kill)
        watchdog.start()
        try:
            exchange({"mode": "synthetic"}, "verify")
            require(inbox.token is not None, "verification captured")
            exchange({"token": inbox.token}, "complete")
            child.stdin.close()
            require(child.wait(12) == 0, "browser exit")
        finally:
            watchdog.cancel()
            if child.poll() is None:
                child.kill()


def run():
    from scripts.validation.sales_pc.edge import make_edge
    from scripts.validation.sales_pc.pc_mail import offline_mail

    inbox = Inbox()
    require(all(not _listeners(port) for port in (19125, 19412, 19413)), "isolated ports")
    jar, digest = package()
    with ExitStack() as stack:
        fx = stack.enter_context(fixture())
        state = Path(fx["RECEIPT"]).parent / "pc-mail"
        state.mkdir()
        password = stack.enter_context(offline_mail(gmail=GMAIL, sql=fx["sql"], state=state, capture=inbox.capture))
        log = stack.enter_context(synthetic(fx, password))
        edge = stack.enter_context(make_edge())
        thread = Thread(target=edge.serve_forever, daemon=True)
        thread.start()
        stack.callback(thread.join, 5)
        stack.callback(edge.shutdown)
        require(_listeners(19413) == [(HOST + ":19413", str(os.getpid()))], "edge owner")
        try:
            _browser(inbox)
            require(verify_ledger(fx["sql"], GMAIL) == inbox.order, "mail order identity")
            require(all((state / (kind + ".accepted")).is_file() for kind in ("verification", "receipt")),
                    "two mock acceptances")
            markers = log.read_bytes().splitlines()
            require(markers.count(b"WI141_ISSUE") == markers.count(b"WI141_CHARGE")
                    == markers.count(b"ATS_PC_RECEIPT_ACCEPTED") == 1
                    and b"WI141_REFUSED" not in markers, "one issue, one charge, one notice")
            require(sha256(jar.read_bytes()).hexdigest() == digest, "package unchanged")
        except Exception:
            print("Offline milestones", re.findall(rb"(?:WI141_|ATS_PC_RECEIPT_)[A-Z_]+", log.read_bytes()))
            print("Fixture counts", fx["sql"]("""
                SELECT (SELECT COUNT(*) FROM users), (SELECT COUNT(*) FROM email_verification_tokens WHERE used=1),
                  (SELECT COUNT(*) FROM payment_orders), (SELECT COUNT(*) FROM sales_order_consent),
                  (SELECT COUNT(*) FROM subscription_payments), (SELECT COUNT(*) FROM billing_mail_notices)
                """))
            raise
    require(all(not _listeners(port) for port in (19125, 19412, 19413)), "port cleanup")
    print("PC synthetic PASS / one verified buyer, KRW 9900 monthly, one issue, one charge,"
          " one verification, one receipt, no downloads or refunds / JAR", digest)


if __name__ == "__main__":
    run()
