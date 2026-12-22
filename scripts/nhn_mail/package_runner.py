"""Offline kits only. Fixed fixtures, isolated ledgers and no listener or real exchange."""
import base64
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
import json
import os
from os.path import samestat
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from types import SimpleNamespace
from typing import Callable

HERE = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))
ROUTES = ("B2", "OPERATOR", "PC", "TRIAL")
HOST_ROUTES = {"VPS": ROUTES[:2], "PC": ("PC",), "TRIAL": ("TRIAL",)}
TRIAL_RELEASE = "ats-pc-15-20261220"
WORKER_WINDOW = timedelta(seconds=20)


def check(condition: object) -> None:
    if not condition:
        raise RuntimeError("CANDIDATE_HOLD")


class NoCapacity(RuntimeError):
    """An intact ledger rules out a new submission for this date or share."""


@dataclass(frozen=True)
class Plan:
    month: str
    total: int
    unit_milliwon: int
    budget_milliwon: int
    other: int
    allocation: tuple
    spent: tuple
    reconciled: bool

    def validate(self) -> str:
        check(self.reconciled is True and type(self.month) is str
              and re.fullmatch(r"(?!0000)[0-9]{4}-(0[1-9]|1[0-2])", self.month))
        check(all(type(row) is tuple and len(row) == 4 for row in (self.allocation, self.spent)))
        check(all(type(v) is int and 0 <= v <= 10**12 for v in (
            self.total, self.unit_milliwon, self.budget_milliwon, self.other, *self.allocation, *self.spent)))
        check(all(used <= cap <= maximum for used, cap, maximum in
                  zip(self.spent, self.allocation, (500, 30, 7, 2))))
        check(self.other + sum(self.allocation) <= self.total and self.unit_milliwon > 0
              and self.total * self.unit_milliwon <= self.budget_milliwon)
        return json.dumps(asdict(self), sort_keys=True)


# 판매 시험 전용 2건을 포함한 가상 배분과 비용이다.
SAMPLE = Plan("2026-12", 8, 1000, 8000, 1, (2, 1, 2, 2), (0, 0, 0, 0), True)


class Reservations:
    """One host's subset of an independently partitioned monthly ceiling."""

    @classmethod
    def fixture(cls, path: Path, host: str, plan: Plan) -> "Reservations":
        check(host in HOST_ROUTES)
        snapshot = plan.validate()
        path.touch(exist_ok=False)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE allocation(host TEXT, snapshot TEXT)")
            db.execute("INSERT INTO allocation VALUES(?,?)", (host, snapshot))
            db.execute("CREATE TABLE usage(route TEXT PRIMARY KEY, reserved INTEGER NOT NULL)")
            db.executemany("INSERT INTO usage VALUES(?,0)", [(r,) for r in HOST_ROUTES[host]])
            db.execute("""CREATE TABLE holds(route TEXT NOT NULL REFERENCES usage(route),
                       event TEXT NOT NULL PRIMARY KEY, units INTEGER NOT NULL,
                       CHECK(units = CASE WHEN route='TRIAL' THEN 2 ELSE 1 END))""")
        return cls(path, host, plan)

    def __init__(self, path: Path, host: str, plan: Plan) -> None:
        check(host in HOST_ROUTES and path.is_file() and not path.is_symlink())
        self.path, self.host, self.plan = path.resolve(), host, plan
        self.identity = self.path.stat()

    def _verify_file(self) -> None:
        check(self.path.is_file() and not self.path.is_symlink()
              and samestat(self.identity, self.path.stat()))

    def take(self, route: str, event: str, day: str) -> int:
        """Commit the entire event or fail closed. Each trial needs both units."""
        check(route in HOST_ROUTES[self.host] and type(event) is str and type(day) is str)
        check((self.host == "VPS" and re.fullmatch("[a-f0-9]{32}", event))
              or (self.host == "PC" and event == day)
              or (self.host == "TRIAL" and event == TRIAL_RELEASE))
        check(date.fromisoformat(day).isoformat() == day)
        self._verify_file()
        index = ROUTES.index(route)
        units = 2 if route == "TRIAL" else 1
        uri = self.path.as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True, timeout=2)) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            self._verify_file()
            check(db.execute("SELECT * FROM allocation").fetchall()
                  == [(self.host, self.plan.validate())])
            # 복원 중 한쪽 기록만 유실되면 남은 한도를 추정하지 않는다.
            rows = db.execute("""SELECT u.route,u.reserved,coalesce(sum(h.units),0)
                               FROM usage u LEFT JOIN holds h USING(route)
                               GROUP BY u.route,u.reserved""").fetchall()
            check(not db.execute("PRAGMA foreign_key_check(holds)").fetchone())
            check({r for r, _, _ in rows} == set(HOST_ROUTES[self.host]))
            check(all(type(n) is int and n == saved and n >= 0 for _, n, saved in rows))
            check(not db.execute("SELECT 1 FROM holds WHERE event=?", (event,)).fetchone())
            reserved = next(n for r, n, _ in rows if r == route)
            if day[:7] != self.plan.month or (
                    self.plan.spent[index] + reserved + units > self.plan.allocation[index]):
                raise NoCapacity("CANDIDATE_HOLD")
            check(db.execute("INSERT INTO holds VALUES(?,?,?)", (route, event, units)).rowcount == 1)
            check(db.execute("UPDATE usage SET reserved=reserved+? WHERE route=?",
                             (units, route)).rowcount == 1)
        self._verify_file()
        return units


