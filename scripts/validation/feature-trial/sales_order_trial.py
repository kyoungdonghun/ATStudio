"""WI009 designated merchant TEST order, granted access, and one same-order success email."""
import argparse
import base64
import contextlib
import datetime as dt
import hashlib
from importlib import util
import json
import os
from pathlib import Path
from queue import Empty, Queue
import re
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RELAY_SOURCE = ROOT / "deploy/single-vps/restricted-mail/relay.py"


def load(name, path):
    spec = util.spec_from_file_location(name, path)
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hosted = load("hosted_toss_trial", HERE / "hosted_toss_trial.py")
shared = hosted.shared
relay = load("sales_restricted_relay", RELAY_SOURCE)
require = shared.require
CAMPAIGN = "wi009-sales-order-20261202"
H2_SHA = "29b70e427cc1c40cdc376283adbb0cc62853073797bb5fe5761f81fe73d57ce0"
H2_PATH = Path.home() / ".gradle/caches/modules-2/files-2.1/com.h2database/h2/2.4.240/686180ad33981ad943fdc0ab381e619b2c2fdfe5/h2-2.4.240.jar"
JAVA_SOURCES = ("BillingNoticeFixture.java", "SalesMailSubmit.java", "SensTrialSubmit.java", "SalesOrderJourney.java")
SOURCES = tuple(HERE / name for name in ("sales_order_trial.py", "hosted_toss_trial.py", "billing_notice_trial.py", *JAVA_SOURCES)) + (RELAY_SOURCE,)
ORDER = r"ATS-BILL-[0-9]{8}-[A-F0-9]{8}"
FINGERPRINT = r"[0-9a-f]{64}"


def compile_candidate(folder, expected):
    bundle = hashlib.sha256()
    for path in SOURCES:
        content = path.read_bytes()
        bundle.update(path.name.encode("ascii") + b"\0" + hashlib.sha256(content).digest())
        if path.suffix == ".java":
            (folder / path.name).write_bytes(content)
    actual = bundle.hexdigest()
    require(expected is None or actual == expected, "Same-order source review mismatch")
    print("Same-order bundle SHA-256 " + actual, flush=True)
    h2 = H2_PATH.read_bytes()
    require(hashlib.sha256(h2).hexdigest() == H2_SHA, "Pinned H2 runtime mismatch")
    java = shared.prepare(hosted.JAR, hosted.JAR_DIGEST, folder, toss=False)
    (folder / "lib/h2-2.4.240.jar").write_bytes(h2)
    subprocess.run([shared.binary("javac"), "-proc:none", "-encoding", "UTF-8", "-cp", java[-1], "-d",
                    str(folder / "probe"), str(folder / "SalesOrderJourney.java")], check=True,
                   env=shared.restricted_environment())
    return java


def valid_budget(date, used):
    today = dt.datetime.now(shared.KST).date().isoformat()
    require(date == today and today.startswith("2026-12-") and type(used) is int and 0 <= used <= 999,
            "Fresh December KST monthly usage and one remaining free delivery required")


def sender_keys(recipient, date, used):
    valid_budget(date, used)
    require(sys.stdin.isatty() and sys.stdout.isatty(), "Private operator console required")
    print(f"One payment-success notice to {recipient}. SENS usage {used}/1000. Incremental cost KRW 0.", flush=True)
    require(input("Type SEND to allow this one same-order email: ") == "SEND", "Stopped before sender access")
    code = """
$ErrorActionPreference='Stop'
$secure=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'ATStudio/Private/sens-mail-sender.credential.xml')
[Console]::Write([Net.NetworkCredential]::new('', $secure).Password)
"""
    proc = subprocess.run([shared.binary("pwsh"), "-NoProfile", "-NonInteractive", "-Command", code],
                          env=shared.restricted_environment(), capture_output=True, timeout=20)
    require(proc.returncode == 0, "Protected SENS sender unavailable")
    keys = json.loads(proc.stdout)
    require(type(keys) is list and len(keys) == 2 and all(isinstance(k, str) and re.fullmatch("[!-~]{1,512}", k)
                                                         for k in keys), "Invalid sender credential")
    return keys


class OneSuccess:
    def __init__(self, java, state, recipient, contact, credentials, live, date, used):
        self.java, self.state, self.recipient, self.contact = java, state, recipient, contact
        self.credentials, self.live, self.date, self.used = credentials, live, date, used
        self.order = self.fingerprint = None

    def arm(self, order, fingerprint):
        require(re.fullmatch(ORDER, order) and re.fullmatch(FINGERPRINT, fingerprint), "Invalid committed event binding")
        self.order, self.fingerprint = order, fingerprint

    def check(self, stage, fields):
        relay.require(self.order is not None and stage == 10 and len(fields) == 4 and fields[0] == self.recipient
                      and fields[3] == self.fingerprint and fields[1] == "[AT.M] 결제가 완료되었습니다"
                      and fields[2].startswith("<div><h2>결제가 완료되었습니다</h2><p>구독 결제 1,000원<br>주문번호 "
                                               + self.order + "<br>현재 이용권 ")
                      and fields[2].endswith("</p><p>결제 문의 및 권리행사 접수처: " + self.contact + "</p></div>"),
                      "UNRELATED_NOTICE_REFUSED")

    def validate(self, stage, fields):
        self.check(stage, fields)
        shared.worker(self.java, "dry", "PAYMENT_SUCCEEDED", fields[1:], fields[0],
                      ("synthetic", "synthetic", "ncp:mail:kr:fixture:atstudio-mail"))

    def submit(self, stage, fields):
        self.check(stage, fields)
        if self.live:
            valid_budget(self.date, self.used)
        # Exclusive permanent campaign slot even across months, processes and uncertain provider responses.
        shared.record(self.state / "mail.claim", self.fingerprint)
        shared.worker(self.java, "operator" if self.live else "dry", "PAYMENT_SUCCEEDED",
                      fields[1:], fields[0], self.credentials)
        shared.record(self.state / "mail.accepted", self.fingerprint)


