"""Date-scoped Ed25519 witness handoff. No key, live transport or activation."""

from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
import re
import sqlite3
from typing import Callable

from backup_protocol import GateError, digest, encoded, exact_id, require, timestamp
from backup_runtime import checked_path, create_bytes
from daily_receipt import KST
from scheduled_dispatch import read, sync_dir
from status_transfer import decode

Pair = tuple[bytes, bytes]
Verify = Callable[[str, bytes, bytes], bool]
Read = Callable[[date], Pair | None]
Clock = Callable[[], float]


@dataclass(frozen=True)
class Policy:
    """Independently approved bindings shared by signer and recipient."""

    first: date
    approval_ref: str
    repository_id: str
    machine_sha256: str
    witness_public_key_sha256: str

    def __post_init__(self) -> None:
        require(type(self.first) is date and
                date(2026, 12, 13) <= self.first <= date.max - timedelta(days=6), "FIRST_DAY")
        match = re.fullmatch(r"REQ-([0-9]{8})-ATS-([0-9]{3})/WI-([0-9]{8})-ATS-([0-9]{3})",
                             self.approval_ref) if type(self.approval_ref) is str else None
        require(match and int(match[2]) and int(match[4]), "B2E_REFERENCE")
        try:
            req, wi = (datetime.strptime(match[i], "%Y%m%d").date() for i in (1, 3))
        except ValueError:
            raise GateError("B2E_REFERENCE") from None
        require(date(2026, 12, 13) <= req <= wi <= self.first, "B2E_REFERENCE")
        for value in (self.repository_id, self.machine_sha256, self.witness_public_key_sha256):
            exact_id(value)

    @property
    def name(self) -> str:
        return f"ats-b2e-{self.first:%Y%m%d}"

    def index(self, day: date) -> int:
        require(type(day) is date and 0 <= (day - self.first).days < 7, "B2E_DAY")
        return (day - self.first).days

    def verify(self, day: date, pair: Pair, signature: Verify, now: float) -> str:
        """Check exact metadata, signature and same-day issuance before delivery."""
        self.index(day)
        require(type(pair) is tuple and len(pair) == 2 and all(type(v) is bytes for v in pair)
                and 0 < len(pair[0]) <= 4096 and len(pair[1]) == 64, "B2E_PAIR")
        data, sig = pair
        doc = decode(data)
        issued = timestamp(doc.get("issued_at"))
        start = datetime.combine(day, time(23), KST).timestamp()
        require(start - 540 <= issued <= now < start, "B2E_STALE")
        expected = dict(version=1, day=str(day), policy_id=self.name,
                        issued_at=datetime.fromtimestamp(issued, timezone.utc).isoformat(),
                        approval_ref=self.approval_ref, repository_id=self.repository_id,
                        machine_sha256=self.machine_sha256,
                        witness_public_key_sha256=self.witness_public_key_sha256,
                        ledger_sha256=exact_id(doc.get("ledger_sha256")),
                        erasure_head=exact_id(doc.get("erasure_head")))
        require(data == encoded(expected) and
                signature(self.witness_public_key_sha256, data, sig) is True, "B2E_SIGNATURE")
        return digest(data + sig)


class ProtectedStore:
    """Recipient-side endpoint for an explicitly supplied private Linux directory."""

    def __init__(self, folder: Path, policy: Policy, verify: Verify, clock: Clock) -> None:
        self.folder, self.policy, self.verify, self.clock = folder, policy, verify, clock

    def _paths(self, day: date) -> tuple[Path, Path]:
        self.policy.index(day)
        root = checked_path(self.folder, private=True)
        require(root.is_dir() and root.name == "witnesses", "B2E_DESTINATION")
        return root / f"{day}.json", root / f"{day}.json.sig"

    def read(self, day: date) -> Pair | None:
        """Reject a partial publication. Never repair or overwrite earlier material."""
        msg, sig = self._paths(day)
        if not any(p.exists() or p.is_symlink() for p in (msg, sig)):
            return None
        require(all(p.is_file() and not p.is_symlink() for p in (msg, sig)), "B2E_PARTIAL")
        return read(checked_path(msg, private=True), 4096), read(checked_path(sig, private=True), 64)

    def deposit(self, day: date, pair: Pair) -> None:
        """Publish the signature last. Interrupted writes are retained for review."""
        self.policy.verify(day, pair, self.verify, self.clock())
        require(self.read(day) is None, "B2E_OCCUPIED")
        msg, sig = self._paths(day)
        create_bytes(msg, pair[0])
        sync_dir(self.folder)
        require(read(checked_path(msg, private=True), 4096) == pair[0], "B2E_MESSAGE_DRIFT")
        self.policy.verify(day, pair, self.verify, self.clock())
        create_bytes(sig, pair[1])
        sync_dir(self.folder)
        require(self.read(day) == pair, "B2E_DESTINATION_DRIFT")


