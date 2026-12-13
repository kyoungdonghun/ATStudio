"""WI076. Temporary files, synthetic rights, service model. No live service or external access."""
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
import os
import stat
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import field_receiver
sys.path[:0] = [str(HERE.parent/k) for k in field_receiver.PROJECT]
import stage_archive as a
import services_test as model

EX = a.d.guard.Hold


class Structures(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(a,'_meta',lambda path,*args:a.d._id(path)))
        for k in ('O_NOFOLLOW','O_NONBLOCK'):
            self.enterContext(patch.object(os,k,getattr(os,k,0),create=True))

    def test_bridge(self):
        mailbox = '/var/lib/atstudio-online-trial/'+'b'*32
        prior = mailbox.replace('b'*32,'c'*32)+'/mailbox'
        body = (mailbox+'/continuity\n/srv/atstudio-b2/public\n/srv/atstudio-b2/private\n').encode()
        self.assertEqual(a._bridge(body,prior),mailbox+'/mailbox')
        for bad in (body+b'\n',body.replace(b'atstudio-b2',b'atstudio'),body.replace(b'b'*32,b'c'*32)):
            with self.assertRaises(EX):
                a._bridge(bad,prior)

    def test_stage(self):
        model.Test.setUpClass()
        real = model.Test()
        real.setUp()
        self.addCleanup(real.doCleanups)
        service = real.runbook
        cfg = dict(helper=b'model',ddl=b'ddl',migrations={'one.sql':b'one'})
        old = set(real.model.files)
        service.stage()
        for unit in a.s.ORDER:
            real.model.put_drop(unit,a.s.GUARD,a.s.FENCE)
            real.model.retire_drop(unit,a.s.GUARD,a.s.FENCE)
        known = a._artifacts(service,cfg)
        paths = {}
        def flatten(path,node):
            body,_,_ = node
            if type(body) is dict:
                for name,child in body.items():
                    flatten(path/name,child)
            else:
                paths[path] = body
        for path,node in known.items():
            flatten(path,node)
        self.assertEqual(len(known),17)
        self.assertEqual(len(known)+7+3,27)
        for name in set(real.model.files)-old:
            self.assertTrue(paths[Path(name)]==real.model.files[name])
        self.assertEqual(set(known[a.ct.BASE][0]['journal'][0]),set(a.JOURNAL))
        self.assertNotIn('fenced',a.JOURNAL)

    def test_unknown_claim(self):
        spec = a._folder({'claims':a._folder(),'ledger':a._file(a.entry.FRESH)})
        dev = self.root.stat().st_dev
        (self.root/'claims').mkdir()
        (self.root/'ledger').write_bytes(a.entry.FRESH)
        a._tree(self.root,spec,dev)
        with self.assertRaisesRegex(EX,'OTHER_DEVICE'):
            a._tree(self.root,spec,dev+1)
        flag = self.root/'claims/b2-pilot.claim'
        flag.touch()
        with self.assertRaisesRegex(EX,'EXTRA'):
            a._tree(self.root,spec,dev)
        flag.unlink()
        (self.root/'ledger').write_bytes(a.entry.FRESH+b'claim')
        with self.assertRaisesRegex(EX,'SIZE'):
            a._tree(self.root,spec,dev)

    def test_owner_cnf(self):
        def body(path):
            role = path.parent.name
            if path.name=='admin.cnf':
                return ('[client]\nuser=root\nprotocol=socket\nsocket='+
                        str(a.d.home(role)/'socket/mysqld.sock')+'\npassword='+'c'*64+'\n').encode()
            return a.d._client(role,path.stem,'b'*64)
        with patch.object(a,'_body',side_effect=body):
            registry = a._db_files()
            self.assertEqual(len(registry),7)
            self.assertEqual(sum(a._area(k)==a.RAM for k in registry),5)
        with patch.object(a,'_body',return_value=b'other'):
            with self.assertRaisesRegex(EX,'CNF'):
                a._db_files()

    def test_database(self):
        for role in a.ROLES:
            uid = 'synthetic'
            sig = a._db_signature(role,uid)
            with patch.object(a.d,'_invoke',return_value='\t'.join(sig)),patch.object(a.d,'_grants') as check:
                a._empty(role,uid,'local')
                self.assertEqual(check.call_count,2)
            for i in range(len(sig)):
                bad = sig.copy()
                bad[i]+='1'
                with patch.object(a.d,'_invoke',return_value='\t'.join(bad)):
                    with self.assertRaisesRegex(EX,'DATABASE'):
                        a._empty(role,uid,'local')

    def test_shutdown_tree(self):
        path = self.root
        data, sock = path/'data', path/'socket'
        data.mkdir()
        sock.mkdir()
        uid = '12345678-1234-4567-89ab-123456789abc'
        (path/'bootstrap-complete').write_bytes(uid.encode())
        for name in a.INTERNAL:
            (data/name).mkdir()
        for name in a.CORE:
            (data/name).write_bytes(b'fixture')
        (data/'auto.cnf').write_bytes(('[auto]\nserver-uuid='+uid+'\n').encode())
        (data/'#innodb_redo/#ib_redo31_tmp').touch()
        system = [*a.SYSTEM,'mysql/log.CSV','sys/sys_config.ibd','performance_schema/one.sdi']
        for name in system[3:]:
            (data/name).touch()
        self.enterContext(patch.object(a,'SYSTEM_NAMES',a._names(system)))
        orig = Path.lstat
        def meta(node):
            item = orig(node)
            if not stat.S_ISREG(item.st_mode):
                return item
            return os.stat_result((stat.S_IFREG|0o640,*tuple(item)[1:]))
        self.enterContext(patch.object(Path,'lstat',meta))
        pins = a._home(path,uid)
        self.assertEqual(a._home(path,uid),pins)
        for name in ('socket/mysqld.pid','data/ibtmp1','data/atstudio_prod/a.ibd',
                     'data/mysql/extra.sdi','data/#innodb_redo/other'):
            item = path/name
            item.touch()
            with self.assertRaises(EX):
                a._home(path,uid)
            item.unlink()
        (data/'ibdata1').write_bytes(b'different')
        self.assertNotEqual(a._home(path,uid),pins)

    def test_preserve(self):
        permanent = self.root/'archive'
        memory = self.root/'tmpfs'
        permanent.mkdir()
        memory.mkdir()
        unit = self.root/'unit'
        hot = self.root/'staging'
        unit.write_bytes(b'fixture')
        hot.mkdir()
        (hot/'lock').write_bytes(b'claimed')
        files = {unit:a._file(b'fixture'),hot:a._folder({'lock':a._file(b'claimed')})}
        pins = {r:a._tree(r,v,r.stat().st_dev) for r,v in files.items()}
        for target,name,value in ((a,'DISK',permanent),(a,'RAM',memory),
               (a,'_area',lambda r:memory if r==unit else permanent),
               (a.d,'fragment',lambda *args:unit),(a.d,'_sync',lambda *args:None),
               (a.d,'_exclusive',lambda p,raw=b'':p.open('xb').close() if not raw else p.write_bytes(raw))):
            self.enterContext(patch.object(target,name,value))
        def rename(_f,src,_g,dst,flag):
            self.assertEqual(flag,1)
            self.assertFalse(os.path.lexists(dst))
            os.rename(src,dst)
            return 0
        self.enterContext(patch.object(a.ctypes,'CDLL',return_value=SimpleNamespace(renameat2=rename)))
        a._archive(list(files),files,{},pins,lambda:True)
        self.assertEqual((permanent/'fragment-00').read_bytes(),(memory/'part-00').read_bytes())
        self.assertEqual((permanent/'part-01/lock').read_bytes(),b'claimed')
        self.assertFalse(unit.exists() or hot.exists())
        unit.touch()
        with self.assertRaisesRegex(EX,'RENAME'):
            a._move(unit,memory/'part-00',a.d._id(unit))


