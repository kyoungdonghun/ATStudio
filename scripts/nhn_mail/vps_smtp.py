"""Local NHN successor. SMTP and MIME adapted from restricted-mail/relay.py.
No legacy module import, routing pin access or listener startup.
"""
import base64
import binascii
import hashlib
import hmac
import re
import socketserver
from email import policy
from email.parser import BytesParser
from email.utils import getaddresses

SENDER = "noreply@atmusic.co.kr"
VERIFY = "[AT.M] 이메일 인증을 완료해주세요"
RESET = "[AT.M] 비밀번호 재설정 안내"
PREFIX = "https://atmusic.co.kr/"
MAX_SIZE = 32768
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
    "[AT.M] 관리자 알림 수신 시험": 26,
}


class Refusal(Exception):
    """Only these internally generated reason codes may be logged."""


def require(condition, reason):
    if not condition:
        raise Refusal(reason)


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def parse_message(raw, recipient, prefix=PREFIX, billing=True):
    require(len(raw) <= MAX_SIZE, "SIZE_REFUSED")
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    for header, expected in (("From", SENDER), ("To", recipient)):
        headers = msg.get_all(header, [])
        require(len(headers) == 1 and not headers[0].defects
                and [x[1] for x in getaddresses(headers)] == [expected], "HEADER_REFUSED")
    require(not any(msg.get_all(x) for x in ("Cc", "Bcc", "Resent-To", "Resent-Cc", "Resent-Bcc")),
            "HEADER_REFUSED")
    subjects = msg.get_all("Subject", [])
    require(len(subjects) == 1 and not subjects[0].defects, "TYPE_REFUSED")
    subject = str(subjects[0])
    require(subject in (VERIFY, RESET) or (billing and subject in BILLING_TYPES), "TYPE_REFUSED")
    parts = [part for part in msg.walk() if part.get_content_type() == "text/html"]
    require(len(parts) == 1, "TEMPLATE_REFUSED")
    html = parts[0]
    require(html.get_content_charset() == "utf-8" and
            html.get("Content-Transfer-Encoding", "7bit").lower() in
            ("base64", "quoted-printable", "7bit", "8bit"), "TEMPLATE_REFUSED")
    try:
        body = html.get_content(errors="strict")
    except UnicodeError:
        raise Refusal("TEMPLATE_REFUSED") from None
    require(all(not part.defects and not part.get_filename() and
                all(len(part.get_all(header, [])) <= 1 for header in
                    ("Content-Type", "Content-Transfer-Encoding", "Content-Disposition")) and
                part.get_content_disposition() != "attachment" and
                part.get_content_type() in ("text/html", "multipart/mixed", "multipart/related")
                for part in msg.walk()), "TEMPLATE_REFUSED")
    if subject in BILLING_TYPES:
        keys = msg.get_all("X-ATStudio-Billing-Event", [])
        require(len(keys) == 1 and re.fullmatch(r"[0-9a-f]{64}", str(keys[0]).strip()), "EVENT_REFUSED")
        require(len(list(msg.walk())) == 1, "TEMPLATE_REFUSED")
        return [recipient, subject, body.rstrip("\r\n"), str(keys[0]).strip()]
    require(not msg.get_all("X-ATStudio-Billing-Event"), "EVENT_REFUSED")
    links = set(re.findall(r'href="([^"]+)"', body))
    require(len(links) == 1, "LINK_REFUSED")
    link = links.pop()
    kind = "password-reset" if subject == RESET else "email-verify"
    require(re.fullmatch(re.escape(prefix + kind) + r"\?token=[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", link),
            "LINK_REFUSED")
    return [recipient, subject, body, link]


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


# Check the same template boundaries before spending a claim and before replay ACK.
AUTH_DIGEST = {
    1: "1e816409b06f7c9dd486640a04db2e330cffe7e524f96b5a6bad67a15ec5989d",
    3: "4e7c1310b432f02b32325ab199bff3b8c6694f35c5bf075ccb89e7055449490e",
}
ESC = r"""(?:[^<>&"'\x00-\x1f\x7f]|<br>|&(?:lt|gt|amp|quot|#39);)"""
CONTACT = r"[A-Za-z0-9._%+-]{1,64}@gmail\.com</p></div>"
BACKUP = ("(?:CAPTURE_FAILED|CAPTURE_INCOMPLETE|MAINTENANCE_REQUIRES_OPERATOR|CAPTURE_26H_STALE|"
          "CAPTURE_MISSED|SCHEDULE_NOT_CONFIGURED|INDEPENDENT_COPY_8D_STALE|DISPATCH_REQUIRES_OPERATOR)")
NOTICE = ESC + r'{1,3200}</p><p><a href="https://atmusic\.co\.kr/notices/[1-9][0-9]{0,18}">변경 공지 보기</a></p><p>문의: ' + CONTACT
STANDARD = ESC + r"{1,1500}</p><p>결제 문의 및 권리행사 접수처: " + CONTACT
TAIL = {
    17: r"관리자 결제 점검 화면에서 이슈 [1-9][0-9]{0,18}번을 확인해 주세요\.</p></div>",
    21: r"관리자 문의 관리에서 접수번호 [1-9][0-9]{0,18}번을 확인해 주세요\.</p></div>",
    22: r"(?:시험 알림<br>)?백업 점검 항목<br>" + BACKUP + "(?:<br>" + BACKUP + "){0,7}</p></div>",
    23: NOTICE, 24: NOTICE,
    26: r"운영 메일 발송 경로에서 보낸 시험 알림입니다\. 별도 조치는 필요하지 않습니다\.</p></div>",
}


def validate(kind, fields):
    _, title, body, key = fields
    for i, field in enumerate(fields):
        maximum = 24000 if i == 2 and kind >= 18 else 8192
        require(0 < len(field.encode()) <= maximum, "FIELD_REFUSED")
    if kind in AUTH_DIGEST:
        template, count = re.subn(r"""<strong>(?:[^<>&"'\x00-\x1f\x7f]|&(?:lt|gt|amp|quot|#39);){1,100}</strong>""",
                                  "<strong>NICK</strong>", body, count=1)
        require(count == 1 and "LINK" not in template and
                sha(template.replace(key, "LINK").replace("\r\n", "\n").strip()) == AUTH_DIGEST[kind],
                "TEMPLATE_REFUSED")
        return sha(key)
    prefix = "<div><h2>" + title.removeprefix("[AT.M] ") + "</h2><p>"
    require(body.startswith(prefix) and re.fullmatch(TAIL.get(kind, STANDARD), body[len(prefix):]),
            "TEMPLATE_REFUSED")
    return sha("billing|" + key)

