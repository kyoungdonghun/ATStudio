"""Offline Windows acceptance for the opt-in sales journey. No remote targets."""
from contextlib import contextmanager, ExitStack
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
import argparse
import base64
import hashlib
from html.parser import HTMLParser
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
from socketserver import ThreadingTCPServer, StreamRequestHandler
import subprocess
import sys
from threading import Thread, Event
import time
from urllib.parse import quote
import uuid
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/sales_migration'))
import rehearse as r

RELEASE = 'ats-local-14r-20261220'
MODE = 'JOURNEY ' + RELEASE
RELEASE18 = 'ats-local-18-20261220'
RELEASE16 = 'ats-local-16-20261220'
HOST = '127.0.0.1'
BUYER = 'buyer@example.invalid'
SHA = '81fd3fb74688f7a9d9cd5392d1e4dfa68354ced183bb074c8d263eecb7089128'
SCENARIOS = ('success', 'lost', 'mismatch', 'refusal', 'issue-mismatch', 'smtp', 'delete-pending')
DECLINED = ('refusal', 'delete-pending')
TOKEN = r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}'
VERIFY_URL = re.compile(r'http://127[.]0[.]0[.]1:18084/email-verify[?]token=(' + TOKEN + ')')


class VerificationLink(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
        self.fallbacks = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.hrefs.extend(v for k,v in attrs if k == 'href')

    def handle_data(self, data):
        if '/email-verify' in data:
            self.fallbacks.append(data.strip())

    def token(self):
        if len(self.hrefs) == 1 and self.hrefs == self.fallbacks:
            match = VERIFY_URL.fullmatch(self.hrefs[0])
            if match:
                return match[1]
        return None


class Lab:
    def __init__(self, scenario='success', *, annual=False):
        self.amount = 99000 if annual else 9900
        if scenario not in SCENARIOS:
            raise ValueError('Unknown local scenario')
        self.scenario = scenario
        self.issues = self.charges = self.mails = 0
        self.accepted = self.deletes = self.rejects = self.requests = 0
        self.customer = None
        self.order = None
        self.attempts = []
        self.verified = Event()

    def token(self):
        if not self.verified.wait(15):
            raise RuntimeError('Verification mail not captured')
        return self.verification


class Mail(StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(12)
        lab = self.server.lab
        self.wfile.write(b'220 local ESMTP\r\n')
        recipient = False
        while line := self.rfile.readline(4096):
            command = line.upper().strip()
            if command.startswith(b'QUIT'):
                self.wfile.write(b'221 bye\r\n')
                return
            if command.startswith(b'RCPT TO:'):
                recipient = command == b'RCPT TO:<' + BUYER.upper().encode() + b'>'
                if recipient and lab.scenario == 'smtp' and not lab.rejects:
                    lab.rejects += 1
                    self.wfile.write(b'550 test refusal\r\n')
                    return
                if not recipient:
                    self.wfile.write(b'550 fixture only\r\n')
                    return
            if command == b'DATA':
                if not recipient:
                    return
                self.wfile.write(b'354 data\r\n')
                data = bytearray()
                while len(data) < 1000000:
                    part = self.rfile.readline(16384)
                    if part == b'.\r\n':
                        break
                    if not part:
                        return
                    data.extend(part)
                else:
                    return
                msg = BytesParser(policy=policy.default).parsebytes(bytes(data))
                lab.mails += 1
                link = VerificationLink()
                for item in msg.walk():
                    if item.get_content_type() == 'text/html':
                        link.feed(item.get_content())
                link.close()
                if found := link.token():
                    lab.verification = found
                    lab.verified.set()
                recipient = False
            self.wfile.write(b'250 local\r\n')


class Billing(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def authorized(self):
        self.server.lab.requests += 1
        local = 'Basic ' + base64.b64encode(b'test_sk_local_inert:').decode()
        return self.headers.get_all('Authorization') == [local]

    def do_DELETE(self):
        lab = self.server.lab
        if not self.authorized() or self.path != '/delete/local-billing-14' or not lab.issues:
            return self.send_error(400)
        lab.deletes += 1
        self.send_response(202 if lab.scenario == 'delete-pending' else 200)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_POST(self):
        lab = self.server.lab
        n = int(self.headers.get('Content-Length', 0))
        if not self.authorized() or self.headers.get_content_type() != 'application/json' or not 0 < n < 16384:
            return self.send_error(400)
        req = json.loads(self.rfile.read(n))
        customer = req.get('customerKey')
        if self.path == '/issue' and customer and req.get('authKey') == 'mock-journey-14':
            lab.issues += 1
            lab.customer = customer
            response = dict(billingKey='local-billing-14', method='CARD', customerKey=customer)
            if lab.scenario == 'issue-mismatch':
                response['customerKey'] = 'different-synthetic-customer'
        elif (self.path == '/charge/local-billing-14' and customer and customer == lab.customer
              and req.get('amount') == lab.amount and req.get('orderId') and req.get('orderName')
              and req.get('customerEmail') == BUYER and self.headers.get('Idempotency-Key','').strip()):
            lab.charges += 1
            lab.attempts.append((req['orderId'], self.headers['Idempotency-Key']))
            lab.order = req['orderId']
            if lab.scenario in DECLINED:
                return self.respond(403, dict(code='REJECT_CARD_PAYMENT', message='Synthetic refusal'))
            lab.accepted += 1
            if lab.scenario == 'lost':
                # Count provider-side success and close before sending even a status line.
                self.close_connection = True
                return
            response = dict(status='DONE', method='CARD', customerKey=customer, totalAmount=lab.amount,
                            paymentKey='local-payment-14' if lab.charges == 1 else 'local-payment-14-'+str(lab.charges),
                            orderId=req['orderId'], currency='KRW',
                            approvedAt=datetime.now(timezone.utc).isoformat())
            if lab.scenario == 'mismatch':
                response['totalAmount'] += 1
            elif lab.scenario == 'smtp':
                # A payment can lack the customer key present in the separate billing-key response.
                del response['customerKey']
                response.update(method='카드', card=dict(number='000000******0014', amount=lab.amount,
                                                       cardType='신용', ownerType='개인'))
        else:
            return self.send_error(400)
        self.respond(200, response)

    def respond(self, status, response):
        data = json.dumps(response).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def listeners():
    lines = subprocess.check_output(['netstat', '-ano', '-p', 'tcp']).decode(errors='replace').splitlines()
    return [x for line in lines if len(x := line.split()) >= 5 and x[1].endswith(':18083') and x[2].endswith(':0')]


@contextmanager
def journey(scenario='success', *, stage16=False, annual=False, pricing=False, renew=False):
    if renew and (not pricing or scenario != 'success'):
        raise ValueError('Renewal requires pricing success fixture')
    if annual and not stage16:
        raise ValueError('Yearly fixture requires stage 16')
    if pricing and not stage16:
        raise ValueError('Pricing requires the annual journey')
    release = RELEASE18 if pricing else RELEASE16 if stage16 else RELEASE
    build = 'sales-journey18-java' if pricing else 'sales-journey16-java' if stage16 else 'sales-journey-java'
    if not __debug__ or listeners():
        raise RuntimeError('Enable assertions and reserve an unused local port')
    jar, = (ROOT/'build'/build/'libs').glob('*-sales-release.jar')
    with zipfile.ZipFile(jar) as z:
        assert z.read('BOOT-INF/classes/atstudio-sales-release-id').decode() == release
    print('jar', hashlib.sha256(jar.read_bytes()).hexdigest(), flush=True)
    lab = Lab(scenario, annual=annual)
    lab.release = release
    with ExitStack() as stack:
        prior = r.p.RELEASE
        stack.callback(setattr, r.p, 'RELEASE', prior)
        r.p.RELEASE = release
        fx = stack.enter_context(r.fixture())
        root = Path(fx['RECEIPT']).parent
        assert hashlib.sha256((root/'public/tracks/audio/source.wav').read_bytes()).hexdigest() == SHA
        env = {'ATS_11B_'+k: str(fx[k]) for k in ['PORT','USER','PASSWORD','PUBLIC','PRIVATE','RECEIPT']}
        env.update({k:os.environ[k] for k in ('SystemRoot','TEMP','TMP')})
        for name, cls, handler in [('MAIL', ThreadingTCPServer, Mail), ('TOSS', ThreadingHTTPServer, Billing)]:
            server = stack.enter_context(cls((HOST, 0), handler))
            server.lab = lab
            Thread(target=server.serve_forever, daemon=True).start()
            stack.callback(server.shutdown)
            env['ATS_14_'+name+'_PORT'] = str(server.server_port if name=='TOSS' else server.server_address[1])
        log = stack.enter_context((root/'java.log').open('wb'))
        if renew:
            env['ATS_18_RENEW_ONCE'] = '1'
        proc = subprocess.Popen(['C:/Program Files/Java/jdk-17/bin/java.exe', '-Xmx432m',
                                 '-Djava.net.preferIPv4Stack=true', '-Djava.io.tmpdir='+str(root.parent),
                                 '-jar', str(jar), '--journey-local'], env=env, cwd=root,
                                stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.PIPE if renew else subprocess.DEVNULL)
        try:
            def own():
                rows = listeners()
                return proc.poll() is None and len(rows)==1 and rows[0][1]=='127.0.0.1:18083' and rows[0][-1]==str(proc.pid)
            lab.own = own
            if renew:
                def renew_once():
                    assert own() and lab.charges == lab.accepted == 1
                    with proc.stdin:
                        proc.stdin.write(b'ATS18_RENEW_ONCE\n')
                    for _ in range(200):
                        markers = (root/'java.log').read_bytes()
                        if b'ATS18_RENEW_OK' in markers:
                            return
                        if b'ATS18_RENEW_FAILED' in markers or proc.poll() is not None:
                            break
                        time.sleep(.1)
                    raise RuntimeError(f'Renewal signal incomplete, mock charges={lab.charges}')
                lab.renew_once = renew_once
            for _ in range(120):
                if own():
                    break
                if proc.poll() is not None:
                    text = (root/'java.log').read_text(errors='replace')
                    print('Startup', re.findall(r'Caused by: ([A-Za-z0-9.]+)', text)[-4:])
                    raise RuntimeError('Local startup failed')
                time.sleep(.5)
            assert own()
            yield fx, lab
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(15)
    assert not listeners()


def replay(fx, lab):
    sql = fx['sql']

    def counts(expected, *tables):
        for table in tables:
            count = sql('SELECT COUNT(*) FROM '+table)
            assert count == str(expected), (table, count)

    def no_purchase():
        counts(0, 'sales_entitlement', 'sales_order_period', 'user_subscriptions', 'subscription_payments',
               'licenses', 'sales_license_period', 'track_downloads')
        assert sql("SELECT COUNT(*) FROM billing_mail_notices WHERE kind='PAYMENT_SUCCEEDED'") == '0'

    def call(path, status=200, body=None, actor=None, headers=None, binary=False):
        assert lab.own()
        conn = http.client.HTTPConnection(HOST, 18083, timeout=20)
        hdr = {'X-ATStudio-Client-IP': HOST, 'X-ATStudio-App-Mode': MODE, **(headers or {})}
        hdr = {k:v for k,v in hdr.items() if v is not None}
        if actor:
            hdr['Authorization'] = 'Bearer '+actor
        if body is not None:
            hdr['Content-Type'] = 'application/json'
        try:
            conn.request('GET' if body is None else 'POST', '/api/'+path,
                         None if body is None else json.dumps(body), hdr)
            response = conn.getresponse()
            data = response.read()
            print(path.partition('?')[0], response.status, flush=True)
            if response.status not in (status if isinstance(status, tuple) else (status,)):
                code = re.search(rb'"errorCode"\s*:\s*"([A-Z_0-9]+)"', data)
                raise RuntimeError('Unexpected response ' + (code[1].decode() if code else 'unknown'))
            assert response.getheader('X-ATStudio-App-Mode') == MODE
            if response.status >= 400 or not data:
                return None
            return data if binary else json.loads(data)
        finally:
            conn.close()

    def login(email, password):
        return call('auth/login', body=dict(email=email, password=password))['data']['accessToken']

    caps = call('utils/public-capabilities')['data']
    assert caps['sales']['phase'] == 'JOURNEY' and caps['sales']['releaseId'] == RELEASE
    password = 'At!'+secrets.token_hex(8)
    versions = {k+'Version':caps['signupPolicies'][k]['version'] for k in ['terms','privacy','marketing']}
    registration = dict(email=BUYER, nickname='Buyer14', password=password, userType='INDIVIDUAL',
                        job='EDITOR', phonePersonal='010-0000-0014', adultConfirmed=True,
                        termsAgreed=True, privacyAgreed=True, marketingAgreed=False, **versions)
    for marker in (None, 'stale'):
        call('users', 409, registration, headers={'X-ATStudio-App-Mode':marker})
    call('users', 403, {**registration, 'email':'other@example.invalid'})
    assert lab.mails == lab.rejects == 0
    if lab.scenario == 'smtp':
        call('users', 503, registration)
        assert lab.rejects == 1 and lab.mails == 0 and not lab.verified.is_set()
        counts(0, 'email_verification_tokens')
        assert sql("SELECT COUNT(*) FROM users WHERE email='buyer@example.invalid'") == '0'
    call('users', 201, registration)
    verify_path = 'auth/verify-email?token='+quote(lab.token(), safe='')
    call(verify_path+'&token='+str(uuid.uuid4()), 400)
    call('auth/verify-email?token='+str(uuid.uuid4()), 400)
    assert sql("SELECT is_verified FROM users WHERE email='buyer@example.invalid'") == '0'
    call('auth/login', 403, dict(email=BUYER, password=password))
    call(verify_path)
    call(verify_path, 400)
    buyer_id = int(sql("SELECT id FROM users WHERE is_verified=1 AND email='buyer@example.invalid'"))
    assert buyer_id > 2 and lab.mails == 1
    if lab.scenario == 'smtp':
        assert buyer_id > 3
    buyer = login(BUYER, password)
    download = 'tracks/1/download'
    call(download, 403, actor=buyer)
    service = 'payments/billing-agreements/'
    body = dict(subscriptionId=1, billingCycle='MONTHLY', purpose='SUBSCRIBE')
    prepared = call(service+'prepare', 201, body, buyer, {'Idempotency-Key':str(uuid.uuid4())})['data']
    quote_data = prepared['purchaseQuote']
    assert len(quote_data['confirmations']) == 5 and prepared['amount'] == 9900
    pair = dict(orderId=prepared['orderId'], quoteId=quote_data['quoteId'])
    confirm = dict(**pair, amount=9900, authKey='mock-journey-14', customerKey=prepared['checkout']['customerKey'])
    for checks, renewal in [([True]*4+[False], True), ([True]*5, False)]:
        call(service+'consent', 400, dict(**pair, confirmations=checks, renewalAccepted=renewal), buyer)
    call(service+'confirm', 400, confirm, buyer)
    assert lab.requests == 0
    counts(0, 'sales_order_consent')
    no_purchase()
    call(service+'consent', 200, dict(**pair, confirmations=[True]*5, renewalAccepted=True), buyer)
    counts(1, 'sales_order_consent')
    if lab.scenario not in ('success', 'smtp'):
        expected = 'FAILED' if lab.scenario in DECLINED else 'PENDING_PROVIDER_CONFIRMATION'
        charges = int(lab.scenario != 'issue-mismatch')
        deletes = int(lab.scenario in DECLINED)
        for _ in range(2):
            call(service+'confirm', 400, confirm, buyer)
            assert lab.requests == 1 + charges + deletes and lab.issues == 1
            assert lab.charges == charges and lab.deletes == deletes
            assert lab.accepted == int(lab.scenario in ('lost', 'mismatch'))
            assert not charges or lab.order == prepared['orderId']
            assert sql('SELECT status FROM payment_orders') == expected
            assert sql('SELECT provider_attempt FROM payment_orders') == '1'
            assert sql("SELECT COUNT(*) FROM billing_agreements WHERE status='ACTIVE'") == '0'
            if lab.scenario == 'delete-pending':
                assert sql("""SELECT COUNT(*) FROM billing_agreements b
                    JOIN payment_reconciliation_incidents i ON i.billing_agreement_id=b.id
                    WHERE b.billing_key_ciphertext IS NOT NULL AND b.billing_key_fingerprint IS NOT NULL
                    AND b.status='CANCELLED' AND b.billing_key_cleanup_status='PENDING_PROVIDER_CONFIRMATION'
                    AND i.status='OPEN' AND i.issue_type='LOCAL_DONE_PROVIDER_NOT_DONE'
                    AND i.provider_status='BILLING_KEY_DELETE_FAILED'
                    AND i.failure_code='BILLING_KEY_DELETE_EXCEPTION' AND i.occurrence_count=1""") == '1'
            elif lab.scenario == 'refusal':
                assert sql("""SELECT COUNT(*) FROM billing_agreements WHERE billing_key_ciphertext IS NULL
                            AND billing_key_fingerprint IS NULL""") == '1'
                assert sql("SELECT COUNT(*) FROM payment_reconciliation_incidents WHERE status='OPEN'") == '0'
            call(download, 403, actor=buyer)
            no_purchase()
            assert lab.mails == 1
        call('auth/logout', 204, {}, buyer)
        print('PASS', lab.scenario, expected, 'issue/charge/accept/delete',
              lab.issues, lab.charges, lab.accepted, lab.deletes, flush=True)
        return
    result = call(service+'confirm', 200, confirm, buyer)['data']
    assert result['orderStatus']=='DONE' and result['agreementStatus']=='ACTIVE'
    repeat = call(service+'confirm', 200, confirm, buyer)['data']
    assert repeat['orderStatus']=='DONE' and repeat['agreementStatus']=='ACTIVE'
    assert lab.requests == 2 and lab.issues == lab.charges == lab.accepted == 1 and lab.order == prepared['orderId']
    counts(1, 'sales_entitlement', 'user_subscriptions', 'subscription_payments', 'payment_orders', 'billing_agreements')
    assert sql('SELECT status FROM payment_orders') == 'DONE'
    assert sql('SELECT provider_attempt FROM payment_orders') == '1'
    if lab.scenario == 'smtp':
        assert sql("""SELECT COUNT(*) FROM billing_agreements
                    WHERE pay_method='카드' AND masked_method='000000******0014'""") == '1'
    assert call('user-subscriptions/me', actor=buyer)['data']['status']=='ACTIVE'
    assert sql(f"SELECT status FROM billing_mail_notices WHERE user_id={buyer_id} AND kind='PAYMENT_SUCCEEDED'")=='PENDING'
    for _ in range(2):
        assert hashlib.sha256(call(download, actor=buyer, binary=True)).hexdigest() == SHA
    row, = call('licenses/me', actor=buyer)['dataList']
    path = 'licenses/'+str(row['id'])
    detail = call(path, actor=buyer)['data']
    period, = detail['periods']
    assert detail['user']['id']==buyer_id and detail['track']['id']==1 and uuid.UUID(row['licenseCode']).version==4
    counts(1, 'licenses', 'sales_order_period', 'sales_license_period', 'track_downloads')
    assert sql("""SELECT COUNT(*) FROM sales_license_period l
            JOIN sales_order_quote q ON q.order_id=l.order_id AND q.quote_id=l.quote_id AND q.user_id=l.user_id
            JOIN sales_order_consent c ON c.quote_id=q.quote_id AND c.renewal_accepted=1 AND c.confirmation_mask=31
            JOIN sales_order_period p ON p.quote_id=q.quote_id AND p.starts_on=l.starts_on AND p.ends_on=l.ends_on
            JOIN sales_recording r ON r.track_id=l.track_id AND r.audio_generation=l.audio_generation
            WHERE l.audio_sha256=r.audio_sha256 AND l.isrc=r.isrc AND l.terms_version=q.terms_version
            AND l.rights_version=q.rights_version AND l.rights_scope=q.rights_scope""") == '1'
    assert period['orderId']==prepared['orderId'] and period['audioSha256']==SHA
    count = call('utils/download-count',actor=buyer)['data']
    assert count['todayDownloads']==1 and count['remaining']==4
    call('auth/logout', 204, {}, buyer)
    for role in ('user', 'admin'):
        other = login(role+'@example.invalid', fx['LOGIN'])
        call(download, 403, actor=other)
        if role=='user':
            call(path, (403,404), actor=other)
            assert not call('licenses/me', actor=other)['dataList']
        call('auth/logout', 204, {}, other)
    assert lab.mails == 1 and lab.requests == 2
    print('PASS', lab.scenario, 'signup SMTP rejected/accepted', lab.rejects, lab.mails,
          'payment mail PENDING, issue/charge', lab.issues, lab.charges, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenarios', nargs='*', metavar='SCENARIO', help=', '.join(SCENARIOS))
    selected = parser.parse_args().scenarios or ['success']
    if set(selected) - set(SCENARIOS):
        parser.error('Unknown local scenario')
    for scenario in selected:
        print('Scenario', scenario, flush=True)
        with journey(scenario) as session:
            replay(*session)
