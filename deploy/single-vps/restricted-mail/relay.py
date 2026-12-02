"""Authenticated, loopback-only ATStudio SMTP relay, WI004 bounded campaign."""
import base64
import binascii
import hashlib
import hmac
import json
import os
import re
import socketserver
import sqlite3
import struct
import subprocess
import sys
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from email import policy
from email.parser import BytesParser
from email.utils import getaddresses
from pathlib import Path


BASE = Path("/opt/atstudio/restricted-mail")
LEDGER = Path("/var/lib/atstudio-restricted-mail/ledger.sqlite")
CAMPAIGN = "WI-20261201-ATS-004"


def routing_pin(name):
    directory = (Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private/routing-pins"
                 if os.name == "nt" else Path("/etc/atstudio/routing-pins"))
    try:
        return (directory / (name + ".sha256")).read_text(encoding="ascii").strip()
    except FileNotFoundError:
        return ""  # No digest can match an absent approval.


RECIPIENT_HASH = routing_pin("recipient")
SERVICE_HASH = routing_pin("service")
JAR_HASH = "0636bac94982d18d39e64f602eb4435e3dc45e319ba66bea7ee4a5f498916ae1"
SENDER = "noreply@atmusic.co.kr"
VERIFY = "[AT.M] 이메일 인증을 완료해주세요"
RESET = "[AT.M] 비밀번호 재설정 안내"
PREFIX = "https://atmusic.co.kr/_mail-trial/"
MAX_SIZE = 32768
STAGE_TYPES = {1: VERIFY, 2: VERIFY, 3: RESET}
BILLING_TYPES = {
    "[AT.M] 결제가 완료되었습니다": 10,
    "[AT.M] 구독 변경이 확정되었습니다": 11,
    "[AT.M] 구독 결제 3일 전 안내": 12,
    "[AT.M] 구독 갱신 결제 실패 안내": 13,
    "[AT.M] 구독 자동 갱신이 중단되었습니다": 14,
    "[AT.M] 구독 해지 신청이 접수되었습니다": 15,
    "[AT.M] 환불이 완료되었습니다": 16,
    "[AT.M] 관리자 결제 점검 요청": 17,
    "[AT.M] 구독 요금 변경 동의 요청": 18,
    "[AT.M] 문의 접수 안내": 19,
    "[AT.M] 문의 처리 안내": 20,
    "[AT.M] 관리자 문의 접수 안내": 21,
    "[AT.M] 백업 점검 요청": 22,
    "[AT.M] 이용약관 변경 안내": 23,
    "[AT.M] 개인정보처리방침 변경 안내": 24,
    "(광고) [AT.M] 이벤트 안내": 25,
}


class Refusal(Exception):
    """Only these internally generated reason codes may be logged."""


def require(condition, reason):
    if not condition:
        raise Refusal(reason)


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def parse_message(raw, recipient, prefix, billing=False):
    require(len(raw) <= MAX_SIZE, "SIZE_REFUSED")
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    for header, expected in (("From", SENDER), ("To", recipient)):
        headers = msg.get_all(header, [])
        require(len(headers) == 1 and [x[1] for x in getaddresses(headers)] == [expected], "HEADER_REFUSED")
    require(not any(msg.get_all(x) for x in ("Cc", "Bcc", "Resent-To", "Resent-Cc", "Resent-Bcc")),
            "HEADER_REFUSED")
    subjects = msg.get_all("Subject", [])
    require(len(subjects) == 1, "TYPE_REFUSED")
    subject = str(subjects[0])
    require(subject in (VERIFY, RESET) or (billing and subject in BILLING_TYPES), "TYPE_REFUSED")
    parts = [part for part in msg.walk() if part.get_content_type() == "text/html"]
    require(len(parts) == 1, "TEMPLATE_REFUSED")
    body = parts[0].get_content()
    if subject in BILLING_TYPES:
        keys = msg.get_all("X-ATStudio-Billing-Event", [])
        require(len(keys) == 1 and re.fullmatch(r"[0-9a-f]{64}", str(keys[0]).strip()), "EVENT_REFUSED")
        require(len(list(msg.walk())) == 1, "TEMPLATE_REFUSED")
        return [recipient, subject, body.rstrip("\r\n"), str(keys[0]).strip()]
    links = set(re.findall(r'href="([^"]+)"', body))
    require(len(links) == 1, "LINK_REFUSED")
    link = links.pop()
    kind = "password-reset" if subject == RESET else "email-verify"
    require(re.fullmatch(re.escape(prefix + kind) + r"\?token=[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", link),
            "LINK_REFUSED")
    return [recipient, subject, body, link]


