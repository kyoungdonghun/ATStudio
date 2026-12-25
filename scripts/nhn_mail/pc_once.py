"""PC15 direct confirmation and durable two-message claim. No provider calls."""
from datetime import date, datetime
from getpass import getpass


FILE = "nhn.once"
PINS = ("binding", "recipient_pin", "reviewed", "client_pin", "secret_pin")


def require(ok):
    if not ok:
        raise RuntimeError("PC15 NHN HOLD")


def today(mod):
    return datetime.now(mod.mail.monitor.KST).date().isoformat()


def confirm(mod):
    day = today(mod)
    require(input("NHN 콘솔 사용량과 잔량을 확인한 오늘 날짜(KST YYYY-MM-DD) > ") == day)
    require(input("지정 발신자 인증, 미확정 건 없음, 다른 발송 중지, 인증·안내 각 1통의 "
                  "무료 잔량과 추가 비용 0원 확인 후 SEND 2 FREE 입력 > ") == "SEND 2 FREE")
    require(input("지정 성인 본인 동의와 개인 스탠다드 월 9,900원 TEST 한 건 확인 후 "
                  "TEST 9900 ONCE 입력 > ") == "TEST 9900 ONCE")
    require(today(mod) == day)
    return day


def unmixed(mod, root, day):
    ledger = "nhn-trial-" + day[:7] + ".sqlite"
    for name in (mod.approval.APPROVAL, mod.approval.CREDENTIALS,
                 ledger, ledger + "-wal", ledger + "-shm", ledger + "-journal"):
        require(not mod.mail.present(root / name))


def provision(mod, launcher, day):
    root = mod.op.private_root()
    recipient = getpass("지정 성인의 Gmail 주소 (표시 안 함) > ").strip().lower()
    pin = mod.op.check_pin(root, "recipient", recipient)
    require(recipient != mod.app.GMAIL and pin != mod.edge.OFFLINE_USER)
    app = getpass("잔량과 발신자를 확인한 NHN AppKey (표시 안 함) > ")
    secret = getpass("같은 프로젝트의 NHN SecretKey (표시 안 함) > ")
    binding = mod.op.digest("\n".join(("v1", "TRIAL", app, secret)))
    bridge = mod.nhn.Bridge(dist=launcher.DIST, java=launcher.JAVA, route="TRIAL",
                            binding=binding, trial_pin=pin, app_key=app, secret_key=secret)
    require(today(mod) == day)
    return bridge, recipient


def check_pins(mod, enrollment, recipient):
    root = mod.op.private_root()
    unmixed(mod, root, enrollment.day)
    require(mod.op.check_pin(root, "recipient", recipient) == enrollment.recipient_pin)
    for role in ("client", "secret"):
        path = root / "routing-pins" / ("toss-test-" + role + ".sha256")
        require(mod.mail.monitor.file_bytes(path, 128).decode("ascii").strip().lower()
                == getattr(enrollment, role + "_pin"))


def snapshot(mod, state):
    """Read the original claim, including after its KST day has ended."""
    monitor = mod.mail.monitor
    require(state == mod.op.run_state() and monitor.file_bytes(state / "consumed", 1) == b"1")
    path = state / FILE
    info = path.lstat()
    raw = monitor.file_bytes(path, 32768)
    data = monitor.decode(monitor.dpapi(raw, decrypt=True))
    require(data.keys() == {"day", "release", "units", "reviewed"}
            and data["release"] == mod.db.RELEASE and type(data["units"]) is int and data["units"] == 2
            and date.fromisoformat(data["day"]).isoformat() == data["day"]
            and monitor.exact(data["reviewed"])
            and info.st_ino and info == path.lstat())
    return dict(data, identity=f"{info.st_dev}:{info.st_ino}", digest=monitor.digest(raw))


class Claim:
    host = "TRIAL"

    def __init__(self, mod, enrollment):
        self.mod, self.enrollment = mod, enrollment
        self.path = mod.op.run_state() / FILE
        self.original = None

    def take(self, host, release, day):
        mod, e = self.mod, self.enrollment
        state = self.path.parent
        require(self.original is None and host == self.host and release == mod.db.RELEASE
                and e.once is True and day == e.day == today(mod) and state == mod.op.run_state()
                and mod.op.status(state) == "CONSUMED_REVIEW_REQUIRED"
                and mod.mail.monitor.file_bytes(state / "consumed", 1) == b"1"
                and not mod.mail.present(self.path))
        unmixed(mod, state.parent, day)
        data = dict(day=day, release=release, units=2, reviewed=e.reviewed)
        mod.mail.monitor.seal(self.path, data)
        actual = snapshot(mod, state)
        require(data.items() <= actual.items() and today(mod) == day)
        self.original = actual
        return 2

    def snapshot(self):
        current = snapshot(self.mod, self.path.parent)
        require(self.original == current)
        return current
