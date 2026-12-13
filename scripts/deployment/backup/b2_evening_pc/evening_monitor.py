"""Finite evening monitor with one durable transaction per observation."""

from datetime import date
import hmac
import sqlite3

from _evening_base import Enrollment, Get, Monitor as BaseMonitor, Submit, _SIGNED, _SLOT
from backup_protocol import GateError, digest, encoded, require


class Monitor(BaseMonitor):
    """Retain the reviewed packet and calendar checks. Never enroll on an ordinary disk poll."""

    def __init__(self, first: date, enrollment: Enrollment, db: sqlite3.Connection,
                 get: Get, *, submit: Submit | None = None, initialize: bool = False) -> None:
        self._initialize = initialize
        super().__init__(first, enrollment, db, get, submit=submit)

    def _bind(self) -> None:
        db = self._db
        existing = self._existing_store()
        db.execute("PRAGMA synchronous=FULL")
        if existing:
            require(self._initialize is False, "B2E_ENROLLMENT")
            self._check_binding()
            return
        persistent = db.execute("PRAGMA database_list").fetchone()[2]
        require(not persistent or self._initialize is True, "B2E_ENROLLMENT")
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE observations(day TEXT PRIMARY KEY,status TEXT NOT NULL,"
                       "checked_at INTEGER NOT NULL,polls INTEGER NOT NULL)")
            db.execute("CREATE TABLE alerts(day TEXT PRIMARY KEY,status TEXT NOT NULL,"
                       "reason TEXT NOT NULL)")
            db.execute("CREATE TABLE b2_binding(policy TEXT PRIMARY KEY,tag BLOB NOT NULL)")
            db.execute("CREATE TABLE receipts(name TEXT PRIMARY KEY,record BLOB NOT NULL)")
            db.execute("INSERT INTO b2_binding VALUES(?,?)", (self.policy, self._tag()))

    def _tag(self) -> bytes:
        """Bind the ordered claims and records to this key, including exhausted polls."""
        db = self._db
        records = [(name, digest(raw)) for name, raw in
                   db.execute("SELECT name,record FROM receipts ORDER BY name")]
        journal = [self.policy, db.execute("SELECT * FROM observations ORDER BY day").fetchall(),
                   db.execute("SELECT * FROM alerts ORDER BY day").fetchall(), records]
        return hmac.digest(self._key, b"ATS-B2E-PC-JOURNAL-V2\0" + encoded(journal), "sha256")

    def _seal(self) -> None:
        require(self._db.in_transaction and self._db.execute(
            "UPDATE b2_binding SET tag=? WHERE policy=?", (self._tag(), self.policy)
        ).rowcount == 1, "B2_BINDING")

    def _classify(self, day: date, code: int, raw: bytes, now: float) -> str:
        if code == 404:
            return "MISSING_RECEIPT"
        if code != 200:
            return "TRANSPORT_UNKNOWN"
        try:
            status, snapshot = self._packet(raw, day, now)
            require(snapshot not in self._seen, "B2_REPEATED_SNAPSHOT")
            return status
        except (GateError, ValueError, KeyError, TypeError, OverflowError):
            return "INVALID_RECEIPT"

    def _record(self, day: date, response: tuple[int, bytes], now: float, prior: bytes) -> str:
        db, label = self._db, str(day)
        # Fetch outside SQLite. Reject a changed journal before consuming this result.
        status = self._classify(day, *response, now)
        with db:
            db.execute("BEGIN IMMEDIATE")
            self._check_binding()
            require(hmac.compare_digest(prior, self._tag()), "B2E_JOURNAL_CHANGED")
            if status in _SIGNED:
                db.execute("INSERT INTO receipts VALUES(?,?)", (_SLOT + label, response[1]))
            db.execute("INSERT INTO observations VALUES(?,?,?,1) ON CONFLICT(day) DO UPDATE SET "
                       "status=excluded.status, checked_at=excluded.checked_at, polls=polls+1",
                       (label, status, int(now)))
            claimed = False
            if status in self._pc.ERROR_CODES:
                state = "LOCAL_ONLY" if self._submit is None else "SUBMISSION_UNCERTAIN"
                claimed = db.execute("INSERT INTO alerts VALUES(?,?,?) ON CONFLICT(day) DO NOTHING",
                                     (label, state, status)).rowcount == 1
            self._seal()
        if claimed and self._submit is not None:
            self._submit_once(label, status)
        return status

    def _submit_once(self, label: str, status: str) -> None:
        """The claim already committed with the observation, including on a process exit."""
        try:
            accepted = self._submit(self.policy, label, status)
        except Exception:
            return
        if accepted is True:
            with self._db as db:
                db.execute("BEGIN IMMEDIATE")
                self._check_binding()
                require(db.execute("UPDATE alerts SET status='ACCEPTED' WHERE day=? "
                                   "AND status='SUBMISSION_UNCERTAIN' AND reason=?",
                                   (label, status)).rowcount == 1, "B2E_CLAIM")
                self._seal()

    def poll(self, now: float) -> list[tuple[str, str]]:
        """Catch up missed checks, retaining the original grace, retry and stop rules."""
        require(type(now) in (int, float) and 0 <= now < 253402300800, "B2_CLOCK")
        rows, _ = self._review(now)
        pending = {day: status not in _SIGNED and count < 8 and now >= checked + 3600
                   for day, status, checked, count in rows}
        due = [day for day in self.days if now >= self.window(day)[1] + self._pc.GRACE
               and pending.get(str(day), True)]
        if not due:
            return []
        prior = self._tag()
        healthy = self.get("probe") == (200, b"ATSMON1\n")
        results = []
        for day in due:
            response = self.get(f"{day}.json") if healthy else (0, b"")
            results.append((str(day), self._record(day, response, now, prior)))
            self._review(now)
            prior = self._tag()
        return results
