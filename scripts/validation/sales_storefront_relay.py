"""In-memory relay pairing the storefront with the owned synthetic journey app only."""
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException
from http.server import ThreadingHTTPServer
import json
import re
import os
import sys
from threading import Thread
from time import monotonic

import sales_journey as lab_api
from sales_journey_relay import ADDRESS, POST as JOURNEY_JSON, Relay as BaseRelay, VERIFY

sys.path.insert(0, str(lab_api.ROOT/'scripts/deployment'))
try:
    import sales_integrated as edge
finally:
    del sys.path[0]

LEGACY = os.environ.get('ATS_STOREFRONT_LEGACY') == '15'
PRICING = os.environ.get('ATS_STOREFRONT_PRICING') == '18'
if PRICING and LEGACY:
    raise ValueError('Conflicting storefront modes')
ID = lab_api.RELEASE18 if PRICING else 'ats-local-15r-20261220' if LEGACY else 'ats-local-16-20261220'
APP = lab_api.MODE if LEGACY else 'JOURNEY ' + ID
MODE = 'STOREFRONT ' + ID
PIN = 'c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e' if PRICING else '9cb5442ea21a3b36922def00b55d34c6a488a85e4453f15f85f3bff70d087b8f'
MANIFEST = edge.ROUTES.with_name('pricing-routes.txt' if PRICING else 'journey-routes.txt')
PAGES = re.compile('|'.join(map(edge.pattern, edge.PAGES)) + r'|/index[.]html')
FORMS = re.compile(r'/api/(notices(?:/[1-9][0-9]*)?|questions)')
STREAM = re.compile(r'/api/tracks/[1-9][0-9]*/stream')
CAPS = '/api/utils/public-capabilities'
ORIGIN = 'http://' + ADDRESS
CSP = ("default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


def routes():
    raw = MANIFEST.read_bytes().replace(b'\r\n', b'\n')
    edge.require(edge.fingerprint(raw) == PIN and APP == ('JOURNEY ats-local-14r-20261220' if LEGACY else 'JOURNEY ats-local-18-20261220' if PRICING else 'JOURNEY ats-local-16-20261220'),
                 'JOURNEY_VERSION')
    return re.compile('|'.join(edge.pattern(line) for line in raw.decode('ascii').splitlines()))


def assets():
    web = lab_api.ROOT/'frontend/dist-sales-storefront'
    edge.ordinary(web)
    result = {}
    for f in web.rglob('*'):
        edge.ordinary(f)
        name = f.relative_to(web).as_posix()
        if name == 'assets' and f.is_dir():
            continue
        edge.require(f.is_file() and (name in ('index.html', 'release-id.txt')
                                     or re.fullmatch(edge.STATIC, name)), 'WEB_FILE')
        content = f.read_bytes()
        if name == 'release-id.txt':
            edge.base.checked_id(content, ID)
            continue
        media = {'.html':'text/html; charset=utf-8', '.js':'application/javascript', '.css':'text/css'}
        result['/'+name] = media[f.suffix], content
    edge.require((web/'release-id.txt').is_file(), 'MISSING_ID')
    links = set(re.findall(r'(?:src|href)="([^"]+)"', result['/index.html'][1].decode())) - {'data:,'}
    entry, = [p for p in links if p.endswith('.js')]
    edge.require(links <= result.keys() and ID.encode() in result[entry][1]
                 and b'STOREFRONT' in result[entry][1], 'ENTRY')
    # Check the compiled lazy imports and the exact route array as in the integrated bundle.
    seen = set()
    pending = list(links)
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        edge.require(name in result, 'MISSING_CHUNK')
        seen.add(name)
        if name.endswith('.js'):
            for dep in re.findall(rb"""["'](?:[.]/|/?assets/)([A-Za-z0-9_.-]+[.](?:js|css))["']""",
                                  result[name][1]):
                pending.append('/assets/'+dep.decode())
    edge.require(seen == set(result)-{'/index.html'} and any(n.endswith('.css') for n in seen),
                 'ASSET_GRAPH')
    scripts = [result[n][1] for n in seen if n.endswith('.js')]
    contract = json.dumps(MANIFEST.read_text(encoding='ascii').splitlines(),separators=(',',':')).encode()
    edge.require(sum(code.count(contract) for code in scripts)==1 and
                 not any(b'js.tosspayments.com' in code for code in scripts), 'WEB_CONTRACT')
    return result


class Relay(BaseRelay):
    timeout = 20

    def handle(self):
        try:
            super().handle()
        except ConnectionError:
            # The browser can abandon an in-flight request when navigating away.
            # Do not repeat the upstream call or infer its outcome.
            self.close_connection = True

    def reply(self, status, media, payload, extra=()):
        self.send_response(status)
        for k,v in extra:
            self.send_header(k,v)
        self.send_header('Content-Type', media)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', CSP)
        self.send_header('X-ATStudio-Sales-Mode', MODE)
        self.end_headers()
        self.wfile.write(payload)

    def reject(self, status):
        self.send_error(status)
        sizes = self.headers.get_all('Content-Length', [])
        if ('Transfer-Encoding' in self.headers or len(sizes) != 1
                or not re.fullmatch('[0-9]{1,9}', sizes[0])):
            return
        size = sizes[0]
        # Closing with unread TCP data can reset the response on Windows.
        # Send the refusal first, then discard a bounded prefix before close.
        remaining = min(int(size), 32 * 1024)
        deadline = monotonic() + 0.25
        while remaining and (wait := deadline - monotonic()) > 0:
            self.connection.settimeout(wait)
            try:
                chunk = self.rfile.read1(remaining)
            except TimeoutError:
                break
            if not chunk:
                break
            remaining -= len(chunk)

    def do_GET(self):
        h = self.headers
        method = self.command
        path, _, query = self.path.partition('?')
        read = method == 'GET'
        if (h.get_all('Host') != [ADDRESS] or 'Transfer-Encoding' in h
                or self.requestline.split()[1] != self.path or '#' in self.path
                or any(len(h.get_all(k, [])) > 1 for k in
                       ('Content-Type','Content-Length','Authorization','Idempotency-Key','Range'))
                or h.get_all('Origin', []) not in ([ORIGIN], []) or (not read and not h.get('Origin'))):
            return self.reject(403)
        size = h.get('Content-Length', '0')
        if (method, path) in (('DELETE','/api/user-subscriptions/me'),
                              ('POST','/api/user-subscriptions/me/reactivate')):
            if (not PRICING or self.path != path or size != '0'
                    or not re.fullmatch(r'Bearer [^ ]+', h.get('Authorization',''))):
                return self.reject(403)
        # The integrated routes also carry large attachment/audio requests.
        # Keep the original journey's small JSON-only contract for member and billing writes.
        member_write = method == 'POST' and (path == '/api/auth/refresh' or JOURNEY_JSON.fullmatch(path)
                or (PRICING and re.fullmatch(r'/api/user-subscriptions/me/price-changes/[1-9][0-9]{0,18}/decision',path)))
        # Axios posts logout without a body, so it can omit Content-Type.
        empty_logout = path == '/api/auth/logout' and size == '0'
        if member_write and (path != self.path or
                             (not empty_logout and h.get_content_type() != 'application/json')):
            return self.reject(403)
        limit = 0 if method in ('GET','DELETE') else (120 if FORMS.fullmatch(path) else 12)*1024**2
        if member_write:
            limit = 16 * 1024
        if not re.fullmatch('[0-9]{1,9}', size):
            return self.send_error(413)
        if int(size) > limit:
            return self.reject(413)
        if read and path in self.server.assets and not query:
            return self.reply(200, *self.server.assets[path])
        if read and PAGES.fullmatch(path):
            if path == '/email-verify' and query and not VERIFY.fullmatch(self.path):
                return self.reject(403)
            return self.reply(200, *self.server.assets['/index.html'])
        art = read and re.fullmatch(edge.ART, path)
        bootstrap = read and (path == CAPS or art or STREAM.fullmatch(path))
        marker = h.get_all('X-ATStudio-App-Mode', [])
        if ((not art and not self.server.routes.fullmatch(method+' '+path))
                or (marker != [MODE] and (marker or not bootstrap))
                or (path == '/api/auth/verify-email' and not VERIFY.fullmatch('/email-verify?'+query))
                or (path.endswith('/download') and self.path != '/api/tracks/1/download')
                or (path == CAPS and query)):
            return self.reject(403)
        body = self.rfile.read(int(size))
        if len(body) != int(size) or not self.server.lab.own():
            return self.send_error(503)
        headers = {'X-ATStudio-Client-IP':lab_api.HOST, 'X-ATStudio-App-Mode':APP}
        for key in ('Authorization','Content-Type','Idempotency-Key','Range'):
            if key in h:
                headers[key] = h[key]
        conn = HTTPConnection(lab_api.HOST, 18083, timeout=20)
        try:
            conn.request(method, self.path, body or None, headers)
            upstream = conn.getresponse()
            if upstream.getheader('X-ATStudio-App-Mode') != APP or 300 <= upstream.status < 400:
                return self.send_error(502)
            extra = [(k,v) for k,v in upstream.getheaders() if k.lower() in
                     ('content-range','accept-ranges','content-disposition','retry-after')]
            payload = upstream.read()
            media = upstream.getheader('Content-Type', 'application/octet-stream')
        except (HTTPException, OSError, ValueError):
            return self.send_error(502)
        finally:
            conn.close()
        self.reply(upstream.status, media, payload, extra)

    do_POST = do_PUT = do_DELETE = do_GET


@contextmanager
def relay(lab):
    if not __debug__ or not lab.own() or APP != 'JOURNEY ' + lab.release:
        raise RuntimeError('Dedicated local app required')
    with ThreadingHTTPServer((lab_api.HOST, 18084), Relay) as server:
        server.assets = assets()
        server.routes = routes()
        server.lab = lab
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield
        finally:
            server.shutdown()
