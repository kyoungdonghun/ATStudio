"""WI010. Verify original retained production inputs and bind one separately reviewed completion."""
import configparser
import datetime as dt
import hashlib
import json
import math
import os
import re
import stat
import sys
import time
import urllib.parse
from pathlib import Path
import boto3
from botocore.config import Config
from botocore import UNSIGNED
from botocore.exceptions import ClientError
CODE=Path(__file__).resolve().parent
sys.path.insert(0,str(CODE))
import outer_recovery as outer
import online_capture as online
import backup_protocol as p
import backup_runtime as rt
from scope_cache import system_info,UNITS

BASE=Path('/var/lib/atstudio-backup/wi010-retained')
OLD=Path('/var/lib/atstudio-backup/wi009-pilot-20261203')
RUN='d00f37964a464153aa98007f067dc009'
CID='d00f3796-4a46-4153-aa98-007f067dc009'
RID='4da4619a-7c83-4c0c-8ca2-e058fa61c010'
BASELINE='f466e3636e84b7da69e1128bcfe22d08d6f81fd5559852dd67c9b9fd07584e8b'
def req(b,msg):p.require(b,msg)
def sha(q):
    with q.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def js(q):return json.loads(q.read_bytes())
def iso(t):return dt.datetime.fromtimestamp(t,dt.timezone.utc).isoformat()
def record(name,data,folder):
    raw=p.encoded(data);key=p.digest(raw);ref=folder/(name+'-'+key+'.json')
    if not ref.exists():rt.create_bytes(ref,raw)
    req(ref.read_bytes()==raw,'EVIDENCE_DRIFT')
    return dict(path=str(ref),sha256=key)
def original():
    m=js(OLD/'capture.entered');req(m['run']==RUN,'WRONG_CAP')
    cs=[q for q in OLD.glob('inputs-*/online-v2.json') if sha(q)==m['config_sha256']]
    req(len(cs)==1,'AMBIGUOUS_OLD_INPUT')
    q=rt.checked_path(cs[0],private=True);c=js(q)
    op=q.with_name('online-approval.json');ori=js(op)
    claim=js(outer.ledger(c)/('attempt-'+RUN)/'claim.json')
    req(sha(op)==claim['online_approval_sha256'] and sha(q)==claim['online_config_sha256'] and ori['config_sha256']==sha(q),'CLAIM_DRIFT')
    lc=Path(c['hook_binary']).parent
    oe=js(lc/'custody.json')
    for n,h in oe.items():req(sha(rt.checked_path(lc/n,trusted=True))==h,'OLD_BUNDLE_DRIFT')
    for n,h in c['online']['module_sha256'].items():req(oe[n]==h,'OLD_MODULE_DRIFT')
    return c,ori,q
def check_bundle():
    pins=js(CODE/'custody.json')
    for n,h in pins.items():req(sha(rt.checked_path(CODE/n,trusted=True))==h,'RECOVERY_BUNDLE_DRIFT')
    return p.digest(p.encoded(pins))
def repository(c):
    uri=urllib.parse.urlsplit(c['repository'][3:]);bucket=uri.path.strip('/')
    req(uri.hostname=='kridc.object.iwinv.kr' and uri.scheme=='https' and '/' not in bucket and bucket and c['s3_bucket_lookup']=='path','INTERNAL_ENDPOINT')
    keys=configparser.ConfigParser(interpolation=None);keys.read(c['aws_credentials_file']);s=keys['default']
    common=dict(endpoint_url='https://kridc.object.iwinv.kr',region_name=c['region'],verify=True)
    root=boto3.client('s3',**common,aws_access_key_id=s['aws_access_key_id'],aws_secret_access_key=s['aws_secret_access_key'],config=Config(signature_version='s3v4',s3={'addressing_style':'path'},retries={'max_attempts':0}))
    res=root.list_objects_v2(Bucket=bucket,MaxKeys=1000)
    rows=sorted((v['Key'],v['Size'],v['ETag']) for v in res['Contents']);key=p.digest(json.dumps(rows,separators=(',',':')).encode())
    req(not res['IsTruncated'] and key==BASELINE,'NOT_ORIGINAL_REPOSITORY_STATE')
    acl=root.get_bucket_acl(Bucket=bucket);owner=acl['Owner']['ID']
    req(acl['Grants'] and all(g['Grantee'].get('ID')==owner and g['Grantee'].get('Type')=='CanonicalUser' for g in acl['Grants']),'BUCKET_ACL_CHANGE')
    try:
        root.get_bucket_policy(Bucket=bucket)
        raise p.GateError('BUCKET_POLICY_CHANGE')
    except ClientError as ex:req(ex.response['Error']['Code']=='NoSuchBucketPolicy','POLICY_UNKNOWN')
    return dict(inventory_sha256=key,objects=len(rows),bytes=sum(v[1] for v in rows),snapshots=sum(v[0].startswith('snapshots/') for v in rows),locks=sum(v[0].startswith('locks/') for v in rows),internal_tls=True,private_owner=True)
