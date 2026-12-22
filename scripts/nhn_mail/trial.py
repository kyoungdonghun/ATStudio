"""Offline-only PC signup and one synthetic checkout through the WI010 worker."""
from contextlib import ExitStack
from dataclasses import replace
from datetime import datetime
from hashlib import sha256
import os
from pathlib import Path
import secrets
from socketserver import TCPServer
import sys
from threading import Lock, Thread
from time import monotonic, sleep

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from offline_bridge import offline_bridge
from package_runner import Reservations, SAMPLE
from pc_candidate import Approval, PcMail, ROOT, monitor, sales, vps_smtp

sys.path.insert(0, str(ROOT))
from scripts.validation.sales_pc import edge, rehearse as pc

JAR = "b35f382bb6c80d701e4d940a58000717f529a48ce1a533fae5f401437ddcbdaa"
BROWSER = "d4182365d5b190a24402528665cb546f54e539bb170894e1289b0025643bcecc"
DIST = ROOT / "build/WI-20261222-ATS-010/dist"
REPLY_SECONDS = 13
STEPS = tuple(edge.BILLING + step for step in ("prepare", "consent", "confirm"))
VERIFIED = f"""
SELECT COUNT(*) FROM users u
JOIN email_verification_tokens t ON t.user_id=u.id AND t.used=1
AND BINARY SHA2(t.token,256)='{{token_hash}}'
JOIN ats11b_control.launch l ON l.id=1 AND BINARY l.server_uuid=@@server_uuid
WHERE DATABASE()='ats11b_sales' AND BINARY l.release_id='{pc.RELEASE}'
AND (SELECT COUNT(*) FROM email_verification_tokens)=1
AND u.id=3 AND u.is_verified=1 AND u.role='USER' AND u.user_type='INDIVIDUAL'
AND u.is_deleted=0 AND BINARY SHA2(u.email,256)='{edge.OFFLINE_USER}'
"""


def reserve_trial(book: Reservations, day: str, bridge) -> Approval:
    """Reserve both notices together before starting the disposable SMTP listener."""
    units = book.take("TRIAL", pc.RELEASE, day)
    pc.require(type(units) is int and units == 2, "exclusive two-message reservation")
    return Approval("TRIAL", bridge.binding, edge.OFFLINE_USER, day, units, pc.RELEASE,
                    book.plan.reconciled, pc.RELEASE)


class Purchase:
    """One in-flight operation. A lost or refused response cannot be replayed."""
    def __init__(self, relay, sql):
        self.relay, self.sql = relay, sql
        self.lock = Lock()
        self.index = 0
        self.held = False

    def forward(self, target, dispatch):
        pc.require(self.lock.acquire(blocking=False), "single in-flight checkout")
        try:
            pc.require(not self.held and self.index < len(STEPS)
                       and target == STEPS[self.index], "single ordered checkout")
            self.held = True
            token_hash = self.relay.check_verification()
            pc.require(monitor.exact(token_hash)
                       and self.sql(VERIFIED.format(token_hash=token_hash)) == "1",
                       "verified test participant")
            pc.require(self.relay.check_verification() == token_hash, "current verification")
            result = dispatch()
            if 200 <= result[0] < 300:
                self.index += 1
                self.held = False
            return result
        finally:
            self.lock.release()


class Handler(edge._Handler):
    def _dispatch(self):
        if self.command == "POST" and self.path.startswith(edge.BILLING):
            return self.server.purchase.forward(self.path, super()._dispatch)
        return super()._dispatch()


class Capture:
    """Expose a token to the browser only after the real relay accepted the fixture."""
    def __init__(self, relay, inbox):
        self.relay, self.inbox = relay, inbox
        self.accepts, self.event = relay.accepts, relay.event

    def deliver(self, raw, recipient):
        started = monotonic()
        self.relay.deliver(raw, recipient)
        _, title, body, _ = vps_smtp.parse_message(raw, recipient, sales.ORIGIN, billing=True)
        self.inbox.capture("verification" if title == vps_smtp.VERIFY else "receipt", title, body)
        # Exercise a slow successful SMTP reply beyond the previous 12 s browser wait.
        sleep(max(0, REPLY_SECONDS - (monotonic() - started)))
        pc.require(monotonic() - started >= REPLY_SECONDS, "delayed SMTP reply")


