"""PC15 NHN candidate. Only public artifact measurement is enabled."""
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import shutil
from socketserver import TCPServer
import stat
import subprocess
import sys
from threading import Event, Lock
import time
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUILD = ROOT / "build/WI-20261225-ATS-008"
ARCHIVE = BUILD / "build/sales-pc-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar"
JAR = "54bb69d5a4046e73866f8fef63b98394c7851bdae4ce39eedef0011ab78cf14b"
DIST = ROOT / "build/WI-20261222-ATS-010/dist"
JAVA = Path("C:/Program Files/Java/jdk-17/bin/java.exe")
RELEASE = "ats-pc-15-20261220"
FIXTURES = {
    ROOT / "src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesPcRehearsal.java":
        "34c267bf0499c913af4c78195e78cf70ea11b2fbb4be06f5fd725e4873e67b57",
    HERE / "test/OfflineBridge.java": "ac9e362631c6f75a26f177acee753b9a0ce788054be01fda0176a1f21d83ef37",
    HERE / "test/TrialExchange.java": "de0dc90bbcbaece2cbc8eeed48fbd06bd7d1da60695ea17477836f6971fa3afc",
    HERE / "trial_faults.py": "4d3a502fcded74634dcedb42b95df70c20249308d375d177f80b40a1e37974b5",
}
FILES = (
    *FIXTURES, HERE / "test_pc_launcher.py", HERE / "pc_once.py", HERE / "test_pc_once.py",
    *(HERE / name for name in ("pc_launcher.py", "pc_approval.py", "pc_disposition.py",
        "pc_candidate.py", "nhn_bridge.py",
        "vps_smtp.py", "package_runner.py", "trial.py", "offline_bridge.py")),
    *(ROOT / "scripts/validation/sales_pc" / name for name in
        ("pc_operator.py", "pc_mail.py", "pc_database.py", "edge.py", "rehearse.py", "browser.cjs")),
    ROOT / "scripts/deployment/b2_evening_live/pc_monitor.py",
    ROOT / "scripts/validation/vps-selling-web/operator.py",
    ROOT / "scripts/sales_migration/rehearse.py", ROOT / "scripts/sales_migration/project.py",
    ROOT / "src/main/resources/schema.sql", ROOT / "src/main/resources/seed.sql",
    *(ROOT / "src/salesCandidate/resources" / name for name in
        ("sales-order-evidence.sql", "sales-license-evidence.sql", "sales-refund.sql")),
    *(ROOT / "frontend/dist-sales-pc-test" / name for name in
        ("release-id.txt", "index.html", "assets/index-DC_CK46l.js",
         "assets/main-BLadB73D.css", "assets/main-i0UcmzDb.js")),
    *(DIST / name for name in ("nhn-mail.jar", "jackson-annotations-2.21.jar",
        "jackson-core-2.21.5.jar", "jackson-databind-2.21.5.jar")),
    ARCHIVE,
)


def require(ok):
    if not ok:
        raise RuntimeError("PC15 NHN HOLD")


