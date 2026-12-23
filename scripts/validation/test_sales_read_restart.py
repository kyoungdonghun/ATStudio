"""Offline checks for WI120 / WI009. No sockets, JVM or DB."""
from collections import Counter
import json
import time
import unittest
from unittest.mock import Mock, patch

import sales_read_restart as smoke


class GuardTests(unittest.TestCase):
    def test_listener(self):
        proc = Mock(pid=888)
        proc.poll.return_value = None
        own = ['TCP','127.0.0.1:18083','0.0.0.0:0','LISTENING','888']
        with patch.object(smoke.j, 'listeners') as rows:
            rows.return_value = [own]
            self.assertTrue(smoke.owned(proc))
            for invalid in ([], [own,own], [own[:-1]+['999']], [['TCP','0.0.0.0:18083',*own[2:]]]):
                rows.return_value = invalid
                self.assertFalse(smoke.owned(proc))
            rows.return_value = [own]
            proc.poll.return_value = 0
            self.assertFalse(smoke.owned(proc))

    def test_budget(self):
        self.assertEqual(smoke.TOTAL, 116)
        self.assertLess(smoke.TOTAL*(smoke.MAX_BODY+1), 8*1024**2)
        with self.assertRaises(RuntimeError):
            smoke.remaining(0)

    def test_media(self):
        media = bytes(range(256))*12
        part = media[2300:2651]
        fields = {'Content-Range':'bytes 2300-2650/3072'}
        smoke.check_read(smoke.READS[1],part,fields,media)
        for body, headers in ((part,{}),(part[::-1],fields),(part[:-1],fields)):
            with self.assertRaises(RuntimeError):
                smoke.check_read(smoke.READS[1],body,headers,media)

    def test_identity(self):
        for case, body in ((('users/me', 'ADMIN', 200), profile('USER')),
                           (('users/me', 'USER', 200), profile('ADMIN')),
                           (('users/me', 'ADMIN', 200), profile('ADMIN').replace(b'"id": 1', b'"id": true')),
                           (('tracks', None, 200), b'{"dataList":[{"id":true,"title":"Demo"}]}'),
                           (('tracks', None, 200), b'{"dataList":[{"id":2,"title":"Demo"}]}')):
            with self.assertRaises(RuntimeError):
                smoke.check_read(case, body, {}, b'')

    def test_wrong_plans_or_denial(self):
        for rows in (plans()[:-1], [*plans(), plans()[0]],
                     [dict(plans()[0], id=True), *plans()[1:]],
                     [{**p, 'priceMonthly': 0} for p in plans()],
                     [{**p, 'isActive': False} for p in plans()]):
            with self.assertRaisesRegex(RuntimeError, 'catalog'):
                smoke.check_read(('subscriptions', None, 200), body(dataList=rows), {}, b'')
        with self.assertRaisesRegex(RuntimeError, 'denial'):
            smoke.check_read((smoke.ADMIN_PLANS, 'USER', 403),
                             body(error='Forbidden', status=403, message='', dataList=plans()), {}, b'')
        for message in (None, '', plans(), json.dumps(plans())):
            with self.assertRaisesRegex(RuntimeError, 'denial'):
                smoke.check_read((smoke.ADMIN_PLANS, 'USER', 403),
                                 body(error='Forbidden', status=403, message=message), {}, b'')


def body(**kwargs):
    return json.dumps(kwargs).encode()


def plans():
    return [dict(id=i, name=n, userType=t, priceMonthly=m, priceYearly=y, isActive=True)
            for i, n, t, m, y in smoke.PLANS]


def profile(actor):
    i, email = smoke.ACTORS[actor]
    return body(data=dict(id=i, email=email, role=actor, isVerified=True))