class Worker:
    def __init__(self, directory, credentials, sales=False):
        self.directory = directory
        self.credentials = credentials
        self.entry = "SalesMailSubmit" if sales else "DomainTrialSend"

    def invoke(self, mode, stage, fields, extra):
        payload = bytearray()
        for index, field in enumerate(fields + extra):
            buf = field.encode()
            maximum = 24000 if index == 2 and stage >= 18 else 8192
            require(0 < len(buf) <= maximum, "FIELD_REFUSED")
            payload.extend(struct.pack(">I", len(buf)) + buf)
        cmd = ["/usr/bin/java", "-Xmx96m", "-Dloader.path=" + str(self.directory / "classes"),
               "-Dloader.main=" + self.entry, "-cp", str(self.directory / "app.jar"),
               "org.springframework.boot.loader.launch.PropertiesLauncher", mode, str(stage)]
        result = subprocess.run(cmd, input=payload, env={"LANG": "C.UTF-8", "PATH": "/usr/bin:/bin"},
                                cwd="/", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=35)
        require(result.returncode == 0, "TEMPLATE_REFUSED" if mode == "dry" else "PROVIDER_UNCONFIRMED")

    def validate(self, stage, fields):
        self.invoke("dry", stage, fields, ["synthetic", "synthetic", "ncp:mail:kr:fixture:atstudio-mail"])

    def submit(self, stage, fields):
        self.invoke("operator", stage, fields, [self.credentials["accessKey"], self.credentials["secretKey"],
                                               self.credentials["serviceId"]])


class Relay:
    def __init__(self, ledger, recipient_hash, worker, clock=time.time):
        self.ledger, self.recipient_hash, self.worker, self.clock = ledger, recipient_hash, worker, clock
        with closing(sqlite3.connect(ledger)) as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("CREATE TABLE IF NOT EXISTS sends (stage INTEGER PRIMARY KEY CHECK(stage BETWEEN 1 AND 3),"
                       " fingerprint TEXT NOT NULL UNIQUE, status TEXT NOT NULL, started INTEGER NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS result (id INTEGER PRIMARY KEY CHECK(id=1), event TEXT NOT NULL)")
            db.commit()

    def event(self, code):
        with closing(sqlite3.connect(self.ledger)) as db:
            db.execute("INSERT OR REPLACE INTO result VALUES(1,?)", (code,))
            db.commit()
        print("Mail relay:", code, flush=True)

    def accepts(self, recipient):
        return sha(recipient) == self.recipient_hash

    def deliver(self, raw, recipient):
        require(self.accepts(recipient), "RECIPIENT_REFUSED")
        fields = parse_message(raw, recipient, PREFIX)
        fingerprint = sha(fields[3])
        self.worker.validate(3 if fields[1] == RESET else 1, fields)
        now = int(self.clock())
        with closing(sqlite3.connect(self.ledger, timeout=5)) as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT status FROM sends WHERE fingerprint=?", (fingerprint,)).fetchone()
            if prior and prior[0] == "accepted":
                db.rollback()
                return  # Successful SMTP acknowledgement can be repeated without another charge.
            rows = db.execute("SELECT stage,status,started FROM sends ORDER BY stage").fetchall()
            require(all(row[1] == "accepted" for row in rows), "RECONCILIATION_REQUIRED")
            stage = len(rows) + 1
            require(stage <= 3, "CAMPAIGN_LIMIT")
            require(fields[1] == STAGE_TYPES[stage], "STAGE_ORDER")
            if stage == 2:
                require(now - rows[0][2] >= 60, "RESEND_COOLDOWN")
            db.execute("INSERT INTO sends VALUES(?,?,'attempting',?)", (stage, fingerprint, now))
            db.commit()  # Once reserved, a crash/timeout is never automatically retried.
            try:
                self.worker.submit(stage, fields)
            except Exception:
                db.execute("UPDATE sends SET status='unknown' WHERE stage=?", (stage,))
                db.commit()
                raise Refusal("PROVIDER_UNCONFIRMED") from None
            db.execute("UPDATE sends SET status='accepted' WHERE stage=?", (stage,))
            db.commit()
        self.event("ACCEPTED")


