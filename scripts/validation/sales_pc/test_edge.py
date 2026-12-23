"""Offline edge checks. Both listeners bind ephemeral loopback ports."""
from contextlib import redirect_stderr
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler
from io import StringIO
import json
import re
import textwrap
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

from scripts.validation.sales_pc import edge


def policies():
    source = edge.ROOT / 'src/salesRelease/java/com/atstudio/atstudio/config/SalesPcTest.java'
    src = source.read_text(encoding='utf-8')
    result = {}
    for name, digest in edge.POLICIES.items():
        raw = re.search('String '+name.upper()+r' = (.*?);', src, re.S).group(1)
        text = textwrap.dedent(raw[4:-3]) if raw.startswith('"""') else raw[1:-1]
        result[name] = {'version':'pc15-20261220@'+digest, 'text':text}
    return result


class App(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *args):
        pass

    def do_GET(self):
        state = self.server
        self.rfile.read(int(self.headers.get('Content-Length', '0')))
        state.calls.append((self.path, self.headers, self.client_address))
        caps = self.path == edge.CAPS
        payload = json.dumps(state.scope if caps else {}).encode()
        self.send_response_only(200 if caps else state.code)
        self.send_header(edge.REPLY, state.marker)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Set-Cookie', 'unused=1')
        if state.disconnect:
            self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(payload)

    do_POST = do_GET