def start(stack, server):
    thread = Thread(target=server.serve_forever)
    thread.start()
    stack.callback(thread.join, 5)
    stack.callback(server.shutdown)


def slow_browser(folder: Path, inbox: pc.Inbox) -> None:
    """Run an isolated WI141 copy with longer waits only for the two mail steps."""
    original = pc.HERE
    script = (original / "browser.cjs").read_bytes()
    pc.require(sha256(script).hexdigest() == BROWSER, "offline browser identity")
    # Wait five seconds beyond the 110 s Axios timeout. Keep the 180 s process watchdog.
    for stage, limit in (("register", 115000), ("verification", 12000),
                         ("approval", 115000), ("replay", 12000)):
        marker = f"step = '{stage}';".encode()
        pc.require(script.count(marker) == 1, "offline browser stage")
        script = script.replace(marker, marker + f" page.setDefaultTimeout({limit});".encode())
    folder.mkdir()
    with (folder / "browser.cjs").open("xb") as target:
        target.write(script)
    # Only the synchronous browser launcher reads HERE during this fixture.
    try:
        pc.HERE = folder
        pc._browser(inbox)
    finally:
        pc.HERE = original


def run():
    ports = (19125, 19412, 19413)
    pc.require(os.name == "nt" and len(sys.argv) == 1 and pc.package()[1] == JAR, "offline package")
    pc.require(all(not pc._listeners(p) for p in ports), "isolated ports")
    bridge = offline_bridge(DIST, "TRIAL", trial=pc.GMAIL)
    day = datetime.now(monitor.KST).date().isoformat()
    inbox = pc.Inbox()
    with ExitStack() as stack:
        fx = stack.enter_context(pc.fixture())
        state = Path(fx["RECEIPT"]).resolve().parent / "nhn-trial"
        book = Reservations.fixture(state.parent / "nhn-quota.sqlite", "TRIAL",
                                    replace(SAMPLE, month=day[:7]))
        approval = reserve_trial(book, day, bridge)
        state.mkdir()
        client = PcMail(state, bridge, approval, pc.GMAIL)
        relay = client.trial(fx["sql"])
        password = secrets.token_urlsafe(32)
        smtp = stack.enter_context(TCPServer((pc.HOST, 19125), vps_smtp.SMTP))
        smtp.password = password.encode("ascii")
        smtp.relay = Capture(relay, inbox)
        start(stack, smtp)
        log = stack.enter_context(pc.synthetic(fx, password))
        web = stack.enter_context(edge.make_edge())
        web.purchase = Purchase(relay, fx["sql"])
        web.RequestHandlerClass = Handler
        start(stack, web)
        for port in (19125, 19413):
            pc.require(pc._listeners(port) == [(f"{pc.HOST}:{port}", str(os.getpid()))], "listener owner")
        slow_browser(state.parent / "nhn-browser", inbox)
        pc.require(web.purchase.index == len(STEPS) and not web.purchase.held, "checkout complete")
        pc.require(pc.verify_ledger(fx["sql"], pc.GMAIL) == inbox.order, "receipt match")
        relay.check_verification(checkout=False)
        pc.require(fx["sql"](VERIFIED.format(token_hash="0" * 64)) == "0", "reject other token")
        for kind in (1, 10):
            client._accepted(kind, None)
        for suffix in ("claim", "accepted"):
            pc.require(monitor.file_bytes(state / ("receipt." + suffix), 1) == b"1", "receipt marker")
        markers = log.read_bytes().splitlines()
        pc.require(markers.count(b"WI141_ISSUE") == markers.count(b"WI141_CHARGE")
                   == markers.count(b"ATS_PC_RECEIPT_ACCEPTED") == 1
                   and b"WI141_REFUSED" not in markers, "one issue, charge and notice")
    pc.require(all(not pc._listeners(p) for p in ports) and pc.package()[1] == JAR, "cleanup and identity")
    print("PASS offline PC / verified account / 3 guarded steps / 1 synthetic KRW 9900 charge /"
          " 2 NHN offline acceptances / each SMTP reply >= 13 s / ports closed / JAR", JAR)


if __name__ == "__main__":
    run()
