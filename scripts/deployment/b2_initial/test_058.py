"""Synthetic storage service only. Run on Windows with -I -B -S."""
import base64
import copy
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import synthetic_058 as fixture
import store_058 as s
l,p=fixture.l,fixture.p


def ok(**fields):
    return dict(ResponseMetadata=dict(HTTPStatusCode=200),**fields)


class Denied(Exception):
    def __init__(self):
        self.response=dict(ResponseMetadata=dict(HTTPStatusCode=403),Error=dict(Code='NoSuchBucketPolicy'))


class Fake:
    def __init__(self):
        self.rows={'config':[1,'e']}
        for i in range(638):
            key=('snapshots/' if i<15 else 'data/aa/')+f'{i:064x}'
            self.rows[key]=[1,'e']
        self.rows['config']=[s.BASE[2]-638,'e']
        self.initial=copy.deepcopy(self.rows)
        self.added={}
        self.calls=[]
        self.fault=''

    def list_objects_v2(self,Bucket,MaxKeys,ContinuationToken='0',Prefix=''):
        assert Bucket=='test-bucket'
        if Prefix and self.fault=='race':
            return ok(KeyCount=1,IsTruncated=False)
        start=int(ContinuationToken)
        all_items=[dict(Key=k,Size=n,ETag=e) for k,(n,e) in self.rows.items() if k.startswith(Prefix)]
        items=all_items[start:start+min(MaxKeys,400)]
        return ok(KeyCount=len(items),Contents=items,IsTruncated=len(all_items)>start+len(items),
                  NextContinuationToken=str(start+len(items)))

    def get_bucket_acl(self,Bucket,Key=''):
        return ok(Owner=dict(ID='self'),Grants=[dict(Grantee=dict(
            Type='Group' if self.fault=='acl' else 'CanonicalUser',ID='self'))])
    get_object_acl=get_bucket_acl

    def head_object(self,**kw):
        if self.fault=='public':
            return ok()
        raise Denied()

    def get_bucket_policy(self,**kw):
        if self.fault=='policy':
            return ok()
        raise Denied()

    def put_object(self,Bucket,Key,Body,ContentMD5,**opts):
        assert Bucket=='test-bucket' and Key.startswith(l.PREFIX) and Key not in self.rows
        assert ContentMD5==base64.b64encode(hashlib.md5(Body,usedforsecurity=False).digest()).decode()
        assert not opts
        self.calls.append(Key)
        self.rows[Key]=[len(Body),ContentMD5]
        self.added[Key]=Body
        if self.fault=='lost':
            raise TimeoutError()
        return ok(ETag=ContentMD5)

    def get_object(self,Bucket,Key):
        data=self.added[Key]
        if self.fault=='corrupt':
            data=bytes([data[0]^1])+data[1:]
        return ok(ContentLength=len(data),ETag=self.rows[Key][1],Body=io.BytesIO(data))


def store(ctx,api):
    return s.Store(ctx,'test-bucket','f'*64,api,api,Denied)


class Tick:
    def tick(self):
        pass