class EdgeTest(TestCase):
    def serve(self, handler):
        server = edge._Edge((edge.IP, 0), handler)
        thread = Thread(target=server.serve_forever, args=(.02,), daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 1)
        self.addCleanup(server.shutdown)
        return server

    def setUp(self):
        self.app = self.serve(App)
        self.app.marker, self.app.code, self.app.disconnect = edge.MARKER, 200, False
        self.app.calls = []
        self.app.scope = {'data':dict(passwordLoginEnabled=True, testUsersEnabled=False,
            signupPolicies=policies(), emailVerification=dict(enabled=True, deliveryMode='REMOTE_SMTP'),
            sales=dict(clientKey='test_ck_offline_stub', ownerId=3, planId=1, releaseId=edge.ID,
                       environment='TEST', phase='RESTRICTED', contractVersion=1, downloadsEnabled=False))}
        def dial(ip, port, timeout):
            if (ip, port) != (edge.IP, 19412):
                raise AssertionError()
            return HTTPConnection(ip, self.app.socket.getsockname()[1], timeout=timeout)
        self.enterContext(patch.object(edge, 'HTTPConnection', dial))
        self.gateway = self.serve(edge._Handler)
        self.gateway.pin, self.gateway.recipient = edge.OFFLINE, edge.OFFLINE_USER
        self.gateway.web = {'/index.html': ('text/html', b'PC'), '/assets/a.js': ('application/javascript', b'')}
        self.headers = {'Host': edge.HOST, edge.MODE:edge.MARKER, 'Sec-Fetch-Site':'same-origin'}
        self.signup = {**self.headers, 'Content-Type':'application/json', 'Origin':edge.ORIGIN}
        self.user = json.dumps(dict(email='offline.test.141@gmail.com'))

    def call(self, path, headers=None, body=None, method=None):
        conn = HTTPConnection(edge.IP, self.gateway.socket.getsockname()[1], timeout=3)
        try:
            conn.request(method or ('POST' if body else 'GET'), path, body, headers or self.headers)
            response = conn.getresponse()
            data = response.read()
            self.assertNotIn('Set-Cookie', response.headers)
            self.assertEqual(response.headers.get('Referrer-Policy'), 'no-referrer')
            self.assertEqual(response.headers.get('Cache-Control'), 'no-store')
            return response.status, data
        finally:
            conn.close()

    def test_preflight_and_write_remain_on_same_socket(self):
        self.assertEqual(self.call('/api/users', {**self.signup,'Cookie':'ignored'}, self.user), (200,b'{}'))
        first, last = self.app.calls
        self.assertEqual(first[0], edge.CAPS)
        self.assertEqual(first[2], last[2])
        self.assertNotIn('Cookie', last[1])
        self.assertEqual(last[1]['Origin'], edge.ORIGIN)
        self.assertEqual(last[1][edge.MODE], edge.MARKER)
        self.assertEqual(last[1]['Host'], '127.0.0.1:'+str(self.app.socket.getsockname()[1]))

    def test_app_mismatch_close_or_marker_loss_prevents_forward(self):
        def refused():
            self.assertEqual(self.call('/api/users', self.signup, self.user)[0], 403)
        self.app.disconnect = True
        refused()
        self.app.disconnect = False
        self.app.marker = 'OTHER'
        refused()
        self.app.marker = edge.MARKER
        data = self.app.scope['data']
        for key, value in [('ownerId',4),('planId',2),('clientKey','test_ck_other'),('environment','LIVE'),
                           ('phase','HOLD'),('downloadsEnabled',True),('releaseId','other')]:
            with patch.dict(data['sales'], {key:value}):
                refused()
        data['signupPolicies']['privacy']['text'] += 'changed'
        refused()
        self.assertTrue(all(call[0] == edge.CAPS for call in self.app.calls))

    def test_missing_owner_header_wrong_site_and_extra_routes(self):
        for path in ['/api/admin', '/api/auth/refresh', '/api/auth/verify-email?token=bad',
                     '/api/users/me', '/api/subscriptions', '/api/tracks/1/download', '/api/users']:
            self.assertEqual(self.call(path)[0], 403)
        for change in [{'Origin':'null'}, {'Origin':'https://example.invalid'}, {'Sec-Fetch-Site':'cross-site'},
                       {'Host':'localhost:19413'}, {edge.MODE:'OTHER'}, {'Content-Type':'text/plain'},
                       {'Transfer-Encoding':'chunked'}, {'Idempotency-Key':'unexpected'}, {'Forwarded':'for=local'}]:
            self.assertEqual(self.call('/api/users', {**self.signup, **change}, self.user)[0], 403)
        for bad in ['{}','{"email":"test@example.invalid"}','{"x":1,"x":1}']:
            self.assertEqual(self.call('/api/users', self.signup, bad)[0], 403)
        self.assertEqual(self.app.calls, [])

    def test_no_retry_or_redirect(self):
        for status in (302, 409, 500):
            self.app.code = status
            self.assertEqual(self.call('/api/users', self.signup, self.user), (502 if status == 302 else status,b'{}'))
        self.assertEqual([call[0] for call in self.app.calls], [edge.CAPS, '/api/users']*3)

    def test_only_fixed_document_routes_without_request_logs(self):
        callback = edge.CHECKOUT+'/success?orderId=ATS-BILL-20261220-ABCDEF12&amount=9900&purchase=1'
        full = callback+'&authKey=synthetic&customerKey=ats_billing_'+'a'*32
        with redirect_stderr(StringIO()) as log:
            for path in ['/', '/signup', edge.START, callback, full, '/assets/a.js']:
                self.assertEqual(self.call(path, {'Host':edge.HOST})[0], 200)
            for path in ['//signup','/admin','/assets/../index.html','/index.html','/release-id.txt',
                         edge.START+'&x=1',full+'&authKey=other',full.replace('9900','1'),callback+'&extra=1']:
                self.assertEqual(self.call(path, {'Host':edge.HOST})[0], 403)
            self.assertEqual(log.getvalue(), '')

    def test_fixed_prepare_and_no_unapproved_body_or_method(self):
        auth = {**self.signup, 'Authorization':'Bearer synthetic','Idempotency-Key':'11111111-1111-4111-8111-111111111111'}
        body = json.dumps(dict(subscriptionId=1, billingCycle='MONTHLY', purpose='SUBSCRIBE'))
        target = edge.BILLING+'prepare'
        self.assertEqual(self.call(target, auth, body)[0], 200)
        self.assertEqual(self.call(target, auth, body.replace('MONTHLY','YEARLY'))[0], 403)
        self.assertEqual(self.call(target, {**auth,'Idempotency-Key':'x'}, body)[0], 403)
        self.assertEqual(self.call(target, auth, body, 'DELETE')[0], 403)
        self.assertEqual(len(self.app.calls), 2)

    def test_paired_offline_identity(self):
        with self.assertRaises(ValueError):
            edge.make_edge(client_sha256='a'*64)
