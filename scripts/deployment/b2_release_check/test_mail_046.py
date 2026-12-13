"""WI046. Packaged sender and policy rehearsal, only loopback and Java dry."""
import json
import re
import shutil
import smtplib
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import uuid
from contextlib import closing
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from io import BytesIO
from pathlib import Path
from textwrap import dedent
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_046 as r
import test_release as fixtures


MAIL = 'd89b841b6dd8d5af96f17b3636835ad2c11007f8942702a5108107399aed77f3'
WEB = '648bf06c3772ddadad7354595b8591d28dfee39c847bacebe43cd33dca0b70a0'
SUMS = 'a928560ea5e4c7d11dce0c8011b45011f6995ed8b434e29c05887e97cdfa686e'
MEMBER = 'member@example.org'
CONTACT = 'fixture' + '@gmail.com'
NOW = 1800000000
rt = r.load(r.HERE/'runtime.py')
adapter = r.load(r.HERE/'policy_046.py')
with ZipFile(BytesIO(r.checked(r.OUT/'mail.zip', MAIL))) as z:
    files = {n:z.read(n) for n in z.namelist()}
with patch.object(Path, 'read_text', side_effect=FileNotFoundError):
    relay = r.load(r.HERE/'assemble.py').load(Path('relay.py'), files['relay.py'])
r.need(relay.RECIPIENT_HASH == relay.SERVICE_HASH == '')


def message(kind, address=MEMBER, key=''):
    msg = EmailMessage()
    msg['From'], msg['To'] = relay.SENDER, address
    if kind in (1,3):
        src = r.HERE.parents[2]/'src/main/java/com/atstudio/atstudio/service/EmailService.java'
        method = 'buildResetEmailBody' if kind == 3 else 'buildVerificationEmailBody'
        template = dedent(re.search(r'private String ' + method + r'.*?return """\n(.*?)\s*"""\.formatted',
                                    src.read_text(encoding='utf-8'), re.S)[1])
        link = 'https://atmusic.co.kr/' + ('password-reset' if kind == 3 else 'email-verify') + '?token=' + str(uuid.uuid4())
        html = template % (('Fixture',link) if kind == 3 else ('Fixture',link,link))
        msg['Subject'] = relay.RESET if kind == 3 else relay.VERIFY
    else:
        subject, = (s for s,v in relay.BILLING_TYPES.items() if v == kind)
        msg['Subject'] = subject
        msg['X-ATStudio-Billing-Event'] = relay.sha(str(kind) + key)
        title = subject.split('[AT.M] ')[1]
        body = f'안내</p><p>결제 문의 및 권리행사 접수처: {CONTACT}'
        if kind == 17:
            body = '관리자 결제 점검 화면에서 이슈 1번을 확인해 주세요.'
        if kind == 21:
            body = '관리자 문의 관리에서 접수번호 1번을 확인해 주세요.'
        if kind == 22:
            body = '백업 점검 항목<br>CAPTURE_FAILED'
        if kind in (23,24):
            body = f'안내</p><p><a href="https://atmusic.co.kr/notices/1">변경 공지 보기</a></p><p>문의: {CONTACT}'
        if kind == 25:
            body = (f'초대</p><p><a href="https://atmusic.co.kr/marketing/unsubscribe#token={"a"*43}">'
                    f'무료 수신거부</a></p><p>발신자: AT.M · 문의: {CONTACT}')
        html = f'<div><h2>{title}</h2><p>{body}</p></div>'
    msg.set_content(html, subtype='html', charset='utf-8')
    return msg.as_bytes()


class Sink:
    def __init__(self):
        self.calls = []
        self.validations = []

    def validate(self, kind, fields):
        self.validations.append(kind)

    def submit(self, kind, fields):
        self.calls.append(kind)


