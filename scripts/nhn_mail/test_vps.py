import base64
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime
from email import policy
from email.message import EmailMessage
from io import BytesIO
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from offline_bridge import offline_bridge
from vps import B2_OVERLAY, KST, Relay, prepare_backup, wire
from vps_smtp import BILLING_TYPES, SENDER, VERIFY, Refusal, sha


DIST = Path(__file__).resolve().parents[2] / "build/WI-20261222-ATS-010/dist"
ADMIN, USER = "offline.synthetic.ops@gmail.com", "member@example.org"
PROBE_EVENT = "WI007/operator-connectivity/v1"
LINK = "https://atmusic.co.kr/email-verify?token=ffffffff-0000-0000-0000-000000000001"
AUTH = f"""<div style="max-width:480px;margin:0 auto;font-family:'Apple SD Gothic Neo',sans-serif;">
  <h2 style="color:#333;">이메일 인증</h2>
  <p>안녕하세요, <strong>Maildeadbeef</strong>님!</p>
  <p>아래 버튼을 클릭하여 이메일 인증을 완료해주세요.</p>
  <a href="{LINK}"
     style="display:inline-block;padding:12px 24px;background:#6366f1;color:#fff;
            border-radius:6px;text-decoration:none;font-weight:600;margin:16px 0;">
    이메일 인증하기
  </a>
  <p style="color:#888;font-size:13px;">이 링크는 24시간 후 만료됩니다.</p>
  <p style="color:#888;font-size:13px;">버튼이 작동하지 않으면 아래 URL을 브라우저에 복사해주세요:<br/>{LINK}</p>
</div>"""
BODY = {
    1: AUTH,
    10: "<div><h2>결제가 완료되었습니다</h2><p>예시</p><p>결제 문의 및 권리행사 접수처: synthetic@gmail.com</p></div>",
    22: "<div><h2>백업 점검 요청</h2><p>시험 알림<br>백업 점검 항목<br>CAPTURE_MISSED</p></div>",
    26: "<div><h2>관리자 알림 수신 시험</h2><p>운영 메일 발송 경로에서 보낸 시험 알림입니다. 별도 조치는 필요하지 않습니다.</p></div>",
}


def mime(kind=10, recipient=USER, event="one", body=None, cc=False):
    msg = EmailMessage(policy=policy.SMTP)
    msg["From"], msg["To"] = SENDER, recipient
    if cc:
        msg["Cc"] = ADMIN
    msg["Subject"] = VERIFY if kind == 1 else next(k for k, v in BILLING_TYPES.items() if v == kind)
    if kind != 1:
        msg["X-ATStudio-Billing-Event"] = sha(event)
    msg.set_content(body or BODY.get(kind, "invalid"), subtype="html", charset="utf-8")
    return msg.as_bytes()


def key(event="one"):
    return sha("billing|" + sha(event))


class Fake:
    route, binding, admin_pin = "B2", sha("route"), sha(ADMIN)
    reply = {"status": "ACCEPTED", "resultCode": 0, "requestId": "valid"}
    state = "SST2"

    def __init__(self):
        self.calls = []

    def submit(self, *args):
        self.calls.append(args)
        if isinstance(self.reply, BaseException):
            raise self.reply
        return self.reply

    def lookup(self, *args):
        self.query = args
        return {"status": "MATCHED", "requestId": "valid", "mailSeq": 3,
                "mailStatusCode": self.state, "isReceived": False}


