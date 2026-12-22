"""Local candidate only. Trusted caller supplies protected state, approved pins and budget."""
from dataclasses import dataclass
from datetime import datetime, timedelta
import hashlib
import importlib.util
from pathlib import Path
from nhn_bridge import Bridge
import vps_smtp
import re
import secrets
from threading import Lock
import time
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]


def load(relative, sha):
    path = ROOT / relative
    if hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise RuntimeError("PC source mismatch")
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


monitor = load("scripts/deployment/b2_evening_live/pc_monitor.py",
               "744f9541f8ee5f938b66beb24468288c2e6d3a53475271dd5acdb92e3d3d5e58")
sales = load("scripts/validation/sales_pc/pc_mail.py",
             "5f52ad64dcecd7cba59eb91f4a5cef5472b35a392fa537e4b9daefeb44a68367")
require = sales.require
STAMP = "%Y-%m-%d %H:%M:%S"
MAX_OBSERVATIONS = 64
FINAL_STATES = {"SST2", "SST3"}
DELIVERY_HOLDS = {"SST3", "SST7", "UNKNOWN"}
# PC sales uses a 45 s SMTP read and a 110 s browser request. Leave five
# seconds after the bounded worker for result persistence and the SMTP reply.
WORKER_SECONDS = 20
SMTP_START_WINDOW = 45 - WORKER_SECONDS - 5
CHECKOUT_SECONDS = 110
ADDRESS = re.compile(
    r"[a-zA-Z0-9._%+-]{1,64}@(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}"
)


class AlertHold(RuntimeError):
    """Report an unresolved alert independently of the observed backup state."""

    def __init__(self, backup_state: str):
        super().__init__("PC alert requires review")
        self.backup_state = backup_state


def present(path: Path) -> bool:
    """Treat only a missing file as absence, including on Windows."""
    try:
        path.lstat()
        return True
    except FileNotFoundError:
        return False


@dataclass(frozen=True)
class Approval:
    route: str
    binding: str
    target_hash: str
    usage_day: str
    remaining: int  # reserved units under approved cost ceiling, exclusive to event
    event: str      # backup date or fixed trial release
    reconciled: bool
    policy: str


def clean(result: dict, lookup: bool = False, *, historical: bool = False) -> dict:
    """Keep only bounded metadata returned by the validated bridge."""
    try:
        require(type(result) is dict)
        status = result["status"]
        if not lookup and status in ("REFUSED", "REJECTED") and len(result) == 1:
            return dict(status=status)
        request = result["requestId"]
        require(re.fullmatch(r"[A-Za-z0-9_-]{1,128}", request))
        out = dict(status=status, requestId=request)
        if "mailSeq" in result:
            seq = result["mailSeq"]
            require(type(seq) is int and 0 <= seq <= 2**63 - 1)
            out["mailSeq"] = seq
        if lookup:
            require(status == "MATCHED" and "mailSeq" in out)
            code = result["mailStatusCode"]
            require(re.fullmatch("SST[01237]", code))
            out["mailStatusCode"] = code
            if "isReceived" in result:
                require(type(result["isReceived"]) is bool)
                out["isReceived"] = result["isReceived"]
        elif status == "UNKNOWN":
            require("mailSeq" not in result)
        else:
            code = result["resultCode"]
            require(type(code) is int and -(2**31) <= code < 2**31)
            require((status == "ACCEPTED" and code == 0)
                    or (historical and status == "REJECTED" and code != 0))
            out["resultCode"] = code
        require(out.keys() == result.keys())
        return out
    except Exception:
        return dict(status="UNKNOWN")


