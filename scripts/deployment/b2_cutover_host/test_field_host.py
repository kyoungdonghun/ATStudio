"""WI073 local-only synthetic checks. No host, credentials, external IO, or persistent fixtures."""
from contextlib import nullcontext
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import field_receiver as rx
sys.path[:0] = [str(HERE.parent/k) for k in rx.PROJECT]
import field_host as f

EX = f.d.guard.Hold
REPO = 's3:'+f.link.owner.storage.ENDPOINT+'/example-test'
PRIOR = dict(repository='a'*64,listing='b'*64,snapshots=[f'{i:064x}' for i in range(15)])
PLAN = dict(stage='verified',prior=PRIOR,expiry=f.EXPIRY,required_until=f.REQUIRED,repository=REPO)


class Inputs(unittest.TestCase):
    def test_baseline(self):
        self.enterContext(patch.object(f.fs,'SOURCE',PurePosixPath('/srv/atstudio')))
        work = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        state = work/'state'
        state.mkdir()
        manifest,journal = work/'manifest.json',state/'state.json'
        manifest.touch()
        journal.touch()
        raw = lambda x:json.dumps(x).encode()
        db = dict(schema=f.d.SCHEMA,tables=['t']*43,mysql_binary='/usr/bin/mysql',
                  mysqldump_binary='/usr/bin/mysqldump',mysql_sha256=f.sha(b'bin'),mysqldump_sha256=f.sha(b'bin'))
        cfg = dict(online=db,mysql_defaults_file='synthetic',lock_file=str(f.ct.LOCK),
                   public_root=str(f.fs.SOURCE/'public'),work_dir=str(work),state_dir=str(state))
        members = {cfg['public_root']+'/file'+str(i):dict(type='file',mode=0o600,uid=999,gid=988,
                   sha256='a'*64,size=1 if i else 10332046007-422) for i in range(423)}
        content = raw(dict(capture_id='one',members=members))
        snaps = PRIOR['snapshots']
        good = dict(capture_id='one',snapshot_id=snaps[-1],content_manifest_sha256=f.sha(content),
                    content_verified=True,inventory_verified=True)
        saved = dict(capture_id='one',stage='COMPLETE',config_sha256=f.sha(raw(cfg)),
                     snapshot_id=snaps[-1],last_good=good)
        baseline = raw(dict(b1=dict(state=saved),original_snapshots=snaps))
        files = {f.FINAL/'storage-baseline.json':baseline,f.FINAL/'online-v2.json':raw(cfg),
                 manifest:content,journal:raw(saved),db['mysql_binary']:b'bin',db['mysqldump_binary']:b'bin'}
        self.enterContext(patch.object(f,'_read',lambda p,*rest:files[p]))
        self.enterContext(patch.object(f,'BASELINE',f.sha(baseline)))
        self.enterContext(patch.object(f.link.h,'checked_path',lambda p,**kw:Path(p)))
        self.enterContext(patch.object(f.ct,'_space'))
        self.assertEqual(f._source(),(cfg,snaps,members))
        for path in (manifest,f.FINAL/'storage-baseline.json',f.FINAL/'online-v2.json'):
            with patch.dict(files,{path:files[path]+b' '}),self.assertRaises(EX):
                f._source()
        files[journal] = raw(saved|dict(last_good=good|dict(content_verified=False)))
        with self.assertRaises(EX):
            f._source()

    def test_bound_service(self):
        import services_test as lab
        lab.Test.setUpClass()
        scenario = lab.Test()
        scenario.setUp()
        self.addCleanup(scenario.doCleanups)
        host = scenario.runbook
        self.enterContext(patch.object(f.s,'Services',return_value=host))
        self.enterContext(patch.object(f,'_pilot'))
        self.enterContext(patch.object(f.d,'_sys',return_value='not-found'))
        self.enterContext(patch.object(f.fs,'health',return_value=True))
        self.enterContext(patch.object(f.Path,'read_text',return_value='MemAvailable: 4200000 kB'))
        check = lambda:f._check_services(None,host.a,scenario.private,lambda:True)
        with self.assertRaisesRegex(EX,'PORT'):
            check()
        self.enterContext(patch.object(scenario.model,'ports',return_value=scenario.model.ports()-{13316}))
        check()
        self.assertEqual(scenario.model.events,[])
        scenario.model.files[f.s.CONFIG]=b'consumed'
        with self.assertRaises(f.fs.renderer.Hold):
            check()

    def test_issued(self):
        roster = [f'{i:064x}' for i in range(1,31)]
        data = [f'{pin}\t{i}\t{i+100}\t4\t2026-11-23\t2026-12-22\t5\t{i%6}' for i,pin in enumerate(roster,1)]
        a,first,b,second = f._grants(roster,'\n'.join(data))
        self.assertEqual((first,second),(f.sha(a),f.sha(b)))
        self.assertEqual(a,b'B1-ISSUANCE-V1\n'+b''.join(f'{i}\n'.encode() for i in range(1,31)))
        self.assertEqual(b.splitlines()[1],b'1,101,4,2026-11-23,2026-12-22,5,1')
        self.assertNotIn(roster[0].encode(),b)
        for rows in (data[:-1],data[::-1],data+[data[-1]],data[:-1]+[data[0]],
                     data[:-1]+[data[-1][:-1]+'6'],data[:-1]+[data[-1].replace('\t130\t','\t102\t')],
                     data[:-1]+[data[-1].replace('11-23','11-24')],data[:-1]+[data[-1].replace('\t4\t','\t7\t')],
                     data[:-1]+[data[-1].replace(roster[-1],'a'*64)]):
            with self.assertRaises(EX):
                f._grants(roster,'\n'.join(rows))

    def test_sql(self):
        cfg = dict(online=dict(mysql_binary='/usr/bin/mysql'),mysql_defaults_file='fixture')
        with patch.object(f.d,'_invoke',return_value='rows') as run:
            self.assertEqual(f._sql(cfg,f.GRANTS),'rows')
            args,raw = run.call_args.args
            self.assertIn('--skip-reconnect',args)
            self.assertIn(b'WITH CONSISTENT SNAPSHOT, READ ONLY;',raw)
            self.assertTrue(raw.endswith(b'; ROLLBACK;'))
            for stmt in ('UPDATE stub','SELECT 1; SELECT 2','INSERT INTO a VALUES(1)'):
                with self.assertRaises(EX):
                    f._sql(cfg,stmt)
            run.assert_called_once()

    def test_instance(self):
        uid = '22222222-2222-4222-8222-222222222222'
        row = uid+'\t13306\tatstudio_prod\t+00:00\tKST\t+00:00\t0\tutf8mb4_unicode_ci\t8.0.46-ubuntu'
        with patch.object(f,'_sql',return_value=row) as sql:
            self.assertEqual(f._identity({}),uid)
            for stamp in ('13306','utf8mb4_unicode_ci','8.0.46','KST','atstudio_prod','+00:00'):
                sql.return_value = row.replace(stamp,'wrong')
                with self.assertRaises(EX):
                    f._identity({})

    def test_native_aes(self):
        java = Path(shutil.which('java')).resolve()
        cls = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        owner = f.link.owner
        subprocess.run(['javac','--release','17','-d',cls,f.link.h.HERE/'HistoryCrypto.java'],check=True,timeout=20)
        fake = SimpleNamespace(repository=REPO)
        fixture_key = lambda cfg,policy:owner.derive.derive_key(bytes(range(33,97)),policy.domain())
        with patch.object(owner.derive,'ledger_key',fixture_key),patch.object(owner.iwinv,'connect',return_value=fake),\
             patch.object(f.entry,'JAVA',java):
            f._crypto(dict(repository=REPO),cls)
        self.assertEqual(f.sha((cls/'HistoryCrypto.class').read_bytes()),f.CLASS)

    def test_private_prior(self):
        cfg = dict(repository=REPO)
        storage = f.link.owner.storage
        fake = Mock(rid=PRIOR['repository'])
        rows = {str(i):[1,'0'] for i in range(639)}
        fake.rows.return_value = fake.pristine.return_value = rows
        for target,name,data in [(f.link,'_packages',nullcontext()),(f.link,'preflight',True),
                (f,'_crypto',None),(f,'_log',None),(storage,'native',fake),(storage,'baseline',PRIOR)]:
            self.enterContext(patch.object(target,name,return_value=data))
        run = lambda snaps: f._prior(cfg,None,None,snaps,lambda:True)
        self.assertEqual(run(PRIOR['snapshots']),PRIOR)
        with self.assertRaises(EX):
            run(PRIOR['snapshots'][:-1])
        fake.pristine.return_value = {}
        with self.assertRaises(EX):
            run(PRIOR['snapshots'])
        rows['b2-history-v1/other'] = rows.pop('0')
        fake.pristine.return_value = rows
        with self.assertRaises(EX):
            run(PRIOR['snapshots'])

    def test_sanitized(self):
        with patch.object(f,'_dispatch',side_effect=ValueError('unreviewed-input')),patch.object(f.os,'write') as send:
            with self.assertRaisesRegex(RuntimeError,'^WI073_HOLD$') as caught:
                f.main(None,False)
            self.assertIsNone(caught.exception.__context__)
            self.assertEqual(send.call_count,2)
            self.assertRegex(send.call_args.args[1],rb'^WI073\t[0-9:+T-]+\thold-[0-9]+-[0-9]+\n$')


