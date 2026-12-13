"""WI052. No credential reads. Use only the synthetic local fixtures."""
import base64
import copy
import hashlib
import json
from pathlib import Path
import stat
import sys
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import credential_host as envelope
import launch_052 as entry
import policy_046 as policy
import runtime
import test_release


def wire(pair):
    return json.dumps(pair,sort_keys=True,separators=(',',':')).encode()


class Entry(unittest.TestCase):
    def setUp(self):
        case = test_release.Release()
        case.setUp()
        self.pair = {k:case.private.pop(k)+'XX' for k in entry.ROLES}
        case.pins.update({k:runtime.sha(v) for k,v in self.pair.items()})
        self.raw = envelope.verify(self.pair,[case.pins[k] for k in entry.ROLES])
        db = {'SPRING_DATASOURCE_URL':'jdbc:mysql://127.0.0.1:13316/atstudio_prod'
              '?serverTimezone=Asia/Seoul&characterEncoding=UTF-8&zeroDateTimeBehavior=convertToNull',
              'SPRING_DATASOURCE_USERNAME':'synthetic','SPRING_DATASOURCE_PASSWORD':'dummy-test-only',
              'JWT_SECRET':base64.b64encode(b'synthetic'*6).decode()}
        job = '/var/lib/atstudio-online-trial/' + 'a'*32 + '/'
        self.env = dict(case.private,**db,B1_CANARY='excluded')
        self.ctx = dict(database={k:runtime.sha(v) for k,v in db.items()},pins=case.pins,
                        sender_sha256=entry.MAIL_SHA,manifest=case.manifest,consent=case.consent,
                        bridge=job+'mailbox',continuity=job+'continuity')

    def compose(self):
        return entry.configuration(self.env,self.ctx,self.raw,runtime,policy,entry.APP_SHA)

    def test_consumer(self):
        self.assertEqual(entry.ROLES,envelope.ROLES)
        self.assertEqual(entry.TOSS,envelope.NAME)
        self.assertEqual(entry.APP_SHA,policy.APP)
        self.assertEqual(entry.pair(self.raw,self.ctx['pins']),self.pair)
        for filename,digest in entry.LIBRARIES.items():
            self.assertEqual(hashlib.sha256((HERE/filename).read_bytes()).hexdigest(),digest)
        argv,env = self.compose()
        self.assertEqual(argv[0],str(entry.JAVA))
        self.assertEqual(argv[argv.index('-jar')+1],runtime.JAR)
        self.assertNotIn('B1_CANARY',env)
        self.assertNotIn('CREDENTIALS_DIRECTORY',env)
        for k,v in self.pair.items():
            self.assertEqual(env[k],v)
            self.assertNotIn(v,' '.join(argv))
        self.assertEqual(env['APP_MAIL_CAMPAIGNS_DISPATCH_ENABLED'],'true')

    def test_not_canonical(self):
        duplicate = self.raw[:-1] + b',"TOSS_CLIENT_KEY":"' + self.pair['TOSS_CLIENT_KEY'].encode() + b'"}'
        for raw in (duplicate,self.raw+b'\n',b'',b'[]',b'null',b'{}',self.raw[:5],b'x'*513,
                    wire({**self.pair,'other':'value'}),wire(dict(TOSS_CLIENT_KEY='missing')),
                    json.dumps(self.pair,indent=2).encode(),b'\xef\xbb\xbf'+self.raw):
            with self.assertRaises(ValueError):
                entry.pair(raw,self.ctx['pins'])

    def test_bad_credentials_even_when_pinned(self):
        for k in self.pair:
            for v in ('',self.pair[entry.ROLES[0 if k==entry.ROLES[1] else 1]],
                      self.pair[k].replace('test_','live_'),self.pair[k]+'\n',
                      self.pair[k][:10],self.pair[k]+'x'*200):
                with self.assertRaises(ValueError):
                    entry.pair(wire({**self.pair,k:v}),{**self.ctx['pins'],k:runtime.sha(v)})
            with self.assertRaises(ValueError):
                entry.pair(self.raw,{**self.ctx['pins'],k:'0'*64})

    def test_database(self):
        key = 'SPRING_DATASOURCE_URL'
        expected = self.env[key]
        for altered in (expected.replace('13316','13306'),expected.replace('13316','3306'),
                        expected.replace('13316','13317'),expected.replace('127.0.0.1','localhost'),
                        expected.replace('atstudio_prod','other'),expected+'&extra=true'):
            self.env[key] = altered
            self.ctx['database'][key] = runtime.sha(altered)
            with self.assertRaises(ValueError):
                self.compose()

    def test_handoff_drift(self):
        for k in ('TOSS_SECRET_KEY','APP_PAYMENT_TOSS_CLIENT_KEY','_JAVA_OPTIONS','LD_PRELOAD',
                  'JDK_JAVA_OPTIONS','SPRING_CONFIG_LOCATION','SPRING_APPLICATION_JSON'):
            with self.assertRaises(ValueError):
                entry.configuration({**self.env,k:'x'},self.ctx,self.raw,runtime,policy,entry.APP_SHA)
        for k in ('sender_sha256','continuity','bridge','untrusted'):
            with self.assertRaises(ValueError):
                entry.configuration(self.env,{**self.ctx,k:'changed'},self.raw,runtime,policy,entry.APP_SHA)
        for part in ('pins','database','consent'):
            for k in self.ctx[part]:
                bad = copy.deepcopy(self.ctx)
                bad[part][k] = '0'*64
                with self.assertRaises(ValueError):
                    entry.configuration(self.env,bad,self.raw,runtime,policy,entry.APP_SHA)
        with self.assertRaises(ValueError):
            entry.configuration(self.env,self.ctx,self.raw,runtime,policy,'0'*64)

    def test_fragment(self):
        service = (HERE/'b2-test-052.conf').read_text(encoding='utf8').splitlines()
        self.assertEqual([s for s in service if s.startswith('LoadCredentialEncrypted=')],
                         ['LoadCredentialEncrypted=',f'LoadCredentialEncrypted={entry.TOSS}:/etc/credstore.encrypted/{entry.TOSS}'])
        self.assertEqual([s for s in service if s.startswith('ExecStart=')],
                         ['ExecStart=','ExecStart=/usr/bin/python3 -I -B -S /opt/atstudio/b2-launch/launch_052.py'])
        self.assertNotIn('TOSS_','\n'.join(service))
        self.assertIn('RestartPreventExitStatus=78',service)
        self.assertEqual([s for s in service if s.startswith('ReadWritePaths=')],
                         ['ReadWritePaths=','ReadWritePaths='+runtime.LEDGER])
        self.assertIn('InaccessiblePaths=/srv/atstudio/public /srv/atstudio/private',service)

    def test_exact_noble_credentials(self):
        # POSIX ACLs observed in the WI052 isolated synthetic service.
        for directory,mode,acl in (
            (True,stat.S_IFDIR | 0o550,'0200000001000500ffffffff02000500e703000004000000ffffffff10000500ffffffff20000000ffffffff'),
            (False,stat.S_IFREG | 0o440,'0200000001000400ffffffff02000400e703000004000000ffffffff10000400ffffffff20000000ffffffff')):
            expected = bytes.fromhex(acl)
            values = dict(st_mode=mode,st_uid=0,st_gid=0,st_nlink=1,st_size=80)
            s = SimpleNamespace(**values)
            entry.credential_mode(s,directory,True,expected)
            for bad in (b'',expected+b'\0',expected.replace(b'\xe7\x03',b'\xe8\x03'),
                        expected.replace(b'\x04\x00\x00\x00',b'\x04\x00\x04\x00')):
                with self.assertRaises(ValueError):
                    entry.credential_mode(s,directory,True,bad)
            with self.assertRaises(ValueError):
                entry.credential_mode(s,directory,False,expected)
            changed = [('st_uid',999),('st_gid',988),('st_mode',mode|4),('st_mode',mode|0o020),
                       ('st_mode',stat.S_IFLNK | stat.S_IMODE(mode))]
            if not directory:
                changed.extend([('st_size',0),('st_size',513),('st_nlink',2)])
            for field,value in changed:
                with self.assertRaises(ValueError):
                    entry.credential_mode(SimpleNamespace(**{**values,field:value}),directory,True,expected)

    def test_json_repeated_approval(self):
        with self.assertRaises(ValueError):
            json.loads('{"pins":{"role":"A","role":"B"}}',object_pairs_hook=entry.unique)

    def test_b2_exact_command(self):
        argv,env = self.compose()
        self.assertEqual(argv[1:3],('-Xms256m','-Xmx2g'))
        self.assertEqual(argv[argv.index('-jar'):],runtime.launch_args(self.ctx['bridge'],self.ctx['continuity']))
        self.assertNotIn('APP_PAYMENT_TOSS_SECRET_KEY',env)
        self.assertEqual(env['TOSS_CLIENT_KEY'],self.pair['TOSS_CLIENT_KEY'])
        self.assertEqual(env['TOSS_SECRET_KEY'],self.pair['TOSS_SECRET_KEY'])
        self.assertEqual(env['SPRING_DATASOURCE_URL'],self.env['SPRING_DATASOURCE_URL'])
        self.assertEqual(env['APP_AUDIO_FFMPEG_PATH'],'/usr/bin/ffmpeg')


if __name__ == '__main__':
    unittest.main(verbosity=2)
