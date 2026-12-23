"""WI045. Disposable, loopback-only PC sales trial with a synthetic Java exchange."""
from contextlib import ExitStack
from dataclasses import replace
from datetime import datetime
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import secrets
from socketserver import TCPServer
import subprocess
import sys
from time import monotonic, sleep
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trial
from nhn_bridge import Bridge, _JVM, _check_launcher, _environment
from trial import PcMail, Reservations, edge, monitor, pc, sales, vps_smtp

PORTS = (19125, 19412, 19413)
CASES = {
    "signup-reject": (1, "reject"),
    "signup-duplicate": (1, "duplicate"),
    "signup-stall": (1, "stall"),
    "signup-ack-timeout": (1, "late"),
    "receipt-outage": (10, "outage"),
    "receipt-lost": (10, "lost"),
    "receipt-duplicate": (10, "duplicate"),
    "receipt-ack-timeout": (10, "late"),
    "fresh-sales-control": (10, "ok"),
}


def refused(action, stage):
    try:
        action()
    except (RuntimeError, FileExistsError):
        return
    raise RuntimeError("Unexpected permission at " + stage)


def exchange(target, mode, counter):
    class Fixture(Bridge):
        def _command(self, work, cp):
            _check_launcher(self.java, compiler=True)
            subprocess.run([str(self.java.with_name("javac.exe")), "-proc:none", "-encoding", "UTF-8",
                            "-cp", cp, "-d", ".", str(HERE / "test/TrialExchange.java")],
                           cwd=work, env=_environment(), timeout=12, check=True)
            return [str(self.java), *_JVM, "-cp", cp + os.pathsep + ".", "TrialExchange",
                    mode, str(target), str(counter)]

    return Fixture(**vars(trial.offline_bridge(trial.DIST, "TRIAL", trial=pc.GMAIL)))


class Capture:
    """Keep only synthetic messages in memory for attempted replay after reconciliation."""
    def __init__(self, relay, target, mode):
        self.relay, self.accepts, self.event = relay, relay.accepts, relay.event
        self.inbox = pc.Inbox()
        self.target, self.mode = target, mode
        self.messages = []
        self.elapsed = []
        self.delayed_data_at = None
        self.late_reply = False

    def deliver(self, raw, recipient):
        started = monotonic()
        self.messages.append((raw, recipient))
        _, title, body, _ = vps_smtp.parse_message(raw, recipient, sales.ORIGIN, billing=True)
        kind = 1 if title == vps_smtp.VERIFY else 10
        try:
            self.relay.deliver(raw, recipient)
        finally:
            self.elapsed.append(monotonic() - started)
        self.inbox.capture("verification" if kind == 1 else "receipt", title, body)
        if self.mode == "late" and self.target == kind:
            # Hold the 250 after the worker and durable acceptance, beyond the 45 s read.
            # The SMTP client waits from the end of DATA, including the worker's time.
            self.delayed_data_at = started
            sleep(48)
            self.late_reply = True


class TrialSMTP(vps_smtp.SMTP):
    def handle(self):
        try:
            super().handle()
        except ConnectionError:
            if not self.server.relay.late_reply:
                raise
            print("SMTP peer closed after deliberate delay", flush=True)


def failed_signup(purchase):
    request = dict(email=pc.GMAIL, password="Ab!3" + secrets.token_hex(12), nickname="Maildeadbeef",
                   phonePersonal="010-0000-0015", phoneCompany=None, job="EDITOR", userType="INDIVIDUAL",
                   adultConfirmed=True, termsAgreed=True, privacyAgreed=True, marketingAgreed=False)
    request.update({key + "Version": "pc15-20261220@" + digest for key, digest in edge.POLICIES.items()})
    headers = {edge.MODE: edge.MARKER, "Origin": edge.ORIGIN,
               "Sec-Fetch-Site": "same-origin", "Content-Type": "application/json"}
    conn = HTTPConnection(pc.HOST, 19413, timeout=110)
    try:
        conn.request("POST", "/api/users", json.dumps(request), headers)
        result = conn.getresponse()
        pc.require(result.status == 503 and result.getheader(edge.REPLY) == edge.MARKER,
                   "registration status " + str(result.status))
    finally:
        conn.close()
    refused(lambda: purchase.forward(trial.STEPS[0], lambda: (201,)), "checkout after signup failure")
    pc.require(purchase.held and purchase.index == 0, "checkout held")


