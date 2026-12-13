"""A single immutable, encrypted B2 point beside the existing B1 repository.

The MA supplies the existing backup lock, operator scope, approved prior inventory,
source proof and independent receipt sink. No systemd unit, setup or CLI on import.
"""
import base64
import configparser
import datetime as dt
import hashlib
import os
from pathlib import Path
import re
import shutil
import uuid

if __package__:
    from . import local_058 as local
else:
    import local_058 as local

p = local.p
ENDPOINT = 'https://kridc.object.iwinv.kr'
HISTORY = 'b2-history-v1/'
RESTIC = '20d4142678d0d95ec11a4759def1b73fd9190abc9ca19e4b62d067c0b387e639'
CAP = 25000
BASE = (15,639,10334516835)


def route(config):
    match = re.fullmatch('s3:'+re.escape(ENDPOINT)+r'/([a-z0-9][a-z0-9.-]{1,61}[a-z0-9])',config['repository'])
    p.need(match and '..' not in match[1] and config['s3_bucket_lookup']=='path'
           and config['repository_layout']=='existing-bucket-root'
           and re.fullmatch('[A-Za-z0-9][A-Za-z0-9-]{0,63}',config['region']),'TARGET')
    return match[1],p.exact(config['repository_id'])


def native(config,work,fenced,runtime,restore,seconds=3600):
    """Use the integrity-checked B1 backup_runtime and restore helpers from the host bundle."""
    p.need(os.name=='posix' and os.geteuid()==0 and fenced() is True,'LINUX')
    bucket,rid = route(config)
    binary = runtime.checked_path(config['restic_binary'],trusted=True)
    password = runtime.checked_path(config['password_file'],private=True)
    credentials = runtime.checked_path(config['aws_credentials_file'],private=True)
    p.need(not credentials.is_relative_to(work) and credentials!=password,'CREDENTIAL_PATH')
    context = local.Local(binary,RESTIC,password,work,fenced,seconds)
    import boto3
    from botocore import UNSIGNED
    from botocore.config import Config
    from botocore.exceptions import ClientError
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(restore.bounded_read(credentials,65536).decode())
    profile = parser['default']
    p.need(profile['aws_access_key_id'] and profile['aws_secret_access_key'],'PROFILE')

    def client(public):
        options = {} if public else dict(aws_access_key_id=profile['aws_access_key_id'],
                                         aws_secret_access_key=profile['aws_secret_access_key'])
        return boto3.client('s3', endpoint_url=ENDPOINT, region_name=config['region'],verify=True,
                            config=Config(signature_version=UNSIGNED if public else 's3v4',
                                          s3={'addressing_style':'path'},retries={'max_attempts':0},
                                          proxies={},connect_timeout=5,read_timeout=40),**options)
    api = client(False)
    conditional = 'IfNoneMatch' in api.meta.service_model.operation_model('PutObject').input_shape.members
    return Store(context,bucket,rid,api,client(True),ClientError,conditional)


def listing_sha(rows):
    # Matches WI046 b2_observe sorted (key, size, ETag) triples.
    return p.digest(p.encoded(sorted((key,*row) for key,row in rows.items())))


def baseline(rows,rid):
    source = {k:v for k,v in rows.items() if not k.startswith((local.PREFIX,HISTORY))}
    points = sorted(p.exact(k[10:]) for k in source if k.startswith('snapshots/'))
    p.need((len(points),len(source),sum(s for s,_ in source.values()))==BASE and
           'config' in source and any(k.startswith('data/') for k in source),'B1_SIZE')
    return dict(repository=p.exact(rid),snapshots=points,listing=listing_sha(source))


def verify(receipt,anchor):
    p.need(p.digest(p.encoded(receipt))==p.exact(anchor),'INDEPENDENT_RECEIPT')
    p.need(set(receipt)=={'version','token','objects','index','repository','snapshot','prior',
                         'proof','bytes','created','review','bucket'} and receipt['version']==local.VERSION,'RECEIPT')
    prefix = local.prefix(receipt)
    p.need(p.digest(p.encoded(receipt['index']))==receipt['objects']
           and local.inventory(receipt['index'],receipt['snapshot'])==receipt['bytes']
           and p.exact(receipt['repository'])!=p.exact(receipt['prior']['repository'])
           and p.exact(receipt['bucket']),'INDEX')
    start = dt.date.fromisoformat(receipt['created'])
    p.need(receipt['review']==(start+dt.timedelta(days=30)).isoformat(),'REVIEW')
    return prefix


