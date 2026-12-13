"""WI080 local tests. Synthetic data only, no production, network, deployment or private PC files."""
import base64
import hashlib
import io
import os
from pathlib import Path
import secrets
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from functools import partial
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'b2_cutover_host'),str(HERE.parent/'b2_initial')]
import server
import server_worker as w
import server_recovery as recovery
import test_058 as fixture
import pc_monitor as pc

SCRATCH=HERE.parents[2]/'build/WI-20261213-ATS-080'
DAY=w.DAYS[0]
BASE='a'*64
TICKET='c'*64
LEDGER=b'fixture'
OPENSSL=Path('C:/Program Files/Git/usr/bin/openssl.exe')


class Storage(fixture.Fake):
    def put_object(self,Bucket,Key,Body,ContentMD5,**opts):
        assert Bucket=='test-bucket' and Key.startswith(w.DAILY) and Key not in self.rows
        assert ContentMD5==base64.b64encode(hashlib.md5(Body,usedforsecurity=False).digest()).decode()
        assert not opts
        self.calls.append(Key)
        self.rows[Key]=[len(Body),ContentMD5]
        self.added[Key]=Body
        if self.fault=='lost':
            raise TimeoutError()
        return fixture.ok(ETag=ContentMD5)


def entry(raw):
    return [len(raw),w.sha(raw)]


