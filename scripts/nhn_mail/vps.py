"""Local VPS relay candidates. No socket or service startup."""
import re
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from os.path import samestat
from time import monotonic

from nhn_bridge import Bridge
from vps_smtp import BILLING_TYPES, RESET, SMTP, Refusal, parse_message, require, sha, validate


KST = timezone(timedelta(hours=9))
PORT = {"B2": 19125, "OPERATOR": 19437}
LIMITS = {"B2": (500, 15, 5), "OPERATOR": (30, 4, 60)}
KINDS = {"B2": {1, 3, *range(10, 25)}, "OPERATOR": {22, 26}}
PIN = re.compile("[a-f0-9]{64}")
ADDRESS = re.compile(r"[a-zA-Z0-9._%+-]{1,64}@(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")
PROBE = sha("billing|" + sha("WI007/operator-connectivity/v1"))
B2_OVERLAY = {"MAIL_SMTP_TIMEOUT": "45000"}
ADMISSION_SECONDS = 10
SQL_BUSY_SECONDS = 2


def wire(server, relay, password, *, client_timeout_ms):
    """Configure an inert server object. Return the handler and intended endpoint."""
    # 선점과 한도 확인 10초, 작업자 20초, 나머지 15초는 결과 저장과 응답용이다.
    require(type(client_timeout_ms) is int and client_timeout_ms >= 45000, "CLIENT_TIMEOUT")
    require(type(password) is bytes and re.fullmatch(rb"[a-zA-Z0-9_-]{43}", password), "LOCAL_AUTH_CONFIGURATION")
    server.password, server.relay = password, relay
    return SMTP, ("127.0.0.1", PORT[relay.route])


def mailbox(recipient):
    local, separator, domain = recipient.rpartition("@")
    return local + separator + domain.lower()


def prepare_backup(owner, peer):
    """One offline cutover decision with both old writers stopped and histories reconciled.

    Pin a single writer in both ledgers and carry the other route's accepted
    fingerprints over for ACK only. Neither runtime needs access to its peer.
    """
    require({owner.route, peer.route} == set(PORT) and owner.uri != peer.uri, "ROUTE_REFUSED")
    with owner.write(peer=peer) as db:
        for name in ("main", "peer"):
            db.execute(f"INSERT OR IGNORE INTO {name}.nhn_backup_owner VALUES(1,?)", (owner.route,))
            pinned = db.execute(f"SELECT route FROM {name}.nhn_backup_owner WHERE id=1").fetchone()
            require(pinned and pinned[0] == owner.route, "BACKUP_OWNER")
        require(not db.execute("""SELECT 1 FROM peer.requests LEFT JOIN peer.nhn_attempt USING(fingerprint)
                                WHERE kind=22 AND (status!='accepted' OR mail_status IN ('SST3','SST7')
                                OR (submission IS NOT NULL AND submission!='accepted' AND mail_status IS NOT 'SST2'))
                                LIMIT 1""").fetchone(),
                "RECONCILIATION_REQUIRED")
        require(not db.execute("""SELECT 1 FROM main.requests JOIN peer.requests USING(fingerprint)
                                WHERE main.requests.kind=22 OR peer.requests.kind=22 LIMIT 1""").fetchone(),
                "RECONCILIATION_REQUIRED")
        db.execute("""INSERT OR IGNORE INTO main.nhn_backup_history
                      SELECT fingerprint,recipient FROM peer.requests WHERE kind=22""")
        require(db.execute("SELECT count(*) FROM main.nhn_backup_history").fetchone()[0] ==
                db.execute("SELECT count(*) FROM peer.requests WHERE kind=22").fetchone()[0],
                "RECONCILIATION_REQUIRED")
        require(not db.execute("""SELECT 1 FROM main.nhn_backup_history h
                      LEFT JOIN peer.requests p ON h.fingerprint=p.fingerprint
                      WHERE p.kind IS NOT 22 OR p.recipient IS NOT h.recipient LIMIT 1""").fetchone(),
                "RECONCILIATION_REQUIRED")


def identifiers(reply):
    rid, seq = reply.get("requestId"), reply.get("mailSeq")
    require(type(rid) is str and re.fullmatch("[A-Za-z0-9_-]{1,128}", rid)
            and ("mailSeq" not in reply or type(seq) is int and 0 <= seq < 2**63), "RESULT_INVALID")
    return rid, seq