class Store:
    def __init__(self,context,bucket,rid,api,public,error,conditional=False):
        self.ctx,self.bucket,self.rid = context,bucket,p.exact(rid)
        self.api,self.public,self.error,self.conditional = api,public,error,conditional
        self.owner=None
        self.attempted=set()

    def call(self,operation,**kw):
        self.ctx.tick()
        result = operation(Bucket=self.bucket,**kw)
        p.need(result['ResponseMetadata']['HTTPStatusCode']==200,'STATUS')
        self.ctx.tick()
        return result

    def rows(self):
        rows,seen,opts = {},set(),{}
        for _ in range(26):
            page = self.call(self.api.list_objects_v2,MaxKeys=1000,**opts)
            items = page.get('Contents',[])
            p.need(page['KeyCount']==len(items)<=1000 and type(page['IsTruncated']) is bool,'PAGE')
            for item in items:
                k,n,e = item['Key'],item['Size'],item['ETag']
                p.need(type(k) is str and k and k not in rows and not k.startswith('locks/')
                       and type(n) is int and n>0 and type(e) is str and e and len(rows)<CAP,'LISTING')
                rows[k]=[n,e]
            if not page['IsTruncated']:
                return rows
            token=page['NextContinuationToken']
            p.need(items and token and token not in seen,'PAGE_LOOP')
            seen.add(token)
            opts={'ContinuationToken':token}
        raise p.Hold('PAGE_LIMIT')

    def acl(self,acl):
        p.need(self.owner and acl['Owner']['ID']==self.owner and acl['Grants'] and all(
            g['Grantee']['Type']=='CanonicalUser' and g['Grantee']['ID']==self.owner
            for g in acl['Grants']),'ACL')

    def object_acl(self,key,sample=False):
        self.acl(self.call(self.api.get_object_acl,Key=key))
        if sample:
            try:
                self.call(self.public.head_object,Key=key)
            except self.error as exc:
                p.need(exc.response['ResponseMetadata']['HTTPStatusCode']==403,'PUBLIC_UNKNOWN')
            else:
                raise p.Hold('PUBLIC')

    def protect(self,rows):
        acl=self.call(self.api.get_bucket_acl)
        if self.owner is None:
            self.owner=acl['Owner']['ID']
        self.acl(acl)
        try:
            self.call(self.api.get_bucket_policy)
        except self.error as exc:
            p.need(exc.response['Error']['Code']=='NoSuchBucketPolicy','POLICY_UNKNOWN')
        else:
            raise p.Hold('POLICY')
        for key in ('config',next(k for k in rows if k.startswith('data/'))):
            self.object_acl(key,True)

    def pristine(self,prior):
        rows=self.rows()
        p.need(baseline(rows,self.rid)==prior and not any(k.startswith(local.PREFIX)
               or k==local.PREFIX.rstrip('/') for k in rows),'BASELINE_OR_OCCUPIED')
        self.protect(rows)
        return rows

    def _put(self,receipt,anchor,name):
        key=verify(receipt,anchor)+local.item(name)
        size,sha=receipt['index'][name]
        p.need(key not in self.attempted,'REPLAY')
        path=self.ctx.work/'sender'/name
        p.directory(path.parent)
        raw=p.bounded(path,size)
        p.need(len(raw)==size and p.digest(raw)==sha,'ENCRYPTED_BYTES')
        md5=base64.b64encode(hashlib.md5(raw,usedforsecurity=False).digest()).decode()
        absent=self.call(self.api.list_objects_v2,Prefix=key,MaxKeys=1)
        p.need(absent['KeyCount']==0 and not absent.get('Contents') and absent['IsTruncated'] is False,'OCCUPIED')
        self.attempted.add(key)
        conditional={'IfNoneMatch':'*'} if self.conditional else {}
        result=self.call(self.api.put_object,Key=key,Body=raw,ContentMD5=md5,**conditional)
        self.object_acl(key)
        return key,[size,result['ETag']]

    def publish(self,roots,expected,prior,claim):
        """claim(anchor) must durably pin the private pending receipt OUTSIDE the VPS once.

        Do not replay after an exception. Reconcile the saved receipt with readback().
        """
        p.need(callable(claim) and not self.attempted,'CLAIM')
        initial=self.pristine(prior)
        p.need(shutil.disk_usage(self.ctx.work).free>=3*expected['plain_bytes']+4*1024**3,'SPACE')
        rid,sid,index=self.ctx.pack(roots,expected)
        size=local.inventory(index,sid)
        p.need(len(index)+len(initial)<=CAP,'CAPACITY')
        created=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
        receipt=dict(version=local.VERSION,token=uuid.uuid4().hex,objects=p.digest(p.encoded(index)),
                     index=index,repository=rid,snapshot=sid,prior=prior,proof=expected,bytes=size,
                     created=created.isoformat(),review=(created+dt.timedelta(days=30)).isoformat(),
                     bucket=p.digest(self.bucket.encode()))
        anchor=local.persisted(self.ctx.work/'pending.json',receipt)
        verify(receipt,anchor)
        p.need(claim(anchor) is True,'OWNER_CLAIM')
        p.need(self.pristine(prior)==initial,'DRIFT')
        added={}
        # Commit the snapshot object last. Incomplete uploads never qualify as a point.
        for name in sorted(index,key=lambda s:(s.startswith('snapshots/'),s)):
            key,entry=self._put(receipt,anchor,name)
            added[key]=entry
        target=self.readback(receipt,anchor,initial|added)
        p.need(p.catalog(roots,self.ctx.tick)[2]==expected,'SOURCE_AFTER_PUBLISH')
        local.persisted(self.ctx.work/'verified.json',dict(receipt=anchor,cipher_bytes=size,
                        objects=len(index),prior_unchanged=True,restored=True,review=receipt['review']))
        return receipt,target

    def readback(self,receipt,anchor,expected_rows=None):
        """Quarantine only. A later application restore also needs WI059 current exclusions and WI060."""
        prefix=verify(receipt,anchor)
        p.need(receipt['bucket']==p.digest(self.bucket.encode())
               and receipt['prior']['repository']==self.rid,'WRONG_TARGET')
        rows=self.rows()
        if expected_rows is not None:
            p.need(rows==expected_rows,'ALTERED')
        self.protect(rows)
        index=receipt['index']
        prior=receipt['prior']
        p.need(all('snapshots/'+p.exact(s) in rows for s in prior['snapshots'])
               and {k:v[0] for k,v in rows.items() if k.startswith(local.PREFIX)}
               =={prefix+k:v[0] for k,v in index.items()},'INCOMPLETE')
        p.need(shutil.disk_usage(self.ctx.work).free>=receipt['bytes']+receipt['proof']['plain_bytes']+
               2*1024**3,'RESTORE_SPACE')
        repo=self.ctx.work/'receiver'
        repo.mkdir(mode=0o700)
        (repo/'locks').mkdir(mode=0o700)
        for name,(size,sha) in index.items():
            key=prefix+name
            self.object_acl(key,sample=name=='config' or name.startswith('snapshots/'))
            response=self.call(self.api.get_object,Key=key)
            body=response['Body']
            try:
                p.need([response['ContentLength'],response['ETag']]==rows[key],'CHANGED')
                raw=body.read(size+1)
                p.need(len(raw)==size and p.digest(raw)==sha,'DOWNLOAD')
            finally:
                body.close()
            path=repo/name
            path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            with path.open('xb') as file:
                p.need(file.write(raw)==size,'CIPHER_WRITE')
                file.flush()
                os.fsync(file.fileno())
        p.need(self.ctx.index(repo,receipt['snapshot'])==index,'DOWNLOADED_INDEX')
        target=self.ctx.unpack(receipt,index)
        p.need(self.rows()==rows,'AFTER_RESTORE')
        self.protect(rows)
        return target