class Metered:
    def __init__(self, bridge, book: Reservations, clock: Callable[[], float]) -> None:
        self.bridge, self.book, self.clock = bridge, book, clock
        self.route, self.binding, self.admin_pin = bridge.route, bridge.binding, bridge.admin_pin
        check(self.route in HOST_ROUTES["VPS"] and book.host == "VPS")

    def submit(self, kind: int, recipient: str, title: str, body: str,
               attempt: str, grouping: str) -> dict:
        day = datetime.fromtimestamp(self.clock(), KST).date().isoformat()
        return self.submit_claim(kind, recipient, title, body, attempt, grouping,
                                 day=day, deadline=monotonic() + 10)

    def submit_claim(self, kind: int, recipient: str, title: str, body: str,
                     attempt: str, grouping: str, *, day: str, deadline: float) -> dict:
        """Keep quota refusal separate from an ambiguous worker response."""
        if not monotonic() < deadline:
            return {"status": "REFUSED"}
        try:
            self.book.take(self.route, attempt, day)
        except NoCapacity:
            return {"status": "REFUSED"}
        # 대기 중 자정 또는 마감이 지나도 이미 반영한 예약은 돌려주지 않는다.
        now = datetime.fromtimestamp(self.clock(), KST)
        if (now.date().isoformat() != day or (now + WORKER_WINDOW).date() != now.date()
                or not monotonic() < deadline):
            return {"status": "REFUSED"}
        return self.bridge.submit(kind, recipient, title, body, attempt, grouping)

    def lookup(self, *args: object) -> dict:
        return self.bridge.lookup(*args)


