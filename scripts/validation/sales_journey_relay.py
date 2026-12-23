"""Limited, in-memory web relay for use inside sales_journey.journey() only."""
from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import re
from threading import Thread

from sales_journey import HOST, ROOT, MODE, RELEASE, TOKEN

ADDRESS = HOST + ':18084'
VERIFY = re.compile(r'/email-verify[?]token=' + TOKEN)
GET = re.compile(r'/api/(utils/public-capabilities|auth/verify-email[?]token=' + TOKEN + r'|users/me|subscriptions|user-subscriptions/me|tracks/1/download|licenses/(me|[1-9][0-9]{0,18}))')
POST = re.compile(r'/api/(users|auth/(login|logout)|payments/billing-agreements/(prepare|consent|confirm))')


def assets():
    web = ROOT/'frontend/dist-sales-journey'
    assert not web.is_symlink() and not web.is_junction()
    assert (web/'release-id.txt').read_text().strip() == RELEASE
    index = (web/'index.html').read_bytes()
    result = {p: ('text/html; charset=utf-8', index) for p in ['/', '/sales-journey']}
    for path in re.findall(r'(?:href|src)="(/assets/[a-zA-Z0-9_-]+[.](?:js|css))"', index.decode()):
        f = web/path[1:]
        assert f.resolve() == f.absolute()
        body = f.read_bytes()
        if f.suffix == '.js':
            assert RELEASE.encode() in body and b'JOURNEY' in body
        result[path] = ('application/javascript' if f.suffix == '.js' else 'text/css', body)
    assert len(result) == 4
    return result


class Relay(BaseHTTPRequestHandler):
    def log_request(self, *args):
        # Never hand verification queries to an access logger.
        pass

    def log_message(self, *args):
        pass

    def reply(self, status, media, payload):
        self.send_response(status)
        self.send_header('Content-Type', media)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('X-ATStudio-Sales-Mode', MODE)
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if (self.headers.get_all('Host') != [ADDRESS] or 'Transfer-Encoding' in self.headers
                or any(len(self.headers.get_all(k, [])) > 1 for k in
                       ('Content-Length', 'Content-Type', 'Authorization', 'Idempotency-Key'))):
            return self.send_error(403)
        post = self.command == 'POST'
        n = self.headers.get('Content-Length','0')
        if not re.fullmatch('[0-9]{1,5}',n) or int(n)>16384 or (not post and int(n)):
            return self.send_error(413)
        if not post and self.path in self.server.assets:
            return self.reply(200, *self.server.assets[self.path])
        if not post and VERIFY.fullmatch(self.path):
            return self.reply(200, *self.server.assets['/'])
        if (self.headers.get_all('X-ATStudio-App-Mode') != [MODE]
                or not (POST if post else GET).fullmatch(self.path) or not self.server.lab.own()):
            return self.send_error(403)
        if post and (self.headers.get_all('Origin') != ['http://'+ADDRESS] or
                     self.headers.get_content_type() != 'application/json'):
            return self.send_error(403)
        headers = {'X-ATStudio-Client-IP':HOST, 'X-ATStudio-App-Mode':MODE}
        for key in ['Authorization','Content-Type','Idempotency-Key']:
            if key in self.headers:
                headers[key] = self.headers[key]
        conn = HTTPConnection(HOST,18083,timeout=15)
        try:
            conn.request(self.command, self.path, self.rfile.read(int(n)) if post else None, headers)
            upstream = conn.getresponse()
            if upstream.getheader('X-ATStudio-App-Mode') != MODE:
                return self.send_error(502)
            self.reply(upstream.status, upstream.getheader('Content-Type','application/octet-stream'), upstream.read())
        finally:
            conn.close()

    do_POST = do_GET


@contextmanager
def relay(lab):
    if not __debug__ or not lab.own():
        raise RuntimeError('Dedicated local app required')
    with ThreadingHTTPServer((HOST,18084),Relay) as server:
        server.assets = assets()
        server.lab = lab
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield
        finally:
            server.shutdown()
