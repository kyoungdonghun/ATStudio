"""WI021. Synthetic byte, wire and deployment checks. No host operation."""
from datetime import datetime
from io import BytesIO
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock, patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import continue_route as c
import route as r

ORIGINAL = (HERE/'route_handler.py').read_bytes()
CANDIDATE = c.render(r, ORIGINAL)
DAY = '2026-12-23'
QUERY = 'status?receipt=' + DAY
PUBLIC = dict(policy='ats-b2e-20261213', password='x'*43, status='a'*64, receipt='b'*64,
              ticket='302a300506032b6570032100'+'c'*64)


def instant(time, day=DAY):
    return int(datetime.fromisoformat(day+'T'+time+'+09:00').timestamp())


class Wire(unittest.TestCase):
    def setUp(self):
        self.api = c.load(CANDIDATE, 'wire')
        self.api.head = lambda: 'd'*64

    def request(self, name, verb='GET', nonce='', authorized=True, body=b''):
        h = self.api
        auth = h.credential(PUBLIC) if authorized else 'Basic denied'
        extra = 'X-AT-Nonce: '+nonce+'\r\n' if nonce else ''
        if body:
            extra += f'Content-Type: application/json\r\nContent-Length: {len(body)}\r\n'
        return BytesIO((f'{verb} {h.PREFIX}{name} HTTP/1.0\r\nHost: atmusic.co.kr\r\n'
                        f'Connection: close\r\nAuthorization: {auth}\r\n{extra}\r\n').encode()+body)

    def test_pins_and_exact_nginx_location(self):
        self.assertEqual(r.sha((HERE/'route.py').read_bytes()), c.HELPER)
        self.assertRaises(r.Hold, c.render, r, ORIGINAL+b' ')
        self.assertRaises(r.Hold, c.render, r, CANDIDATE)
        base = c.load(ORIGINAL, 'old')
        self.assertEqual(self.api.DAYS, base.DAYS+(DAY,))
        self.assertEqual(self.api.NAMES, base.NAMES+(QUERY,))
        block = r.block('8.8.8.8', base.PREFIX+QUERY.split('?')[0], False)
        for line in ('limit_except GET { deny all; }', 'allow 8.8.8.8;', 'access_log off;',
                     'proxy_set_header Authorization $http_authorization;',
                     'proxy_pass http://unix:/run/atstudio-b2-evening-route.sock;'):
            self.assertIn(line, block)

    def test_only_exact_authenticated_get(self):
        h = self.api
        clock = lambda: instant('23:29:59')
        self.assertEqual(h.handle(self.request(QUERY), PUBLIC, clock), (204, b''))
        for name in (DAY+'.json', 'status?receipt=2026-12-24', QUERY+'&extra', QUERY+'#',
                     QUERY.replace('-', '%2D'), QUERY+'?receipt='+DAY, 'probe?', 'status'):
            self.assertRaises(h.Hold, h.handle, self.request(name), PUBLIC, clock)
        for args in (dict(authorized=False), dict(nonce='c'*64), dict(verb='PUT'),
                     dict(verb='HEAD'), dict(body=b'x')):
            self.assertRaises(h.Hold, h.handle, self.request(QUERY, **args), PUBLIC, clock)

    def test_wire_204(self):
        h = self.api
        out = BytesIO()
        h.sys = SimpleNamespace(platform='linux', flags=SimpleNamespace(
            no_site=True, isolated=True, dont_write_bytecode=True, optimize=False),
            stdin=SimpleNamespace(buffer=self.request(QUERY)), stdout=SimpleNamespace(buffer=out))
        h.os = SimpleNamespace(getuid=lambda: 0, geteuid=lambda: 0, umask=lambda _: None)
        h.private = lambda _: h.canonical(PUBLIC)
        handle = h.handle
        h.handle = lambda stream, keys: handle(stream, keys, lambda: instant('22:00'))
        h.serve()
        self.assertEqual(out.getvalue(), b'HTTP/1.0 204 No Content\r\nConnection: close\r\n\r\n')

    def test_pc_channel_to_handler(self):
        import continue_pc as pc
        h = self.api
        conn = MagicMock()
        channel = pc.Channel(PUBLIC)
        now = instant('22:00')

        def forward(method, path, headers):
            self.assertEqual(method, 'GET')
            request = (f'{method} {path} HTTP/1.0\r\nHost: atmusic.co.kr\r\nConnection: close\r\n'
                       f'Authorization: {headers["Authorization"]}\r\n\r\n')
            response = conn.getresponse.return_value.__enter__.return_value
            response.status, response.read.return_value = h.handle(BytesIO(request.encode()), PUBLIC, lambda: now)

        conn.request.side_effect = forward
        with patch.object(pc.m.http.client, 'HTTPSConnection', return_value=conn), \
             patch.object(pc.m.ssl, 'create_default_context'):
            self.assertEqual(channel(DAY+'.json'), (204, b''))
            now = instant('23:35')
            data = dict(kind='receipt', policy=h.POLICY, day=DAY, at=instant('23:01'),
                        head=h.head(), ticket='a'*64, point='b'*64, bytes=123, outcome='OK')
            raw = h.canonical(dict(data=data, mac=h._mac(data, PUBLIC)))
            h.private = Mock(return_value=raw)
            self.assertEqual(channel(DAY+'.json'), (200, raw))
            self.assertEqual(pc.m.authenticated(raw, 'receipt', DAY, PUBLIC), data)

    def test_status_and_ticket_gaps(self):
        h = self.api
        nonce = 'b'*64
        h.ticket = Mock(return_value=(201, b'fake'))
        for day in ['2026-12-'+str(i) for i in range(20, 25)]:
            clock = lambda: instant('22:51', day)
            status = self.request('status', nonce=nonce)
            ticket = self.request('ticket', 'PUT', body=b'fake')
            if day == DAY:
                note = h.decode(h.handle(status, PUBLIC, clock)[1])
                self.assertEqual(note['data']['day'], DAY)
                self.assertEqual(note['data']['nonce'], nonce)
                self.assertEqual(note['mac'], h._mac(note['data'], PUBLIC))
                self.assertEqual(h.handle(ticket, PUBLIC, clock), (201, b'fake'))
            else:
                for request in (ticket, status):
                    self.assertRaises(h.Hold, h.handle, request, PUBLIC, clock)
        self.assertEqual(h.ticket.call_count, 1)

    def test_ticket_time_gate_unchanged(self):
        h = self.api
        data = dict(policy=h.POLICY, kind='ticket', day=DAY, nonce='a'*64, head=h.head())
        h.verify = Mock(side_effect=h.Hold)
        for time in ('22:50:59', '22:51', '22:59:59', '23:00'):
            now = instant(time)
            packet = h.canonical(dict(data=dict(data, at=now), signature='a'*128))
            self.assertRaises(h.Hold, h.handle, self.request('ticket', 'PUT', body=packet), PUBLIC, lambda: now)
            self.assertEqual(h.verify.called, time in ('22:51', '22:59:59'))
            h.verify.reset_mock()

    def test_receipt_continuity_and_mac(self):
        h = self.api
        for day, name in (('2026-12-16', '2026-12-16.json'), (DAY, QUERY)):
            data = dict(kind='receipt', policy=h.POLICY, day=day, at=instant('23:01', day),
                        head=h.head(), ticket='a'*64, point='b'*64, bytes=123, outcome='OK')
            raw = h.canonical(dict(data=data, mac=h._mac(data, PUBLIC)))
            h.private = Mock(return_value=raw)
            clock = lambda: instant('23:30')
            self.assertEqual(h.handle(self.request(name), PUBLIC, clock), (200, raw))
            h.private.assert_called_once_with(h.STORE/'receipts'/(day+'.json'))
            h.private.return_value = raw.replace(b'123,', b'124,')
            self.assertRaises(h.Hold, h.handle, self.request(name), PUBLIC, clock)
        h.private.side_effect = FileNotFoundError()
        self.assertEqual(h.handle(self.request(QUERY), PUBLIC, clock), (404, b''))
        self.assertRaises(h.Hold, h.handle, self.request(QUERY), PUBLIC, lambda: instant('00:00', '2027-01-13'))