class ExclusiveSMTP(relay.SMTPServer):
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


@contextlib.contextmanager
def local_relay(state, sender, password):
    policy = dict(activation="SALES_MAIL_APPROVED", recipientPolicy="allowlist",
                  recipientHashes=[relay.sha(sender.recipient)], monthlyLimit=1, recipientDailyLimit=1,
                  minimumIntervalSeconds=1, billingNotices=True)
    with ExclusiveSMTP(("127.0.0.1", 19125), relay.SMTP) as server:
        server.relay = relay.SalesRelay(state / "mail.sqlite", policy, sender)
        server.password = password.encode("ascii")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield
        finally:
            server.shutdown()
            thread.join()


@contextlib.contextmanager
def app_process(java, work):
    # All credential-bearing requests and candidate responses remain on private pipes.
    with subprocess.Popen([*java, "SalesOrderJourney"], cwd=work, env=shared.restricted_environment(),
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        def call(op, **fields):
            proc.stdin.write((json.dumps(dict(op=op, **fields), ensure_ascii=True) + "\n").encode())
            proc.stdin.flush()
            results = Queue(maxsize=1)
            threading.Thread(target=lambda: results.put(proc.stdout.readline(8193)), daemon=True).start()
            try:
                raw = results.get(timeout=320)
            except Empty:
                proc.kill()
                raise shared.Hold("Application response timeout. Preserve the private campaign")
            require(len(raw) <= 8192 and raw.endswith(b"\n"), "Application response missing")
            value = json.loads(raw)
            require(type(value) is dict and value.get("status") in ("PREPARED", "GRANTED", "DISPATCHED", "CLEANUP_PENDING", "CLEANED"),
                    "Application held the order. Preserve evidence and use recovery")
            return value
        try:
            yield call
        finally:
            proc.stdin.close()
            try:
                proc.wait(timeout=12)
            except subprocess.TimeoutExpired:
                proc.kill()


def db_keys(state, pins, create):
    path = state / "database.dpapi"
    if path.exists():
        data = json.loads(hosted.protect(path.read_bytes(), decrypt=True))
        require(data["pins"] == pins, "Original designated merchant pair required")
    else:
        require(create and not any(p.name != "session.lock" for p in state.iterdir()), "No intact campaign database binding")
        data = dict(pins=pins, dbPassword=secrets.token_hex(32),
                    encryptionKey=base64.b64encode(secrets.token_bytes(32)).decode())
        hosted.persist(path, hosted.protect(json.dumps(data).encode("ascii")))
    return {name: data[name] for name in ("dbPassword", "encryptionKey")}


def bind_order(state, order):
    require(isinstance(order, str) and re.fullmatch(ORDER, order), "Application order format mismatch")
    path = state / "order.claim"
    if not path.exists():
        shared.record(path, order)
    require(path.read_text(encoding="ascii") == order, "Received a different application order")


def bind_event(state, result):
    bind_order(state, result["order"])
    fp = result["fingerprint"]
    require(isinstance(fp, str) and re.fullmatch(FINGERPRINT, fp), "Missing confirmed order event fingerprint")
    path = state / "event.claim"
    if not path.exists():
        shared.record(path, fp)
    require(path.read_text(encoding="ascii") == fp, "Confirmed order event changed")
    return fp


def verified_mail(state, fp, recipient):
    claim, receipt = state / "mail.claim", state / "mail.accepted"
    if not claim.exists() or not receipt.exists():
        return False
    with contextlib.closing(sqlite3.connect((state / "mail.sqlite").resolve().as_uri() + "?mode=ro", uri=True)) as db:
        entries = db.execute("SELECT fingerprint, recipient, kind, status FROM requests").fetchall()
    return (claim.read_text(encoding="ascii") == receipt.read_text(encoding="ascii") == fp
            and entries == [(relay.sha("billing|" + fp), relay.sha(recipient.lower()), 10, "accepted")])


def journey(mode, state, app, sender, inputs, register, verify_unused):
    result = app("open", **inputs)
    if result["status"] == "PREPARED":
        require(mode in ("start", "dry") and not (state / "host-confirm.claim").exists(),
                "Prepared order with no fresh confirmation authority. No payment replay")
        bind_order(state, result["order"])
        require(re.fullmatch(r"ats_billing_[A-Za-z0-9_-]{32}", result["customer"]), "Unexpected prepared customer")
        verify_unused(result["order"])
        auth = register(result["customer"])
        shared.record(state / "host-confirm.claim", "RESERVED")
        result = app("confirm", auth=auth)
        require(result["status"] == "GRANTED", "Grant unconfirmed. Recover by order without another charge")
    status = result["status"]
    if status == "GRANTED":
        fp = bind_event(state, result)
        print("APP_PAID_ORDER_AND_ACTIVE_GRANT_CONFIRMED", flush=True)
        # Always close a known-granted order, including blocked/unknown email submissions.
        try:
            if mode != "cleanup":
                sender.arm(result["order"], fp)
                require(not (state / "mail.claim").exists() or verified_mail(state, fp, sender.recipient),
                        "Mail submission uncertain. No resubmission")
                delivery = app("dispatch")
                require(delivery["status"] == "DISPATCHED" and bind_event(state, delivery) == fp
                        and verified_mail(state, fp, sender.recipient), "Mail delivery unconfirmed")
                print("SAME_ORDER_SUCCESS_NOTICE_ACCEPTED", flush=True)
        finally:
            sender.order = sender.fingerprint = None
            result = app("cleanup")
    elif status in ("DISPATCHED", "CLEANUP_PENDING"):
        bind_event(state, result)
        result = app("cleanup")
    require(result["status"] == "CLEANED", "Refund and key cleanup unconfirmed")
    fp = bind_event(state, result)
    print("APP_ORDER_CLEANED", flush=True)
    require(verified_mail(state, fp, sender.recipient),
            "Financial cleanup confirmed. A single accepted success notice remains unverified")
    print("SAME_ORDER_LOCAL_DRY_CONFIRMED" if mode == "dry" else "SAME_ORDER_TEST_CONFIRMED", flush=True)


def execute(args, work, state, java):
    dry = args.mode == "dry"
    with hosted.locked(state):
        if dry:
            print("Local dry run. Provider calls use synthetic responses. External requests: 0.", flush=True)
            client, secret, pins = "test_ck_synthetic", "test_sk_synthetic", ["dry-client", "dry-secret"]
            recipient, service, contact = "fixture@example.invalid", "ncp:mail:kr:fixture:atstudio-mail", "sample@gmail.com"
            keys = ["synthetic", "synthetic"]
        else:
            recipient, service, contact = shared.private_inputs()
            keys = [] if args.mode == "cleanup" else sender_keys(recipient, args.usage_date, args.month_used)
            client, secret, pins = hosted.merchant()
        db = db_keys(state, pins, dry or args.mode == "start")
        password = secrets.token_urlsafe(32)
        sender = OneSuccess(java, state, recipient, contact, [*keys, service], not dry, args.usage_date, args.month_used)
        inputs = dict(mode="recover" if args.mode == "cleanup" else args.mode, directory=str(state.resolve()),
                      client=client, secret=secret, recipient=recipient, contact=contact, smtpPassword=password, **db)
        original_customer = None
        if dry:
            # Re-open the exact encrypted application DB after a prepared order, as after a canceled callback.
            with app_process(java, work) as first:
                prepared = first("open", **inputs)
                require(prepared["status"] == "PREPARED", "Dry restart did not prepare an order")
                bind_order(state, prepared["order"])
                original_customer = prepared["customer"]
        def register(customer):
            if dry:
                require(customer == original_customer, "Dry restart returned a different prepared customer")
                print("SAME_PREPARED_ORDER_REOPENED", flush=True)
                return "synthetic-auth"
            return hosted.callback(client, customer, not args.no_browser)
        def verify_unused(order):
            if not dry:
                require(shared.toss_read(secret, order) == (404, "NOT_FOUND_PAYMENT"), "Merchant order preflight refused")
        smtp = contextlib.nullcontext() if args.mode == "cleanup" else local_relay(state, sender, password)
        with smtp, app_process(java, work) as app:
            journey(args.mode, state, app, sender, inputs, register, verify_unused)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("dry", "start", "recover", "cleanup"))
    parser.add_argument("--review-sha256")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--usage-date")
    parser.add_argument("--month-used", type=int)
    args = parser.parse_args()
    require(args.mode == "dry" or re.fullmatch(FINGERPRINT, args.review_sha256 or ""), "Independently verified digest required")
    if args.mode in ("start", "recover"):
        valid_budget(args.usage_date, args.month_used)
    with tempfile.TemporaryDirectory(prefix="ats-sales-order-") as temporary:
        work = Path(temporary)
        java = compile_candidate(work, args.review_sha256)
        state = work / "dry-state" if args.mode == "dry" else Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private" / CAMPAIGN
        execute(args, work, state, java)


if __name__ == "__main__":
    try:
        main()
    except shared.Hold as failure:
        sys.exit(str(failure))
    except (Exception, KeyboardInterrupt) as failure:
        sys.exit("Stopped (" + type(failure).__name__ + "). Preserve the campaign and reconcile before a new effect.")