def sales_policy(data):
    required = {"activation", "recipientPolicy", "recipientHashes", "monthlyLimit", "recipientDailyLimit",
                "minimumIntervalSeconds"}
    require(type(data) is dict and required <= set(data) <= required | {"billingNotices", "operatorRecipientHash", "operationalNotices"}
            and type(data.get("billingNotices", False)) is bool and data["activation"] == "SALES_MAIL_APPROVED",
            "SALES_APPROVAL_REQUIRED")
    require(type(data.get("operationalNotices", False)) is bool and
            (not data.get("operationalNotices") or data.get("billingNotices") is True
             and "operatorRecipientHash" in data), "OPERATIONAL_POLICY")
    if "operatorRecipientHash" in data:
        require(data.get("billingNotices") is True and type(data["operatorRecipientHash"]) is str
                and re.fullmatch(r"[0-9a-f]{64}", data["operatorRecipientHash"]), "OPERATOR_POLICY")
    require(data["recipientPolicy"] in ("allowlist", "application") and type(data["recipientHashes"]) is list
            and all(type(v) is str and re.fullmatch(r"[0-9a-f]{64}", v) for v in data["recipientHashes"])
            and ((data["recipientPolicy"] == "allowlist") == bool(data["recipientHashes"])), "RECIPIENT_POLICY")
    for key in ("monthlyLimit", "recipientDailyLimit", "minimumIntervalSeconds"):
        require(type(data[key]) is int and data[key] > 0, "SALES_LIMIT_REQUIRED")
    require(data["recipientDailyLimit"] <= data["monthlyLimit"], "SALES_LIMIT_INVALID")
    return data


class SalesRelay(Relay):
    """Separate activation, independent account events, durable monthly and per-user caps."""
    def __init__(self, ledger, policy_data, worker, clock=time.time):
        self.ledger, self.policy, self.worker, self.clock = ledger, sales_policy(policy_data), worker, clock
        with closing(sqlite3.connect(ledger)) as db:
            db.execute("CREATE TABLE IF NOT EXISTS requests (fingerprint TEXT PRIMARY KEY, recipient TEXT NOT NULL,"
                       " kind INTEGER NOT NULL, status TEXT NOT NULL, started INTEGER NOT NULL,"
                       " month TEXT NOT NULL, day TEXT NOT NULL)")
            db.execute("CREATE INDEX IF NOT EXISTS by_month ON requests(month)")
            db.execute("CREATE INDEX IF NOT EXISTS by_recipient ON requests(recipient,day)")
            db.execute("CREATE TABLE IF NOT EXISTS result (id INTEGER PRIMARY KEY CHECK(id=1),event TEXT NOT NULL)")
            db.commit()

    def accepts(self, recipient):
        return (bool(re.fullmatch(r"[^\s,@;<>\x00-\x1f]{1,64}@[^\s,@;<>\x00-\x1f]+\.[^\s,@;<>\x00-\x1f]+", recipient))
                and len(recipient) <= 254 and (self.policy["recipientPolicy"] == "application"
                or sha(recipient.lower()) in self.policy["recipientHashes"]))

    def deliver(self, raw, recipient):
        require(self.accepts(recipient), "RECIPIENT_REFUSED")
        fields = parse_message(raw, recipient, "https://atmusic.co.kr/", billing=self.policy.get("billingNotices", False))
        kind = BILLING_TYPES.get(fields[1], 3 if fields[1] == RESET else 1)
        require(kind < 18 or self.policy.get("operationalNotices") is True, "TYPE_REFUSED")
        if kind in (17, 21, 22):
            require(self.policy.get("operatorRecipientHash") == sha(recipient.lower()), "OPERATOR_RECIPIENT_REFUSED")
        self.worker.validate(kind, fields)
        account = sha(recipient.lower())
        token = sha("billing|" + fields[3]) if kind in BILLING_TYPES.values() else sha(fields[3])
        now = int(self.clock())
        day = datetime.fromtimestamp(now, timezone(timedelta(hours=9))).date().isoformat()
        with closing(sqlite3.connect(self.ledger, timeout=5)) as db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT status,recipient,kind FROM requests WHERE fingerprint=?", (token,)).fetchone()
            if prior == ("accepted", account, kind):
                db.rollback()
                return
            require(not prior and not db.execute("SELECT 1 FROM requests WHERE recipient=? AND status!='accepted' LIMIT 1",
                                                 (account,)).fetchone(), "RECONCILIATION_REQUIRED")
            monthly = db.execute("SELECT count(*) FROM requests WHERE month=?", (day[:7],)).fetchone()[0]
            daily = db.execute("SELECT count(*) FROM requests WHERE recipient=? AND day=?", (account, day)).fetchone()[0]
            recent = db.execute("SELECT max(started) FROM requests WHERE recipient=? AND kind=?", (account, kind)).fetchone()[0]
            require(monthly < self.policy["monthlyLimit"], "MONTHLY_LIMIT")
            require(daily < self.policy["recipientDailyLimit"], "RECIPIENT_DAILY_LIMIT")
            require(recent is None or now - recent >= self.policy["minimumIntervalSeconds"], "RECIPIENT_COOLDOWN")
            db.execute("INSERT INTO requests VALUES(?,?,?,'attempting',?,?,?)", (token, account, kind, now, day[:7], day))
            db.commit()
            try:
                self.worker.submit(kind, fields)
            except Exception:
                db.execute("UPDATE requests SET status='unknown' WHERE fingerprint=?", (token,))
                db.commit()
                raise Refusal("PROVIDER_UNCONFIRMED") from None
            db.execute("UPDATE requests SET status='accepted' WHERE fingerprint=?", (token,))
            db.commit()
        self.event("ACCEPTED")