def run_vps(root: Path, plan: Plan, timeout: str) -> dict:
    from offline_bridge import offline_bridge
    from test_vps import ADMIN, USER, PROBE_EVENT, SENDER, mime
    from vps import B2_OVERLAY, Relay, prepare_backup, wire
    from vps_backup import backup_reserver, notify_backup
    from vps_smtp import sha

    check(timeout == B2_OVERLAY["MAIL_SMTP_TIMEOUT"] == "45000")
    book = Reservations.fixture(root / "quota.sqlite", "VPS", plan)
    relays = {}

    def clock() -> float:
        return datetime(2026, 12, 19, 23, 40, tzinfo=KST).timestamp()

    for route in ROUTES[:2]:
        ledger = root / (route + ".sqlite")
        with closing(sqlite3.connect(ledger)) as db:
            db.executescript("""CREATE TABLE requests(fingerprint TEXT PRIMARY KEY, recipient TEXT NOT NULL,
                kind INTEGER NOT NULL, status TEXT NOT NULL, started INTEGER NOT NULL, month TEXT NOT NULL, day TEXT NOT NULL);
                CREATE TABLE result(id INTEGER PRIMARY KEY CHECK(id=1),event TEXT NOT NULL);""")
        bridge = Metered(offline_bridge(HERE / "dist", route, ADMIN), book, clock)
        relays[route] = Relay(ledger, route, sha(ADMIN), bridge, reconciled=True, clock=clock)
    prepare_backup(relays["B2"], relays["OPERATOR"])

    def smtp(route: str, kind: int, recipient: str, event: str) -> bool:
        server = SimpleNamespace()
        password = (b"x" if route == "B2" else b"y") * 43
        handler, endpoint = wire(server, relays[route], password,
                                 client_timeout_ms=int(timeout) if route == "B2" else 50000)
        check(endpoint == ("127.0.0.1", 19125 if route == "B2" else 19437))
        stream = (b"EHLO test\r\nAUTH PLAIN " + base64.b64encode(b"\0atstudio-app\0" + password)
                  + f"\r\nMAIL FROM:<{SENDER}>\r\nRCPT TO:<{recipient}>\r\nDATA\r\n".encode()
                  + mime(kind, recipient, event) + b".\r\nQUIT\r\n")
        answers = []
        handler.handle(SimpleNamespace(server=server, connection=SimpleNamespace(settimeout=lambda _: None),
                                       rfile=BytesIO(stream), answer=answers.append))
        return "250 Accepted" in answers

    check(smtp("B2", 1, USER, "member"))
    check(smtp("B2", 1, USER, "member"))
    check(smtp("OPERATOR", 26, ADMIN, PROBE_EVENT))
    check(not smtp("OPERATOR", 22, ADMIN, "backup"))
    with closing(sqlite3.connect(relays["OPERATOR"].ledger)) as db:
        check(db.execute("SELECT route FROM nhn_backup_owner").fetchall() == [("B2",)])
        check(db.execute("SELECT kind FROM requests").fetchall() == [(26,)])
    reserve = backup_reserver(root)
    for expected in ("SMTP_ACCEPTED", "RESERVED_HOLD"):
        result = notify_backup(relays["B2"], password=b"x" * 43, recipient=ADMIN,
                               window="backup", codes=["CAPTURE_FAILED"],
                               reserve_fn=reserve, timeout_ms=int(timeout))
        check(result == {"delivery": expected, "recipient_received": "UNVERIFIED"})
    with closing(sqlite3.connect(book.path)) as db:
        check(db.execute("SELECT route FROM holds ORDER BY route").fetchall() == [("B2",), ("B2",), ("OPERATOR",)])
    return {"member": "ACCEPTED", "probe": "ACCEPTED", "backupOwner": "B2", "reservations": 3}


def run_pc(root: Path, plan: Plan) -> dict:
    os.environ["LOCALAPPDATA"] = str(root)
    from offline_bridge import offline_bridge
    from pc_candidate import AlertHold, Approval, PcMail, monitor

    target = "ops@example.invalid"
    bridge = offline_bridge(HERE / "dist", "PC", admin=target)
    try:
        book = Reservations.fixture(root / "quota.sqlite", "PC", plan)
    except (RuntimeError, sqlite3.Error, ValueError, OSError):
        # 예산을 확인할 수 없어도 백업은 관측하고 필요시 로컬 경고를 남긴다.
        book = None
    public = {"test": True, "policy": monitor.POLICY}
    monitor.fresh(root / "exclusive.lock", b"0")

    def unavailable(*args: object) -> None:
        raise TimeoutError()

    def reserve(event: str, usage_day: str) -> int:
        return book.take("PC", event, usage_day) if book is not None else 0

    results = {}
    with monitor.locked(root):
        for day in monitor.DAYS[-2:]:
            now = monitor.timestamp(day, 23, 40)
            approval = Approval("PC", bridge.binding, bridge.admin_pin, day, 1,
                                day, True, monitor.POLICY)
            client = PcMail(root, bridge, approval, target, lambda: now)
            try:
                state = client.observe(public, unavailable, reserve=reserve)
                alert = client.alert_state(public)
            except AlertHold as held:
                state, alert = held.backup_state, "LOCAL_WARNING"
            results[day] = {"backup": state, "alert": alert}
    return results


if __name__ == "__main__":
    check(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and len(sys.argv) == 1)
    sys.path.insert(0, str(HERE))
    host = (HERE / "host").read_text("ascii")
    check(host in ("VPS", "PC"))
    with TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        if host == "PC":
            result = run_pc(root, SAMPLE)
        else:
            result = run_vps(root, SAMPLE, (HERE / "MAIL_SMTP_TIMEOUT").read_text("ascii"))
        print(json.dumps(result, sort_keys=True))
        if any(isinstance(v, dict) and v.get("alert") == "LOCAL_WARNING" for v in result.values()):
            sys.exit(2)
