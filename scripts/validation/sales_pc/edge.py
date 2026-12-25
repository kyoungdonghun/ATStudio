"""Same-origin, in-memory PC trial edge. The owning runner starts and stops it."""
from hashlib import sha256
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import socket
from urllib.parse import parse_qsl


ROOT = Path(__file__).resolve().parents[3]
IP = '127.0.0.1'
HOST = IP + ':19413'
ORIGIN = 'http://' + HOST
ID = 'ats-pc-15-20261220'
MARKER = 'PC-TEST ' + ID
MODE = 'X-ATStudio-App-Mode'
REPLY = 'X-ATStudio-Sales-Mode'
CAPS = '/api/utils/public-capabilities'
BILLING = '/api/payments/billing-agreements/'
PLANS = '/api/subscriptions?userType=INDIVIDUAL'
GET = {CAPS, '/api/users/me', PLANS, '/api/user-subscriptions/me', BILLING+'me'}
PUBLIC = {CAPS, '/api/users', '/api/auth/login'}
POST = {'/api/users', '/api/auth/login', BILLING+'prepare', BILLING+'consent', BILLING+'confirm'}
UUID = r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}'
ORDER = r'ATS-BILL-[0-9]{8}-[0-9A-F]{8}'
CHECKOUT = '/subscriptions/checkout'
START = CHECKOUT + '?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE'
POLICIES = {
    'terms': '07b92e95c3bcc33be450c582480f36c08b17139a86e9efdb547ceb71259eb323',
    'privacy': 'd9f744dc2af22d8910ceb499d96a330327e9d6f5efb80421c05ad9954fe0f89a',
    'marketing': '517254ac94c04d06f56856224042ca7c0978dbe78f5aefdb110b0c8cf9d64630',
}
PINS = {
    'index.html': 'cdec405500ba7f9c9261edcc825f651d5fba2ff99579b83f1c792ce8a5956a7c',
    'assets/index-DC_CK46l.js': '58b8be2c5a4d5c0af0106058dfeb8118c37db208115e0978807bef285eb39850',
    'assets/main-BLadB73D.css': 'd8636ab30bd3fd39b702cdfacbac0772d5f675cfbb827ac8b3e03bb2c467a7b8',
    'assets/main-i0UcmzDb.js': 'f1cb0d7caaf29d8e66ad42cf782d974482984ccf4045a789a84a9604a4b8c063',
}
OFFLINE = sha256(b'test_ck_offline_stub').hexdigest()
OFFLINE_USER = sha256(b'offline.test.141@gmail.com').hexdigest()


def require(value):
    if not value:
        raise ValueError('PC trial unavailable')


def assets():
    web = ROOT/'frontend/dist-sales-pc-test'
    require((web/'release-id.txt').read_bytes() == ID.encode('ascii'))
    result = {}
    for path, expected in PINS.items():
        payload = (web/path).read_bytes()
        require(sha256(payload).hexdigest() == expected)
        media = {'.html': 'text/html', '.css': 'text/css', '.js': 'application/javascript'}
        result['/'+path] = media[Path(path).suffix]+'; charset=utf-8', payload
    return result


def document(target):
    if target in ('/', '/signup', '/login', '/email-verify', START):
        return True
    if re.fullmatch(r'/email-verify\?token=' + UUID, target):
        return True
    path, _, query = target.partition('?')
    if path not in (CHECKOUT+'/success', CHECKOUT+'/fail'):
        return False
    items = parse_qsl(query, strict_parsing=True, max_num_fields=5, errors='strict')
    values = dict(items)
    if (len(values) != len(items) or values.get('amount') != '9900' or values.get('purchase') != '1'
            or not re.fullmatch(ORDER, values.get('orderId', ''))):
        return False
    extras = values.keys() - {'orderId', 'amount', 'purchase'}
    if not extras:
        return True
    if path.endswith('/fail'):
        return extras <= {'code', 'message'}
    return (extras == {'authKey', 'customerKey'} and bool(values['authKey'].strip())
            and bool(re.fullmatch(r'ats_billing_[A-Za-z0-9_-]{32}', values['customerKey'])))


def _object(items):
    data = dict(items)
    require(len(data) == len(items))
    return data


def _json(raw):
    return json.loads(raw.decode('utf-8'), object_pairs_hook=_object)


def _read(conn):
    response = conn.getresponse()
    require(response.headers.get_all(REPLY) == [MARKER]
            and response.getheader('Content-Type', '').split(';')[0].lower() == 'application/json'
            and not response.getheader('Location') and not response.getheader('Content-Encoding'))
    payload = response.read(65537)
    require(len(payload) <= 65536 and isinstance(_json(payload), dict))
    return response.status, payload


def _capabilities(conn, pin):
    conn.request('GET', CAPS, headers={MODE: MARKER, 'Accept': 'application/json'})
    status, payload = _read(conn)
    data = _json(payload)['data']
    sales = data['sales']
    key = sales.pop('clientKey')
    require(status == 200 and re.fullmatch(r'test_ck_[A-Za-z0-9_-]+', key)
            and key != 'test_ck_local_inert' and sha256(key.encode()).hexdigest() == pin
            and sales == dict(releaseId=ID, environment='TEST', phase='RESTRICTED', planId=1,
                             ownerId=3, contractVersion=1, downloadsEnabled=False)
            and data['passwordLoginEnabled'] is True and data['testUsersEnabled'] is False
            and data['emailVerification'] == dict(enabled=True, deliveryMode='REMOTE_SMTP'))
    for name, digest in POLICIES.items():
        doc = data['signupPolicies'][name]
        require(doc['version'] == 'pc15-20261220@' + digest
                and sha256(doc['text'].encode()).hexdigest() == digest)
    return payload