class Handoff:
    """Claim once before invoking the isolated signer. Transfer only the signed pair."""

    def __init__(self, policy: Policy, db: sqlite3.Connection, *, clock: Clock,
                 issue: Callable[[date], Pair], verify: Verify,
                 deposit: Callable[[date, Pair], None], readback: Read,
                 initialize: bool = False) -> None:
        self.policy, self.db, self.clock = policy, db, clock
        self.issue, self.verify, self.deposit, self.readback = issue, verify, deposit, readback
        self.binding = digest(encoded(dict(asdict(policy), first=str(policy.first))))
        persistent = self._store()
        tables = set(db.execute("SELECT type,name FROM sqlite_master WHERE type!='index'"))
        if tables:
            require(initialize is False and tables == {("table", "b2e_handoff"),
                                                       ("table", "b2e_identity")}, "B2E_FOREIGN_DB")
        else:
            require(not persistent or initialize is True, "B2E_ENROLLMENT")
            with db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE b2e_identity (binding TEXT PRIMARY KEY)")
                db.execute("INSERT INTO b2e_identity VALUES(?)", (self.binding,))
                db.execute("CREATE TABLE b2e_handoff (day TEXT PRIMARY KEY, binding TEXT NOT NULL,"
                           "status TEXT NOT NULL, commitment TEXT)")
        self._check_identity()

    def _check_identity(self) -> None:
        require(self.db.execute("SELECT binding FROM b2e_identity").fetchall() == [(self.binding,)],
                "B2E_IDENTITY")

    def _store(self) -> bool:
        db = self.db
        require(not db.in_transaction and getattr(db, "autocommit", None) is not True,
                "B2E_TRANSACTION")
        stores = db.execute("PRAGMA database_list").fetchall()
        require(len(stores) == 1 and stores[0][1] == "main", "B2E_DB")
        if stores[0][2]:
            p = Path(stores[0][2])
            require(p.parent.name == f"b2-evening-monitor-{self.policy.first:%Y%m%d}"
                    and p.name == "handoff.sqlite" and p.resolve() == p and p.stat().st_nlink == 1,
                    "B2E_DB")
        db.execute("PRAGMA synchronous=FULL")
        return bool(stores[0][2])

    def _window(self, day: date) -> float:
        now = self.clock()
        start = datetime.combine(day, time(23), KST).timestamp()
        require(start - 540 <= now < start, "B2E_DELIVERY_WINDOW")
        return now

    def deliver(self, day: date) -> str:
        """Hold on any consumed claim, gap, uncertain response or elapsed deadline."""
        index = self.policy.index(day)
        self._store()
        self._window(day)
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self._check_identity()
            rows = self.db.execute("SELECT * FROM b2e_handoff ORDER BY day").fetchall()
            require(len(rows) == index and all(
                label == str(self.policy.first + timedelta(days=i)) and pin == self.binding
                and status == "DELIVERED" and exact_id(commitment)
                for i, (label, pin, status, commitment) in enumerate(rows)), "B2E_HISTORY")
            self.db.execute("INSERT INTO b2e_handoff VALUES(?,?,'ISSUANCE_UNCERTAIN',NULL)",
                            (str(day), self.binding))
        try:
            require(self.readback(day) is None, "B2E_OCCUPIED")
            self._window(day)
            pair = self.issue(day)
            commitment = self.policy.verify(day, pair, self.verify, self._window(day))
            with self.db:
                self.db.execute("UPDATE b2e_handoff SET status='DELIVERY_UNCERTAIN',commitment=? "
                                "WHERE day=?", (commitment, str(day)))
            self._window(day)
            self.deposit(day, pair)
            require(self.readback(day) == pair, "B2E_READBACK")
            self._window(day)
        except Exception:
            raise GateError("B2E_HANDOFF_HOLD") from None
        with self.db:
            self.db.execute("UPDATE b2e_handoff SET status='DELIVERED' WHERE day=?", (str(day),))
        return "DELIVERED"

    def compare(self, day: date) -> str:
        """Read-only reconciliation preserves an uncertain claim, even on a match."""
        self.policy.index(day)
        self._store()
        self._check_identity()
        row = self.db.execute("SELECT status,commitment FROM b2e_handoff WHERE day=? AND binding=?",
                              (str(day), self.binding)).fetchone()
        require(row and row[0] in ("DELIVERY_UNCERTAIN", "DELIVERED"), "B2E_NO_COMMITMENT")
        try:
            pair = self.readback(day)
            require(type(pair) is tuple and len(pair) == 2 and len(pair[1]) == 64 and
                    digest(pair[0] + pair[1]) == row[1], "B2E_READBACK")
        except Exception:
            raise GateError("B2E_COMPARISON_HOLD") from None
        return row[0]