class Package(unittest.TestCase):
    def setUp(self):
        self.case = fixtures.Release()
        self.case.setUp()
        for key in ('TOSS_CLIENT_KEY','TOSS_SECRET_KEY'):
            self.case.private[key] += 'XX'
            self.case.pins[key] = rt.sha(self.case.private[key])
        self.tmp = tempfile.TemporaryDirectory(dir=r.OUT)
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        self.policy = adapter.relay_policy(CONTACT, approved_contact_sha=rt.sha(CONTACT))
        self.sink = Sink()
        self.db = self.work/'test.db'
        self.app = relay.SalesRelay(self.db, self.policy, self.sink, clock=lambda:NOW)

    def test_inventory(self):
        with ZipFile(BytesIO(r.checked(r.OUT/'release.zip', WEB))) as web:
            inv = {name:r.sha(web.read(name)) for name in web.namelist()}
            self.assertEqual(len(inv),153)
            self.assertEqual(''.join(f'{inv[n]}  {n}\n' for n in sorted(inv)).encode(),
                             r.checked(r.OUT/'SHA256SUMS', SUMS))
            self.assertEqual(inv.pop('app.jar'),r.JAR_SHA)
            self.assertEqual(r.sha(''.join(f'{inv[n]}  {n[9:]}\n' for n in sorted(inv)).encode()),r.FRONTEND_SHA)
        self.assertEqual(json.loads(files['sales-artifacts.json']),
                         {'app.jar':r.JAR_SHA, **{n:r.sha(v) for n,v in files.items() if n.startswith('classes/')}})
        for path in (r.APP,r.UI/'frontend.sha256',r.HERE/'policy_046.py'):
            with patch.dict(r.PINS,{path:'0'*64}),self.assertRaisesRegex(ValueError,'INPUT_DRIFT'):
                r.read(path)

    def test_binding(self):
        def bind(app=r.JAR_SHA,mail=MAIL):
            c = self.case
            return adapter.bindings(rt,c.private,c.pins,consent=c.consent,manifest=c.manifest,
                                    app_sha=app,sender_sha=mail,approved_sender_sha=MAIL)
        env,policy = bind()
        self.assertEqual(env['APP_MAIL_CAMPAIGNS_DISPATCH_ENABLED'],'true')
        self.assertEqual(json.loads(policy),self.policy)
        with self.assertRaises(ValueError):
            bind(app='0'*64)
        with self.assertRaises(ValueError):
            bind(mail='0'*64)
        with self.assertRaises(ValueError):
            adapter.relay_policy(CONTACT,approved_contact_sha='0'*64)
        for k,v in [('monthlyLimit',501),('recipientDailyLimit',16),('minimumIntervalSeconds',1),
                    ('recipientPolicy','allowlist'),('operationalNotices',False)]:
            with self.assertRaises(relay.Refusal):
                relay.sales_policy({**self.policy,k:v})

    def test_no_ad_no_invalid(self):
        for domain in ('test.invalid','nested.Example.INVALID','a.INvalid.', 'test.invalid..'):
            address = 'person@' + domain
            with self.assertRaisesRegex(relay.Refusal,'RECIPIENT_REFUSED'):
                self.app.deliver(b'',address)
        self.assertTrue(self.app.accepts('person@invalid.example.org'))
        for k in (17,21,22,25):
            with self.assertRaisesRegex(relay.Refusal,'TYPE_REFUSED' if k == 25 else 'OPERATOR_RECIPIENT_REFUSED'):
                self.app.deliver(message(k),MEMBER)
        self.assertEqual((self.sink.calls,self.sink.validations),([],[]))
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM requests').fetchone(),(0,))

    def test_native(self):
        (self.work/'app.jar').write_bytes(r.read(r.APP))
        (self.work/'classes').mkdir()
        for name,body in files.items():
            if name.startswith('classes/'):
                (self.work/name).write_bytes(body)

        def validate(kind, fields):
            values = [*fields,'fixture','fixture','ncp:mail:kr:fixture:atstudio-mail']
            raw = b''.join(struct.pack('>I',len(s.encode())) + s.encode() for s in values)
            proc = subprocess.run([shutil.which('java'),'-Xmx96m','-Dloader.path=classes',
                                   '-Dloader.main=SalesMailSubmit','-cp','app.jar',
                                   'org.springframework.boot.loader.launch.PropertiesLauncher','dry',str(kind)],
                                  input=raw,capture_output=True,cwd=self.work,timeout=35)
            self.assertEqual(proc.returncode,int(kind == 25))
        self.sink.validate = validate
        positive = [1,3,*range(10,25)]
        for kind in positive:
            with self.subTest(kind=kind):
                address = CONTACT if kind in (17,21,22) else MEMBER
                self.app.deliver(message(kind,address),address)
        self.assertEqual(self.sink.calls,positive)
        validate(25,relay.parse_message(message(25),MEMBER,'https://atmusic.co.kr/',True))

    def test_loopback(self):
        with relay.SMTPServer(('127.0.0.1',0),relay.SMTP) as server:
            server.password,server.relay = b'fixture',self.app
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with smtplib.SMTP('127.0.0.1',server.server_address[1],timeout=5,local_hostname='localhost') as smtp:
                    smtp.ehlo()
                    self.assertEqual(smtp.mail(relay.SENDER)[0],530)
                    smtp.login('atstudio-app','fixture')
                    smtp.mail(relay.SENDER)
                    self.assertEqual(smtp.rcpt('fixture@demo.InValid.')[0],550)
                    for kind,expected in ((25,451),(24,250)):
                        smtp.mail(relay.SENDER)
                        self.assertEqual(smtp.rcpt(MEMBER)[0],250)
                        self.assertEqual(smtp.data(message(kind))[0],expected)
                self.assertEqual(self.sink.calls,[24])
            finally:
                server.shutdown()
                thread.join(timeout=5)
                self.assertFalse(thread.is_alive())

    def seed(self,n):
        day = datetime.fromtimestamp(NOW,timezone(timedelta(hours=9))).date().isoformat()
        with closing(sqlite3.connect(self.db)) as db:
            db.executemany('INSERT INTO requests VALUES (?,?,?,?,?,?,?)',
                           [(relay.sha(str(i)),relay.sha(MEMBER if i<14 else str(i)),10,
                             'accepted' if i<14 else 'unknown',NOW-10,day[:7],day) for i in range(n)])
            db.commit()
        self.app.deliver(message(10),MEMBER)
        self.app.deliver(message(10),MEMBER)
        self.assertEqual(self.sink.calls,[10])

    def test_daily(self):
        self.seed(14)
        upper = MEMBER.upper()
        with self.assertRaisesRegex(relay.Refusal,'RECIPIENT_DAILY_LIMIT'):
            self.app.deliver(message(11,upper),upper)

    def test_monthly(self):
        self.seed(499)
        with self.assertRaisesRegex(relay.Refusal,'MONTHLY_LIMIT'):
            self.app.deliver(message(17,CONTACT),CONTACT)

    def test_cooldown(self):
        self.app.deliver(message(10),MEMBER)
        with self.assertRaisesRegex(relay.Refusal,'RECIPIENT_COOLDOWN'):
            self.app.deliver(message(10,key='next'),MEMBER)
        self.app.clock = lambda:NOW+5
        self.app.deliver(message(10,key='next'),MEMBER)
        self.assertEqual(self.sink.calls,[10,10])


if __name__ == '__main__':
    unittest.main(verbosity=2)
