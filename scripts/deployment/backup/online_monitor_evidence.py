"""Local evidence adapter for online capture and a Windows receipt journal. No transports."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import uuid

from backup_protocol import digest, encoded, exact_id, require, timestamp
from status_transfer import clean_state, receive, token, verify_artifact


def released_capture(state):
    """Pass a trusted, canonical online-state read after the native RELEASED reply."""
    require(isinstance(state, dict) and state.get("version") == 1 and
            state.get("stage") == "COMPLETE", "ONLINE_RELEASE_REQUIRED")
    good = state.get("last_good")
    require(isinstance(good, dict) and good.get("version") == 1 and
            good.get("protocol") == "ats-online-v1" and good.get("status") == "VERIFIED" and
            good.get("restore_verified") is False and
            all(good.get(k) is True for k in ("content_verified", "inventory_verified", "helpers_ended")),
            "ONLINE_VERIFIED_RECEIPT_REQUIRED")
    require(state.get("receipt_sha256") == digest(encoded(good)), "ONLINE_RECEIPT_BINDING")
    capture = good.get("capture_id")
    try:
        canonical = str(uuid.UUID(capture))
    except (TypeError, ValueError, AttributeError):
        canonical = None
    require(bool(canonical) and canonical == capture == state.get("capture_id") and
            canonical.replace("-", "") == good.get("run_id") == state.get("run_id"), "ONLINE_RUN_BINDING")
    exact_id(good.get("repository_id"))
    for field in ("snapshot_id", "manifest_sha256", "dump_sha256"):
        require(exact_id(good.get(field)) == state.get(field), "ONLINE_CONTENT_BINDING")
    exact_id(good.get("content_manifest_sha256"))
    captured = good.get("captured_at")
    require(timestamp(captured) <= timestamp(good.get("verified_at")) <= timestamp(state.get("updated_at")),
            "ONLINE_TIME_ORDER")
    return clean_state({"attempt": {"stage": "COMPLETE", "maintenance": False},
                        "last_good": {"snapshot_id": good["snapshot_id"], "captured_at": captured}})


class ReceiptJournal:
    """Open DB connection must belong to the private monitor principal. The HMAC key stays in memory."""
    def __init__(self, connection, secret, namespace=None):
        self.db = connection
        self.secret = secret
        self.slot = "accepted-record" if namespace is None else "accepted-record-" + token(namespace)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS receipts (name TEXT PRIMARY KEY, record BLOB NOT NULL)")

    @contextmanager
    def lock(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def read(self, name, missing=False):
        if name == "auth-key":
            return self.secret
        require(name == "accepted-record", "MONITOR_RECORD")
        row = self.db.execute("SELECT record FROM receipts WHERE name=?", (self.slot,)).fetchone()
        require(row is not None or missing, "MISSING_RECORD")
        return row[0] if row else None

    def write(self, name, data):
        require(self.db.in_transaction and name == "accepted-record", "MONITOR_RECORD")
        self.db.execute("INSERT OR REPLACE INTO receipts(name,record) VALUES (?,?)", (self.slot, data))

    def accept(self, data, source, target, now):
        return receive(self, data, "auth-key", token(source), token(target), now)

    def last(self, source, target, now):
        data = self.read("accepted-record", missing=True)
        return verify_artifact(data, self.secret, token(source), token(target), now) if data else None


def elapsed_windows(previous_poll, now, start_hhmm, window_seconds):
    """Enumerate daily deadlines passed since the last poll, including gaps while the PC was off."""
    start_time = datetime.strptime(start_hhmm, "%H:%M").time()
    require(start_time.strftime("%H:%M") == start_hhmm and 60 <= window_seconds <= 1800,
            "MONITOR_WINDOW")
    require(0 <= now - previous_poll <= 31 * 86400, "MONITOR_GAP_NEEDS_RECONCILIATION")
    kst = timezone(timedelta(hours=9))
    day = datetime.fromtimestamp(previous_poll - window_seconds, kst).date()
    last = datetime.fromtimestamp(now, kst).date()
    rows = []
    while day <= last:
        start = datetime.combine(day, start_time, tzinfo=kst).timestamp()
        end = start + window_seconds
        if previous_poll < end <= now:
            rows.append((day.isoformat(), start, end))
        day += timedelta(days=1)
    return rows