def source(c,state):
    release=Path(c['release_root']);ref=js(CODE/'release-manifest.json');cut=p.timestamp(state['captured_at'])
    items=[release,*release.rglob('*')];req(all(not v.is_symlink() and not v.stat().st_mode&0o022 and v.stat().st_uid==0 and max(v.stat().st_ctime,v.stat().st_mtime)<=cut for v in items),'RELEASE_HISTORY_DRIFT')
    observed={v.relative_to(release).as_posix():sha(v) for v in items if v.is_file()};req(observed==ref and len(ref)==204,'RELEASE_BYTES_DRIFT')
    settings=c['settings'];req(settings==['/var/lib/atstudio/tmp'],'SETTING_SET');tmp=rt.checked_setting_source(c,settings[0])
    ds=[tmp,*tmp.rglob('*')];req(all(v.is_dir() and not v.is_symlink() and max(v.stat().st_ctime,v.stat().st_mtime)<=cut for v in ds),'SETTING_HISTORY_DRIFT')
    w=Path(c['work_dir'])/RUN;d=Path(c['online']['bridge_dir'])/'captures'/CID
    req(sha(w/'references.json')==state['manifest_sha256']==sha(d/'manifest.json') and sha(w/'database.sql')==state['dump_sha256'] and js(d/'seal.json')==dict(capture_id=CID,dump_sha256=state['dump_sha256'],manifest_sha256=state['manifest_sha256']),'RETAINED_SEAL')
    refs=js(w/'references.json')['refs']
    for v in refs:
        path=online.safe_member(Path(c[v['root'].lower()+'_root']),v['key'])
        if v['present']:req(path.is_file() and max(path.stat().st_ctime,path.stat().st_mtime)<=cut,'PINNED_DRIFT')
        else:req(not os.path.lexists(path),'ABSENCE_DRIFT')
    return dict(release_files_sha256=p.digest(p.encoded(observed)),file_count=len(observed),settings_files_empty=True,
                settings_directories=len(ds),refs=len(refs),present=sum(v['present'] for v in refs),
                captured_at=state['captured_at'],manifest_sha256=state['manifest_sha256'],dump_sha256=state['dump_sha256'])
def scope_check():
    stamp=os.environ['INVOCATION_ID'];u=system_info(UNITS['recovery'])
    req(u['InvocationID']==stamp and int(u['MainPID'])==os.getpid() and u['ControlGroup']=='/system.slice/'+UNITS['recovery'],'RECOVERY_SCOPE')
    stats=dict(l.split(':',1) for l in Path('/proc/self/status').read_text().splitlines() if ':' in l)
    req(int(stats['CapEff'],16)==int(stats['CapBnd'],16)==15 and stats['NoNewPrivs'].strip()=='1','RECOVERY_CAPS')
    arm=Path('/run/atstudio-wi010-watch-recovery')/('armed-'+stamp)
    until=time.monotonic()+15
    while not arm.exists() and time.monotonic()<until:time.sleep(.05)
    req(arm.is_file() and js(arm)==dict(scoped_cache=True) and (BASE/('bpf-'+stamp)).is_file(),'RECOVERY_SUPERVISION')
    _,_,oq=original();before=js(outer.ledger(js(oq))/('attempt-'+RUN)/'before.json')
    visible={line.split()[4] for line in Path('/proc/self/mountinfo').read_text().splitlines()}
    for role in before.values():
        pid=role['pid'];req({f'/proc/{pid}/mem',f'/proc/{pid}/task'}<=visible,'MASKS_REQUIRED')
    return stamp
class WatchedMonitor(rt.LinuxMonitor):
    def tick(self,**kwargs):
        if hasattr(self,'heartbeat'):
            age=time.monotonic()-float(self.heartbeat.read_text())
            req(0<=age<6,'CACHE_SUPERVISOR_MISSING')
        return super().tick(**kwargs)