class PcMail:
    def __init__(self, root, bridge: Bridge, approval: Approval, recipient, clock=time.time, *, enrollment=monitor):
        self.enrollment = enrollment
        self.root = Path(root)
        self.bridge, self.approval = bridge, approval
        self.recipient, self.clock = recipient, clock
        require(self.root.is_dir() and self.root.resolve() == self.root)
        self.identity()

    def identity(self):
        a = self.approval
        pin = self.bridge.admin_pin if a.route == "PC" else self.bridge.trial_pin
        require(a.reconciled is True and self.bridge.route == a.route
                and monitor.exact(a.binding) and a.binding == self.bridge.binding
                and a.target_hash == pin == sales.digest(self.recipient))
        require(len(self.recipient) <= 100 and ADDRESS.fullmatch(self.recipient)
                and not self.recipient.startswith(".") and ".." not in self.recipient
                and ".@" not in self.recipient)
        require((a.route == "PC" and a.event in self.enrollment.DAYS
                 and a.policy == self.enrollment.POLICY
                 and (self.enrollment is monitor or a.policy != monitor.POLICY))
                or (a.route == "TRIAL" and a.event == a.policy == "ats-pc-15-20261220"
                    and re.fullmatch(r"[a-z0-9._%+-]{1,64}@gmail\.com", self.recipient)))
        return dict(route=a.route, binding=a.binding, recipientHash=a.target_hash, event=a.event, policy=a.policy)

    def budget(self, seconds: int = 0) -> datetime:
        self.identity()
        a = self.approval
        now = datetime.fromtimestamp(self.clock(), monitor.KST)
        require(now.date().isoformat() == (now + timedelta(seconds=seconds)).date().isoformat()
                == a.usage_day and type(a.remaining) is int
                and a.remaining >= (1 if a.route == "PC" else 2))
        if a.route == "PC":
            start = self.enrollment.timestamp(a.event, 23, 35)
            require(start <= now.timestamp() and now.timestamp() + seconds < start + 86400)
        return now

    def file(self, kind, suffix):
        a = self.approval
        require(type(kind) is int)
        if a.route == "PC":
            require(kind == 22)
            label = a.event
        else:
            require(kind in (1, 10))
            label = "verification" if kind == 1 else "receipt"
        return self.root / f"{label}.nhn.{suffix}.dpapi"

    def _lookups(self, kind: int):
        # Path.glob suppresses read failures, which would hide an unresolved lookup.
        pattern = self.file(kind, "lookup-*").name
        return (p for p in self.root.iterdir() if p.match(pattern))

    def _has_records(self, kind: int) -> bool:
        """Even a lone protected lookup means this event must remain consumed."""
        return (present(self.file(kind, "attempt")) or present(self.file(kind, "result"))
                or any(self._lookups(kind)))

    def _send(self, kind: int, title: str, body: str, attempt: str, *, deadline: float | None = None) -> None:
        grouping = secrets.token_hex(16)
        require(attempt != grouping and not self._has_records(kind))
        start = self.budget(WORKER_SECONDS)
        entry = dict(**self.identity(), kind=kind, at=start.strftime(STAMP),
                     attempt=attempt, grouping=grouping)
        monitor.seal(self.file(kind, "attempt"), entry)
        require(timedelta() <= self.budget(WORKER_SECONDS) - start <= timedelta(minutes=5))
        if self.approval.route == "TRIAL":
            require(deadline is not None and monotonic() < deadline)
        try:
            out = clean(self.bridge.submit(kind, self.recipient, title, body, attempt, grouping))
        except Exception:
            out = dict(status="UNKNOWN")
        monitor.seal(self.file(kind, "result"), dict(attempt=attempt, **out))
        require(out["status"] == "ACCEPTED")

    def _attempt(self, kind: int) -> dict:
        identity = self.identity()
        entry = monitor.opened(self.file(kind, "attempt"))
        require(set(entry) == set(identity) | {"kind", "at", "attempt", "grouping"}
                and all(entry[k] == v for k, v in identity.items())
                and type(entry["kind"]) is int and entry["kind"] == kind)
        attempt, grouping = entry["attempt"], entry["grouping"]
        require(attempt != grouping and all(re.fullmatch("[a-f0-9]{32}", v)
                                            for v in (attempt, grouping)))
        at = datetime.strptime(entry["at"], STAMP)
        require(entry["at"] == at.strftime(STAMP))
        if kind == 22:
            start = self.enrollment.timestamp(self.approval.event, 23, 35)
            require(start <= at.replace(tzinfo=monitor.KST).timestamp() < start + 86400)
        return entry

    def _result(self, kind: int, attempt: str, *, recovery: bool = False) -> dict:
        path = self.file(kind, "result")
        try:
            saved = monitor.opened(path)
        except Exception:
            if recovery:
                # 손상된 결과는 보존하고 검증된 시도 기록의 조회 키만 사용한다.
                return {}
            raise
        require(saved.pop("attempt") == attempt and clean(saved, historical=True) == saved)
        return saved

    def _accepted(self, kind: int, expected: str | None) -> None:
        attempt = self._attempt(kind)["attempt"]
        require(expected is None or expected == attempt)
        require(self._result(kind, attempt)["status"] == "ACCEPTED")

    def _lookup_history(self, kind: int, attempt: str) -> tuple[dict, int, str]:
        """Bind further reads to the same provider record after a lost reply."""
        prior = self._result(kind, attempt, recovery=True)
        require(prior.get("status") not in ("REFUSED", "REJECTED"))
        pins = {k: prior[k] for k in ("requestId", "mailSeq") if k in prior}
        states = set()
        count = 0
        for count, path in enumerate(self._lookups(kind), start=1):
            require(count <= MAX_OBSERVATIONS)
            saved = monitor.opened(path)
            require(saved.pop("attempt") == attempt and clean(saved, lookup=True) == saved)
            states.add(saved.get("mailStatusCode", "UNKNOWN"))
            if saved["status"] == "MATCHED":
                for key in ("requestId", "mailSeq", "mailStatusCode"):
                    if key == "mailStatusCode" and saved[key] not in FINAL_STATES:
                        continue
                    require(pins.setdefault(key, saved[key]) == saved[key])
        # 파일 이름은 무작위다. 순회 순서와 무관하게 모순은 보류하고 SST2는 SST7을 해소한다.
        precedence = ("SST3", "UNKNOWN", "SST2", "SST7", "SST1", "SST0")
        state = next((value for value in precedence if value in states), "UNCHECKED")
        return pins, count, state

    def delivery_state(self, kind: int) -> str:
        """Report protected provider observations separately from submission acceptance."""
        attempt = self._attempt(kind)["attempt"]
        return self._lookup_history(kind, attempt)[2]

    def lookup(self, kind: int) -> dict:
        entry = self._attempt(kind)
        attempt, grouping = entry["attempt"], entry["grouping"]
        at = datetime.strptime(entry["at"], STAMP)
        pins, count, _ = self._lookup_history(kind, attempt)
        require(count < MAX_OBSERVATIONS)
        try:
            result = clean(self.bridge.lookup(
                kind, self.recipient, attempt, grouping,
                (at - timedelta(minutes=5)).strftime(STAMP),
                (at + timedelta(minutes=15)).strftime(STAMP),
                pins.get("requestId"), pins.get("mailSeq")), lookup=True)
            require(all(result.get(key) == value for key, value in pins.items()))
        except Exception:
            result = dict(status="UNKNOWN")
        monitor.seal(self.file(kind, "lookup-" + secrets.token_hex(8)), dict(attempt=attempt, **result))
        return result

    def alert_state(self, public: dict) -> str:
        """Check the approved date's alert journal without polling or submitting."""
        a, day = self.approval, self.approval.event
        require(a.route == "PC" and public["policy"] == a.policy)
        rows = self.enrollment.slots(self.root, public, day, self.clock())
        claim = self.root / (day + ".alert.dpapi")
        accepted = self.root / (day + ".accepted.dpapi")
        try:
            nhn = self._has_records(22)
            if not present(claim):
                require(not nhn and not present(accepted)
                        and not any(r["state"] in monitor.ERRORS for r in rows))
                return "NONE"
            item = monitor.opened(claim)
            require(item["day"] == day and item["policy"] == a.policy
                    and type(item["at"]) is int and item["at"] <= self.clock()
                    and item["reason"] in monitor.ERRORS
                    and any(r["state"] == item["reason"] and r["checked"] <= item["at"]
                            for r in rows))
            require(monitor.canonical(item) == monitor.canonical(monitor.opened(accepted)))
            expected = {"day", "policy", "reason", "at"}
            if nhn:
                require(set(item) == expected | {"nhnAttempt"} and type(item["nhnAttempt"]) is str)
                self._accepted(22, item["nhnAttempt"])
                return "ACCEPTED"
            require(set(item) == expected)
            return "LEGACY_ACCEPTED"
        except Exception:
            return "UNCONFIRMED"

    def observe(self, public, channel, *, reserve=None):
        """Run under the existing monitor lock with authenticated enrollment."""
        a = self.approval
        engine = self.enrollment
        require(a.route == "PC" and public["policy"] == a.policy)

        requested = []
        state = engine.observe(self.root, public, channel, a.event, self.clock(), requested.append)
        try:
            if requested:
                now = int(self.budget(WORKER_SECONDS).timestamp())
                reason = engine.slots(self.root, public, a.event, now)[-1]["state"]
                require(requested == [a.event] and reason == state and reason in monitor.ERRORS)
                accepted = self.root / (a.event + ".accepted.dpapi")
                require(not present(accepted) and not self._has_records(22))
                if reserve is not None:
                    units = reserve(a.event, a.usage_day)
                    require(type(units) is int and units == 1)
                    now = int(self.budget(WORKER_SECONDS).timestamp())
                attempt = secrets.token_hex(16)
                item = dict(day=a.event, policy=a.policy, reason=reason, at=now, nhnAttempt=attempt)
                monitor.seal(self.root / (a.event + ".alert.dpapi"), item)
                body = ("<div><h2>백업 점검 요청</h2><p>백업 점검 항목<br>"
                        + monitor.ERRORS[reason] + "</p></div>")
                self._send(22, "[AT.M] 백업 점검 요청", body, attempt)
                monitor.seal(accepted, item)
            alert = self.alert_state(public)
            require(alert != "UNCONFIRMED")
            if alert == "ACCEPTED":
                require(self.delivery_state(22) not in DELIVERY_HOLDS)
        except Exception:
            raise AlertHold(state) from None
        return state

    def trial(self, sql):
        """Build a single in-process relay for the reviewed protocol. No listener."""
        require(self.approval.route == "TRIAL" and not any(self.root.iterdir()))
        self.budget(WORKER_SECONDS)
        sales.record(self.root / "started")
        attempts = {}
        lock = Lock()
        token_hash = None
        deadline = None

        def marker(name: str) -> None:
            require(monitor.file_bytes(self.root / name, 1) == b"1")

        def verification() -> None:
            marker("verification.claim")
            marker("verification.accepted")
            self._accepted(1, attempts["verification"])
            require(self.delivery_state(1) not in DELIVERY_HOLDS)

        def submit(name: str, fields: list) -> None:
            nonlocal token_hash
            address, title, body, key = fields
            require(address == self.recipient and name not in attempts)
            marker("started")
            marker(name + ".claim")
            require(not present(self.root / (name + ".accepted")))
            if name == "receipt":
                verification()
            attempts[name] = secrets.token_hex(16)
            self._send({"verification": 1, "receipt": 10}[name], title, body, attempts[name],
                       deadline=deadline)
            if name == "verification":
                token_hash = sales.digest(key.split("token=")[1])

        class TrialRelay(sales.PcRelay):
            def check_verification(relay, *, checkout: bool = True) -> str:
                """Bind the live check to the accepted token without exporting its value."""
                require(relay.verified and token_hash is not None)
                marker("started")
                verification()
                self.budget(CHECKOUT_SECONDS if checkout else 0)
                return token_hash

            def deliver(relay, raw: bytes, recipient: str) -> None:
                nonlocal deadline
                require(lock.acquire(blocking=False))
                try:
                    deadline = monotonic() + SMTP_START_WINDOW
                    if relay.verified:
                        relay.check_verification(checkout=False)
                    else:
                        marker("started")
                    self.budget(WORKER_SECONDS)
                    name = "receipt" if relay.verified else "verification"
                    if present(self.root / (name + ".claim")):
                        raise FileExistsError("Trial already claimed")
                    super().deliver(raw, recipient)
                    marker(name + ".accepted")
                finally:
                    deadline = None
                    lock.release()

        return TrialRelay(vps_smtp, self.root, self.recipient, sql, submit)
