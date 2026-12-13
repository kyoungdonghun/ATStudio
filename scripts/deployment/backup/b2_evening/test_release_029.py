"""Offline WI033 qualification. No scheduler, sign operation, networking or credentials."""
from datetime import datetime
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import release_029 as r

WORKER = 'cc63d83eb7a86b4d42e869f83500802a2d0ee67a743e9dad97c3c24672216032'
PROBE = '3c97c4bfa0008385b064c3406a48e633684c71f553f75829152e46ad86706985'
PINS = {r.WORKER: WORKER, r.HOST: PROBE, r.SIGNER: r.BASE[r.SIGNER][1]}


def synthetic_process(action):
    """Child in a fresh scratch directory. Reuse only WI047's 42 synthetic worker cases."""
    def guard(event, args):
        if event.startswith(('socket.', 'subprocess.', 'os.system')):
            raise ValueError('EXTERNAL_OPERATION')
    sys.addaudithook(guard)
    root = Path.cwd()
    r.check(root.parent == r.OUT and root.name.startswith('tmp'))
    tempfile.tempdir = str(root)
    r.regular(HERE / 'review.py', '266382fde00440f639b0d5d08295b8ee67d6cac302aa0eb201ff5a2429393613')
    r.regular(HERE / 'test_review.py', '5aa2a01b7bb0e0e0b1b78540520095043e19eb22a10561fc928fb537672dd5a5')
    r.regular(HERE.parent / 'b2_cutover/package.py',
              'ab4c09d6be3c6eff7a5157c13a1c584731ae1b1c6fd272116961409f3e7ec63b')
    r.publish(r.artifacts(), True)
    suite = runpy.run_path(str(HERE / 'test_review.py'))['harness']()
    if action == 'fixture':
        r.check(not any(root.iterdir()))
        with (root / 'b1.json').open('xb') as stream:
            stream.write(json.dumps(suite['local_fixture']().one_off()).encode())
        return
    r.check(list(root.iterdir()) == [root / 'b1.json'])
    with ZipFile(BytesIO(r.regular(r.OUT / r.WORKER, WORKER))) as archive:
        archive.extractall(root / 'capsule')
    suite['integrated']()
    r.check(sys.modules['b2_observe'].JAR_SHA == r.NEW)
    print('WI033_WORKER_42_OK')


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = r.artifacts()
        r.publish(cls.files, True)

    def test_candidate(self):
        self.assertEqual({k: r.sha(v) for k, v in self.files.items()}, PINS)
        self.assertEqual(self.files[r.SIGNER], (r.PRIOR / r.SIGNER).read_bytes())
        self.assertEqual(self.files[r.HOST], (r.PRIOR / r.HOST).read_bytes().replace(
            r.BASE[r.WORKER][1].encode(), WORKER.encode()))
        with ZipFile(r.PRIOR / r.WORKER) as old, ZipFile(BytesIO(self.files[r.WORKER])) as new:
            self.assertEqual(old.namelist(), new.namelist())
            self.assertEqual({n for n in old.namelist() if old.read(n) != new.read(n)},
                             {'b2_observe.py', 'custody.json'})
            self.assertEqual(old.read('b2_observe.py').replace(r.OLD.encode(), r.NEW.encode()),
                             new.read('b2_observe.py'))
            modules = json.loads(new.read('custody.json'))
            self.assertEqual(len(modules), 22)
            self.assertEqual(modules, {n: r.sha(new.read(n)) for n in modules})

    def test_archive_and_time_guard(self):
        probe = runpy.run_path(str(r.OUT / r.HOST))
        self.assertTrue(probe['check_archive'](r.OUT / r.WORKER))
        for bad in (r.PRIOR / r.WORKER, r.OUT / r.SIGNER, r.OUT / 'missing.zip'):
            self.assertFalse(probe['check_archive'](bad))
        for stamp, expected in (('00:25:00', False), ('04:00:00', True), ('21:15:59', True),
                                ('21:16:00', False), ('22:51:00', False), ('23:00:00', False),
                                ('23:35:00', False), ('23:35:01', True)):
            t = datetime.fromisoformat('2026-12-13T' + stamp + '+09:00')
            self.assertEqual(probe['outside_window'](t), expected)

    def test_pin_mismatch(self):
        for key in ('NEW', 'MANIFEST', 'BUILDER', 'OLD'):
            with self.subTest(key=key), patch.object(r, key, '0'*64), self.assertRaises(ValueError):
                r.artifacts()
        for name, (size, _) in r.BASE.items():
            with self.subTest(name=name), patch.dict(r.BASE, {name: (size, '0'*64)}), self.assertRaises(ValueError):
                r.artifacts()

    def test_missing_and_conflicting_files(self):
        with tempfile.TemporaryDirectory(dir=r.OUT) as temp, patch.object(r, 'OUT', Path(temp)):
            with self.assertRaises(FileNotFoundError):
                r.publish(self.files, True)
            conflict = Path(temp) / r.HOST
            conflict.write_bytes(b'conflict')
            with self.assertRaises(ValueError):
                r.publish(self.files, False)
            self.assertEqual(conflict.read_bytes(), b'conflict')
            self.assertEqual(list(Path(temp).iterdir()), [conflict])

    def test_exact_inventory(self):
        with tempfile.TemporaryDirectory(dir=r.OUT) as temp:
            root = Path(temp)
            (root / 'backend').mkdir()
            (root / 'backend/app.jar').write_bytes(b'synthetic')
            r.inventory(root, {'backend/app.jar'})
            with self.assertRaises(ValueError):
                r.inventory(root, {'backend/APP.jar'})
            (root / 'backend/extra').write_bytes(b'not in manifest')
            with self.assertRaises(ValueError):
                r.inventory(root, {'backend/app.jar'})
            (root / 'extra').mkdir()
            with self.assertRaises(ValueError):
                r.inventory(root, {'backend/app.jar', 'backend/extra'})

    def test_worker(self):
        with tempfile.TemporaryDirectory(dir=r.OUT) as temp:
            for action in ('fixture', 'worker'):
                child = subprocess.run([sys.executable, '-I', '-B', '-S', str(Path(__file__).resolve()), action],
                                       cwd=temp, capture_output=True, text=True, timeout=220,
                                       env=dict(os.environ, TMP=temp, TEMP=temp, TMPDIR=temp))
                self.assertEqual(child.returncode, 0, child.stderr[-1800:])
            self.assertIn('WI033_WORKER_42_OK', child.stdout)
            self.assertIn('Ran 42 tests', child.stderr)
            print(child.stderr, flush=True)
        self.assertFalse(Path(temp).exists())


if __name__ == '__main__':
    r.check(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize)
    if sys.argv[1:] in (['fixture'], ['worker']):
        synthetic_process(sys.argv[1])
    else:
        unittest.main(verbosity=2)