def run(activate):
    os.umask(0o077);c,original_approval,oldq=original();bundle=check_bundle()
    if activate:
        stamp=scope_check()
        reviews=js(CODE/'native-review.json')
        req(reviews['reviewer']=='sales_browser' and reviews['status']=='PASS' and
            all(reviews['code_sha256'].get(q.name)==sha(q) for q in CODE.glob('*.py')),'INDEPENDENT_REVIEW_REQUIRED')
    state=json.loads(outer.raw_state(c));req(state.get('stage')=='HOLD' and state.get('failed_stage')=='PINNED' and state.get('failure_code')=='GROUP_MEMORY_PRESSURE','ORIGINAL_HOLD')
    fo=BASE/'evidence';src=source(c,state);repo=repository(c);launch=outer.attempt_custody(c,RUN)
    ended=outer.terminated_retained(c,launch)
    sre=record('source',src,fo);rep=record('repository',repo,fo);ter=record('ended',ended,fo)
    assert len(ended)>0
    review=record('review',{'bundle_sha256':bundle,'code_review':sha(CODE/'native-review.json') if (CODE/'native-review.json').is_file() else 'PREFLIGHT_ONLY','release':sha(CODE/'release-manifest.json'),'synthetic_proof':sha(CODE/'scratch-proof.json')},fo)
    source_evidence=record('combined',dict(source=sre,repository=rep,terminated=ter,original_config_sha256=sha(oldq)),fo)
    with outer.gate(c) as own:
        req(source(c,state)==src and repository(c)==repo,'PRETRANSFER_SOURCE_OR_REPO_DRIFT')
        outer.mailbox_quiescent(c,{'capture_id':CID})
        ev,_,raw=outer.evidence(c,RUN,64*1024**2,10000)
        start=math.floor(time.time())
        end=start+1730 if not activate else start+math.floor(1730-(time.monotonic()-float(os.environ['WI010_STARTED'])))
        req(1610<=end-start<=1730,'STARTUP_TIME_LIMIT')
        inner=dict(operation='complete-retained-online',resolution=outer.RETAINED,original_approval_sha256=p.digest(p.encoded(original_approval)),
                   config_sha256=sha(oldq),state_sha256=p.digest(raw),run_id=RUN,capture_id=CID,repository_id=c['repository_id'],settings_files_empty=True,
                   release_files_sha256=src['release_files_sha256'],source_attestation_sha256=sre['sha256'],repository_attestation_sha256=rep['sha256'],
                   termination_evidence_sha256=ter['sha256'],recovery_id=RID,captured_at=state['captured_at'],manifest_sha256=state['manifest_sha256'],
                   dump_sha256=state['dump_sha256'],completion_dir=str(BASE/'completed'/RUN),not_before=iso(start),not_after=iso(end))
        authority=dict(version=2,operation='outer-dispose',recovery_id=RID,run_id=RUN,capture_id=CID,config_sha256=sha(oldq),
                       manifest_sha256=p.digest(p.encoded(ev)),resolution=outer.RETAINED,inner_approval=inner,not_before=iso(start),not_after=iso(end),
                       max_dispositions=1,max_bytes=64*1024**2,max_entries=10000,evidence_owner='WI010 native operations',reviewer='WI010 independent recovery review',review_evidence=review,source_evidence=source_evidence)
        outer.validate_authority(c,authority,time.time())
        outer.retained_prior(c,authority,state,ev,outer.ledger(c)/('attempt-'+RUN))
        if not activate:
            print('NATIVE_RETAINED_PREFLIGHT_PASS',len(src),repo['snapshots'],flush=True);return
        mon=WatchedMonitor(c,end);mon.heartbeat=Path('/run/atstudio-wi010-watch-recovery')/('heartbeat-'+stamp);mon.monotonic_end=min(mon.monotonic_end,float(os.environ['WI010_STARTED'])+1730)
        runner=rt.LinuxRunner(mon,rt.restic_environment(c))
        mbox=online.Mailbox(Path(c['online']['bridge_dir']),mon.tick,c['online']['bridge_seconds'],owner=(c['online']['app_uid'],c['online']['app_gid']))
        def check():
            req(check_bundle()==bundle and sha(oldq)==inner['config_sha256'] and time.time()<end,'DRIFT_OR_WINDOW')
            mon.tick()
        def complete(approval,owner):
            req(approval==inner and time.time()<end-1550,'RETAINED_HEADROOM')
            req(repository(c)==repo,'PRETRANSFER_REPO_DRIFT')
            try:return online.complete_retained(c,original_approval,approval,runner,mbox,mon.tick,Path(inner['completion_dir']),owner=owner)
            finally:runner.stop_owned()
        rt.create_bytes(BASE/'recovery-entered.json',p.encoded(authority))
        result=outer.dispose(c,authority,own,complete,observe_ended=outer.terminated_retained,recheck=check,allow_retained=True)
        print('RETAINED_FINAL',result['status'],flush=True)
if __name__=='__main__':
    try:
        req(sys.argv[1:] in (['preflight'],['complete']),'ACTION')
        run(sys.argv[1:] == ['complete'])
    except Exception as err:
        import traceback
        at=traceback.extract_tb(err.__traceback__)[-1]
        print('RETAINED_HOLD',type(err).__name__,str(err)[:85] if isinstance(err,p.GateError) else 'native check',Path(at.filename).name,at.lineno,flush=True)
        sys.exit(2)