class Controller(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.cmds = []
        self.archived = False
        def invoke(*arguments):
            self.cmds.append(arguments)
            return 'not-found'
        def move(*args):
            self.archived = True
        fake = SimpleNamespace(h=SimpleNamespace(ports=lambda:set()))
        ready = lambda role,*args:(a.d.PORTS[role],(role,{}))
        files = {self.root/'fake':((1,2),)}
        self.n = lambda: True
        for target,name,fn in ((a,'_log',lambda *x:None),(a.f,'_owner',lambda root:self.n),
                (a.f,'_source',lambda:({'online':{'mysql_binary':'sim'}},[],{})),
                (a,'DISK',self.root/'archive'),(a,'RAM',self.root/'volatile'),
                (a.ct,'_exclusive',lambda *args:nullcontext(self.n)),(a.entry,'_root',lambda *args:None),
                (a.f,'_inputs',lambda *args:dict(auth={'previous':'old'})),(a,'_body',lambda *args:b'dummy'),
                (a,'_bridge',lambda *args:'bridge'),(a.s,'Services',lambda *args,**kw:fake),
                (a.f,'_identity',lambda *args:'source'),(a,'_guard',lambda *args:None),
                (a,'_probes',lambda:None),(a,'_artifacts',lambda *args:dict(files)),
                (a,'_db_files',lambda:{}),(a.d,'_auto',lambda r:r),(a,'_verified',lambda *args:dict(files)),
                (a,'_instance',ready),(a.d,'_directory',lambda path:path.mkdir()),
                (a.d,'_exclusive',lambda p:p.touch(exist_ok=False)),(a.d,'_sys',invoke),
                (a.d,'_service',lambda *args:0),(a,'_home',lambda path,uid:(uid,{})),(a,'_archive',move)):
            self.enterContext(patch.object(target,name,fn))

    def test_verify(self):
        self.assertEqual(a.main(self.root,False)['stage'],'archive-verified')
        self.assertEqual(self.cmds,[])
        self.assertFalse(self.archived)
        self.assertFalse(a.DISK.exists())

    def test_execute(self):
        self.assertEqual(a.main(self.root,True)['stage'],'archived')
        self.assertTrue(self.archived)
        self.assertEqual([c for c in self.cmds if c[0]=='stop'],[('stop',a.d.unit(r)) for r in a.ROLES])
        n = len(self.cmds)
        with self.assertRaises(RuntimeError):
            a.main(self.root,True)
        self.assertEqual(n,len(self.cmds))

    def test_extra(self):
        with patch.object(a,'_verified',side_effect=EX('EXTRA')):
            with self.assertRaises(RuntimeError):
                a.main(self.root,True)
        self.assertFalse(a.DISK.exists())
        self.assertFalse(self.cmds)

    def test_unconfirmed_stop(self):
        with patch.object(a.d,'_service',return_value=1):
            with self.assertRaises(RuntimeError):
                a.main(self.root,True)
        self.assertFalse(self.archived)
        self.assertEqual(self.cmds,[('stop',a.d.unit('replay'))])
        self.assertTrue((a.DISK/'claimed').is_file())


if __name__=='__main__':
    unittest.main(verbosity=2)