class Tests(unittest.TestCase):
    def setUp(self):
        SCRATCH.mkdir(exist_ok=True,parents=True)
        folder=tempfile.TemporaryDirectory(dir=SCRATCH)
        self.addCleanup(folder.cleanup)
        self.tmp=Path(folder.name)
        self.media={'private/.continuity-owner':b'fixture','public/same.wav':b'never resend',
                    'public/changed.wav':b'old', 'public/remove.wav':b'absent'}
        self.base={k:entry(v) for k,v in self.media.items()}
        self.rows=self.base|{'public/changed.wav':entry(b'new'),'private/시험':entry(b'added')}
        self.rows.pop('public/remove.wav')
        self.payload={'exclusions.v1':LEDGER,'database.sql':b'synthetic',
                      'media/public/changed.wav':b'new','media/private/시험':b'added'}
        self.entries={key:entry(raw) for key,raw in self.payload.items()}
        self.meta=w.metadata(DAY,BASE,w.sha(LEDGER),self.base,self.rows,self.entries)
        self.proof=dict(day=DAY,base=BASE,head=w.sha(LEDGER),manifest=w.sha(w.encode(self.meta)))
        body=w.encode(self.meta)
        self.frame=w.HEAD+struct.pack('>Q',len(body))+body+b''.join(self.payload[k] for k in sorted(self.payload))

    def test_timer(self):
        unit=server.units(w,{'ips':['192.0.2.4','192.0.2.5']})
        timer,worker=unit[server.TIMER],unit[server.SERVICE]
        self.assertEqual(w.DAYS,pc.DAYS)
        self.assertEqual(timer.count(b'OnCalendar='),7)
        for day in w.DAYS:
            self.assertIn((day+' 23:00:00 Asia/Seoul\n').encode(),timer)
        for prop in [b'RefuseManualStart=yes',b'IPAddressDeny=any',b'Restart=no',
                     b'ProtectSystem=strict',b'MemoryMax=1G',b'SystemCallFilter=~ptrace']:
            self.assertIn(prop,worker)
        self.assertIn(b'Persistent=false',timer)
        with self.assertRaises(ValueError):
            server.units(w,{'ips':['192.0.2.4','192.0.2.5\nExecStart=bad']})

    def test_wi070_empty_staging_commitment(self):
        cfg={'state_dir':str(self.tmp/'state'),'work_dir':str(self.tmp/'work')}
        for path in cfg.values():
            Path(path).mkdir()
        expected={name:None for name in (
            'media/public','media/private','media/public/.staging','media/public/tracks',
            'media/public/tracks/audio')}
        marker=self.tmp/'private/.continuity-owner'
        marker.parent.mkdir()
        marker.write_bytes(b'marker')
        expected['media/private/.continuity-owner']=entry(b'marker')
        members={}
        for i in range(423):
            name='public/tracks/audio/'+str(i)
            size=10332046007-422 if i==0 else 1
            expected['media/'+name]=[size,BASE]
            members['/srv/atstudio/'+name]=dict(type='file',size=size,sha256=BASE)
        raw=w.encode(dict(members=members))
        (self.tmp/'work/manifest.json').write_bytes(raw)
        state=dict(last_good=dict(content_manifest_sha256=w.sha(raw)))
        (self.tmp/'state/state.json').write_bytes(w.encode(state))
        self.assertEqual(len(expected),429)
        with patch.object(w,'MEDIA',self.tmp),patch.object(w,'rootread',side_effect=lambda file,*args:file.read_bytes()):
            valid={'proof':{'media':w.sha(w.encode(expected))}}
            self.assertEqual(len(w.base_files(cfg,valid)),424)
            expected.pop('media/public/.staging')
            with self.assertRaisesRegex(w.p.Hold,'BASE_MEDIA'):
                w.base_files(cfg,{'proof':{'media':w.sha(w.encode(expected))}})

    def test_ticket_and_receipt(self):
        self.assertEqual(w.sha(OPENSSL.read_bytes()),'21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b')
        pair=pc.java_run('generate',b'')
        auth=pc.validate(dict(policy=w.POLICY,ticket=pair[:44].hex(),status=secrets.token_hex(32),
                    receipt=secrets.token_hex(32),password=secrets.token_urlsafe(32)))
        data=dict(day=DAY,kind='ticket',policy=w.POLICY,at=pc.timestamp(DAY,22,53),nonce='e'*64,head=w.sha(LEDGER))
        signed=dict(data=data,signature=pc.java_run('ticket',pair+pc.canonical(data)).hex())
        actual_run=subprocess.run
        def local_run(args,**opts):
            return actual_run([OPENSSL,*args[1:]],**{**opts,'env':{'SystemRoot':os.environ['SystemRoot']}})
        with patch.object(w.subprocess,'run',side_effect=local_run):
            tag=w.check_ticket(pc.canonical(signed),auth,DAY,data['head'],self.tmp)
            for i,mut in enumerate([dict(at=pc.timestamp(DAY,22,50)),dict(at=pc.timestamp(DAY,23,0)),
                        dict(day=w.DAYS[1]),dict(head='b'*64),dict(nonce='f'*64),dict(kind='status')]):
                folder=self.tmp/str(i)
                folder.mkdir()
                with self.assertRaises(w.p.Hold):
                    w.check_ticket(pc.canonical(signed|{'data':data|mut}),auth,DAY,data['head'],folder)
        self.assertEqual(tag,pc.digest(pc.canonical(signed)))
        with patch.object(pc,'opened',return_value=signed),patch.object(w.time,'time',return_value=pc.timestamp(DAY,23,2)):
            for point,size,expected in [('1'*64,600,'VERIFIED'),(w.ZERO,0,'FAILED')]:
                msg=w.receipt(auth,DAY,data['head'],tag,point,size)
                self.assertEqual(pc.classify(self.tmp,auth,DAY,w.encode(msg),pc.timestamp(DAY,23,35)),expected)
            bad=w.receipt(auth,DAY,data['head'],TICKET,'2'*64,500)
            with self.assertRaises(pc.Hold):
                pc.classify(self.tmp,auth,DAY,w.encode(bad),pc.timestamp(DAY,23,35))
            with self.assertRaises(w.p.Hold):
                w.receipt(auth,DAY,data['head'],tag,'a'*64,w.CAP+1)

    def test_invalid_manifests(self):
        for rows,delta in [(self.rows|{'../bad':entry(b'')},self.entries),
                           (self.rows|{'public/same.wav':entry(b'modified')}, self.entries),
                           (self.rows, self.entries|{'media/public/same.wav':self.base['public/same.wav']}),
                           (self.rows,self.entries|{'exclusions.v1':entry(b'other')}),
                           (self.rows|{'private/a':[w.CAP,'0'*64]},self.entries)]:
            with self.assertRaises(w.p.Hold):
                w.metadata(DAY,BASE,w.sha(LEDGER),self.base,rows,delta)

    def test_extract(self):
        self.assertEqual(w.extract(io.BytesIO(self.frame),self.proof,self.base,lambda:None), self.meta)
        for data in (b'',self.frame[:-2],self.frame+b'0',self.frame[:-1]+b'q',w.HEAD+b'\xff'*8):
            with self.assertRaises(w.p.Hold):
                w.extract(io.BytesIO(data),self.proof,self.base,lambda:None)
        with self.assertRaises(w.p.Hold):
            w.extract(io.BytesIO(self.frame),self.proof|{'manifest':'0'*64},self.base,lambda:None)

    def test_new_claim_rejects_unreconciled_previous(self):
        with patch.object(w,'STATE',self.tmp),patch.object(w,'rootread',side_effect=lambda path,*args:path.read_bytes()):
            first=dict(latest='a'*64,history=['d'*64])
            self.assertEqual(w.checkpoint(first,w.DAYS[1]),first)
            (self.tmp/'days'/DAY).mkdir(parents=True)
            with self.assertRaises(FileNotFoundError):
                w.checkpoint(first,w.DAYS[1])
            pin=w.local.persisted(self.tmp/'days'/DAY/'pending.json',{'data':1})
            done={'point':pin,'previous':first['latest'],'history':first['history'],'latest':'f'*64}
            w.local.persisted(self.tmp/'days'/DAY/'done.json',done)
            self.assertEqual(w.checkpoint(first,w.DAYS[1]),done)
            with self.assertRaisesRegex(w.p.Hold,'CHAIN'):
                w.checkpoint(first|{'latest':'b'*64},w.DAYS[1])

    def initial_media(self):
        folder=self.tmp/'initial'
        for name,data in self.media.items():
            path=folder/'media'/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
        return folder

    def test_offline_rejects_alias_and_wrong_base(self):
        delta=self.tmp/'isolated'
        w.extract(io.BytesIO(self.frame),self.proof,self.base,lambda:None,delta)
        initial=self.initial_media()
        with self.assertRaisesRegex(w.p.Hold,'QUARANTINE'):
            recovery.assemble(initial,delta,initial/'out',self.proof,self.base,lambda:None)
        (initial/'media/public/same.wav').write_bytes(b'bad')
        with self.assertRaisesRegex(w.p.Hold,'QUARANTINE_INPUT'):
            recovery.assemble(initial,delta,self.tmp/'damaged',self.proof,self.base,lambda:None)

    def test_no_replay(self):
        api=Storage()
        store=fixture.store(fixture.Tick(),api)
        store.protect(store.rows())
        key=w.DAILY+DAY+'/test'
        api.fault='lost'
        with self.assertRaises(TimeoutError):
            w.put(store,key,b'x')
        with self.assertRaises(w.p.Hold):
            w.put(store,key,b'x')
        api.fault='corrupt'
        with self.assertRaises(w.p.Hold):
            w.get(store,key,1,w.sha(b'x'))
        with self.assertRaises(w.p.Hold):
            w.put(store,'config',b'x')
        with self.assertRaises(w.p.Hold):
            w.put(store,'b2-history-v1/test',b'x')
        self.assertEqual(api.calls,[key])
        api.fault='race'
        with self.assertRaises(w.p.Hold):
            w.put(store,key+'2',b'x')
        self.assertEqual(api.calls,[key])

    def test_capture_refuses_inconsistent_state(self):
        refs=[('public/same.wav',None,None,None)]
        clean={key:(1,) for key in self.rows}
        for tree,identities in [({},[1,1]),(clean,[1,2])]:
            with patch.object(w.backup,'read_ledger', return_value=LEDGER),\
                    patch.object(w,'stable',side_effect=[(k,refs) for k in identities]),\
                    patch.object(w,'dump',return_value=self.tmp),\
                    patch.object(w,'media_tree',return_value=tree):
                with self.assertRaises(w.p.Hold):
                    w.snapshot(self.tmp,self.base,{},LEDGER,[],lambda:None)
        with patch.object(w.backup,'read_ledger',return_value=b'new'):
            with self.assertRaisesRegex(w.p.Hold,'STALE'):
                w.snapshot(self.tmp,self.base,{},LEDGER,[],lambda:None)

    def test_dump_read_stays_in_memory_and_bounded(self):
        spawn=subprocess.Popen
        def run(argv,**opts):
            self.assertEqual(argv[0],'/usr/bin/mysqldump')
            self.assertIn('--single-transaction',argv)
            command='import sys; sys.stdout.buffer.write(b"a"*'+str(size)+')'
            return spawn([sys.executable,'-I','-S','-B','-c',command],
                         **{**opts,'cwd':self.tmp,'env':{'SystemRoot':os.environ['SystemRoot']}})
        with patch.object(w.subprocess,'Popen',side_effect=run),patch.object(w.backup.restore,'MAX_SQL',128),\
                patch.object(w.backup.restore,'sql_model',return_value={}),\
                patch.object(w.backup,'verify_dump_erasure') as verified:
            size=128
            self.assertEqual(w.dump({}),b'a'*128)
            for size in (0,129,200000):
                with self.assertRaisesRegex(w.p.Hold,'DUMP_SIZE'):
                    w.dump({})
            self.assertEqual(verified.call_count,1)
            self.assertEqual(list(self.tmp.iterdir()),[])

    def test_append_after_two_withdrawals(self):
        h=w.history
        java=Path(shutil.which('java')).resolve()
        javac=Path(shutil.which('javac')).resolve()
        src=HERE.parent/'b2_history/HistoryCrypto.java'
        subprocess.run([javac,'-d',self.tmp,src],check=True,timeout=20)
        signer=bytes.fromhex('302a300506032b6570032100'+'4'*64)
        head=w.ZERO
        ledger=h.HEADER
        ledgers=[]
        for event in ('PILOT:'+'a'*64,'b'*64,'c'*64):
            head=w.sha((head+':'+event).encode())
            ledger+=(event+' '+head+'\n').encode()
            ledgers.append(ledger)
        setup={'repository':'s3:https://kridc.object.iwinv.kr/test-bucket'}
        initial={'proof':dict(ledger=w.sha(ledgers[0]),seal=w.backup.ledger_head(ledgers[0])[0])}
        policy=h.Policy(setup['repository'],initial['proof']['ledger'],initial['proof']['seal'],signer,4102444799)
        api=Storage()
        store=fixture.store(fixture.Tick(),api)
        store.protect(store.rows())
        class Objects:
            repository=setup['repository']
            def get(self,key):
                return api.added.get(key)
            def put(self,key,raw):
                assert key==h.PREFIX+w.sha(raw) and key not in api.rows
                api.added[key]=raw
                api.rows[key]=[len(raw),w.sha(raw)]
        mirror=h.Mirror(policy,secrets.token_bytes(32),partial(h.jce,java,self.tmp),Objects())
        (self.tmp/'history').mkdir()
        point=mirror.publish(lambda:ledgers[0],None,self.tmp/'history')
        def link(config,java,classes,proposed):
            self.assertEqual(proposed,policy)
            return mirror
        with patch.object(w,'STATE',self.tmp),patch.object(w,'JAVA',java),\
                patch.object(w,'rootread',return_value=signer),patch.object(w,'ledger_cfg',return_value={}),\
                patch.object(w.backup,'read_ledger',return_value=ledger),\
                patch.object(w.owner,'native_mirror',side_effect=link):
            record={'history':list(point.objects)}
            old=store.rows()
            self.assertEqual(w.mirror_check(setup,store,initial,ledger,old,record,False),(record['history'],old))
            self.assertEqual(len(api.added),1)
            ids,new=w.mirror_check(setup,store,initial,ledger,old,record,True)
            self.assertEqual(len(ids),3)
            self.assertTrue(all(len(v)==172 and b'PILOT' not in v for v in api.added.values()))
            self.assertTrue(all(new[k]==v for k,v in old.items()))
            self.assertEqual(w.mirror_check(setup,store,initial,ledger,new,{'history':ids},True),(ids,new))
            with self.assertRaisesRegex(w.p.Hold,'MIRROR_INDEX'):
                w.mirror_check(setup,store,initial,ledgers[1],new,{'history':ids},True)

    def test_real_restic_synthetic_storage_full_round_trip(self):
        password=self.tmp/'pw'
        password.write_bytes(secrets.token_hex(32).encode())
        paths={key:self.tmp/key for key in self.payload if key.startswith('media/')}
        for key,path in paths.items():
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(self.payload[key])
        paths.update({key:raw for key,raw in self.payload.items() if not key.startswith('media/')})
        ctx=fixture.fixture.session(self.tmp,password)
        api=Storage()
        store=fixture.store(ctx,api)
        old=store.rows()
        store.protect(old)
        proof=w.pack(ctx,self.meta,paths)
        w.restore(ctx,proof,self.base,ctx.work/'sender')
        (self.tmp/'days'/DAY).mkdir(parents=True)
        with patch.object(w,'STATE', self.tmp),patch.object(w,'ledger_cfg',return_value={}),\
                patch.object(w.backup,'read_ledger',return_value=LEDGER):
            point,total,listing=w.publish(store,proof,self.base,old,LEDGER,['d'*64],TICKET,DAY)
            self.assertEqual(point,w.sha(api.added[api.calls[-1]]))
            self.assertEqual(listing,w.storelib.listing_sha(store.rows()))
            self.assertEqual(total,sum(len(v) for v in api.added.values()))
            self.assertEqual(api.calls[-1],w.DAILY+DAY+'/verified.json')
            self.assertTrue(all(api.rows[k]==v for k,v in old.items()))
            with self.assertRaisesRegex(w.p.Hold,'DUPLICATE'):
                w.publish(store,proof,self.base,store.rows(),LEDGER,['d'*64],TICKET,DAY)
        other=fixture.fixture.session(self.tmp/'fresh',password)
        reader=fixture.store(other,api)
        receipt=dict(day=DAY,policy=w.POLICY,kind='receipt',ticket=TICKET,
                     outcome='OK',point=point,bytes=total,head=w.sha(LEDGER))
        with self.assertRaisesRegex(w.p.Hold,'READBACK'):
            recovery.receive(reader,receipt|{'point':'b'*64},BASE,self.base)
        before=api.calls.copy()
        # Tighten the synthetic staging bound to 12MB on this PC.
        with patch.object(w,'CAP',12000000):
            target,downloaded=recovery.receive(reader,receipt,BASE,self.base)
        self.assertEqual(before,api.calls)
        self.assertEqual(downloaded,proof)
        self.assertEqual(w.p.canonical((target/'manifest.json').read_bytes()),self.meta)
        for name,raw in self.payload.items():
            self.assertEqual((target/name).read_bytes(),raw)
        self.assertFalse((target/'media/public/remove.wav').exists())
        self.assertFalse((target/'media/public/same.wav').exists())
        initial=self.initial_media()
        output=self.tmp/'quarantine'
        self.assertEqual(recovery.assemble(initial,target,output,proof,self.base,other.tick),len(self.rows)+2)
        for name,pair in self.rows.items():
            self.assertEqual(w.p.inspect(output/'media'/name,other.tick),pair)
        self.assertFalse((output/'media/public/remove.wav').exists())
        self.assertEqual((initial/'media/public/remove.wav').read_bytes(),b'absent')
        self.assertEqual((initial/'media/public/changed.wav').read_bytes(),b'old')


if __name__=='__main__':
    unittest.main()
