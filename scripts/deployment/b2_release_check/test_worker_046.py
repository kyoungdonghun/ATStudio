"""Exercise only the new unarmed WI046 worker. No remote, credentials or scheduler."""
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
import release_046 as r

WORKER = '7778122bfbbadc9f9953737a5bdb029f7d9fe4c78427f0463c34fb62c7f4acf6'
PROBE = '53cd49856a40f5cced451caef1b228d307f26cb5c2f9233f1af9fe2712448739'


def run_local(action):
    def guard(event, args):
        if event.startswith(('socket.', 'subprocess.', 'os.system')):
            raise ValueError('EXTERNAL_OPERATION')
    sys.addaudithook(guard)
    root = Path.cwd()
    r.need(root.parent == r.OUT and root.name.startswith('tmp'))
    tempfile.tempdir = str(root)
    r.checked(r.EVENING / 'review.py', '266382fde00440f639b0d5d08295b8ee67d6cac302aa0eb201ff5a2429393613')
    r.checked(r.EVENING / 'test_review.py', '5aa2a01b7bb0e0e0b1b78540520095043e19eb22a10561fc928fb537672dd5a5')
    r.checked(r.EVENING.parent / 'b2_cutover/package.py',
              'ab4c09d6be3c6eff7a5157c13a1c584731ae1b1c6fd272116961409f3e7ec63b')
    sys.path.insert(0, str(r.EVENING))
    suite = runpy.run_path(str(r.EVENING / 'test_review.py'))['harness']()
    if action == 'fixture':
        r.need(not any(root.iterdir()))
        with (root/'b1.json').open('xb') as stream:
            stream.write(json.dumps(suite['local_fixture']().one_off()).encode())
        return
    r.need(list(root.iterdir()) == [root/'b1.json'])
    with ZipFile(BytesIO(r.checked(r.OUT / r.DAILY, WORKER))) as archive:
        archive.extractall(root / 'capsule')
    suite['integrated']()
    obs = sys.modules['b2_observe']
    r.need(obs.JAR_SHA == r.JAR_SHA and obs.FRONTEND_SHA == r.FRONTEND_SHA)
    print('WI046_WORKER_OK')


class Worker(unittest.TestCase):
    def test_candidate(self):
        for key, expected in r.backup().items():
            self.assertEqual(expected, r.checked(r.OUT/key, {
                r.DAILY: WORKER, r.PROBE: PROBE, r.SIGNER: r.PINS[r.PRIOR/r.SIGNER]}[key]))
        with ZipFile(r.OUT/r.DAILY) as archive:
            pins = json.loads(archive.read('custody.json'))
            self.assertEqual(len(pins),22)
            self.assertEqual(pins, {k:r.sha(archive.read(k)) for k in pins})
            with ZipFile(r.PRIOR/r.DAILY) as old:
                expected = old.read('b2_observe.py').replace(
                    b'bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2',r.JAR_SHA.encode()
                ).replace(b'6042410106bcc10330e475669315b9291acdc5abdbe07d16eec15d261ab0c903',r.FRONTEND_SHA.encode())
                self.assertEqual(expected, archive.read('b2_observe.py'))

    def test_probe(self):
        r.checked(r.OUT/r.PROBE, PROBE)
        probe = runpy.run_path(str(r.OUT/r.PROBE))
        self.assertTrue(probe['check_archive'](r.OUT/r.DAILY))
        for candidate in (r.PRIOR/r.DAILY, r.OUT/r.SIGNER, r.OUT/'missing.zip'):
            self.assertFalse(probe['check_archive'](candidate))
        for stamp, expected in (('00:25:00',False),('04:00:00',True),('21:15:59',True),
                                ('21:16:00',False),('22:51:00',False),('23:00:00',False),
                                ('23:35:00',False),('23:35:01',True)):
            value = datetime.fromisoformat('2026-12-13T'+stamp+'+09:00')
            self.assertEqual(probe['outside_window'](value),expected)

    def test_drift(self):
        for name in (r.DAILY, r.SIGNER, r.PROBE):
            with patch.dict(r.PINS,{r.PRIOR/name:'0'*64}), self.assertRaises(ValueError):
                r.backup()

    def test_synthetic_worker(self):
        with tempfile.TemporaryDirectory(dir=r.OUT) as temp:
            env = {k:os.environ[k] for k in ('PATH','SystemRoot','COMSPEC','ProgramFiles','PATHEXT') if k in os.environ}
            for action in ('fixture','worker'):
                child = subprocess.run([sys.executable,'-I','-B','-S',str(Path(__file__).resolve()),action],
                                       cwd=temp,capture_output=True,text=True,timeout=220,
                                       env=dict(env,TMP=temp,TEMP=temp,TMPDIR=temp))
                self.assertEqual(child.returncode,0,child.stderr[-1800:])
            self.assertIn('WI046_WORKER_OK',child.stdout)
            self.assertIn('Ran 42 tests',child.stderr)
            print(child.stderr[-160:],flush=True)
        self.assertFalse(Path(temp).exists())


if __name__ == '__main__':
    r.need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize)
    if sys.argv[1:] in (['fixture'],['worker']):
        run_local(sys.argv[1])
    else:
        unittest.main(verbosity=2)