class Tests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ledger = Path(temp.name) / "sales.sqlite"
        self.now = int(datetime(2026, 12, 31, 23, 59, 50, tzinfo=KST).timestamp())
        self.fake = Fake()
        with closing(sqlite3.connect(self.ledger)) as db:
            db.executescript("""CREATE TABLE requests(fingerprint TEXT PRIMARY KEY, recipient TEXT NOT NULL,
                kind INTEGER NOT NULL, status TEXT NOT NULL, started INTEGER NOT NULL, month TEXT NOT NULL, day TEXT NOT NULL);
                CREATE TABLE result(id INTEGER PRIMARY KEY CHECK(id=1),event TEXT NOT NULL);""")

    def open(self, bridge=None):
        bridge = bridge or self.fake
        return Relay(self.ledger, bridge.route, sha(ADMIN), bridge, reconciled=True, clock=lambda: self.now)

    def peer(self, route="OPERATOR"):
        other = Tests()
        other.setUp()
        self.addCleanup(other.doCleanups)
        other.fake.route = route
        other.fake.binding = sha(route)
        return other

    def query(self, sql, args=()):
        with closing(sqlite3.connect(self.ledger)) as db:
            result = db.execute(sql, args).fetchall()
            db.commit()
            return result

    def seed(self, status="accepted", account=USER, count=1):
        with closing(sqlite3.connect(self.ledger)) as db:
            db.executemany("INSERT INTO requests VALUES(?,?,10,?,?,'2026-12','2026-12-31')",
                           [(key("one" if i == 0 else str(i)), sha(account), status, self.now - 60)
                            for i in range(count)])
            db.commit()

    def test_b2_java(self):
        relay = self.open(offline_bridge(DIST, "B2", ADMIN))
        relay.deliver(mime(1), USER)
        self.assertEqual("SST1", relay.lookup(sha(LINK), USER))
        prepare_backup(relay, self.peer().open())
        relay.deliver(mime(22, ADMIN), ADMIN)
        self.assertEqual([("accepted", 2)], self.query("SELECT status,count(*) FROM requests GROUP BY status"))

    def test_operator_java(self):
        relay = self.open(offline_bridge(DIST, "OPERATOR", ADMIN))
        relay.deliver(mime(26, ADMIN, PROBE_EVENT), ADMIN)
        self.assertEqual("SST1", relay.lookup(key(PROBE_EVENT), ADMIN))

    def test_legacy_accepted(self):
        self.seed()
        relay = self.open()
        relay.deliver(mime(), USER)
        with self.assertRaises(Refusal):
            relay.deliver(mime(10, ADMIN), ADMIN)
        self.assertFalse(self.fake.calls)

    def test_legacy_held(self):
        self.seed("attempting")
        with self.assertRaises(Refusal):
            self.open().deliver(mime(event="new"), USER)
        self.assertFalse(self.fake.calls)

    def test_concurrent(self):
        relay = self.open()
        def send(_):
            try:
                relay.deliver(mime(), USER)
            except Refusal:
                pass
        with ThreadPoolExecutor(4) as threads:
            list(threads.map(send, range(8)))
        self.assertEqual(1, len(self.fake.calls))
        self.assertEqual([("accepted",)], self.query("SELECT status FROM requests"))

    def test_loss_restart(self):
        self.fake.reply = TimeoutError()
        with self.assertRaises(Refusal):
            self.open().deliver(mime(), USER)
        relay = self.open()
        with self.assertRaises(Refusal):
            relay.lookup(key(), ADMIN)
        for state in ("SST1", "SST3"):
            self.fake.state = state
            self.assertEqual(state, relay.lookup(key(), USER))
            with self.assertRaises(Refusal):
                relay.deliver(mime(), USER)
        self.assertEqual(1, len(self.fake.calls))

    def test_crash(self):
        self.fake.reply = SystemExit()
        with self.assertRaises(SystemExit):
            self.open().deliver(mime(), USER)
        relay = self.open()
        self.assertEqual([("attempting",)], self.query("SELECT status FROM requests"))
        self.assertEqual("SST2", relay.lookup(key(), USER))
        relay.deliver(mime(), USER)
        self.assertEqual(1, len(self.fake.calls))
        attempt, grouping = self.fake.calls[0][-2:]
        self.assertNotEqual(attempt, grouping)
        self.assertEqual((attempt, grouping), self.fake.query[2:4])
        self.assertNotIn(USER.encode(), self.ledger.read_bytes())

    def test_unknown_id(self):
        self.fake.reply = {"status": "UNKNOWN", "requestId": "valid"}
        relay = self.open()
        with self.assertRaises(Refusal):
            relay.deliver(mime(), USER)
        relay.lookup(key(), USER)
        self.assertEqual("valid", self.fake.query[-2])

    def test_malformed_and_refused(self):
        for i, reply in enumerate((None, {"status": "ACCEPTED"}, {"status": "REJECTED"}, {"status": "REFUSED"})):
            self.fake.reply = reply
            user = str(i) + USER
            with self.assertRaises(Refusal):
                self.open().deliver(mime(10, user, str(i)), user)
            with self.assertRaises(Refusal):
                self.open().deliver(mime(10, user, str(i)), user)
        self.assertEqual(4, len(self.fake.calls))
        self.assertEqual([("unknown",), ("unknown",), ("rejected",), ("refused",)],
                         self.query("SELECT submission FROM nhn_attempt ORDER BY rowid"))

    def test_b2_guards(self):
        relay = self.open()
        self.assertFalse(relay.accepts("test@example.invalid"))
        for raw in (mime(22), mime(17), mime(21), mime(25), mime(26), mime(cc=True),
                    mime(body="bad"), mime(1, body=AUTH.replace("24", "48")), b"x" * 32769):
            with self.assertRaises(Refusal):
                relay.deliver(raw, USER)
        self.assertFalse(self.fake.calls)

    def test_operator(self):
        self.fake.route = "OPERATOR"
        relay = self.open()
        prepare_backup(relay, self.peer("B2").open())
        self.assertFalse(relay.accepts(USER))
        with self.assertRaises(Refusal):
            relay.deliver(mime(10, ADMIN), ADMIN)
        relay.deliver(mime(22, ADMIN), ADMIN)
        self.now += 59
        with self.assertRaisesRegex(Refusal, "COOLDOWN"):
            relay.deliver(mime(22, ADMIN, "two"), ADMIN)
        self.now += 1
        relay.deliver(mime(22, ADMIN, "two"), ADMIN)

    def test_caps(self):
        self.seed(count=15)
        relay = self.open()
        with self.assertRaisesRegex(Refusal, "DAILY_LIMIT"):
            relay.deliver(mime(event="next"), USER)
        self.query("UPDATE requests SET fingerprint='other'||fingerprint")
        self.seed(count=485, account=ADMIN)
        with self.assertRaisesRegex(Refusal, "MONTHLY_LIMIT"):
            relay.deliver(mime(event="next"), USER)
        self.now += 10
        relay.deliver(mime(event="next"), USER)
        self.assertEqual([("2027-01-01",)], self.query("SELECT day FROM requests WHERE fingerprint=?", (key("next"),)))

    def test_restore_and_route(self):
        with self.assertRaises(Refusal):
            Relay(self.ledger, "B2", sha(ADMIN), self.fake)
        self.open()
        self.fake.route = "OPERATOR"
        with self.assertRaises(Refusal):
            self.open()

    def test_smtp_handler(self):
        server = SimpleNamespace()
        password = b"x"*43
        for deadline in (10000, 20000, 30000, True):
            with self.assertRaisesRegex(Refusal, "CLIENT_TIMEOUT"):
                wire(server, self.open(), password, client_timeout_ms=deadline)
        self.assertIn(b"250 Accepted", self.smtp())

    def smtp(self):
        server = SimpleNamespace()
        password = b"x"*43
        handler, endpoint = wire(server, self.open(), password, client_timeout_ms=int(B2_OVERLAY["MAIL_SMTP_TIMEOUT"]))
        self.assertEqual(("127.0.0.1", 19125), endpoint)
        stream = (b"EHLO test\r\nAUTH PLAIN " + base64.b64encode(b"\0atstudio-app\0"+password)
                  + f"\r\nMAIL FROM:<{SENDER}>\r\nRCPT TO:<{USER}>\r\nDATA\r\n".encode()
                  + mime() + b".\r\nQUIT\r\n")
        out = BytesIO()
        handler.handle(SimpleNamespace(server=server, connection=SimpleNamespace(settimeout=lambda _: None),
                                       rfile=BytesIO(stream), answer=lambda s: out.write(s.encode()+b"\n")))
        return out.getvalue()

    def test_changed_marker(self):
        relay = self.open()
        self.query("UPDATE nhn_route SET route='OPERATOR'")
        with self.assertRaises(Refusal):
            relay.deliver(mime(), USER)
        self.assertFalse(self.fake.calls)

    def test_stale_lookup(self):
        relay = self.open()
        relay.deliver(mime(), USER)
        self.assertEqual("SST2", relay.lookup(key(), USER))
        self.fake.state = "SST1"
        self.assertEqual("UNKNOWN", relay.lookup(key(), USER))
        self.assertEqual([("SST2",)], self.query("SELECT mail_status FROM nhn_attempt"))

    def test_failed_result_write(self):
        relay = self.open()
        self.query("""CREATE TRIGGER unavailable BEFORE UPDATE ON requests
                   BEGIN SELECT RAISE(ABORT, 'fixture'); END""")
        with self.assertRaises(sqlite3.Error):
            relay.deliver(mime(), USER)
        self.assertEqual([("attempting",)], self.query("SELECT submission FROM nhn_attempt"))
        with self.assertRaises(Refusal):
            self.open().deliver(mime(), USER)
        self.assertEqual(1, len(self.fake.calls))

    def test_recipient_case_and_identity(self):
        address = "Member@EXAMPLE.ORG"
        relay = self.open()
        with self.assertRaisesRegex(Refusal, "HEADER_REFUSED"):
            relay.deliver(mime(10, address), address.lower())
        self.assertFalse(relay.accepts("Member@EXAMPLE.INvaLid"))
        relay.deliver(mime(10, address), address)
        self.open().deliver(mime(), USER)
        self.assertEqual(1, len(self.fake.calls))
        self.assertEqual("Member@example.org", self.fake.calls[0][1])
        self.assertEqual("SST2", relay.lookup(key(), address))
        self.assertEqual("Member@example.org", self.fake.query[1])
        with self.assertRaisesRegex(Refusal, "COOLDOWN"):
            relay.deliver(mime(event="distinct"), USER)

    def test_address_limit_new_claim_only(self):
        exact = "u"*64 + "@" + "a"*31 + ".org"
        long = "z"*64 + "@" + "a"*32 + ".org"
        self.seed(account=long)
        relay = self.open()
        relay.deliver(mime(10, long), long)
        with self.assertRaisesRegex(Refusal, "RECIPIENT_REFUSED"):
            relay.deliver(mime(10, long, "next"), long)
        relay.deliver(mime(10, exact, "next"), exact)
        self.assertEqual([exact], [call[1] for call in self.fake.calls])

    def test_mime_rejected_before_claim(self):
        relay = self.open()
        for bad in (mime(body=BODY[10].replace("예시", "예시\t안내")),
                    mime().replace(b"text/html", b"text/html; charset=ascii"),
                    b"Content-Transfer-Encoding: base64\r\n" + mime(),
                    b"X-ATStudio-Billing-Event: forbidden\r\n" + mime(1)):
            with self.assertRaises(Refusal):
                relay.deliver(bad, USER)
        self.assertFalse(self.query("SELECT 1 FROM requests"))
        self.assertFalse(self.fake.calls)

    def test_backup_single_route_after_restart(self):
        other = self.peer()
        owner, inactive = self.open(), other.open()
        alert = mime(22, ADMIN)
        for relay in (owner, inactive):
            with self.assertRaisesRegex(Refusal, "BACKUP_OWNER"):
                relay.deliver(alert, ADMIN)
        prepare_backup(owner, inactive)
        with self.assertRaisesRegex(Refusal, "BACKUP_OWNER"):
            prepare_backup(inactive, owner)
        def submit(relay):
            try:
                relay.deliver(alert, ADMIN)
            except Refusal as error:
                self.assertEqual("BACKUP_OWNER", str(error))
        with ThreadPoolExecutor(2) as threads:
            list(threads.map(submit, [owner, inactive]))
        prepare_backup(self.open(), other.open())
        submit(self.open())
        submit(other.open())
        self.assertEqual([22], [args[0] for args in self.fake.calls])
        self.assertFalse(other.fake.calls)

    def test_backup_legacy_peer(self):
        other = self.peer()
        other.query("INSERT INTO requests VALUES(?,?,22,'unknown',?,'2026-12','2026-12-31')",
                    (key(), sha(ADMIN), self.now-60))
        with self.assertRaisesRegex(Refusal, "RECONCILIATION_REQUIRED"):
            prepare_backup(self.open(), other.open())
        self.assertFalse(self.query("SELECT 1 FROM nhn_backup_owner"))
        other.query("UPDATE requests SET status='accepted'")
        prepare_backup(self.open(), other.open())
        for relay in (self.open(), other.open()):
            relay.deliver(mime(22, ADMIN), ADMIN)
        self.assertFalse(self.fake.calls or other.fake.calls)
        self.assertFalse(self.query("SELECT 1 FROM requests"))
        self.open().deliver(mime(22, ADMIN, "distinct"), ADMIN)
        self.assertEqual(1, len(self.fake.calls))

    def test_fixed_probe_survives_restart_and_legacy_history(self):
        self.fake.route = "OPERATOR"
        raw = mime(26, ADMIN, PROBE_EVENT)
        self.query("INSERT INTO requests VALUES(?,?,26,'accepted',?,'2026-12','2026-12-31')",
                   (key(PROBE_EVENT), sha(ADMIN), self.now-600))
        self.open().deliver(raw, ADMIN)
        with self.assertRaisesRegex(Refusal, "PROBE_REFUSED"):
            self.open().deliver(mime(26, ADMIN, "changed"), ADMIN)
        self.assertFalse(self.fake.calls)
        other = self.peer()
        other.open().deliver(raw, ADMIN)
        other.open().deliver(raw, ADMIN)
        self.assertEqual(1, len(other.fake.calls))

    def test_review_keeps_refusal_and_permits_only_new_event(self):
        for status in ("REFUSED", "REJECTED"):
            case = self.peer("B2")
            case.fake.reply = {"status": status}
            with self.assertRaisesRegex(Refusal, "PROVIDER_UNCONFIRMED"):
                case.open().deliver(mime(), USER)
            case.now += 60
            case.fake.reply = Fake.reply
            relay = case.open()
            with self.assertRaises(Refusal):
                relay.lookup(key(), USER)
            with self.assertRaises(Refusal):
                relay.review_refusal(key(), USER, key("new"))
            with self.assertRaises(Refusal):
                relay.review_refusal(key(), USER, key(), approved=True)
            relay.review_refusal(key(), USER, key("new"), approved=True)
            with self.assertRaises(Refusal):
                relay.deliver(mime(event="other"), USER)
            case.open().deliver(mime(event="new"), USER)
            with self.assertRaises(Refusal):
                relay.deliver(mime(), USER)
            self.assertEqual(2, len(case.fake.calls))
            self.assertEqual([("unknown", status.lower()), ("accepted", "accepted")],
                             case.query("""SELECT status,submission FROM requests JOIN nhn_attempt USING(fingerprint)
                                        ORDER BY started"""))

    def test_unknown_cannot_be_released_by_refusal_review(self):
        self.fake.reply = {"status": "REJECTED", "resultCode": -123, "requestId": "conflict"}
        relay = self.open()
        with self.assertRaises(Refusal):
            relay.deliver(mime(), USER)
        with self.assertRaisesRegex(Refusal, "REVIEW_REQUIRED"):
            relay.review_refusal(key(), USER, key("new"), approved=True)
        self.assertEqual([("unknown",)], self.query("SELECT submission FROM nhn_attempt"))

    def test_lookup_conflict_and_failed_commit(self):
        self.fake.reply = {"status": "UNKNOWN", "requestId": "original"}
        relay = self.open()
        with self.assertRaises(Refusal):
            relay.deliver(mime(), USER)
        self.assertEqual("UNKNOWN", self.open().lookup(key(), USER))
        self.fake.lookup = lambda *args: dict(status="MATCHED", requestId="original", mailSeq=3,
                                             mailStatusCode="SST2", extraneous=True)
        self.assertEqual("UNKNOWN", relay.lookup(key(), USER))
        self.fake.lookup = lambda *args: dict(status="MATCHED", requestId="original", mailSeq=3,
                                             mailStatusCode="SST2")
        self.query("""CREATE TRIGGER deny BEFORE UPDATE ON requests
                   BEGIN SELECT RAISE(IGNORE); END""")
        with self.assertRaisesRegex(Refusal, "RECONCILIATION_REQUIRED"):
            relay.lookup(key(), USER)
        self.assertEqual([(None,)], self.query("SELECT mail_status FROM nhn_attempt"))
        self.query("DROP TRIGGER deny")
        self.assertEqual("SST2", self.open().lookup(key(), USER))
        relay.deliver(mime(), USER)
        self.assertEqual([("ACCEPTED",)], self.query("SELECT event FROM result"))
        self.assertEqual(1, len(self.fake.calls))

    def test_early_lookup_does_not_lose_ack(self):
        relay = self.open()
        def submit(*args):
            self.fake.calls.append(args)
            self.fake.state = "SST1"
            self.assertEqual("SST1", self.open().lookup(key(), USER))
            return self.fake.reply
        self.fake.submit = submit
        relay.deliver(mime(), USER)
        self.open().deliver(mime(), USER)
        self.assertEqual(1, len(self.fake.calls))
        self.assertEqual([("accepted", 3, "SST1")],
                         self.query("SELECT submission,seq,mail_status FROM nhn_attempt"))

    def test_early_failed_or_unauthenticated_lookup_blocks_initial_smtp_success(self):
        for state in ("SST3", "SST7"):
            with self.subTest(state=state):
                case = self.peer("B2")
                case.fake.state = state
                def submit(*args):
                    case.fake.calls.append(args)
                    self.assertEqual(state, case.open().lookup(key(), USER))
                    return case.fake.reply
                case.fake.submit = submit
                response = case.smtp()
                self.assertIn(b"451 Submission not confirmed", response)
                self.assertNotIn(b"250 Accepted", response)
                self.assertEqual([("RECONCILIATION_REQUIRED",)], case.query("SELECT event FROM result"))
                self.assertEqual([("unknown", "accepted", "valid", 3, 0, state)], case.query(
                    """SELECT status,submission,request_id,seq,code,mail_status
                       FROM requests JOIN nhn_attempt USING(fingerprint)"""))
                self.assertIn(b"451 Submission not confirmed", case.smtp())
                self.assertEqual(1, len(case.fake.calls))
                case.fake.state = "SST2"
                if state == "SST7":
                    self.assertEqual("SST2", case.open().lookup(key(), USER))
                    self.assertIn(b"250 Accepted", case.smtp())
                    self.assertEqual([("ACCEPTED",)], case.query("SELECT event FROM result"))
                    self.assertEqual(1, len(case.fake.calls))
                else:
                    self.assertEqual("UNKNOWN", case.open().lookup(key(), USER))
                    case.now += 60
                    with self.assertRaises(Refusal):
                        case.open().deliver(mime(event="new"), USER)
                    case.open().review_refusal(key(), USER, key("new"), approved=True)
                    self.assertIn(b"451 Submission not confirmed", case.smtp())
                    del case.fake.submit
                    case.open().deliver(mime(event="new"), USER)
                    self.assertEqual(2, len(case.fake.calls))

    def test_replaced_ledger_and_partial_restore(self):
        relay = self.open()
        copy = self.ledger.with_name("copy.sqlite")
        shutil.copyfile(self.ledger, copy)
        copy.replace(self.ledger)
        with self.assertRaisesRegex(Refusal, "RESTORE_HOLD"):
            relay.deliver(mime(), USER)
        self.query("DROP TABLE nhn_attempt")
        with self.assertRaisesRegex(Refusal, "RESTORE_HOLD"):
            self.open()
        self.assertFalse(self.fake.calls)

    def test_unauthenticated_hold_can_later_reconcile(self):
        relay = self.open()
        self.fake.reply = TimeoutError()
        with self.assertRaises(Refusal):
            relay.deliver(mime(), USER)
        self.fake.state = "SST7"
        self.assertEqual("SST7", relay.lookup(key(), USER))
        with self.assertRaisesRegex(Refusal, "REVIEW_REQUIRED"):
            relay.review_refusal(key(), USER, key("new"), approved=True)
        self.now += 60
        with self.assertRaises(Refusal):
            self.open().deliver(mime(event="new"), USER)
        self.fake.state = "SST2"
        self.assertEqual("SST2", self.open().lookup(key(), USER))
        relay.deliver(mime(), USER)
        self.assertEqual(1, len(self.fake.calls))

    def test_delivery_failure_not_an_automatic_resend(self):
        for accepted in (True, False):
            case = self.peer("B2")
            relay = case.open()
            if accepted:
                relay.deliver(mime(), USER)
            else:
                case.fake.reply = TimeoutError()
                with self.assertRaises(Refusal):
                    relay.deliver(mime(), USER)
                case.fake.reply = Fake.reply
            case.now += 60
            case.fake.state = "SST3"
            self.assertEqual("SST3", relay.lookup(key(), USER))
            with self.assertRaisesRegex(Refusal, "RECONCILIATION_REQUIRED"):
                case.open().deliver(mime(event="new"), USER)
            relay.review_refusal(key(), USER, key("new"), approved=True)
            with self.assertRaises(Refusal):
                relay.deliver(mime(), USER)
            case.open().deliver(mime(event="new"), USER)
            self.assertEqual(2, len(case.fake.calls))
            self.assertEqual([("SST3",)], case.query(
                "SELECT mail_status FROM nhn_attempt WHERE fingerprint=?", (key(),)))

    def test_multiple_reviews_are_conjunctive_but_each_new_event_can_proceed(self):
        relay = self.open()
        for event in ("one", "two"):
            relay.deliver(mime(event=event), USER)
            self.now += 20
        self.fake.state = "SST3"
        for event in ("one", "two"):
            self.assertEqual("SST3", relay.lookup(key(event), USER))
        relay.review_refusal(key("one"), USER, key("next-one"), approved=True)
        with self.assertRaisesRegex(Refusal, "RECONCILIATION_REQUIRED"):
            relay.deliver(mime(event="next-one"), USER)
        relay.review_refusal(key("two"), USER, key("next-two"), approved=True)
        with self.assertRaisesRegex(Refusal, "RECONCILIATION_REQUIRED"):
            relay.deliver(mime(10, ADMIN, "next-one"), ADMIN)
        for event in ("next-two", "next-one"):
            with self.assertRaisesRegex(Refusal, "RECONCILIATION_REQUIRED"):
                relay.deliver(mime(event="unrelated"), USER)
            self.open().deliver(mime(event=event), USER)
            self.now += 20
        relay.deliver(mime(event="unrelated"), USER)
        for event in ("one", "two"):
            with self.assertRaisesRegex(Refusal, "RECONCILIATION_REQUIRED"):
                relay.deliver(mime(event=event), USER)
        self.assertEqual(5, len(self.fake.calls))

    def test_ignored_reservation_or_ack_write(self):
        relay = self.open()
        for table in ("requests", "nhn_attempt", "result"):
            self.query(f"CREATE TRIGGER refuse BEFORE INSERT ON {table} BEGIN SELECT RAISE(IGNORE); END")
            with self.assertRaisesRegex(Refusal, "RECONCILIATION_REQUIRED"):
                relay.deliver(mime(), USER)
            self.query("DROP TRIGGER refuse")
            if table != "result":
                self.assertFalse(self.fake.calls)
                self.assertFalse(self.query("SELECT 1 FROM requests"))
        self.assertEqual([("attempting",)], self.query("SELECT submission FROM nhn_attempt"))
        with self.assertRaises(Refusal):
            self.open().deliver(mime(), USER)
        self.assertEqual("SST2", relay.lookup(key(), USER))
        self.open().deliver(mime(), USER)
        self.assertEqual(1, len(self.fake.calls))