def delayed_window(capture, finished, elapsed):
    pc.require(capture.delayed_data_at is not None, "delayed DATA observed")
    wait = finished - capture.delayed_data_at
    pc.require(44 < wait <= elapsed < 110, f"DATA to client completion {wait:.2f}s, journey {elapsed:.2f}s")
    print(f"DATA to client completion {wait:.2f}s", flush=True)


def blocked_link(token):
    """Observe the edge's own preflight and app reply. The edge also uses 403 on local errors."""
    pc.require(token is not None, "link present in accepted fixture")
    observed = []

    class ObservedConnection(HTTPConnection):
        def getresponse(self):
            response = super().getresponse()
            observed.append((response.status, response.getheader(edge.REPLY)))
            return response

    conn = HTTPConnection(pc.HOST, 19413, timeout=10)
    try:
        with patch.object(edge, "HTTPConnection", ObservedConnection):
            conn.request("GET", "/api/auth/verify-email?token=" + token,
                         headers={edge.MODE: edge.MARKER, "Sec-Fetch-Site": "same-origin"})
            result = conn.getresponse()
            pc.require(result.status == 403 and result.getheader(edge.REPLY) == edge.MARKER
                       and observed == [(200, edge.MARKER), (403, edge.MARKER)],
                       "rolled-back link denied by application")
    finally:
        conn.close()


def database(sql, target, mode, log):
    markers = log.read_bytes().splitlines()
    count = int(target == 10)
    pc.require(markers.count(b"WI141_ISSUE") == markers.count(b"WI141_CHARGE") == count
               and b"WI141_REFUSED" not in markers, "synthetic issue and charge counts")
    if target == 1:
        pc.require(sql("SELECT COUNT(*) FROM users") == "2", "signup rollback")
        for table in ("user_consents", "email_verification_tokens", "payment_orders", "billing_agreements",
                      "subscription_payments", "user_subscriptions", "billing_mail_notices"):
            pc.require(sql("SELECT COUNT(*) FROM " + table) == "0", "rollback " + table)
        return
    if mode == "ok":
        return pc.verify_ledger(sql, pc.GMAIL)
    pc.require(markers.count(b"ATS_PC_RECEIPT_UNKNOWN") == 1
               and b"ATS_PC_RECEIPT_ACCEPTED" not in markers, "receipt held")
    for table in ("email_verification_tokens", "payment_orders", "billing_agreements", "subscription_payments",
                  "user_subscriptions", "billing_mail_notices", "sales_payment_period", "sales_order_consent"):
        pc.require(sql("SELECT COUNT(*) FROM " + table) == "1", "one " + table)
    pc.require(sql("""
        SELECT COUNT(*) FROM payment_orders o JOIN users u ON u.id=o.user_id AND u.is_verified
        JOIN email_verification_tokens t ON t.user_id=u.id AND t.used
        JOIN billing_agreements a ON a.id=o.billing_agreement_id AND a.user_id=u.id AND a.status='ACTIVE'
        JOIN subscription_payments p ON p.payment_order_id=o.id AND p.user_id=u.id
            AND p.payment_status='DONE' AND p.amount=9900 AND BINARY p.pg_transaction_id=BINARY o.pg_transaction_id
        JOIN user_subscriptions s ON s.id=o.user_subscription_id AND s.user_id=u.id AND s.status='ACTIVE'
            AND s.id=p.user_subscription_id AND s.subscription_id=o.subscription_id
        JOIN billing_mail_notices n ON BINARY n.event_key=BINARY o.order_id AND n.user_id=u.id
            AND n.kind='PAYMENT_SUCCEEDED' AND n.status='UNKNOWN'
            AND BINARY n.fingerprint=SHA2(CONCAT('3|PAYMENT_SUCCEEDED|',o.order_id),256)
        WHERE u.id=3 AND o.status='DONE' AND o.provider_attempt=1 AND o.amount=9900
          AND o.currency='KRW' AND o.subscription_id=1 AND o.billing_cycle='MONTHLY'
          AND NOT EXISTS (SELECT 1 FROM payment_refunds) AND NOT EXISTS (SELECT 1 FROM track_downloads)
        """) == "1", "committed payment and uncertain notice")
    return sql("SELECT order_id FROM payment_orders")