class SMTP(socketserver.StreamRequestHandler):
    def answer(self, text):
        self.wfile.write(text.encode("ascii") + b"\r\n")

    def handle(self):
        self.connection.settimeout(12)
        self.answer("220 localhost ATStudio")
        auth = sender = False
        recipient = None
        for _ in range(30):
            line = self.rfile.readline(1025)
            if not line or len(line) > 1024 or not line.endswith(b"\n"):
                return
            verb, _, arg = line.rstrip(b"\r\n").partition(b" ")
            verb = verb.upper()
            if verb == b"EHLO":
                sender, recipient = False, None
                self.answer("250-localhost")
                self.answer("250-AUTH PLAIN")
                self.answer("250 SIZE 32768")
            elif verb == b"AUTH" and not auth:
                mech, _, encoded = arg.partition(b" ")
                if mech.upper() != b"PLAIN":
                    self.answer("504 PLAIN required")
                    continue
                if not encoded:
                    self.answer("334 ")
                    encoded = self.rfile.readline(1025).strip()
                try:
                    auth_data = base64.b64decode(encoded, validate=True).split(b"\0")
                except (ValueError, binascii.Error):
                    auth_data = []
                auth = (len(auth_data) == 3 and auth_data[0] in (b"", b"atstudio-app")
                        and hmac.compare_digest(auth_data[1], b"atstudio-app")
                        and hmac.compare_digest(auth_data[2], self.server.password))
                self.answer("235 Authenticated" if auth else "535 Authentication failed")
                if not auth:
                    self.server.relay.event("SMTP_AUTH_REFUSED")
                    return
            elif verb == b"QUIT":
                self.answer("221 Bye")
                return
            elif not auth:
                self.answer("530 Authentication required")
            elif verb == b"MAIL":
                sender = bool(re.fullmatch(rb"FROM:<noreply@atmusic\.co\.kr>(?: SIZE=\d+)?", arg, flags=re.I))
                recipient = None
                self.answer("250 Ok" if sender else "550 Sender refused")
            elif verb == b"RCPT" and sender:
                match = re.fullmatch(rb"TO:<([^<>\s]{3,254})>", arg, flags=re.I)
                address = match[1].decode("ascii", "replace") if match else ""
                if recipient is not None or not self.server.relay.accepts(address):
                    sender, recipient = False, None
                    self.server.relay.event("RECIPIENT_REFUSED")
                    self.answer("550 Recipient refused")
                else:
                    recipient = address
                    self.answer("250 Ok")
            elif verb == b"DATA" and recipient and not arg:
                self.answer("354 End with dot")
                body = bytearray()
                while len(body) <= MAX_SIZE:
                    part = self.rfile.readline(8193)
                    if not part or len(part) > 8192:
                        return
                    if part == b".\r\n":
                        break
                    body.extend(part[1:] if part.startswith(b"..") else part)
                else:
                    self.answer("552 Too large")
                    return
                try:
                    self.server.relay.deliver(bytes(body), recipient)
                    self.answer("250 Accepted")
                except Exception as error:
                    self.server.relay.event(str(error) if type(error) is Refusal else "SUBMISSION_UNCONFIRMED")
                    self.answer("451 Submission not confirmed")
                sender, recipient = False, None
            elif verb == b"RSET":
                sender, recipient = False, None
                self.answer("250 Ok")
            elif verb == b"NOOP":
                self.answer("250 Ok")
            else:
                self.answer("503 Unexpected command")


