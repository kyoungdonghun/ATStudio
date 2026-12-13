"""WI079 synthetic checks. No production imports, network, systemd or operator state."""
import copy
import hashlib
import os
from pathlib import Path
import stat
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parent))
import cleanup as c


def etag(body):
    return '"'+hashlib.md5(body,usedforsecurity=False).hexdigest()+'"'


class Evidence(unittest.TestCase):
    def setUp(self):
        source = {f'snapshots/{i}':(1,'v') for i in range(15)}
        source.update({f'data/{i}':(1,'v') for i in range(623)})
        source['config']=(10334516835-638,'master')
        index = {'config':[1,c.sha(b'1')]}
        raw = {'media':None,'media/public':None,'media/public/test':[2,c.sha(b'ab')]}
        self.receipt = dict(objects=c.sha(c.canonical(index)),index=index,bucket=c.sha(b'synthetic'),
                            prior=dict(snapshots=sorted(str(i) for i in range(15)),
                                       listing=c.sha(c.canonical(sorted((k,*v) for k,v in source.items())))),
                            token='token',proof={'inventory':c.sha(c.canonical({k:v for k,v in raw.items() if k!='media'}))})
        self.obj = c.B2+'token/'+self.receipt['objects']+'/config'
        self.history = b'0'*172
        self.hk = c.HISTORY+c.sha(self.history)
        self.rows = dict(source)
        self.rows.update({self.obj:(1,etag(b'1')),self.hk:(172,etag(self.history))})
        self.trees = [({'config':copy.deepcopy(index['config']),'locks':None},{'config':etag(b'1').strip('"')},{})
                      for _ in range(2)]+[(raw,{},{}),({'test':raw['media/public/test']},{},{})]

    def validate(self):
        tags = c._remote((self.receipt,self.history),lambda:('synthetic',self.rows))
        with patch.object(c,'COUNTS',(1,1,1,2,1)):
            return c._validate((self.receipt,self.history),tags,self.trees)

    def test_valid(self):
        self.assertEqual(self.validate(),dict(bytes=6,files=4))

    def test_remote_drift(self):
        for k in ('snapshots/0','data/1',self.obj,self.hk):
            with self.subTest(k=k),patch.dict(self.rows,{k:(self.rows[k][0],'bad')}):
                self.assertRaises(c.Hold,self.validate)
            with self.subTest(k=k),patch.dict(self.rows,{}):
                del self.rows[k]
                self.assertRaises(c.Hold,self.validate)

    def test_local_drift(self):
        for i,k in enumerate(['config','config','media/public/test','test']):
            with self.subTest(i=i),patch.dict(self.trees[i][0],{k:[1,'drift']}):
                self.assertRaises(c.Hold,self.validate)
            with self.subTest(i=i),patch.dict(self.trees[i][0],{'unrelated':None}):
                self.assertRaises(c.Hold,self.validate)

    def test_permissions(self):
        sample=dict(st_uid=0,st_gid=0,st_mode=stat.S_IFREG|0o600,st_nlink=1,st_size=0)
        c._info(SimpleNamespace(**sample),False,False)
        for override in [dict(st_nlink=2),dict(st_uid=999),dict(st_mode=stat.S_IFLNK|0o600),
                         dict(st_mode=stat.S_IFREG|0o644),dict(st_mode=stat.S_IFIFO|0o600)]:
            self.assertRaises(c.Hold,c._info,SimpleNamespace(**(sample|override)),False,False)

    def test_no_reentry(self):
        with patch.object(c.os.path,'lexists',return_value=True):
            self.assertRaisesRegex(c.Hold,'CLAIMED',c._transaction,'x',None,True,None)

    def test_plan(self):
        def transaction(execute,changed=False):
            totals=dict(files=4,bytes=6)
            with patch.object(c.os.path,'lexists',return_value=False),patch.object(c,'_trusted'), \
                 patch.object(c,'_dir'),patch.object(c,'_mount'),patch.object(c.os,'close'), \
                 patch.object(c,'_states',side_effect=[0,int(changed)]),patch.object(c,'_proof'), \
                 patch.object(c,'_remote'),patch.object(c,'_scan',side_effect=self.trees), \
                 patch.object(c,'_validate',return_value=totals),patch.object(c.os.path,'samestat',return_value=True), \
                 patch.object(c.Path,'lstat'),patch.object(c,'_unused'),patch.object(c,'_same'),patch.object(c,'_retire') as remove:
                try:
                    result=c._transaction('x',None,execute,None)
                finally:
                    self.assertEqual(remove.call_count,int(execute and not changed))
                return result['stage']
        self.assertEqual(transaction(False),'verified')
        self.assertEqual(transaction(True),'retired')
        self.assertRaisesRegex(c.Hold,'BOUNDARY',transaction,True,True)

    def test_exact_inode_unlink(self):
        props = dict(st_dev=1,st_ino=2,st_mode=stat.S_IFREG|0o600,st_uid=0,st_gid=0,
                     st_nlink=1,st_size=123,st_mtime_ns=100,st_ctime_ns=123)
        original = SimpleNamespace(**props)
        ids = {'foo':c._key(original)}
        with patch.object(c.os,'stat',return_value=original),patch.object(c.os,'unlink') as unlink:
            c._remove(11,'foo',ids,4,{},'foo')
            unlink.assert_called_once_with('foo',dir_fd=11)
        for key in props:
            swapped = SimpleNamespace(**(props|{key:9000}))
            with patch.object(c.os,'stat',return_value=swapped),patch.object(c.os,'unlink') as unlink:
                self.assertRaises(c.Hold,c._remove,11,'foo',ids,4,{},'foo')
                unlink.assert_not_called()

    def test_busy_files(self):
        ref = SimpleNamespace(stat=lambda:SimpleNamespace(st_dev=4,st_ino=5))
        class Process:
            def __truediv__(self,key):
                return SimpleNamespace(iterdir=lambda:[]) if key=='fd' else ref
        with patch.object(Path,'glob',return_value=[Process()]):
            self.assertRaisesRegex(c.Hold,'OPEN_REFERENCE',c._unused,[({}, {}, {'':(4,5)})])


if __name__=='__main__':
    unittest.main()