class Guards(unittest.TestCase):
    def test_route(self):
        conf=dict(repository='s3:'+s.ENDPOINT+'/test-bucket',s3_bucket_lookup='path',
                  repository_layout='existing-bucket-root',region='default',repository_id='f'*64)
        self.assertEqual(s.route(conf)[0],'test-bucket')
        for change in [dict(repository=conf['repository']+'/b2-history-v1'),dict(repository='s3:http://else/b'),
                       dict(s3_bucket_lookup='virtual'),dict(repository_layout='bucket-prefix')]:
            with self.assertRaises(p.Hold):
                s.route(conf|change)

    def test_names(self):
        for name in ['../key','keys/a','data/fe/'+'f'*64,'snapshots/../config','b2-history-v1/other','locks/test']:
            with self.assertRaises(p.Hold):
                l.item(name)
        for name in ['db/../file','a\\b','/var/db','file:stream','./name','foo/CON']:
            with self.assertRaises(p.Hold):
                p.safe(name)

    def test_invalid_prior(self):
        api=Fake()
        st=store(Tick(),api)
        prior=s.baseline(api.rows,st.rid)
        self.assertEqual(st.pristine(prior),api.rows)
        for change in [{'locks/b':[1,'x']},{l.PREFIX+'already':[1,'x']},{'config':[1,'x']},
                       {'config':[api.initial['config'][0],'different']}]:
            api.rows=api.initial|change
            with self.assertRaises(p.Hold):
                st.pristine(prior)
        api.rows=api.initial
        for api.fault in ['acl','public','policy']:
            with self.assertRaises(p.Hold):
                st.pristine(prior)
        self.assertFalse(api.calls)

    def test_over_budget(self):
        point='a'*64
        rows={'config':[1,point],'keys/'+point:[1,point],'index/'+point:[1,point],'snapshots/'+point:[1,point]}
        rows.update({f'data/00/{i:064x}':[l.LIMIT,point] for i in range(200)})
        with self.assertRaisesRegex(p.Hold,'RESTIC_LAYOUT'):
            l.inventory(rows,point)

    def test_synthetic_restic(self):
        fixture.SCRATCH.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=fixture.SCRATCH) as temp:
            tmp=Path(temp)
            roots,password=fixture.inputs(tmp)
            ctx=fixture.session(tmp,password)
            rows,paths,proof=p.catalog(roots,ctx.tick)
            receiver=tmp/'existing'
            receiver.mkdir()
            with self.assertRaises(p.Hold):
                p.receive(io.BytesIO(p.HEADER+b'\xff'*8),receiver,proof,ctx.tick)
            original=rows['release/app.jar'][1]
            rows['release/app.jar'][1]='0'*64
            with self.assertRaises(p.Hold):
                p.validate(rows)
            rows['release/app.jar'][1]=original
            bad=roots['authority']/'unexpected'
            bad.touch()
            with self.assertRaises(p.Hold):
                p.catalog(roots,ctx.tick)
            bad.unlink()
            api=Fake()
            st=store(ctx,api)
            prior=s.baseline(api.rows,st.rid)
            claims=[]

            def claim(anchor):
                self.assertFalse(api.calls)
                data=p.bounded(ctx.work/'pending.json',2**20)
                self.assertEqual(p.digest(data),anchor)
                claims.append(anchor)
                return True

            receipt,target=st.publish(roots,proof,prior,claim)
            self.assertEqual({k:api.rows[k] for k in api.initial},api.initial)
            self.assertEqual(len(claims),1)
            anchor=claims[0]
            self.assertEqual(api.calls[-1],l.prefix(receipt)+'snapshots/'+receipt['snapshot'])
            self.assertEqual(set(api.calls),set(api.added))
            self.assertTrue(all(key.startswith(l.prefix(receipt)) for key in api.added))
            self.assertEqual(p.catalog({k:target/k for k in p.DIRS},ctx.tick)[0],rows)
            self.assertFalse(any(b'only-fixture' in raw for raw in api.added.values()))
            for change in [dict(bytes=1),dict(token='0'*32),dict(snapshot='1'*64),dict(objects='f'*64)]:
                with self.assertRaises(p.Hold):
                    s.verify(receipt|change,anchor)
            with self.assertRaisesRegex(p.Hold,'CLAIM'):
                st.publish(roots,proof,prior,claim)
            with self.assertRaisesRegex(p.Hold,'REPLAY'):
                st._put(receipt,anchor,'config')
            new=fixture.session(tmp/'new',password)
            fresh=store(new,api)
            with self.assertRaisesRegex(p.Hold,'INDEPENDENT_RECEIPT'):
                fresh.readback(receipt,'a'*64)
            key=api.calls[-1]
            entry=api.rows.pop(key)
            with self.assertRaisesRegex(p.Hold,'INCOMPLETE'):
                fresh.readback(receipt,anchor)
            api.rows[key]=entry
            writes=list(api.calls)
            isolated=fresh.readback(receipt,anchor)
            self.assertEqual(p.catalog({k:isolated/k for k in p.DIRS},new.tick)[0],rows)
            api.fault='corrupt'
            corrupt=fixture.session(tmp/'corrupt',password)
            with self.assertRaisesRegex(p.Hold,'DOWNLOAD'):
                store(corrupt,api).readback(receipt,anchor)
            self.assertFalse((corrupt.work/'isolated').exists())
            self.assertEqual(api.calls,writes)
            conflict=Fake()
            blocked=store(ctx,conflict)
            conflict.fault='race'
            with self.assertRaisesRegex(p.Hold,'OCCUPIED'):
                blocked._put(receipt,anchor,'config')
            self.assertFalse(conflict.calls)
            conflict.fault='lost'
            with self.assertRaises(TimeoutError):
                blocked._put(receipt,anchor,'config')
            with self.assertRaisesRegex(p.Hold,'REPLAY'):
                blocked._put(receipt,anchor,'config')
            with self.assertRaisesRegex(p.Hold,'BASELINE_OR_OCCUPIED'):
                store(new,conflict).pristine(prior)
            self.assertEqual(len(conflict.calls),1)
            print('SYNTHETIC',len(rows),len(api.added),proof['plain_bytes'],receipt['bytes'],flush=True)


if __name__=='__main__':
    unittest.main(verbosity=2)