def digest(path):
    info = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
            and info.st_nlink == 1
            and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    result = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def fingerprint():
    # Measurement only. Never infer review or eligibility from this command.
    pins = {p.relative_to(ROOT).as_posix(): digest(p) for p in FILES}
    require(pins[ARCHIVE.relative_to(ROOT).as_posix()] == JAR)
    require(all(pins[path.relative_to(ROOT).as_posix()] == pin for path, pin in FIXTURES.items()))
    pins["jdk17/bin/java.exe"] = digest(JAVA)
    return sha256(json.dumps(pins, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def modules():
    sys.path[:0] = [str(HERE), str(ROOT)]
    import nhn_bridge
    import offline_bridge
    import pc_approval
    import pc_candidate
    import pc_disposition
    import pc_once
    import trial
    from scripts.validation.sales_pc import pc_database, pc_operator
    return SimpleNamespace(nhn=nhn_bridge, offline=offline_bridge, mail=pc_candidate, trial=trial, app=trial.pc,
                           edge=trial.edge, db=pc_database, op=pc_operator,
                           approval=pc_approval, disposition=pc_disposition, once=pc_once)


@dataclass(frozen=True, repr=False)
class Enrollment:
    """Immutable review result. The provisioner retains responsibility for credentials."""
    reviewed: str
    day: str
    recipient_pin: str
    binding: str
    sender_verified: bool
    billing_verified: bool
    incremental_krw: int
    client_pin: str = ""
    secret_pin: str = ""
    approval_digest: str = ""
    credentials_digest: str = ""
    ledger_id: str = ""
    once: bool = False


def validate(mod, enrollment, bridge, recipient, book):
    e = enrollment
    require(e.sender_verified is True and e.billing_verified is True
            and type(e.incremental_krw) is int and e.incremental_krw == 0
            and e.day == datetime.now(mod.mail.monitor.KST).date().isoformat()
            and book.host == bridge.route == "TRIAL" and e.binding == bridge.binding
            and re.fullmatch(r"[a-z0-9._%+-]{1,64}@gmail\.com", recipient)
            and not recipient.startswith(".") and ".." not in recipient and ".@" not in recipient
            and e.recipient_pin == bridge.trial_pin == mod.op.digest(recipient)
            and bridge.dist == DIST and bridge.java == JAVA
            and mod.app.RELEASE == mod.edge.ID == mod.db.RELEASE == RELEASE)
    if e.once:
        require(e.once is True and type(book) is mod.once.Claim and book.enrollment == e
                and book.mod is mod and book.path == mod.op.run_state() / mod.once.FILE
                and not (e.ledger_id or e.approval_digest or e.credentials_digest)
                and all(mod.mail.monitor.exact(getattr(e, name)) for name in mod.once.PINS))
        mod.once.unmixed(mod, book.path.parent.parent, e.day)
    else:
        require(book.plan.reconciled is True and book.plan.month == e.day[:7]
                and book.plan.spent[3] == 0 and book.plan.allocation[3] == 2)
        book.plan.validate()
    require(e.reviewed == fingerprint() and mod.edge.assets())
    require(all(digest(DIST / p) == expected for p, expected in mod.nhn._JARS.items()))


def purchase(mod, relay, sql, recipient_pin):
    """Share the one-shot guard, binding its fixed SELECT to the designated owner."""
    query = mod.trial.VERIFIED
    fixture = mod.edge.OFFLINE_USER
    require(mod.mail.monitor.exact(recipient_pin) and query.count(fixture) == 1)

    def designated(statement):
        require(statement.count(fixture) == 1)
        return sql(statement.replace(fixture, recipient_pin))

    return mod.trial.Purchase(relay, designated)


class CheckoutWindow:
    """Admit a single network write only while the participant is still present."""
    def __init__(self, current):
        self.current = current
        self.expiry = time.monotonic() + 1800
        self.closed = Event()
        self.sending = Lock()
        self.signup_started = False
        self.signup_accepted = Event()

    def close(self):
        self.closed.set()
        with self.sending:
            pass  # Drain an already admitted write. Never cancel or replay its outcome.

    def send(self, relay, dispatch):
        require(not self.closed.is_set())
        try:
            with self.sending:
                require(not self.closed.is_set() and time.monotonic() < self.expiry)
                self.current()
                if relay is None:
                    # Claim signup before forwarding. A lost HTTP reply cannot reopen it.
                    require(not self.signup_started)
                    self.signup_started = True
                else:
                    require(self.signup_accepted.is_set())
                    relay.check_verification()
                require(not self.closed.is_set() and time.monotonic() < self.expiry)
                dispatch()
        except BaseException:
            self.closed.set()
            raise

    def participate(self, participant, kst, day):
        try:
            return participant(kst, day)
        finally:
            self.close()


def guarded_handler(mod, window):
    class Handler(mod.trial.Handler):
        def _dispatch(self):
            self.started = time.monotonic()
            result = super()._dispatch()
            if self.command == "POST" and self.path == "/api/users":
                require(result[0] == 201)
                user = mod.edge._json(result[2]).get("data")
                require(type(user) is dict and type(user.get("id")) is int and user["id"] == 3
                        and user.get("role") == "USER" and user.get("userType") == "INDIVIDUAL"
                        and type(user.get("email")) is str and mod.op.digest(user["email"]) == self.server.recipient)
                window.signup_accepted.set()
            return result

        def _send_upstream(self, conn, target, body, forward):
            send = super()._send_upstream
            if self.command == "POST" and (target == "/api/users" or target.startswith(mod.edge.BILLING)):
                relay = None if target == "/api/users" else self.server.purchase.relay

                def submit():
                    # PC 요청의 110초에 SQL, 본문, 소켓 확인, 승인 재검사를 모두 포함한다.
                    require(time.monotonic() + conn.timeout < self.started + mod.mail.CHECKOUT_SECONDS)
                    send(conn, target, body, forward)

                window.send(relay, submit)
            else:
                send(conn, target, body, forward)
    return Handler


def guarded_mail(mod, review):
    class Mail(mod.mail.PcMail):
        def _send(self, kind: int, title: str, body: str, attempt: str, *,
                  deadline: float | None = None) -> None:
            # 결제 처리 중 승인이 바뀔 수 있다. 이미 기록한 claim과 SMTP 시작 기한을 유지한다.
            require(deadline is not None and time.monotonic() < deadline)
            review()
            require(time.monotonic() < deadline)
            super()._send(kind, title, body, attempt, deadline=deadline)

    return Mail


class QuietSMTP(TCPServer):
    def handle_error(self, *args):
        pass


@contextmanager
def serving(mod, server, port):
    with server, ExitStack() as stack:
        server.daemon_threads = False
        mod.trial.start(stack, server)
        require(mod.op.owns(mod.app, port, os.getpid()))
        yield server


def submissions(mod, client, relay):
    # The original exclusive PC lock spans both reads and the participant comparison.
    relay.check_verification(checkout=False)
    rows = []
    for kind in (1, 10):
        entry = client._attempt(kind)
        result = client._result(kind, entry["attempt"])
        require(result["status"] == "ACCEPTED" and client.delivery_state(kind) not in mod.mail.DELIVERY_HOLDS)
        rows.append((entry, result))
    require(len({entry[key] for entry, _ in rows for key in ("attempt", "grouping")}) == 4)
    first, second = (result for _, result in rows)
    if first["requestId"] == second["requestId"]:
        require("mailSeq" in first and "mailSeq" in second and first["mailSeq"] != second["mailSeq"])
    return rows


def reconcile(mod, gate, client, relay, state, fx, received):
    require(gate.index == len(mod.trial.STEPS) and not gate.held)
    accepted = submissions(mod, client, relay)
    # Exact single order, amount, entitlement, consent, provider proof, inbox and markers.
    mod.op.compare_receipt(mod, state, client.recipient, fx, received)
    require(submissions(mod, client, relay) == accepted)
    return accepted


def trusted_digest():
    """No trust anchor is installed. Never derive one from the record itself."""
    return None


def external_review(mod=None):
    pin = trusted_digest()
    require(type(pin) is str and re.fullmatch("[0-9a-f]{64}", pin))
    if mod is None:
        mod = modules()
    return mod.approval.review(mod, sys.modules[__name__], pin)


ONCE_REVIEW = HERE / "reviewed.sha256"


def trusted_once():
    # Same public review format as pc_operator, separate artifact set. Never self-enroll.
    require(ONCE_REVIEW.lstat().st_size <= 66)
    before = digest(ONCE_REVIEW)
    pin = ONCE_REVIEW.read_text("ascii").strip()
    require(re.fullmatch("[0-9a-f]{64}", pin) and before == digest(ONCE_REVIEW))
    return pin


def current_review(mod, enrollment, recipient, *, claimed=False, claim=None):
    require(enrollment.reviewed == fingerprint())
    if enrollment.once and recipient != mod.app.GMAIL:
        require(trusted_once() == enrollment.reviewed)
        mod.once.check_pins(mod, enrollment, recipient)
    elif recipient != mod.app.GMAIL:
        current, _ = external_review(mod)
        require(current == enrollment and current.sender_verified is True and current.billing_verified is True
                and type(current.incremental_krw) is int and current.incremental_krw == 0
                and mod.op.check_pin(mod.op.private_root(), "recipient", recipient) == enrollment.recipient_pin)
    require(enrollment.recipient_pin == mod.op.digest(recipient)
            and enrollment.day == datetime.now(mod.mail.monitor.KST).date().isoformat())
    if claimed:
        state = mod.op.run_state()
        require(mod.op.status(state) == "CONSUMED_REVIEW_REQUIRED"
                and mod.mail.monitor.file_bytes(state / "consumed", 1) == b"1")
        if enrollment.once:
            require(type(claim) is mod.once.Claim and claim.mod is mod and claim.enrollment == enrollment
                    and claim.path == state / mod.once.FILE)
            claim.snapshot()
            require(enrollment.day == mod.once.today(mod))


@contextmanager
def application(mod, fx, password, recipient, keys, enrollment, *, claim=None):
    """Start only the paired JAR. Standalone readiness uses inert TEST values."""
    op, app = mod.op, mod.app
    current_review(mod, enrollment, recipient, claimed=True, claim=claim)
    env = {}
    for role, prefix in (("CLIENT", "ck"), ("SECRET", "sk")):
        name = "ATS_PC_" + role
        value, pin = keys[name + "_KEY"], keys[name + "_SHA256"]
        require(re.fullmatch("test_" + prefix + "_[A-Za-z0-9_-]+", value)
                and pin == op.digest(value)
                and (value == "test_" + prefix + "_offline_stub" if recipient == app.GMAIL
                     else pin == getattr(enrollment, role.lower() + "_pin")))
        env[name + "_KEY"], env[name + "_SHA256"] = value, pin
    database = op.run_state() / "database"
    mod.db.validate(database)
    require(Path(fx["RECEIPT"]).parent == database / "fixture"
            and not app._listeners(19412) and digest(ARCHIVE) == JAR)
    local = database / "pc.jar"
    with ARCHIVE.open("rb") as src, local.open("xb") as dst:
        shutil.copyfileobj(src, dst)
    env.update(SystemRoot=os.environ["SystemRoot"], TEMP=str(database), TMP=str(database),
               ATS_PC_GMAIL=recipient, ATS_PC_ADULT_ATTESTED="1", ATS_PC_SMTP_PASSWORD=password,
               ATS_PC_USAGE_DATE=enrollment.day, **app.db_env(fx))
    command = [JAVA, "-Xmx448m", "-Djava.net.preferIPv4Stack=true",
               "-Djava.io.tmpdir=" + str(database), "-Dfile.encoding=UTF-8", "-XX:-CreateCoredumpOnCrash",
               "-jar", str(local), "--pc-test"]
    require(digest(local) == JAR)
    current_review(mod, enrollment, recipient, claimed=True, claim=claim)
    with subprocess.Popen(command, cwd=database, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as child:
        env.clear()
        try:
            deadline = time.monotonic() + 90
            while not op.owns(app, 19412, child.pid):
                require(child.poll() is None and time.monotonic() < deadline)
                time.sleep(.5)
            require(child.poll() is None)
            yield child
        finally:
            if child.poll() is None:
                child.terminate()
            child.wait(20)
    require(not app._listeners(19412))


def operator():
    # No private input, imports from the checkout or subprocess before independent review.
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and not sys.flags.optimize)
    enrollment, provision = external_review()
    require(enrollment.reviewed == fingerprint())
    mod = modules()
    op = mod.op
    op.tty()
    require(op.status(op.run_state()) == "UNUSED")
    require(input("지정 성인 본인의 동의, TEST 9,900원 한 건 확인 후 TEST 9900 ONCE 입력 > ")
            == "TEST 9900 ONCE")
    require(input("NHN 발송 두 건과 추가 비용 0원 확인 후 SEND 2 입력 > ") == "SEND 2")
    bridge, recipient, book = provision()
    require(type(bridge) is mod.nhn.Bridge and recipient != mod.app.GMAIL
            and op.check_pin(op.private_root(), "recipient", recipient) == enrollment.recipient_pin
            and book.path == op.private_root() / ("nhn-trial-" + enrollment.day[:7] + ".sqlite"))
    mod.db.owner(op.regular(book.path))
    validate(mod, enrollment, bridge, recipient, book)
    keys = op.merchant(op.private_root())
    try:
        require(keys["ATS_PC_CLIENT_SHA256"] == enrollment.client_pin
                and keys["ATS_PC_SECRET_SHA256"] == enrollment.secret_pin)
        op.supervise_children()

        def start(fx, password):
            return application(mod, fx, password, recipient, keys, enrollment)

        _session(mod, enrollment, bridge, recipient, book, keys["ATS_PC_CLIENT_SHA256"],
                 start, op.instructions)
    finally:
        keys.clear()


def once_operator(*, dispose=False):
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and not sys.flags.optimize)
    reviewed = trusted_once()
    require(reviewed == fingerprint())
    mod = modules()
    op = mod.op
    op.tty()
    state = op.run_state()
    mod.approval._folder(mod, state.parent)
    if dispose:
        require(op.status(state) == "CONSUMED_REVIEW_REQUIRED"
                and mod.once.snapshot(mod, state)["reviewed"] == reviewed)

        def confirm():
            answer = input("대조한 PC 시험 자료만 정리합니다. DISPOSE PC15 MATCHED 입력 > ")
            require(trusted_once() == reviewed == fingerprint()
                    and mod.once.snapshot(mod, state)["reviewed"] == reviewed)
            return answer

        mod.disposition.dispose(mod, confirm, once=True)
        return
    require(op.status(state) == "UNUSED" and not any(mod.app._listeners(p) for p in op.PORTS))
    mod.once.unmixed(mod, state.parent, mod.once.today(mod))
    day = mod.once.confirm(mod)
    bridge, recipient = mod.once.provision(mod, sys.modules[__name__], day)
    keys = op.merchant(state.parent)
    try:
        enrollment = Enrollment(reviewed, day, bridge.trial_pin, bridge.binding, True, True, 0,
                                client_pin=keys["ATS_PC_CLIENT_SHA256"],
                                secret_pin=keys["ATS_PC_SECRET_SHA256"], once=True)
        book = mod.once.Claim(mod, enrollment)
        op.supervise_children()

        def start(fx, password):
            return application(mod, fx, password, recipient, keys, enrollment, claim=book)

        _session(mod, enrollment, bridge, recipient, book,
                 enrollment.client_pin, start, op.instructions)
    finally:
        keys.clear()


def _session(mod, enrollment, bridge, recipient, book, client_pin, application, participant,
             wrap_relay=lambda relay: relay):
    """Internal shared session. No credential lookup, cleanup, provider polling or retry."""
    # Do not accept a network-capable Bridge even via a direct call.
    if type(bridge) is mod.offline._Offline:
        require(recipient == mod.app.GMAIL and client_pin == mod.edge.OFFLINE)
        if enrollment.once:
            require(client_pin == enrollment.client_pin
                    and enrollment.secret_pin == mod.op.digest("test_sk_offline_stub"))
    elif enrollment.once:
        require(type(bridge) is mod.nhn.Bridge and recipient != mod.app.GMAIL
                and client_pin == enrollment.client_pin and client_pin != mod.edge.OFFLINE)
        current_review(mod, enrollment, recipient)
    else:
        require(external_review(mod)[0] == enrollment and type(bridge) is mod.nhn.Bridge
                and recipient != mod.app.GMAIL and client_pin != mod.edge.OFFLINE
                and client_pin == enrollment.client_pin)
        require(type(book) is mod.approval.Reservations
                and book.path == mod.op.private_root() / ("nhn-trial-" + enrollment.day[:7] + ".sqlite")
                and enrollment.ledger_id == f"{book.identity.st_dev}:{book.identity.st_ino}")
        book._verify_file()
    op, app, db, monitor = mod.op, mod.app, mod.db, mod.mail.monitor
    validate(mod, enrollment, bridge, recipient, book)
    state = op.run_state()
    require(op.status(state) == "UNUSED" and not any(app._listeners(p) for p in op.PORTS))
    require(enrollment.day == datetime.now(monitor.KST).date().isoformat())
    op.reserve(state, db)
    monitor.fresh(state / "exclusive.lock", b"0")
    with monitor.locked(state):
        require(enrollment.day == datetime.now(monitor.KST).date().isoformat())
        units = book.take("TRIAL", RELEASE, enrollment.day)
        require(type(units) is int and units == 2)

        def review():
            require(op.run_state() == state)
            current_review(mod, enrollment, recipient, claimed=True, claim=book)

        approval = mod.mail.Approval("TRIAL", enrollment.binding, enrollment.recipient_pin,
                                     enrollment.day, units, RELEASE, True, RELEASE)
        mail = state / "mail"
        mail.mkdir()
        db.owner(mail)
        client = guarded_mail(mod, review)(mail, bridge, approval, recipient)
        with db.trial_database(state / "database") as fx:
            relay = client.trial(fx["sql"])
            gate = purchase(mod, relay, fx["sql"], enrollment.recipient_pin)
            password = secrets.token_urlsafe(32)
            receiver = wrap_relay(relay)
            smtp = QuietSMTP((app.HOST, 19125), mod.mail.vps_smtp.SMTP)
            smtp.password, smtp.relay = password.encode("ascii"), receiver
            with serving(mod, smtp, 19125):
                with application(fx, password) as child:
                    review()
                    web = mod.edge.make_edge(client_sha256=client_pin,
                                             recipient_sha256=enrollment.recipient_pin)
                    def current():
                        review()
                        client.budget(mod.mail.WORKER_SECONDS)

                    window = CheckoutWindow(current)
                    web.purchase, web.RequestHandlerClass = gate, guarded_handler(mod, window)
                    with serving(mod, web, 19413):
                        received = window.participate(participant, monitor.KST, enrollment.day)
                        require(child.poll() is None and op.owns(app, 19412, child.pid))
            require(not any(app._listeners(p) for p in op.PORTS))
            accepted = reconcile(mod, gate, client, relay, state, fx, received)
        review()
        db.write(state / "matched", db.MATCH)
        mod.disposition.record_match(mod, client, accepted, enrollment, book)


def main(args):
    isolated = sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize
    if args == ["--fingerprint"] and isolated:
        print(fingerprint())
        return 0
    if args in (["--run"], ["--once"], ["--dispose-once"]) and isolated:
        try:
            if args == ["--run"]:
                operator()
            else:
                once_operator(dispose=args == ["--dispose-once"])
        except BaseException:
            print("PC15 NHN HOLD")
            return 2
        print("PC15 NHN LOCAL DISPOSITION COMPLETE" if args == ["--dispose-once"]
              else "PC15 NHN MATCHED · RETAINED FOR REVIEW")
        return 0
    # No approved operator enrollment or protected NHN credential source exists.
    # No CLI argument, environment override or digest can activate an external trial.
    print("PC15 NHN HOLD")
    return 2


if __name__ == "__main__":
    try:
        code = main(sys.argv[1:])
    except BaseException:
        print("PC15 NHN HOLD")
        code = 1
    sys.exit(code)