class _Handler(BaseHTTPRequestHandler):
    timeout = 8

    def log_message(self, *args):
        pass

    def send_error(self, code, *args, **kwargs):
        self.reply(403, 'text/plain', b'Blocked')

    def reply(self, status, media, payload):
        self.close_connection = True
        self.send_response_only(status)
        for key, value in (
            ('Content-Type', media), ('Content-Length', str(len(payload))), ('Connection', 'close'),
            ('Cache-Control', 'no-store'), ('Referrer-Policy', 'no-referrer'),
            ('Content-Security-Policy', "base-uri 'none'; object-src 'none'; frame-ancestors 'none'"),
            ('X-Content-Type-Options', 'nosniff'), ('X-Frame-Options', 'DENY'), (REPLY, MARKER),
        ):
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        try:
            result = self._dispatch()
        except Exception:
            # Never log targets, request bodies, account identifiers or provider errors.
            self.send_error(403)
            return
        self.reply(*result)

    do_POST = do_GET

    def _dispatch(self):
        h = self.headers
        target = self.path
        post = self.command == 'POST'
        require(self.client_address[0] == IP and self.request_version == 'HTTP/1.1'
                and self.requestline.split()[1] == target and '#' not in target and len(target) <= 4096
                and not h.defects and h.get_all('Host') == [HOST]
                and h.get_all('Origin', []) in ([[ORIGIN]] if post else [[], [ORIGIN]])
                and not any(k in h for k in ('Transfer-Encoding', 'Expect', 'Upgrade', 'Forwarded',
                                             'X-Forwarded-Host', 'X-Forwarded-For', 'Proxy-Authorization'))
                and all(len(h.get_all(k, [])) <= 1 for k in
                        ('Content-Type', 'Content-Length', 'Authorization', 'Idempotency-Key', MODE))
                and (post or ('Content-Type' not in h and 'Content-Length' not in h)))
        if not target.startswith('/api/'):
            require(not post and 'Authorization' not in h and MODE not in h and 'Idempotency-Key' not in h)
            page = document(target)
            require(page or target.startswith('/assets/') and target in self.server.web)
            return (200, *self.server.web['/index.html' if page else target])

        verify = re.fullmatch(r'/api/auth/verify-email\?token=' + UUID, target)
        outcome = re.fullmatch('/api/payments/orders/' + ORDER + '/outcome', target)
        require((target in POST if post else (target in GET or verify or outcome))
                and h.get(MODE) == MARKER and h.get_all('Sec-Fetch-Site') == ['same-origin'])
        forward = {MODE: MARKER, 'Accept': 'application/json'}
        if target in PUBLIC or verify:
            require('Authorization' not in h)
        else:
            require(re.fullmatch(r'Bearer [A-Za-z0-9_.-]{1,4096}', h.get('Authorization', '')))
            forward['Authorization'] = h['Authorization']
        if target == BILLING+'prepare':
            require(re.fullmatch(UUID, h.get('Idempotency-Key', '')))
            forward['Idempotency-Key'] = h['Idempotency-Key']
        else:
            require('Idempotency-Key' not in h)
        body = None
        if post:
            require(h.get('Content-Type', '').lower() == 'application/json'
                    and re.fullmatch('[1-9][0-9]{0,3}', h.get('Content-Length', '')))
            size = int(h['Content-Length'])
            body = self.rfile.read(size)
            require(len(body) == size)
            data = _json(body)
            require(isinstance(data, dict))
            if target in PUBLIC:
                require(sha256(data['email'].encode()).hexdigest() == self.server.recipient)
            if target == BILLING+'prepare':
                require(data == dict(subscriptionId=1, billingCycle='MONTHLY', purpose='SUBSCRIBE'))
            forward.update({'Content-Type': 'application/json', 'Origin': ORIGIN})

        conn = HTTPConnection(IP, 19412, timeout=100)
        try:
            # Verify this connection before handing over even the email verification token.
            caps = _capabilities(conn, self.server.pin)
            if target == CAPS:
                return 200, 'application/json', caps
            require(conn.sock is not None)
            conn.auto_open = False
            self._send_upstream(conn, target, body, forward)
            status, payload = _read(conn)
            if not 200 <= status < 300:
                return (status if 400 <= status < 600 else 502), 'application/json', b'{}'
            return status, 'application/json', payload
        finally:
            conn.close()

    def _send_upstream(self, conn, target, body, forward):
        # An owning launcher can recheck its session after preflight on this socket.
        conn.request(self.command, target, body, forward)


class _Edge(ThreadingHTTPServer):
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        # Bind numeric loopback without a machine-name or reverse DNS lookup.
        self.socket.bind(self.server_address)

    def handle_error(self, *args):
        pass


def make_edge(*, client_sha256=OFFLINE, recipient_sha256=OFFLINE_USER):
    require(all(re.fullmatch('[a-f0-9]{64}', pin) for pin in (client_sha256, recipient_sha256))
            and (client_sha256 == OFFLINE) == (recipient_sha256 == OFFLINE_USER))
    web = assets()
    conn = HTTPConnection(IP, 19412, timeout=5)
    try:
        _capabilities(conn, client_sha256)
    finally:
        conn.close()
    edge = _Edge((IP, 19413), _Handler)
    edge.web, edge.pin, edge.recipient = web, client_sha256, recipient_sha256
    return edge
