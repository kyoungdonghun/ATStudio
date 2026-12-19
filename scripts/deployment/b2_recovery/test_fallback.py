"""Local WI014 checks. No privilege, system operations or real configuration."""
import hashlib
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock


class FallbackTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.cfg = runpy.run_path(str(Path(__file__).with_name('fallback.py')))['run'].__globals__
        self.cur = b'root ' + bytes(self.cfg['CUR']) + b';\n'
        self.prev = b'root ' + bytes(self.cfg['OLD']) + b';\n'
        self.live = self.cfg['HOLD'] + self.cur + b'allow 192.0.2.1;\n' * 18
        self.old = self.cfg['HOLD'] + self.prev + b'allow 192.0.2.2;\n' * 18
        self.target = self.live.replace(self.cur, self.prev)
        for name in ('SITE', 'HELD', 'UNDO_SLOT', 'HTTP', 'TEST', 'PROXY', 'LOCK'):
            self.cfg[name] = root / name
        self.held = self.cfg['HELD']
        self.undo = self.cfg['UNDO_SLOT']
        self.held.write_bytes(self.old)
        self.cfg['SITE'].write_bytes(self.live)
        self.cfg['LOCK'].touch()
        self.lock = self.cfg['LOCK'].stat()
        main, test = [self.cfg['include'](self.cfg[k]) for k in ('SITE', 'HELD')]
        self.cfg['HTTP'].write_bytes(main)
        self.cfg['TEST'].write_bytes(test)
        self.cfg['PROXY'].write_bytes(b'proxy')
        for name, content in [('ACTIVE', self.live), ('STALE', self.old), ('TARGET', self.target),
                              ('MAIN', main), ('BACK_TEST', test), ('PX', b'proxy')]:
            self.cfg[name] = hashlib.sha256(content).hexdigest()

        def swap():
            was, saved = self.held.read_bytes(), self.undo.read_bytes()
            self.held.write_bytes(saved)
            self.undo.write_bytes(was)

        self.cfg.update(read=lambda p, **kw: p.read_bytes(), nginx=Mock(), state=lambda: ('mock',),
                        verify_tree=Mock(), preflight=Mock(), sync_dir=Mock(), exchange=Mock(side_effect=swap))
        self.runmode = lambda name: self.cfg['run'](name, self.lock)
        self.reject = self.cfg['Stop']

    def test_check_is_read_only_and_apply_undo_are_idempotent(self):
        self.runmode('CHECK')
        self.assertFalse(self.undo.exists())
        self.assertEqual(self.held.read_bytes(), self.old)
        self.cfg['preflight'].assert_called_once_with(self.cfg['HTTP'].read_bytes(), self.target)
        for mode in ('APPLY', 'APPLY', 'STATUS'):
            self.runmode(mode)
            self.assertEqual(self.cfg['pair'](), (self.target, self.old))
        for mode in ('UNDO', 'UNDO'):
            self.runmode(mode)
            self.assertEqual(self.cfg['pair'](), (self.old, self.target))
        self.assertEqual(self.cfg['exchange'].call_count, 2)
        self.assertEqual(self.cfg['SITE'].read_bytes(), self.live)

    def test_post_check_failure_reverts_only_the_inactive_pair(self):
        self.cfg['nginx'].side_effect = [None, None, None, self.reject('HELD_AFTER')]
        with self.assertRaisesRegex(self.reject, 'HELD_AFTER'):
            self.runmode('APPLY')
        self.assertEqual(self.cfg['pair'](), (self.old, self.target))
        self.assertEqual(self.cfg['SITE'].read_bytes(), self.live)
        self.assertEqual(self.cfg['exchange'].call_count, 2)

    def test_stale_unrelated_drift_even_if_repinned(self):
        changed = self.old.replace(b'return 403;', b'return 200;')
        self.held.write_bytes(changed)
        self.cfg['STALE'] = self.cfg['sha'](changed)
        with self.assertRaisesRegex(self.reject, 'ACL_DRIFT'):
            self.runmode('APPLY')
        self.assertFalse(self.undo.exists())

    def test_wrong_number_of_acl_differences(self):
        changed = self.old.replace(b'192.0.2.2', b'192.0.2.1', 1)
        self.held.write_bytes(changed)
        self.cfg['STALE'] = self.cfg['sha'](changed)
        with self.assertRaisesRegex(self.reject, 'ACL_DRIFT'):
            self.runmode('APPLY')

    def test_live_hold_cannot_be_removed_even_if_repinned(self):
        changed = self.live.replace(b'return 403;', b'return 200;')
        self.cfg['SITE'].write_bytes(changed)
        self.cfg['ACTIVE'] = self.cfg['sha'](changed)
        with self.assertRaisesRegex(self.reject, 'ACTIVE_PIN'):
            self.runmode('APPLY')
        self.assertFalse(self.undo.exists())

    def test_slot_collision(self):
        self.undo.write_bytes(b'other')
        with self.assertRaisesRegex(self.reject, 'SLOT_COLLISION'):
            self.runmode('APPLY')
        self.assertEqual(self.cfg['pair'](), (self.old, b'other'))

    def test_candidate_rejection(self):
        self.cfg['preflight'].side_effect = self.reject('CANDIDATE_SYNTAX')
        with self.assertRaisesRegex(self.reject, 'CANDIDATE_SYNTAX'):
            self.runmode('APPLY')
        self.assertEqual(self.cfg['pair'](), (self.old, None))

    def test_drift_during_preflight(self):
        self.cfg['preflight'].side_effect = lambda *_: self.cfg['SITE'].write_bytes(self.live + b'\n')
        with self.assertRaisesRegex(self.reject, 'DRIFT'):
            self.runmode('APPLY')
        self.cfg['exchange'].assert_not_called()

    def test_wrong_driver(self):
        self.cfg['TEST'].write_bytes(self.cfg['HTTP'].read_bytes())
        with self.assertRaisesRegex(self.reject, 'DRIVER'):
            self.runmode('APPLY')
        self.assertFalse(self.undo.exists())


if __name__ == '__main__':
    unittest.main()
