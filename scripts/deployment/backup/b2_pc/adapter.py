"""Finite B2 PC observation. No enrollment, scheduler, network or sender defaults."""

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
import hmac
from pathlib import Path
import sqlite3
from typing import Callable

from backup_protocol import require, timestamp
from daily_receipt import KST, TARGET
import daily_windows
from online_monitor_evidence import ReceiptJournal
from status_transfer import verify_artifact

Get = Callable[[str], tuple[int, bytes]]
Submit = Callable[[str, str, str], bool]
_SLOT = "accepted-record-"
_TABLES = {"b2_binding", "receipts", "observations", "alerts"}
_DELIVERY = {"LOCAL_ONLY", "SUBMISSION_UNCERTAIN", "ACCEPTED"}
_SIGNED = {"VERIFIED", "BACKUP_FAILED"}


@dataclass(frozen=True)
class Enrollment:
    """Policy and 32-byte verification key supplied by the B2 credential owner."""

    policy: str
    key: bytes = field(repr=False)


class Monitor:
    """Bind the existing poll loop to one independent seven-day B2 calendar.

    Args:
        first: Independently selected first KST date.
        enrollment: Fresh policy-specific B2 key, never read from the pilot.
        db: Caller-owned, single-writer private SQLite connection.
        get: Authenticated bounded GET callback accepting only exact origin paths.
        submit: Optional separately authorized callback for policy, day and reason.
    """

    def __init__(self, first: date, enrollment: Enrollment, db: sqlite3.Connection,
                 get: Get, *, submit: Submit | None = None) -> None:
        require(type(first) is date and
                date(2026, 12, 13) <= first <= date.max - timedelta(days=6), "FIRST_DAY")
        self.days = tuple(first + timedelta(days=i) for i in range(7))
        self.policy = f"ats-pilot-{first:%Y%m%d}"
        self.prefix = f"/.well-known/atstudio-backup-pilot/{self.policy}/"
        self.private_folder = f"daily-monitor-{first:%Y%m%d}"
        require(type(enrollment) is Enrollment and type(enrollment.policy) is str
                and enrollment.policy == self.policy
                and type(enrollment.key) is bytes and len(enrollment.key) == 32, "B2_ENROLLMENT")
        require(callable(get) and (submit is None or callable(submit)), "B2_DEPENDENCIES")
        self._key = enrollment.key
        self._get, self._submit, self._db = get, submit, db
        self._dates = {str(day): day for day in self.days}
        self._names = {"probe", *(f"{day}.json" for day in self.days)}
        self._seen: set[str] = set()

        # 날짜별 독립 모듈에서 기존 poll과 finished를 그대로 사용한다.
        pc = daily_windows.load_file("b2_poller", Path(daily_windows.__file__))
        require(pc.GRACE == 300 and pc.TARGET == "windows-pilot", "POLL_CONTRACT")
        pc.POLICY, pc.DAYS, pc.PREFIX = self.policy, self.days, self.prefix
        pc.window, pc.evaluate = self.window, self._evaluate
        self._pc = pc
        self._bind()

    def window(self, day: date) -> tuple[float, float]:
        """Return the KST start and publication deadline as Unix seconds."""
        require(day in self.days, "B2_DAY")
        start = datetime.combine(day, time(3), KST).timestamp()
        return start, start + 1800

    def _existing_store(self) -> bool:
        """Check the connection before DDL, claims or reading any stored evidence."""
        db = self._db
        require(not db.in_transaction and getattr(db, "autocommit", None) is not True,
                "B2_TRANSACTION_MODE")
        stores = db.execute("PRAGMA database_list").fetchall()
        require(len(stores) == 1 and stores[0][1] == "main", "B2_PRIVATE_DB")
        if stores[0][2]:
            path = Path(stores[0][2])
            require(path.name == "monitor.sqlite" and path.parent.name == self.private_folder
                    and path.resolve() == path and path.stat().st_nlink == 1, "B2_PRIVATE_DB")
        objects = db.execute("SELECT type,name FROM sqlite_master WHERE type!='index'").fetchall()
        require(not objects or set(objects) == {("table", name) for name in _TABLES},
                "B2_FOREIGN_STORE")
        return bool(objects)

    def _bind(self) -> None:
        """Refuse an unrelated database before issuing any DDL or data writes."""
        db = self._db
        if self._existing_store():
            self._check_binding()
            return
        self._pc.schema(db)
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE b2_binding(policy TEXT PRIMARY KEY, tag BLOB NOT NULL)")
            db.execute("INSERT INTO b2_binding VALUES(?,?)", (self.policy, self._tag()))
            db.execute("CREATE TABLE receipts(name TEXT PRIMARY KEY, record BLOB NOT NULL)")

    def _tag(self) -> bytes:
        return hmac.digest(self._key, b"ATS-B2-PC-V1\0" + self.policy.encode("ascii"), "sha256")

    def _check_binding(self) -> None:
        rows = self._db.execute("SELECT policy,tag FROM b2_binding").fetchall()
        require(len(rows) == 1 and rows[0][0] == self.policy and type(rows[0][1]) is bytes
                and hmac.compare_digest(rows[0][1], self._tag()), "B2_BINDING")

    def get(self, name: str) -> tuple[int, bytes]:
        """Adapt a valid B2 probe only inside the poll loop, never on the wire."""
        require(name in self._names, "B2_ROUTE")
        try:
            code, raw = self._get(self.prefix + name)
        except Exception:
            return 0, b""
        if type(code) is not int or type(raw) is not bytes:
            return 0, b""
        if name == "probe":
            expected = f"ATSMON2 {self.policy}\n".encode("ascii")
            return (200, b"ATSMON1\n") if (code, raw) == (200, expected) else (0, b"")
        return code, raw

    def _packet(self, raw: bytes, day: date, now: float) -> tuple[str, str | None]:
        payload = verify_artifact(raw, self._key, self.policy, TARGET, now)
        start, deadline = self.window(day)
        require(payload["sequence"] == self.days.index(day) + 1
                and start <= timestamp(payload["exported_at"]) <= deadline, "B2_PUBLICATION")
        state = payload["state"]
        if payload["dispatch_code"] == "DISPATCH_FAILED":
            require(state == {"attempt": {"stage": "FAILED", "maintenance": False}},
                    "B2_FAILURE")
            return "BACKUP_FAILED", None
        good = state.get("last_good")
        require(payload["dispatch_code"] is None
                and state["attempt"] == {"stage": "COMPLETE", "maintenance": False}
                and good and start <= timestamp(good["captured_at"]) < start + 1740, "B2_CAPTURE")
        return "VERIFIED", good["snapshot_id"]

    def _evaluate(self, db: sqlite3.Connection, raw: bytes, day: date, secret: bytes,
                  now: float) -> str:
        status, snapshot = self._packet(raw, day, now)
        require(snapshot not in self._seen, "B2_REPEATED_SNAPSHOT")
        ReceiptJournal(db, secret, namespace=str(day)).accept(raw, self.policy, TARGET, now)
        if snapshot:
            self._seen.add(snapshot)
        return status

    def _alert(self, db: sqlite3.Connection, day: str, reason: str, test: bool) -> None:
        require(not test and day in self._dates and reason in self._pc.ERROR_CODES, "B2_EVENT")
        state = "LOCAL_ONLY" if self._submit is None else "SUBMISSION_UNCERTAIN"
        with db:
            claimed = db.execute("INSERT OR IGNORE INTO alerts VALUES(?,?,?)",
                                 (day, state, reason)).rowcount
        if not claimed or self._submit is None:
            return
        try:
            accepted = self._submit(self.policy, day, reason)
        except Exception:
            return
        if accepted is True:
            with db:
                db.execute("UPDATE alerts SET status='ACCEPTED' WHERE day=?", (day,))

    def _review(self, now: float | None = None) -> tuple[list, list]:
        """Recheck stored signed bytes and require complete, consistent journal rows."""
        require(self._existing_store(), "B2_STORE_MISSING")
        self._check_binding()
        db = self._db
        rows = db.execute("SELECT day,status,checked_at,polls FROM observations ORDER BY day")
        observations = rows.fetchall()
        alerts = db.execute("SELECT day,status,reason FROM alerts ORDER BY day").fetchall()
        events = {day for day, _, _ in alerts}
        require(events <= {row[0] for row in observations} and all(
            s in _DELIVERY and r in self._pc.ERROR_CODES for _, s, r in alerts), "B2_EVENT")
        records = dict(db.execute("SELECT name,record FROM receipts"))
        self._seen.clear()
        for label, status, checked, count in observations:
            require(label in self._dates and type(count) is int and 1 <= count <= 8
                    and type(checked) is int and (now is None or checked <= now)
                    and checked >= self.window(self._dates[label])[1] + self._pc.GRACE
                    and (status == "VERIFIED" or
                         (status in self._pc.ERROR_CODES and label in events)), "B2_OBSERVATION")
            if status in _SIGNED:
                raw = records.pop(_SLOT + label, None)
                signed, snapshot = self._packet(raw, self._dates[label], checked)
                require(signed == status and snapshot not in self._seen, "B2_SIGNED_RECORD")
                if snapshot:
                    self._seen.add(snapshot)
        require(not records, "B2_ORPHAN_RECEIPT")
        return observations, alerts

    def poll(self, now: float) -> list[tuple[str, str]]:
        """Observe eligible days once, respecting retry and terminal boundaries."""
        require(type(now) in (int, float) and 0 <= now < 253402300800, "B2_CLOCK")
        self._review(now)
        results = self._pc.poll(self._db, self, self._key, now, self._alert)
        self._review(now)
        return results

    def verify_received(self, day: date, raw: bytes) -> str:
        """Compare independent bytes with one accepted slot without making a new claim."""
        require(day in self.days and type(raw) is bytes, "B2_RECEIPT_INPUT")
        rows, _ = self._review()
        slot = self._db.execute("SELECT record FROM receipts WHERE name=?",
                                (_SLOT + str(day),)).fetchone()
        require(slot is not None, "B2_NO_RECEIPT")
        require(hmac.compare_digest(slot[0], raw), "B2_RECEIPT_CONFLICT")
        return next(status for label, status, _, _ in rows if label == str(day))

    def finished(self) -> bool:
        """Return terminality only. Failed or exhausted days can also be terminal."""
        self._review()
        return self._pc.finished(self._db)

    def summary(self) -> dict:
        """Return redacted observations and alert claims, never receipt contents."""
        rows, alerts = self._review()
        verified = sum(status == "VERIFIED" for _, status, _, _ in rows)
        return dict(policy=self.policy, finished=self._pc.finished(self._db), verified=verified,
                    hold=verified != 7 or any(state != "ACCEPTED" for _, state, _ in alerts),
                    days=[(day, status, count) for day, status, _, count in rows],
                    alerts=alerts)