def exercise(case):
    target, mode = CASES[case]
    pc.require(os.name == "nt" and pc.package()[1] == trial.JAR
               and all(not pc._listeners(p) for p in PORTS), "PC pin and free ports")
    day = datetime.now(monitor.KST).date().isoformat()
    with ExitStack() as stack:
        fx = stack.enter_context(pc.fixture())
        sql = fx["sql"]
        root = Path(fx["RECEIPT"]).resolve().parent
        counter, state = root / "calls", root / "trial"
        counter.touch(exist_ok=False)
        state.mkdir()
        bridge = exchange(target, mode, counter)
        plan = replace(trial.SAMPLE, month=day[:7])
        book = Reservations.fixture(root / "quota.sqlite", "TRIAL", plan)
        approval = trial.reserve_trial(book, day, bridge)
        client = PcMail(state, bridge, approval, pc.GMAIL)
        relay = client.trial(sql)
        capture = Capture(relay, target, mode)
        password = secrets.token_urlsafe(32)
        smtp = stack.enter_context(TCPServer((pc.HOST, 19125), TrialSMTP))
        smtp.password, smtp.relay = password.encode("ascii"), capture
        trial.start(stack, smtp)
        log = stack.enter_context(pc.synthetic(fx, password))
        web = stack.enter_context(edge.make_edge())
        web.purchase = trial.Purchase(relay, sql)
        web.RequestHandlerClass = trial.Handler
        trial.start(stack, web)
        for port in (19125, 19413):
            pc.require(pc._listeners(port) == [(f"{pc.HOST}:{port}", str(os.getpid()))], "listener owner")
        started = monotonic()
        if target == 1:
            failed_signup(web.purchase)
        else:
            trial.slow_browser(root / "browser", capture.inbox)
            pc.require(web.purchase.index == 3 and not web.purchase.held, "three checkout steps")
            refused(lambda: web.purchase.forward(trial.STEPS[2], lambda: (201,)), "duplicate approval")
        finished = monotonic()
        elapsed = finished - started
        if mode == "late":
            delayed_window(capture, finished, elapsed)
            if target == 1:
                blocked_link(capture.inbox.token)
        if mode == "stall":
            pc.require(19 < capture.elapsed[-1] < 30, f"bounded worker deadline {capture.elapsed[-1]:.2f}s")
        order = database(sql, target, mode, log)
        if target == 10 and mode in ("ok", "late"):
            pc.require(order == capture.inbox.order and order is not None, "order receipt match")
        expected = {"reject": "REJECTED", "ok": "ACCEPTED", "late": "ACCEPTED"}.get(mode, "UNKNOWN")
        name = "verification" if target == 1 else "receipt"
        pc.require((state / (name + ".claim")).read_bytes() == b"1", "claim consumed")
        pc.require((state / (name + ".accepted")).is_file() == (expected == "ACCEPTED"), "acceptance marker")
        posts = ["POST 1"] if target == 1 else ["POST 1", "POST 10"]
        pc.require(len(capture.messages) == len(posts) and counter.read_text().splitlines() == posts,
                   "one attempt per event, no automatic lookup")
        # Re-open the protected records. A later status is never a new submission permission.
        reader = PcMail(state, bridge, approval, pc.GMAIL)
        attempt = reader._attempt(target)["attempt"]
        result = reader._result(target, attempt)
        pc.require(result["status"] == expected, "persisted worker status")
        if mode == "reject":
            refused(lambda: reader.lookup(target), "lookup of explicit rejection")
        elif expected == "UNKNOWN":
            statuses = ["SST2"] if mode == "duplicate" else ["SST7", "SST2"]
            for status in statuses:
                pc.require(reader.lookup(target).get("mailStatusCode") == status
                           and reader.delivery_state(target) == status, "manual lookup after recovery")
                posts.append("GET " + str(target))
            pc.require(reader._result(target, attempt) == result
                       and not (state / (name + ".accepted")).exists(), "no inferred acceptance")
        refused(lambda: reader.trial(sql), "restart")
        refused(lambda: trial.reserve_trial(Reservations(book.path, "TRIAL", plan), day, bridge), "reserved quota")
        refused(lambda: relay.deliver(*capture.messages[-1]), "duplicate message")
        pc.require(counter.read_text().splitlines() == posts, "no new submission after review")
        pc.require(database(sql, target, mode, log) == order, "same order after review")
    if mode == "late":
        pc.require(capture.late_reply, "SMTP delay completed")
    pc.require(all(not pc._listeners(p) for p in PORTS) and pc.package()[1] == trial.JAR,
               "listener cleanup and package")
    print(f"PASS {case} {expected} calls={len(posts)} relay={capture.elapsed[-1]:.2f}s "
          f"journey={elapsed:.2f}s", flush=True)


if __name__ == "__main__":
    cases = sys.argv[1:] or list(CASES)
    pc.require(len(set(cases)) == len(cases) and all(c in CASES for c in cases), "fixed scenarios")
    for case in cases:
        exercise(case)