class SMTPServer(socketserver.TCPServer):
    allow_reuse_address = True

    def handle_error(self, request, client_address):
        print("Mail relay: SMTP_CONNECTION_ENDED", flush=True)


def report(ledger):
    with closing(sqlite3.connect(ledger.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT stage,status FROM sends ORDER BY stage").fetchall()
        event = db.execute("SELECT event FROM result WHERE id=1").fetchone()
    return {"campaign": CAMPAIGN, "stages": [{"stage": s, "status": status} for s, status in rows],
            "last_event": event[0] if event else "READY"}


def sales_report(ledger):
    with closing(sqlite3.connect(ledger.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        counts = dict(db.execute("SELECT status,count(*) FROM requests GROUP BY status").fetchall())
        event = db.execute("SELECT event FROM result WHERE id=1").fetchone()
    return {"mode": "sales", "counts": counts, "last_event": event[0] if event else "READY"}


def verify_operational_artifacts(base, path):
    require(path.is_file() and not path.is_symlink() and not path.stat().st_mode & 0o222, "ARTIFACT_MANIFEST")
    digests = json.loads(path.read_text(encoding="ascii"))
    names = {"app.jar", "classes/SalesMailSubmit.class", "classes/SensTrialSubmit.class"}
    require(type(digests) is dict and set(digests) == names, "ARTIFACT_MANIFEST")
    for name in names:
        file = base / name
        require(type(digests[name]) is str and re.fullmatch(r"[0-9a-f]{64}", digests[name])
                and file.is_file() and not file.is_symlink()
                and hashlib.sha256(file.read_bytes()).hexdigest() == digests[name], "ARTIFACT_MISMATCH")


def serve(sales=False):
    os.umask(0o077)
    require(os.geteuid() != 0, "DEDICATED_SERVICE_REQUIRED")
    directory = Path(os.environ["CREDENTIALS_DIRECTORY"])
    keys = json.loads((directory / "provider.json").read_bytes())
    require(set(keys) == {"serviceId", "accessKey", "secretKey"}
            and all(type(v) is str and 0 < len(v) <= 512 for v in keys.values())
            and sha(keys["serviceId"]) == SERVICE_HASH, "CREDENTIAL_CONFIGURATION")
    password = (directory / "smtp-auth").read_bytes()
    require(re.fullmatch(rb"[a-zA-Z0-9_-]{43}", password), "LOCAL_AUTH_CONFIGURATION")
    if sales:
        path = directory / "sales-policy"
        metadata = path.lstat()
        require(path.is_file() and not path.is_symlink() and not metadata.st_mode & 0o222,
                "SALES_POLICY_NOT_READ_ONLY")
        policy_data = sales_policy(json.loads(path.read_text(encoding="utf-8")))
        if policy_data.get("operationalNotices"):
            verify_operational_artifacts(BASE, directory / "sales-artifacts")
        else:
            require(hashlib.sha256((BASE / "app.jar").read_bytes()).hexdigest() == JAR_HASH, "ARTIFACT_MISMATCH")
        relay = SalesRelay(LEDGER.with_name("sales.sqlite"), policy_data,
                           Worker(BASE, keys, True))
    else:
        require(hashlib.sha256((BASE / "app.jar").read_bytes()).hexdigest() == JAR_HASH, "ARTIFACT_MISMATCH")
        relay = Relay(LEDGER, RECIPIENT_HASH, Worker(BASE, keys))
    with SMTPServer(("127.0.0.1", 19125), SMTP) as server:
        server.password, server.relay = password, relay
        print("Mail relay ready", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["status"]:
            print(json.dumps(report(LEDGER)))
        elif sys.argv[1:] == ["status-sales"]:
            print(json.dumps(sales_report(LEDGER.with_name("sales.sqlite"))))
        elif sys.argv[1:] == ["serve"]:
            serve()
        elif sys.argv[1:] == ["serve-sales"]:
            serve(sales=True)
        else:
            raise Refusal("EXPECTED_SERVE_OR_STATUS")
    except Exception as error:
        print(str(error) if type(error) is Refusal else "RELAY_CONFIGURATION_OR_STORAGE_ERROR", file=sys.stderr)
        sys.exit(1)
