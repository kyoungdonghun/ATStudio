"""Offline WI019 tests with synthetic receipts, local temporary units and simulated systemd."""
import datetime as dt
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'b2_cutover_host')]
import continue_server as c
import server as s
import server_worker as w
import server_recovery as recovery


class Continuation(unittest.TestCase):
    def override(self, obj, name, value):
        p = patch.object(obj, name, value)
        self.addCleanup(p.stop)
        p.start()

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.override(c, 'ROOT', root)
        self.override(c, 'SAVED', root/'previous')
        self.override(s, 'COMMISSION', root/'commission.json')
        self.override(s, 'UNIT', root/'unit')
        self.override(w, 'STATE', root/'state')
        self.override(w, 'rootread', lambda f, *args: f.read_bytes())
        self.override(w, 'authority', lambda: {'receipt': '42'*32})
        self.override(w, 'source', lambda: None)
        self.override(w, 'routes', lambda cfg: self.ips)
        self.override(w, 'loadcfg', lambda: {})
        self.override(w.p, 'inspect', lambda *args: [1, w.p.APP])
        self.override(c, 'read', Path.read_bytes)
        self.override(s, 'material', lambda folder: {self.worker.name: self.worker.read_bytes()})
        self.override(s, 'exclusive', lambda path, raw: path.write_bytes(raw))
        self.override(s, 'worker', lambda path: w)
        self.override(c, 'sync', lambda path: None)
        self.override(c, 'window', lambda now: None)
        self.override(s, 'ctl', self.ctl)
        self.override(c.subprocess, 'check_output', self.busctl)
        self.ips = ['192.0.2.10', '192.0.2.20']
        self.running = True
        self.ops = []
        self.dropin = ''
        self.next = None
        s.UNIT.mkdir()
        self.worker = root/'server_worker.py'
        self.worker.write_bytes((HERE/self.worker.name).read_bytes())
        self.timer = s.UNIT/s.TIMER
        units = s.units(w, dict(ips=self.ips))
        for unit, raw in units.items():
            (s.UNIT/unit).write_bytes(raw)
        self.record = dict(latest='a'*64, initial='b'*64, history=['c'*64], ips=self.ips,
                           auth=w.sha(w.encode(w.authority())), units=s.identity(units),
                           files=s.identity(s.material(root)))
        s.COMMISSION.write_bytes(w.encode(self.record))
        self.override(c, 'COMMISSION', w.sha(s.COMMISSION.read_bytes()))
        self.override(c, 'SERVICE', w.sha(units[s.SERVICE]))
        self.original = {f: f.read_bytes() for f in (self.worker, self.timer, s.COMMISSION)}
        for kind in ('days', 'receipts', 'tickets'):
            (w.STATE/kind).mkdir(parents=True)
        last = self.record
        for day in c.OLD:
            point = ticket = w.ZERO
            if day in c.SIZES:
                folder = w.STATE/'days'/day
                folder.mkdir()
                ticket = w.local.persisted(w.frame(day, 'ticket'), dict(day=day))
                w.local.persisted(folder/'claim.json', dict(day=day, ticket=ticket))
                point = w.local.persisted(folder/'pending.json', dict(day=day, head='1'*64,
                                          history=last['history'], ticket=ticket))
                last = dict(point=point, previous=last['latest'], latest=w.sha(day.encode()),
                            history=last['history'])
                w.local.persisted(folder/'done.json', last)
            receipt = w.receipt(w.authority(), day, '1'*64, ticket, point, c.SIZES.get(day, 0))
            w.local.persisted(w.frame(day, 'receipt'), receipt)

    def ctl(self, *args):
        if args[0] in ('stop', 'start', 'daemon-reload'):
            self.ops.append(args)
            if args[0] != 'daemon-reload':
                self.assertEqual(args[1:], (s.TIMER,))
                self.running = args[0] == 'start'
            return ''
        if args[0] == 'is-enabled':
            return 'enabled'
        self.assertEqual(args[0], 'show')
        unit = args[-1]
        active = 'active' if unit == s.TIMER and self.running else 'inactive'
        if '--value' in args:
            return active
        return (f'ActiveState={active}\nLoadState=loaded\nNeedDaemonReload=no\n'
                f'FragmentPath={s.UNIT/unit}\nDropInPaths={self.dropin}')

    def busctl(self, args, **kw):
        self.assertEqual(args[-1], 'NextElapseUSecRealtime')
        if self.next is not None:
            return self.next
        return b't 1798034400000000' if b'2026-12-23' in self.timer.read_bytes() else b't 18446744073709551615'

    def test_apply_verify_restore(self):
        c.run(s, 'check')
        self.assertFalse(self.ops)
        self.assertFalse(c.SAVED.exists())
        c.run(s, 'apply')
        self.assertEqual(self.ops, [('stop', s.TIMER), ('daemon-reload',), ('start', s.TIMER)])
        self.assertEqual(self.timer.read_bytes().count(b'OnCalendar='), 8)
        self.assertIn(b'Persistent=false', self.timer.read_bytes())
        updated = SimpleNamespace(__file__=w.__file__)
        exec(compile(self.worker.read_bytes(), w.__file__, 'exec'), vars(updated))
        self.assertEqual(updated.DAYS, c.DAYS)
        self.assertEqual(updated.POLICY, w.POLICY)
        self.assertEqual(updated.CAP, 12000000000)
        self.assertEqual(s.units(updated, self.record)[s.TIMER], self.timer.read_bytes())
        record = w.p.canonical(s.COMMISSION.read_bytes())
        self.assertEqual(record['files'], s.identity(s.material(c.ROOT)))
        self.assertEqual(record['units'], s.identity(s.units(updated, record)))
        self.assertEqual(record['latest'], self.record['latest'])
        self.override(w, 'DAYS', updated.DAYS)
        self.assertEqual(recovery.w.DAYS, c.DAYS)
        c.run(s, 'verify')
        with self.assertRaises(c.Hold):
            c.run(s, 'apply')
        c.run(s, 'rollback')
        self.assertTrue(self.running)
        for p, raw in self.original.items():
            self.assertEqual(raw, p.read_bytes())
            self.assertEqual(raw, (c.SAVED/p.name).read_bytes())

    def test_tamper(self):
        for path in (*self.original, s.UNIT/s.SERVICE):
            raw = path.read_bytes()
            path.write_bytes(raw + b' ')
            with self.assertRaises(c.Hold):
                c.run(s, 'apply')
            path.write_bytes(raw)
        self.assertFalse(self.ops)

    def test_evidence(self):
        for file in [w.frame(c.OLD[-1], 'ticket'), w.frame(c.OLD[-2], 'receipt'),
                     *(w.STATE/'days'/c.OLD[0]).iterdir()]:
            raw = file.read_bytes()
            doc = w.p.canonical(raw)
            doc[next(iter(doc))] = 'altered'
            file.write_bytes(w.encode(doc))
            with self.assertRaises((c.Hold, w.p.Hold, TypeError)):
                c.run(s, 'apply')
            file.write_bytes(raw)
        self.assertFalse(self.ops)

    def test_unknown_claim(self):
        for day in [c.DAY, '2026-12-20', '2026-12-16']:
            folder = w.STATE/'days'/day
            folder.mkdir()
            with self.assertRaisesRegex(c.Hold, 'DATES'):
                c.run(s, 'apply')
            folder.rmdir()
        self.assertFalse(self.ops)

    def test_source_or_ip_drift(self):
        self.ips = ['192.0.2.22', '192.0.2.23']
        with self.assertRaisesRegex(c.Hold, 'IP_DRIFT'):
            c.run(s, 'apply')
        self.override(w.p, 'inspect', lambda *args: [1, 'incorrect'])
        with self.assertRaisesRegex(c.Hold, 'APP'):
            c.run(s, 'apply')
        self.assertFalse(self.ops)

    def test_unexpected_schedule(self):
        self.dropin = 'override'
        with self.assertRaisesRegex(c.Hold, 'UNIT'):
            c.run(s, 'apply')
        self.dropin = ''
        self.next = b't 1798034400000000'
        with self.assertRaisesRegex(c.Hold, 'NEXT'):
            c.run(s, 'apply')
        self.assertFalse(self.ops)

    def test_postcondition_reverts(self):
        self.next = b't 18446744073709551615'
        with self.assertRaisesRegex(c.Hold, 'REVERTED'):
            c.run(s, 'apply')
        self.assertTrue(self.running)
        for p, raw in self.original.items():
            self.assertEqual(raw, p.read_bytes())

    def test_interrupted_swap_and_rollback(self):
        c.run(s, 'apply')
        self.worker.write_bytes(self.original[self.worker])
        self.timer.write_bytes(b'unexpected')
        with self.assertRaisesRegex(c.Hold, 'DRIFT'):
            c.run(s, 'rollback')
        self.assertEqual(self.timer.read_bytes(), b'unexpected')
        self.timer.write_bytes(self.original[self.timer])
        c.run(s, 'rollback')
        for p, raw in self.original.items():
            self.assertEqual(raw, p.read_bytes())


class Timings(unittest.TestCase):
    def test_cutoff(self):
        c.window(c.WHEN - dt.timedelta(minutes=11))
        for delta in [10, 0, -1, 24*60, -24*60]:
            with self.assertRaisesRegex(c.Hold, 'WINDOW'):
                c.window(c.WHEN - dt.timedelta(minutes=delta))


if __name__ == '__main__':
    unittest.main()