def outcome(reply):
    if reply == {"status": "REJECTED"} or reply == {"status": "REFUSED"}:
        return reply["status"].lower(), None, None, None
    if type(reply) is dict and set(reply) == {"status", "requestId"} and reply["status"] == "UNKNOWN":
        return "unknown", identifiers(reply)[0], None, None
    if (type(reply) is dict and set(reply) <= {"status", "requestId", "mailSeq", "resultCode"}
            and reply.get("status") == "ACCEPTED"):
        rid, seq = identifiers(reply)
        code = reply.get("resultCode")
        require(type(code) is int and code == 0, "RESULT_INVALID")
        return "accepted", rid, seq, code
    return "unknown", None, None, None


class Relay:
    def __init__(self, ledger, route, admin_hash, bridge: Bridge, *, reconciled=False, clock=time.time):
        require(reconciled is True and ledger.is_file() and not ledger.is_symlink(), "RESTORE_HOLD")
        require(route in PORT and PIN.fullmatch(admin_hash) and route == bridge.route
                and admin_hash == bridge.admin_pin and PIN.fullmatch(bridge.binding), "ROUTE_REFUSED")
        self.uri = ledger.resolve().as_uri() + "?mode=rw"
        self.ledger, self.identity = ledger, ledger.stat()
        self.route, self.admin_hash, self.clock = route, admin_hash, clock
        self.bridge, self.binding = bridge, bridge.binding
        with self.write(initial=True) as db:
            # Never create a new legacy ledger or reset its counters.
            db.execute("SELECT fingerprint,recipient,kind,status,started,month,day FROM requests LIMIT 0")
            db.execute("SELECT id,event FROM result LIMIT 0")
            present = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name GLOB 'nhn_*'")}
            old = {"nhn_route", "nhn_attempt"}
            require(not present or present == old or
                    present == old | {"nhn_backup_owner", "nhn_backup_history", "nhn_review"}, "RESTORE_HOLD")
            mismatch = "kind NOT IN (22,26)" if route == "OPERATOR" else "kind=26"
            require(not db.execute(f"SELECT 1 FROM requests WHERE {mismatch} LIMIT 1").fetchone(),
                    "ROUTE_REFUSED")
            db.execute("CREATE TABLE IF NOT EXISTS nhn_route (id INTEGER PRIMARY KEY CHECK(id=1), route TEXT NOT NULL)")
            if not present:
                db.execute("INSERT INTO nhn_route VALUES (1,?)", (route,))
            self.marker(db)
            db.execute("""CREATE TABLE IF NOT EXISTS nhn_attempt (
                fingerprint TEXT PRIMARY KEY REFERENCES requests(fingerprint),
                provider TEXT NOT NULL, version INTEGER NOT NULL, binding TEXT NOT NULL,
                attempt TEXT NOT NULL UNIQUE, grouping TEXT NOT NULL UNIQUE,
                submission TEXT NOT NULL, request_id TEXT, seq INTEGER, code INTEGER,
                mail_status TEXT, received INTEGER)""")
            require(not db.execute("PRAGMA foreign_key_check(nhn_attempt)").fetchone(), "RESTORE_HOLD")
            db.execute("""CREATE TABLE IF NOT EXISTS nhn_backup_owner (
                id INTEGER PRIMARY KEY CHECK(id=1), route TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS nhn_backup_history (
                fingerprint TEXT PRIMARY KEY, recipient TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS nhn_review (
                fingerprint TEXT PRIMARY KEY REFERENCES nhn_attempt(fingerprint),
                next_fingerprint TEXT NOT NULL UNIQUE)""")
            require(not db.execute("PRAGMA foreign_key_check(nhn_review)").fetchone(), "RESTORE_HOLD")

    def verify(self):
        require(self.ledger.is_file() and not self.ledger.is_symlink()
                and samestat(self.ledger.stat(), self.identity), "RESTORE_HOLD")
        require(self.bridge.route == self.route and self.bridge.binding == self.binding
                and self.bridge.admin_pin == self.admin_hash, "ROUTE_REFUSED")

    def marker(self, db, name="main"):
        marker = db.execute(f"SELECT route FROM {name}.nhn_route WHERE id=1").fetchone()
        require(marker and marker[0] == self.route, "ROUTE_REFUSED")

    @contextmanager
    def write(self, initial=False, peer=None):
        self.verify()
        with closing(sqlite3.connect(self.uri, timeout=SQL_BUSY_SECONDS, uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA synchronous=FULL")
            db.execute("PRAGMA foreign_keys=ON")
            if peer is not None:
                peer.verify()
                db.execute("ATTACH DATABASE ? AS peer", (peer.uri,))
                db.execute("PRAGMA peer.synchronous=FULL")
                for name in ("main", "peer"):
                    require(db.execute(f"PRAGMA {name}.journal_mode").fetchone()[0] in
                            ("delete", "truncate", "persist"), "BACKUP_JOURNAL")
            db.execute("BEGIN IMMEDIATE")
            self.verify()
            if not initial:
                self.marker(db)
            if peer is not None:
                peer.verify()
                peer.marker(db, "peer")
            yield db
            db.commit()

    def event(self, code):
        with self.write() as db:
            db.execute("INSERT OR REPLACE INTO result VALUES(1,?)", (code,))

    def accepts(self, recipient):
        if not recipient.isascii():
            return False
        recipient = mailbox(recipient)
        return (len(recipient) <= 254 and ADDRESS.fullmatch(recipient) is not None
                and not recipient.startswith(".") and ".." not in recipient and ".@" not in recipient
                and recipient.rpartition(".")[2] != "invalid"
                and (self.route == "B2" or recipient.endswith("@gmail.com")
                     and self.admin_hash in (sha(recipient.lower()), sha(recipient))))

    def check(self, kind, recipient):
        require(self.accepts(recipient), "RECIPIENT_REFUSED")
        require(kind in KINDS[self.route], "TYPE_REFUSED")
        account = sha(recipient.lower())
        if kind in (17, 21, 22, 26):
            require(recipient.endswith("@gmail.com") and sha(recipient) == self.admin_hash
                    and (self.route != "B2" or recipient == recipient.lower()), "OPERATOR_RECIPIENT_REFUSED")
        return account

    def review_refusal(self, token, recipient, next_token, *, approved=False):
        """After an explicit review, admit a specific fresh event. Never resend the refused one."""
        require(approved is True and PIN.fullmatch(next_token) and token != next_token, "REVIEW_REQUIRED")
        with self.write() as db:
            row = db.execute("""SELECT kind,recipient FROM requests JOIN nhn_attempt USING(fingerprint)
                    WHERE fingerprint=? AND binding=? AND provider='NHN' AND version=1
                    AND ((submission IN ('refused','rejected') AND mail_status IS NULL
                          AND status IN ('unknown','refused','rejected')) OR mail_status='SST3')""",
                             (token, self.binding)).fetchone()
            require(row and row["recipient"] == self.check(row["kind"], mailbox(recipient))
                    and not db.execute("SELECT 1 FROM requests WHERE fingerprint=?", (next_token,)).fetchone(),
                    "REVIEW_REQUIRED")
            recorded = db.execute("INSERT INTO nhn_review VALUES(?,?)", (token, next_token))
            require(recorded.rowcount == 1, "REVIEW_REQUIRED")

    def reserve(self, token, account, kind, recipient):
        with self.write() as db:
            prior = db.execute("""SELECT status,recipient,kind,submission,mail_status FROM requests
                               LEFT JOIN nhn_attempt USING(fingerprint) WHERE fingerprint=?""", (token,)).fetchone()
            if prior and tuple(prior)[:3] == ("accepted", account, kind):
                require(prior["mail_status"] not in ("SST3", "SST7"), "RECONCILIATION_REQUIRED")
                require(prior["submission"] in (None, "accepted") or
                        prior["submission"] in ("unknown", "attempting") and prior["mail_status"] == "SST2",
                        "RECONCILIATION_REQUIRED")
                return None
            require(not prior, "RECONCILIATION_REQUIRED")
            if kind == 22:
                owner = db.execute("SELECT route FROM nhn_backup_owner WHERE id=1").fetchone()
                require(owner and owner[0] == self.route, "BACKUP_OWNER")
                history = db.execute("SELECT recipient FROM nhn_backup_history WHERE fingerprint=?", (token,)).fetchone()
                if history:
                    require(history[0] == account, "RECONCILIATION_REQUIRED")
                    return None
            if kind == 26:
                require(token == PROBE and not db.execute("SELECT 1 FROM requests WHERE kind=26 LIMIT 1").fetchone(),
                        "PROBE_REFUSED")
            require(len(recipient) <= 100, "RECIPIENT_REFUSED")
            assigned = db.execute("""SELECT recipient FROM nhn_review JOIN requests USING(fingerprint)
                                    WHERE next_fingerprint=?""", (token,)).fetchone()
            require(not assigned or assigned[0] == account, "RECONCILIATION_REQUIRED")
            pending, reviewed, matched = db.execute("""SELECT count(*),count(v.next_fingerprint),
                    count(CASE WHEN v.next_fingerprint=? THEN 1 END)
                FROM requests r
                LEFT JOIN nhn_attempt a USING(fingerprint)
                LEFT JOIN nhn_review v USING(fingerprint)
                LEFT JOIN requests fresh ON fresh.fingerprint=v.next_fingerprint AND fresh.recipient=r.recipient
                WHERE r.recipient=? AND (r.status!='accepted' OR a.mail_status IN ('SST3','SST7'))
                  AND fresh.fingerprint IS NULL""", (token, account)).fetchone()
            require(pending == 0 or (pending == reviewed and matched == 1), "RECONCILIATION_REQUIRED")
            now = int(self.clock())
            day = datetime.fromtimestamp(now, KST).date().isoformat()
            month_cap, day_cap, delay = LIMITS[self.route]
            monthly = db.execute("SELECT count(*) FROM requests WHERE month=?", (day[:7],)).fetchone()[0]
            daily = db.execute("SELECT count(*) FROM requests WHERE recipient=? AND day=?", (account, day)).fetchone()[0]
            last = db.execute("SELECT max(started) FROM requests WHERE recipient=? AND kind=?",
                              (account, kind)).fetchone()[0]
            require(monthly < month_cap, "MONTHLY_LIMIT")
            require(daily < day_cap, "RECIPIENT_DAILY_LIMIT")
            require(last is None or now - last >= delay, "RECIPIENT_COOLDOWN")
            attempt, grouping = secrets.token_hex(16), secrets.token_hex(16)
            require(attempt != grouping, "IDENTIFIERS_REFUSED")
            saved = db.execute("INSERT INTO requests VALUES(?,?,?,'attempting',?,?,?)",
                               (token, account, kind, now, day[:7], day))
            require(saved.rowcount == 1, "RECONCILIATION_REQUIRED")
            saved = db.execute("""INSERT INTO nhn_attempt(fingerprint,provider,version,binding,attempt,grouping,submission)
                          VALUES(?,'NHN',1,?,?,?,'attempting')""", (token, self.binding, attempt, grouping))
            require(saved.rowcount == 1, "RECONCILIATION_REQUIRED")
            return attempt, grouping, day

    def deliver(self, raw, recipient):
        deadline = monotonic() + ADMISSION_SECONDS
        require(self.accepts(recipient), "RECIPIENT_REFUSED")
        fields = parse_message(raw, recipient)
        _, title, body, _ = fields
        recipient = mailbox(recipient)
        kind = BILLING_TYPES.get(title, 3 if title == RESET else 1)
        account = self.check(kind, recipient)
        token = validate(kind, fields)
        claim = self.reserve(token, account, kind, recipient)
        if claim is None:
            return
        attempt, grouping, day = claim
        try:
            self.verify()
            submit_claim = getattr(self.bridge, "submit_claim", None)
            args = (kind, recipient, title, body, attempt, grouping)
            if datetime.fromtimestamp(self.clock(), KST).date().isoformat() != day or monotonic() >= deadline:
                reply = {"status": "REFUSED"}
            elif submit_claim is not None:
                reply = submit_claim(*args, day=day, deadline=deadline)
            else:
                reply = self.bridge.submit(*args)
            status, rid, seq, code = outcome(reply)
        except Exception:
            status, rid, seq, code = "unknown", None, None, None
        with self.write() as db:
            updated = db.execute("""UPDATE nhn_attempt SET submission=?,request_id=coalesce(request_id,?),
                seq=coalesce(seq,?),code=? WHERE fingerprint=? AND attempt=? AND submission='attempting'
                AND (mail_status IS NULL OR (?='accepted' AND request_id=? AND (? IS NULL OR seq=?)))""",
                                 (status, rid, seq, code, token, claim[0], status, rid, seq, seq))
            require(updated.rowcount == 1, "RECONCILIATION_REQUIRED")
            # Original status readers only count attempting, accepted and unknown.
            # A lookup can finish during SUBMIT. Keep the provider acceptance above,
            # but never acknowledge an already failed or unauthenticated delivery.
            state = db.execute("SELECT mail_status FROM nhn_attempt WHERE attempt=?", (claim[0],)).fetchone()[0]
            hold = state in ("SST3", "SST7")
            legacy = "accepted" if status == "accepted" and not hold else "unknown"
            updated = db.execute("""UPDATE requests SET status=? WHERE fingerprint=?
                                 AND (status='attempting' OR (status='accepted' AND ?='accepted'))""",
                                 (legacy, token, legacy))
            require(updated.rowcount == 1, "RECONCILIATION_REQUIRED")
            if status == "accepted":
                event = "RECONCILIATION_REQUIRED" if hold else "ACCEPTED"
                saved = db.execute("INSERT OR REPLACE INTO result VALUES(1,?)", (event,))
                require(saved.rowcount == 1, "RECONCILIATION_REQUIRED")
        require(not hold, "RECONCILIATION_REQUIRED")
        require(status == "accepted", "PROVIDER_UNCONFIRMED")

    def lookup(self, token, recipient):
        """Reconcile a single attempt without ever issuing a SUBMIT."""
        recipient = mailbox(recipient)
        with self.write() as db:
            row = db.execute("""SELECT * FROM requests JOIN nhn_attempt USING(fingerprint)
                WHERE fingerprint=? AND binding=? AND provider='NHN' AND version=1""",
                             (token, self.binding)).fetchone()
            require(row and row["submission"] in ("attempting", "unknown", "accepted")
                    and self.check(row["kind"], recipient) == row["recipient"], "LOOKUP_REFUSED")
        start = datetime.fromtimestamp(row["started"], KST)
        fmt = "%Y-%m-%d %H:%M:%S"
        try:
            reply = self.bridge.lookup(row["kind"], recipient, row["attempt"], row["grouping"],
                                       (start - timedelta(minutes=5)).strftime(fmt),
                                       (start + timedelta(minutes=5)).strftime(fmt), row["request_id"], row["seq"])
            rid, seq = identifiers(reply)
            state, received = reply.get("mailStatusCode"), reply.get("isReceived")
            if (type(reply) is not dict or set(reply) - {"status","requestId","mailSeq","mailStatusCode","isReceived"}
                    or reply.get("status") != "MATCHED" or seq is None or state not in ("SST0","SST1","SST2","SST3","SST7")
                    or ("isReceived" in reply and type(received) is not bool)
                    or row["request_id"] not in (None, rid) or row["seq"] not in (None, seq)):
                return "UNKNOWN"
        except Exception:
            return "UNKNOWN"
        if row["mail_status"] in ("SST2", "SST3") and row["mail_status"] != state:
            return "UNKNOWN"
        if row["mail_status"] == "SST7" and state in ("SST0", "SST1"):
            return "UNKNOWN"
        if row["received"] and not received:
            received = True
        with self.write() as db:
            updated = db.execute("""UPDATE nhn_attempt SET request_id=?,seq=?,mail_status=?,received=?
                WHERE attempt=? AND submission=? AND mail_status IS ? AND request_id IS ? AND seq IS ? AND received IS ?""",
                                 (rid, seq, state, received, row["attempt"], row["submission"],
                                  row["mail_status"], row["request_id"], row["seq"], row["received"]))
            require(updated.rowcount == 1, "RECONCILIATION_REQUIRED")
            if state == "SST2" and row["status"] in ("attempting", "unknown"):
                updated = db.execute("UPDATE requests SET status='accepted' WHERE fingerprint=? AND status=?",
                                     (token, row["status"]))
                require(updated.rowcount == 1, "RECONCILIATION_REQUIRED")
                saved = db.execute("INSERT OR REPLACE INTO result VALUES(1,'ACCEPTED')")
                require(saved.rowcount == 1, "RECONCILIATION_REQUIRED")
        return state
