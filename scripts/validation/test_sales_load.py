"""Offline regressions for WI026 and WI028."""
import io
import time
import unittest
from unittest.mock import Mock, patch

import sales_load as load


class Rehearsal(unittest.TestCase):
    def test_limits_and_mix(self):
        self.assertEqual(load.plan(), ([(2, 1), (5, 1), (8, 1), (8, 16)], 1003))
        for key, value in [('STAGES', (0, 7, 8)), ('STAGES', (2, 4, 9)), ('ROUNDS', 17)]:
            with patch.object(load, key, value), self.assertRaises(RuntimeError):
                load.plan()
        with patch.object(load.base, 'MAX_BODY', 67000), self.assertRaises(RuntimeError):
            load.plan()
        self.assertEqual(load.STAGES, (2, 5, 8))
        self.assertEqual(load.ROUNDS, 16)
        self.assertLess(1003*(load.base.MAX_BODY+1), 64*1024**2)
        for i in range(8):
            cases = load.journey(i)
            role = 'ADMIN' if i % 2 else 'USER'
            self.assertEqual(cases, [
                ('tracks', None, 200, None), ('subscriptions', None, 200, None),
                ('tracks/1/stream', None, 206, (0, 15999)),
                ('tracks/1/stream', None, 206, (24000, 31999)),
                ('tracks/1/stream', None, 206, (8000, 15999)),
                ('users/me', role, 200, None),
                ('subscriptions/admin', role, 200 if i % 2 else 403, None)])

    def profile(self, headers, data):
        wire = (b'HTTP/1.1 200 OK\r\nX-ATStudio-App-Mode: ' + load.base.MODE.encode()
                + b'\r\n' + headers + b'\r\n' + data)
        sock = Mock()
        sock.makefile.return_value = io.BytesIO(wire)
        with load.http.client.HTTPResponse(sock) as response:
            response.begin()
            body = response.read(load.base.MAX_BODY + 1)
            load.verify(load.journey(0)[5], response, body, b'')

    def test_parseable_truncation_and_framing(self):
        data = b'{"data":{"id":2,"email":"user@example.invalid","role":"USER","isVerified":true}}'
        chunk = b'%x\r\n' % len(data) + data + b'\r\n'
        encoding = b'Transfer-Encoding: chunked\r\n'
        self.profile(encoding, chunk + b'0\r\n\r\n')
        with self.assertRaises(load.http.client.IncompleteRead):
            self.profile(encoding, chunk)
        for headers in [b'', b'Content-Length: 999\r\n', b'Transfer-Encoding: identity\r\n']:
            with self.assertRaisesRegex(RuntimeError, 'framing'):
                self.profile(headers, data)

    def test_identity_and_duplicate_fields(self):
        data = b'{"data":{"id":2,"email":"user@example.invalid","role":"USER","isVerified":true}}'
        self.profile(b'Content-Length: %d\r\n' % len(data), data)
        for bad in [data.replace(b'2', b'1'), data.replace(b'USER', b'ADMIN'),
                    data.replace(b'user@', b'admin@'), data.replace(b'true', b'1'),
                    data.replace(b'"id":2', b'"id":1,"id":2')]:
            with self.assertRaises(RuntimeError):
                self.profile(b'Content-Length: %d\r\n' % len(bad), bad)

    def test_seek_contract(self):
        media = bytes(range(256))*130
        body = media[24000:32000]
        headers = {'X-ATStudio-App-Mode': load.base.MODE, 'Content-Length': '8000',
                   'Content-Range': 'bytes 24000-31999/33280'}
        response = Mock(status=206, getheader=headers.get)
        case = load.journey(0)[3]
        load.verify(case, response, body, media)
        with self.assertRaises(RuntimeError):
            load.verify(case, response, body[::-1], media)
        for key, value in [('Content-Length','8001'), ('Content-Range','bytes 0-7999/33280'),
                           ('Transfer-Encoding','chunked'), ('X-ATStudio-App-Mode','wrong')]:
            with patch.dict(headers, {key:value}), self.assertRaises(RuntimeError):
                load.verify(case, response, body, media)
        response.status = 200
        with self.assertRaises(RuntimeError):
            load.verify(case, response, body, media)

    @patch.object(load.base, 'owned', return_value=True)
    def test_timeout_blocks_next_wave_and_round(self, owned):
        fetch = Mock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            load.stage(2, None, time.monotonic()+5, fetch, 2)
        self.assertEqual(owned.call_count, 1)
        self.assertTrue(all(call.args[0][0] == 'tracks' for call in fetch.call_args_list))

    @patch.object(load.base, 'owned', return_value=False)
    def test_listener_loss_stops_before_read(self, owned):
        fetch = Mock()
        with self.assertRaises(RuntimeError):
            load.stage(2, None, time.monotonic()+5, fetch)
        fetch.assert_not_called()

    @patch.object(load.http.client, 'HTTPConnection')
    def test_duplicate_login_does_not_replace_identity(self, conn):
        data = b'{"data":{"accessToken":"sample","tokenType":"Bearer"}}'
        headers = {'X-ATStudio-App-Mode': load.base.MODE, 'Content-Length': str(len(data))}
        response = conn.return_value.getresponse.return_value
        response.status = 200
        response.getheader.side_effect = headers.get
        response.read.return_value = data
        tokens = {'USER': 'sample'}
        with self.assertRaisesRegex(RuntimeError, 'login mismatch'):
            load.request(('auth/login', 'ADMIN', 200, None), time.monotonic()+10, b'', tokens, 'test')
        self.assertEqual(tokens, {'USER': 'sample'})
        response.read.assert_called_once_with(65537)
        conn.return_value.close.assert_called_once()

    def test_oversize_rejected_before_parsing(self):
        body = b' ' * (load.base.MAX_BODY + 1)
        headers = {'X-ATStudio-App-Mode': load.base.MODE, 'Content-Length': str(len(body))}
        with self.assertRaisesRegex(RuntimeError, 'body'):
            load.verify(load.journey(0)[0], Mock(status=200, getheader=headers.get), body, b'')

    @patch.object(load.http.client, 'HTTPConnection')
    def test_slow_response_closes_without_retry(self, conn):
        with patch.object(load.time, 'perf_counter', side_effect=[0, 3.1]):
            with self.assertRaisesRegex(RuntimeError, 'slow response'):
                load.request(load.journey(0)[0], time.monotonic()+10, b'', {})
        conn.assert_called_once_with('127.0.0.1', 18083, timeout=8)
        conn.return_value.request.assert_called_once()
        conn.return_value.close.assert_called_once()