class WorkloadTests(unittest.TestCase):
    media = bytes(range(256)) * 12

    def setUp(self):
        self.calls = []
        self.mode = smoke.MODE
        self.status = 403
        self.catalog = plans()
        self.duplicate = False
        self.login_headers = {}
        self.connections = []
        self.track = body(dataList=[dict(id=1, title='Demo')])

    def reply(self, method, path, payload, headers):
        route = path.removeprefix('/api/')
        actor = headers.get('Authorization', '').removeprefix('Bearer ') or None
        status = 200
        fields = {}
        if route == 'auth/login':
            self.assertEqual(method, 'POST')
            self.assertIsNone(actor)
            email = json.loads(payload)['email']
            actor, = (a for a, (_, e) in smoke.ACTORS.items() if e == email)
            data = body(data=dict(accessToken='same' if self.duplicate else actor))
            fields.update(self.login_headers)
        else:
            self.assertEqual(method, 'GET')
            self.assertIsNone(payload)
            if route == 'tracks':
                data = self.track
            elif route == smoke.STREAM:
                self.assertEqual(headers['Range'], 'bytes=2300-2650')
                status = 206
                data = self.media[2300:2651]
                fields = {'Content-Range': 'bytes 2300-2650/3072'}
            elif route == 'users/me':
                data = profile(actor)
            elif route == smoke.ADMIN_PLANS and actor == 'USER':
                status = self.status
                data = body(error='Forbidden', status=403, message='해당 정보를 열람할 수 없습니다.')
            else:
                data = body(dataList=self.catalog)
        self.calls.append((route, actor, status))
        response = Mock(status=status, headers=fields)
        fields['X-ATStudio-App-Mode'] = self.mode
        if route == smoke.STREAM:
            fields['Content-Length'] = str(len(data))
        response.getheader.side_effect = fields.get
        response.read.return_value = data
        return response

    def connection(self, host, port, timeout):
        self.assertEqual((host, port), ('127.0.0.1', 18083))
        conn = Mock()
        self.connections.append(conn)
        conn.getresponse.side_effect = lambda: self.reply(*conn.request.call_args.args)
        return conn

    def exercise(self, owned=True):
        with patch('builtins.print'), patch.object(smoke, 'owned', return_value=owned), \
             patch.object(smoke.http.client, 'HTTPConnection', side_effect=self.connection):
            smoke.workload(None, {'LOGIN': 'synthetic'}, self.media, time.monotonic()+15)

    def test_role_and_route_counts(self):
        self.exercise()
        self.assertEqual(Counter(self.calls), Counter({
            ('auth/login', 'USER', 200): 1,
            ('auth/login', 'ADMIN', 200): 1,
            ('tracks', None, 200): 8,
            ('tracks/1/stream', None, 206): 8,
            ('subscriptions', None, 200): 8,
            ('users/me', 'USER', 200): 8,
            ('users/me', 'ADMIN', 200): 8,
            ('subscriptions/admin', 'ADMIN', 200): 8,
            ('subscriptions/admin', 'USER', 403): 8,
        }))

    def test_no_second_wave_on_failure(self):
        for field, value, reason in [('status', 200, 'unexpected status'),
                                     ('catalog', [], 'catalog mismatch'),
                                     ('track', b'X' * (smoke.MAX_BODY+1), 'body cap')]:
            with self.subTest(field=field):
                original = getattr(self, field)
                setattr(self, field, value)
                self.calls.clear()
                with self.assertRaisesRegex(RuntimeError, reason):
                    self.exercise()
                self.assertLessEqual(len(self.calls), len(smoke.ACTORS)+len(smoke.READS))
                setattr(self, field, original)

    def test_bad_length_stops_before_next_login(self):
        size = str(len(body(data=dict(accessToken='USER'))))
        for fields in [{'Content-Length': str(int(size)+1)}, {'Content-Length': size+', '+size},
                       {'Content-Length': size, 'Transfer-Encoding': 'chunked'}]:
            with self.subTest(fields=fields):
                self.calls.clear()
                self.login_headers = fields
                with self.assertRaisesRegex(RuntimeError, 'body length'):
                    self.exercise()
                self.assertEqual(self.calls, [('auth/login', 'USER', 200)])
                self.connections[-1].close.assert_called_once_with()

    def test_timeout_drains_only_first_wave(self):
        reply = self.reply

        def interrupted(method, path, payload, headers):
            response = reply(method, path, payload, headers)
            if path == '/api/tracks':
                response.read.side_effect = TimeoutError
            return response

        with patch.object(self, 'reply', side_effect=interrupted), self.assertRaises(TimeoutError):
            self.exercise()
        self.assertEqual(len(self.calls), len(smoke.ACTORS) + len(smoke.READS))
        for conn in self.connections:
            conn.close.assert_called_once_with()

    def test_stop_before_reads(self):
        with self.assertRaisesRegex(RuntimeError, 'listener'):
            self.exercise(owned=False)
        self.assertFalse(self.calls)
        self.mode = 'unexpected'
        with self.assertRaisesRegex(RuntimeError, 'release'):
            self.exercise()
        self.assertEqual(len(self.calls), 1)
        self.mode = smoke.MODE
        self.duplicate = True
        with self.assertRaisesRegex(RuntimeError, 'login mismatch'):
            self.exercise()
        self.assertEqual(len(self.calls), 3)


if __name__ == '__main__':
    unittest.main()