class Guards(unittest.TestCase):
    def test_window_day_and_files(self):
        with patch.object(r, 'datetime') as clock, patch.object(r, 'trusted'), \
             patch.object(c.os.path, 'lexists', return_value=False) as exists:
            for moment in ('2026-12-22T22:00', '2026-12-23T22:51', '2026-12-24T00:00'):
                clock.now.return_value = datetime.fromisoformat(moment+'+09:00')
                self.assertRaises(r.Hold, c.window, r)
            clock.now.return_value = datetime.fromisoformat('2026-12-23T22:50:59+09:00')
            c.window(r)
            for folder in ('tickets', 'receipts', 'days'):
                exists.side_effect = lambda p: p.parent.name == folder
                self.assertRaises(r.Hold, c.window, r)

    def test_exchange_refuses_mismatch_before_writing(self):
        with patch.object(c, 'pair', return_value=(ORIGINAL, b'changed')), patch('ctypes.CDLL') as lib:
            self.assertRaises(r.Hold, c.exchange, r, 'live', 'slot', (ORIGINAL, CANDIDATE))
            lib.assert_not_called()


class Installation(unittest.TestCase):
    def setUp(self):
        self.files = (ORIGINAL, None)
        self.lock = SimpleNamespace(st_dev=1, st_ino=1)
        self.enterContext(patch.object(r, 'LOCK', SimpleNamespace(lstat=lambda: self.lock)))
        self.enterContext(patch.object(c, 'pair', side_effect=lambda *_: self.files))
        self.probe = self.enterContext(patch.object(c, 'probe'))
        self.context = self.enterContext(patch.object(c, 'context', return_value='stable'))
        self.window = self.enterContext(patch.object(c, 'window'))

        def stage(path, raw, mode):
            self.assertEqual(mode, 0o400)
            self.assertEqual(self.files, (ORIGINAL, None))
            self.files = (ORIGINAL, raw)

        def swap(helper, live, slot, expected):
            self.assertEqual(self.files, expected)
            self.files = expected[::-1]

        self.enterContext(patch.object(r, 'write', side_effect=stage))
        self.enterContext(patch.object(c, 'exchange', side_effect=swap))

    def test_check_apply_revert_and_replay(self):
        self.assertEqual(c.run(r, 'check', self.lock), 'original')
        self.assertEqual(c.run(r, 'apply', self.lock), 'extended')
        self.assertEqual(self.files, (CANDIDATE, ORIGINAL))
        self.assertEqual(c.run(r, 'check', self.lock), 'extended')
        self.assertRaises(r.Hold, c.run, r, 'apply', self.lock)
        self.assertEqual(c.run(r, 'rollback', self.lock), 'reverted')
        self.assertEqual(self.files, (ORIGINAL, CANDIDATE))
        for action in ('apply', 'rollback'):
            self.assertRaises(r.Hold, c.run, r, action, self.lock)

    def test_failed_proof_restores_exact_original(self):
        self.probe.side_effect = [None, r.Hold('GET'), None]
        self.assertRaises(r.Hold, c.run, r, 'apply', self.lock)
        self.assertEqual(self.files, (ORIGINAL, CANDIDATE))
        self.assertEqual(self.probe.call_count, 3)

    def test_drift_and_consumed_slots(self):
        for pair in ((CANDIDATE, None), (ORIGINAL, b'corrupt'), (CANDIDATE, b'corrupt')):
            self.files = pair
            self.assertRaises(r.Hold, c.run, r, 'apply', self.lock)
            self.assertEqual(self.files, pair)
        self.files = ORIGINAL, None
        self.context.side_effect = ['stable', 'changed']
        self.assertRaises(r.Hold, c.run, r, 'apply', self.lock)
        self.assertEqual(self.files, (ORIGINAL, CANDIDATE))

    def test_outside_window(self):
        self.window.side_effect = r.Hold('WINDOW')
        self.assertRaises(r.Hold, c.run, r, 'apply', self.lock)
        self.assertEqual(self.files, (ORIGINAL, None))


if __name__ == '__main__':
    unittest.main()