class Barrier(unittest.TestCase):
    def setUp(self):
        self.root = HERE
        self.events = []
        self.owner = Mock(return_value=True)
        self.enterContext(patch.object(f,'_owner',return_value=self.owner))
        self.enterContext(patch.object(f,'_log',side_effect=self.events.append))
        self.prepare = self.enterContext(patch.object(f,'_prepare',return_value=(PLAN,{})))
        self.confirm = self.enterContext(patch.object(rx,'confirm',return_value=True))
        self.pilot = self.enterContext(patch.object(f,'_pilot'))
        self.lock = self.enterContext(patch.object(f,'_lock'))
        self.result = dict(epoch=1,receipt='c'*64,private='private-only')
        self.runbook = self.enterContext(patch.object(f.ct,'run',return_value=self.result))

    def test_verify_only(self):
        self.assertEqual(rx.verified(f.main(self.root,False)),PLAN)
        self.confirm.assert_not_called()
        self.runbook.assert_not_called()

    def test_refuse_mode(self):
        for mode in ('true',1,None):
            with self.assertRaises(RuntimeError):
                f.main(self.root,mode)
        self.prepare.assert_not_called()
        self.runbook.assert_not_called()

    def test_active(self):
        result = f.main(self.root,True)
        self.assertEqual(result,dict(stage='active',receipt='c'*64,epoch=1))
        self.prepare.assert_called_once()
        self.confirm.assert_called_once_with(PLAN)
        self.runbook.assert_called_once_with(approval=f.ct.APPROVE)
        self.assertEqual(self.events,['start','verified','accepted','active'])

    def test_unconfirmed(self):
        for answer in (False,1,None):
            self.confirm.return_value = answer
            with self.assertRaises(RuntimeError):
                f.main(self.root,True)
        self.runbook.assert_not_called()

    def test_drift(self):
        self.pilot.side_effect = EX('identity')
        with self.assertRaises(RuntimeError):
            f.main(self.root,True)
        self.runbook.assert_not_called()

    def test_uncertain(self):
        self.runbook.side_effect = EX('unknown')
        with self.assertRaises(RuntimeError):
            f.main(self.root,True)
        self.runbook.assert_called_once()
        self.assertNotIn('active',self.events)


if __name__=='__main__':
    unittest.main(verbosity=2)
