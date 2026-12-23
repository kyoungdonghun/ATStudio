"""In-memory relay contract tests. Never contacts the application."""
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

import sales_journey_relay as r
from sales_journey import VerificationLink


class MailTest(unittest.TestCase):
    def test_button_must_match_exact_local_fallback(self):
        token = str(uuid.uuid4())
        link = 'http://127.0.0.1:18084/email-verify?token=' + token
        button = '<a href="' + link + '">Verify</a>'

        def parsed(html):
            parser = VerificationLink()
            parser.feed(html)
            parser.close()
            return parser.token()

        fallback = '<p>' + link + '</p>'
        self.assertTrue(parsed(button + fallback) == token)
        for bad in [fallback, button, button+button+fallback,
                    button.replace(token, str(uuid.uuid4()))+fallback,
                    (button+fallback).replace('18084', '18083'),
                    (button+fallback).replace(token, token+'&token=again')]:
            self.assertIsNone(parsed(bad))


class RelayTest(unittest.TestCase):
    def setUp(self):
        server = ThreadingHTTPServer((r.HOST, 0), r.Relay)
        server.assets = {'/': ('text/html', b'local')}
        server.lab = SimpleNamespace(own=lambda: True)
        self.port = server.server_port
        Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        stub = patch.object(r, 'HTTPConnection')
        self.upstream = stub.start()
        self.addCleanup(stub.stop)
        self.response = self.upstream.return_value.getresponse.return_value
        self.response.getheader.side_effect = lambda name, default=None: r.MODE if name=='X-ATStudio-App-Mode' else default
        self.response.status = 200
        self.response.read.return_value = b'{}'

    def invoke(self, method, path, **headers):
        conn = HTTPConnection(r.HOST, self.port, timeout=3)
        try:
            conn.request(method, path, headers={'Host':r.ADDRESS, **headers})
            res = conn.getresponse()
            self.headers = res.headers
            return res.status, res.getheader('X-ATStudio-Sales-Mode'), res.read()
        finally:
            conn.close()

    def test_entry_and_exclusions(self):
        self.assertEqual(self.invoke('GET','/'), (200,r.MODE,b'local'))
        for path in ['/api/tracks/2/download', '/api/admin/stats', '/uploads/a.wav']:
            self.assertEqual(self.invoke('GET',path,**{'X-ATStudio-App-Mode':r.MODE})[0], 403)
        self.assertEqual(self.invoke('GET','/',Host='localhost')[0],403)
        self.upstream.assert_not_called()

    def test_stale_write_and_origin(self):
        valid = {'Origin':'http://'+r.ADDRESS, 'Content-Type':'application/json','X-ATStudio-App-Mode':r.MODE}
        for change in [{'Origin':'null'}, {'X-ATStudio-App-Mode':'stale'}]:
            self.assertEqual(self.invoke('POST','/api/users',**{**valid, **change})[0],403)
        self.upstream.assert_not_called()
        self.assertEqual(self.invoke('POST','/api/users',**valid), (200,r.MODE,b'{}'))

    def test_wrong_app(self):
        self.response.getheader.side_effect = None
        self.response.getheader.return_value = 'stale'
        self.assertEqual(self.invoke('GET','/api/users/me',**{'X-ATStudio-App-Mode':r.MODE})[:2], (502,None))

    def test_verification_link_is_only_an_entry_page(self):
        path = '/email-verify?token=' + str(uuid.uuid4())
        with patch.object(r.Relay, 'log_message') as log:
            self.assertEqual(self.invoke('GET',path), (200,r.MODE,b'local'))
            self.assertEqual(self.headers.get('Referrer-Policy'), 'no-referrer')
            self.assertEqual(self.headers.get('Cache-Control'), 'no-store')
            self.assertNotIn(path, str(log.call_args_list))
        self.upstream.assert_not_called()

    def test_verification_link_shape_and_stale_reads(self):
        path = '/email-verify?token=' + str(uuid.uuid4())
        valid = {'X-ATStudio-App-Mode':r.MODE}
        for bad in ['/email-verify','/email-verify?token=',path[:-1],path+'&token=extra',path+'&url=http']:
            self.assertEqual(self.invoke('GET',bad,**valid)[0],403)
        self.assertEqual(self.invoke('POST',path,**valid)[0],403)
        api = path.replace('/email-verify', '/api/auth/verify-email')
        for req in [{}, {'X-ATStudio-App-Mode':'stale'}]:
            self.assertEqual(self.invoke('GET',api,**req)[0],403)
        self.assertEqual(self.invoke('GET',api+'&token=extra',**valid)[0],403)
        self.upstream.assert_not_called()
        self.assertEqual(self.invoke('GET',api,**valid), (200,r.MODE,b'{}'))


if __name__ == '__main__':
    unittest.main()
