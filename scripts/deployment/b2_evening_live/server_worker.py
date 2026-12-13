"""WI080. One capture per KST date. A daily archive is paired with the immutable WI070 base.
It contains a complete consistent SQL snapshot, the entire ordered exclusion ledger and
a complete media manifest. Only media different from the immutable base are re-sent.
No live service is stopped, no Java bridge request, no ordinary-user data leaves the host unencrypted.
"""
import base64
import datetime as dt
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import socket
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE/'src/b2_cutover_host'))
import point_link as link

owner, p, history = link.owner, link.p, link.h
storelib, backup = owner.storage, history.observer
local = storelib.local
need, sha, encode = p.need, p.digest, p.encoded
POLICY = 'ats-b2e-20261213'
FIRST = dt.date(2026,12,13)
DAYS = tuple((FIRST+dt.timedelta(days=i)).isoformat() for i in range(7))
KST = dt.timezone(dt.timedelta(hours=9))
STATE = Path('/var/lib/atstudio-b2-evening')
FINAL = Path('/var/lib/atstudio-b1-final/attempt')
INITIAL = Path('/var/lib/atstudio-b2-cutover/point-work')
BASE = '5c7768418855c03f17a04cd581aea6284ceb5244191ef878e03715d766b267d5'
LEDGER = Path('/var/lib/atstudio-b2-authority/exclusions.v1')
MEDIA = Path('/srv/atstudio-b2')
CNF = Path('/var/lib/atstudio-b2-db-owner/b2/member.cnf')
JAVA = Path('/usr/lib/jvm/java-17-openjdk-amd64/bin/java')
CLASS = '5d07a4689b4b76bb90f4557d6295fd2b9e36d8cb0e272ad073b8a0d8398114c9'
LOCK = Path('/run/atstudio-operations/operations.lock')
DAILY = 'b2-evening-v1/'+POLICY+'/'
HEAD = b'ATSTUDIO-B2-DAY-1\n'
SCHEMA = 'atstudio_prod'
CAP = 12000000000
ZERO = '0'*64
ENV = dict(PATH='/usr/bin:/bin', HOME='/nonexistent', LANG='C.UTF-8', MYSQL_TEST_LOGIN_FILE='/nonexistent/login.cnf')


def rootread(path, bound=1048576):
    backup.runtime.checked_path(path, trusted=True)
    return p.bounded(path,bound)


def authority():
    raw = rootread(STATE/'auth.json',2048)
    need(not (STATE/'auth.json').stat().st_mode & 0o077, 'AUTH_MODE')
    auth = p.canonical(raw)
    need(set(auth)=={'ticket','status','receipt','policy','password'} and auth['policy']==POLICY
         and re.fullmatch('302a300506032b6570032100[0-9a-f]{64}',auth['ticket'])
         and p.exact(auth['status'])!=p.exact(auth['receipt'])
         and re.fullmatch('[a-zA-Z0-9_-]{43}',auth['password']), 'AUTH')
    return auth


def frame(day,kind):
    return STATE/(kind+'s')/(day+'.json')


def check_ticket(raw,auth,day,head,work):
    note = p.canonical(raw)
    data = note['data']
    need(day in DAYS and set(note)=={'data','signature'} and set(data)=={'day','at','kind','head','nonce','policy'}
         and data['policy']==POLICY and data['day']==day and data['kind']=='ticket'
         and p.exact(data['nonce']) and data['head']==p.exact(head)
         and type(data['at']) is int and re.fullmatch('[a-f0-9]{128}',note['signature']),'TICKET')
    at = dt.datetime.fromtimestamp(data['at'],KST)
    need(at.date().isoformat()==day and at.hour==22 and at.minute>=51,'TICKET_TIME')
    pub = bytes.fromhex(auth['ticket'])
    need(len(pub)==44 and pub[:12]==bytes.fromhex('302a300506032b6570032100'),'KEY')
    for name,blob in (('public.der',pub),('msg',encode(data)),('sig',bytes.fromhex(note['signature']))):
        with (work/name).open('xb') as out:
            out.write(blob)
    cmd = ['/usr/bin/openssl','pkeyutl','-verify','-pubin','-keyform','DER','-inkey','public.der',
           '-rawin','-in','msg','-sigfile','sig']
    need(subprocess.run(cmd,cwd=work,env=ENV,capture_output=True,timeout=5).returncode==0,'SIGNATURE')
    return sha(raw)


def receipt(auth,day,head,ticket,point=ZERO,size=0):
    data = dict(policy=POLICY,kind='receipt',day=day,at=int(time.time()),head=p.exact(head),
                ticket=p.exact(ticket),point=p.exact(point),bytes=size,outcome='FAIL' if point==ZERO else 'OK')
    need(day in DAYS and ((size==0 and point==ZERO) or (0<size<=CAP and point!=ZERO and ticket!=ZERO)),'RESULT')
    return dict(data=data,mac=hmac.digest(bytes.fromhex(auth['receipt']),encode(data),'sha256').hex())


def loadcfg():
    raw = rootread(FINAL/'storage-baseline.json',8388608)
    need(sha(raw)==BASE,'B1')
    prior = json.loads(raw)
    raw = rootread(FINAL/'online-v2.json',8388608)
    need(sha(raw)==prior['b1']['state']['config_sha256'],'CONFIG')
    cfg = json.loads(raw)
    need(cfg['lock_file']==str(LOCK) and cfg['online']['schema']==SCHEMA,'CONFIG_PATH')
    for name in ('mysql','mysqldump'):
        path = Path(cfg['online'][name+'_binary'])
        need(path==Path('/usr/bin')/name and sha(rootread(path,128*1024**2))==cfg['online'][name+'_sha256'],'MYSQL')
    backup.runtime.checked_path(CNF,private=True)
    need(b'\nport=13316\n' in rootread(CNF,1024) and b'\nhost=127.0.0.1\n' in rootread(CNF,1024),'B2_PORT')
    return cfg


def routes(cfg):
    storelib.route(cfg)
    ips = sorted({row[4][0] for row in socket.getaddrinfo('kridc.object.iwinv.kr',443,type=socket.SOCK_STREAM)})
    allowed = subprocess.check_output(['/usr/bin/systemctl','show','atstudio-b1-final.service',
                                       '--property=IPAddressAllow','--value'],env=ENV,timeout=8).decode().split()
    need(len(ips)==2 and all(ipaddress.ip_address(ip).version==4 and ip+'/32' in allowed for ip in ips),'ROUTES')
    for ip in ips:
        rows=json.loads(subprocess.check_output(['/usr/sbin/ip','-json','route','get',ip],env=ENV,timeout=8))
        need(len(rows)==1 and ipaddress.ip_address(rows[0]['prefsrc']).is_private,'INTERNAL')
    return ips


def ledger_cfg():
    raw = p.bounded(MEDIA/'private/.continuity-owner',2048)
    marker = re.fullmatch(rb'(/var/lib/atstudio-online-trial/[0-9a-f]{32})/continuity\n'
                          rb'/srv/atstudio-b2/public\n/srv/atstudio-b2/private\n',raw)
    need(marker,'MARKER')
    folder=Path(marker[1].decode())
    backup.check_continuity(folder/'continuity')
    return dict(b2_authority={'trial_ledger':str(LEDGER)},online=dict(bridge_dir=str(folder/'mailbox'),
                app_uid=999,app_gid=988),public_root=str(MEDIA/'public'),private_root=str(MEDIA/'private'),settings=[])


def source():
    stamp=[]
    for unit in ('atstudio.service','atstudio-b2-db.service'):
        fields = subprocess.check_output(['/usr/bin/systemctl','show','-p',
            'ActiveState,MainPID,SubState,InvocationID,NeedDaemonReload,Requires',unit],timeout=8,env=ENV).decode()
        values = dict(line.split('=',1) for line in fields.splitlines())
        need(values['ActiveState']=='active' and values['SubState']=='running' and values['NeedDaemonReload']=='no'
             and int(values['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',values['InvocationID'])
             and (unit!='atstudio.service' or 'atstudio-b2-db.service' in values['Requires'].split()),'SOURCE')
        stamp.append((values['MainPID'],values['InvocationID']))
    return stamp


def query(text):
    body='SET SESSION TRANSACTION READ ONLY; START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY; '+text+'; ROLLBACK;'
    cmd=['/usr/bin/mysql','--defaults-extra-file='+str(CNF),'--batch','--skip-column-names','--raw',SCHEMA]
    result=subprocess.run(cmd,input=body.encode(),capture_output=True,env=ENV,timeout=20)
    need(result.returncode==0 and len(result.stdout)<16*1024**2,'READ')
    return result.stdout.decode().rstrip('\r\n')


def stable():
    tables = query("SELECT TABLE_NAME,TABLE_TYPE,COALESCE(ENGINE,'') FROM information_schema.tables "
                   "WHERE table_schema=DATABASE() ORDER BY table_name")
    backup.verify_tables(sorted(p.TABLES),tables.splitlines())
    backup.check_media_idle(query,SCHEMA)
    row = query("SELECT @@port,DATABASE(),@@server_uuid,(SELECT COUNT(*) FROM b2_trial_file_cleanup),"
                "(SELECT count(*) FROM b2_trial_control WHERE id=1 AND closed_at IS NULL),"
                "(SELECT count(*) FROM b2_trial_members WHERE closing_at IS NOT NULL),"
                "(SELECT count(*) FROM storage_mutations),(SELECT COALESCE(MAX(id),0) FROM storage_mutations)")
    values=row.split('\t')
    need(len(values)==8 and values[:2]==['13316',SCHEMA] and values[3:6]==['0','1','0'],'DB_STATE')
    need(rootread(Path('/var/lib/atstudio-b2-mysql/bootstrap-complete'),64)==values[2].encode(),'INSTANCE')
    refs=[]
    for root,table,col,required in (
        ('public','tracks','audio_file',True),('public','tracks','stream_audio_file',False),
        ('public','tracks','thumbnail',False),('public','albums','thumbnail',False),
        ('public','playlists','thumbnail',False),('private','company_certification_documents','stored_path',True),
        ('private','notice_attachments','file_path',True),('private','question_attachments','file_path',True)):
        where='' if required else f" WHERE {col} IS NOT NULL AND TRIM({col})<>''"
        rows=query(f"SELECT id,HEX({col}) FROM {table}"+where+' ORDER BY id')
        for line in rows.splitlines():
            ident,key=line.split('\t')
            need(key and key!='NULL','REQUIRED')
            name=root+'/'+bytes.fromhex(key).decode('utf-8')
            p.safe(name)
            refs.append((name,table,col,ident))
    return row,refs


def dump(config):
    cmd=['/usr/bin/mysqldump','--defaults-extra-file='+str(CNF),'--single-transaction','--quick','--hex-blob',
         '--skip-triggers','--set-gtid-purged=OFF','--no-tablespaces','--skip-extended-insert',
         '--skip-add-drop-table','--tz-utc','--default-character-set=utf8mb4','--order-by-primary','--databases',SCHEMA]
    # Never stage a plaintext dump on disk, including after a hard service timeout.
    with subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL,env=ENV) as child:
        timer=threading.Timer(50,child.kill)
        timer.start()
        try:
            raw=child.stdout.read(backup.restore.MAX_SQL+1)
            need(0<len(raw)<=backup.restore.MAX_SQL,'DUMP_SIZE')
            need(child.wait(timeout=5)==0,'DUMP')
        finally:
            if child.poll() is None:
                child.kill()
            timer.cancel()
            timer.join()
    model=backup.restore.sql_model(raw,SCHEMA,sorted(p.TABLES))
    backup.verify_dump_erasure(config,model)
    return raw


def media_tree():
    found={}
    def visit(file):
        info=file.lstat()
        name=file.relative_to(MEDIA).as_posix()
        p.safe(name)
        need(len(found)<50000 and (info.st_uid,info.st_gid)==(999,988)
             and not os.path.ismount(file) and info.st_dev==MEDIA.stat().st_dev,'OWNER')
        if stat.S_ISDIR(info.st_mode):
            need(not info.st_mode&0o077,'FOLDER')
            found[name]=None
            for child in sorted(file.iterdir()):
                visit(child)
        else:
            p.ordinary(info)
            need(not info.st_mode&0o077,'FILE_MODE')
            found[name]=(info.st_dev,info.st_ino,info.st_ctime_ns,info.st_mtime_ns,info.st_size)
    for sub in ('public','private'):
        visit(MEDIA/sub)
    return found


def base_files(cfg,initial):
    files=list(Path(cfg['work_dir']).rglob('manifest.json'))
    need(len(files)==1,'BASE_MANIFEST')
    raw=rootread(files[0],8388608)
    states=list(Path(cfg['state_dir']).glob('*.json'))
    need(len(states)==1 and json.loads(rootread(states[0]))['last_good']['content_manifest_sha256']==sha(raw),
         'B1_MANIFEST')
    rows={name.removeprefix('/srv/atstudio/'):[row['size'],p.exact(row['sha256'])]
          for name,row in json.loads(raw)['members'].items()
          if name.startswith('/srv/atstudio/public/') and row['type']=='file'}
    need(len(rows)==423 and sum(v[0] for v in rows.values())==10332046007,'B1_COUNT')
    rows['private/.continuity-owner']=p.inspect(MEDIA/'private/.continuity-owner',lambda:None)
    # WI070 included this empty directory in its media commitment.
    # Never infer the immutable base from mutable current directory contents.
    layout={'media/public/.staging':None}
    for name,pair in rows.items():
        parts=name.split('/')
        for n in range(1,len(parts)):
            layout['media/'+'/'.join(parts[:n])]=None
        layout['media/'+name]=pair
    need(sha(encode(layout))==initial['proof']['media'],'BASE_MEDIA')
    return rows


def snapshot(target,base,config,ledger,stamp,tick):
    need(backup.read_ledger(config)==ledger,'STALE')
    before=stable()
    tree=media_tree()
    refs={entry[0] for entry in before[1]}
    need(refs and all(tree.get(n) is not None for n in refs),'MISSING')
    sql=dump(config)
    need(stable()==before and backup.read_ledger(config)==ledger,'DUMP_DRIFT')
    rows={}
    paths={}
    for name,item in tree.items():
        if item is not None:
            need(not name.startswith(('public/.staging/','private/.staging/')),'STAGING')
            # Unreferenced new private files must never be retained accidentally.
            need(name in refs or name in base and name.startswith('public/') or name=='private/.continuity-owner',
                 'UNREFERENCED')
            value=p.inspect(MEDIA/name,tick)
            rows[name]=value
            if base.get(name)!=value:
                paths['media/'+name]=MEDIA/name
    need(media_tree()==tree and stable()==before and source()==stamp
         and backup.read_ledger(config)==ledger,'MUTATION')
    return sql,rows,paths


def metadata(day,anchor,head,content,rows,entries):
    need(day in DAYS and p.exact(anchor) and p.exact(head) and type(rows) is dict and len(rows)<=50000,'SHAPE')
    for name,value in rows.items():
        p.safe(name)
        need(name.startswith(('private/','public/')) and type(value) is list and len(value)==2 and
             type(value[0]) is int and 0<=value[0]<=CAP and p.exact(value[1]),'MEDIA')
    need('private/.continuity-owner' in rows and 'database.sql' in entries and 'exclusions.v1' in entries
         and entries['exclusions.v1'][1]==head and entries['database.sql'][0]<=backup.restore.MAX_SQL,'DB')
    need(sum(row[0] for row in rows.values())+entries['database.sql'][0]<=CAP,'TOTAL')
    need(entries=={**{k:entries[k] for k in ('database.sql','exclusions.v1')},
                  **{'media/'+k:v for k,v in rows.items() if content.get(k)!=v}},'DELTA')
    return dict(version='B2-DAY-1',day=day,base=anchor,head=head,files=rows,delta=entries)


def pack(ctx,meta,paths):
    body=encode(meta)
    need(len(body)<=16*1024**2 and set(paths)==set(meta['delta']),'HEADER')
    def writer(sink):
        prefix=HEAD+struct.pack('>Q',len(body))+body
        need(sink.write(prefix)==len(prefix),'FRAME')
        for name in sorted(paths):
            if name in ('database.sql','exclusions.v1'):
                ctx.tick()
                raw=paths[name]
                need(type(raw) is bytes and [len(raw),sha(raw)]==meta['delta'][name]
                     and sink.write(raw)==len(raw),'CONTENT')
            else:
                need(p.inspect(paths[name],ctx.tick,sink.write)==meta['delta'][name],'CONTENT')
    sender=ctx.work/'sender'
    ctx.execute(sender,['init','--repository-version','2'])
    ctx.execute(sender,['backup','--host','b2-initial','--stdin','--stdin-filename',local.STREAM],writer=writer)
    rid,sid=ctx.identify(sender)
    index=ctx.index(sender,sid)
    return dict(version='B2-DAY-1',day=meta['day'],base=meta['base'],head=meta['head'],manifest=sha(body),
                repository=rid,snapshot=sid,index=index,bytes=local.inventory(index,sid))


def extract(stream,proof,base,tick,target=None):
    """Use a private, fresh isolated target only. Never start services from the raw restore."""
    need(stream.read(len(HEAD))==HEAD,'HEADER')
    n,=struct.unpack('>Q',stream.read(8))
    need(0<n<=16*1024**2,'HEADER_LENGTH')
    body=stream.read(n)
    need(len(body)==n and sha(body)==proof['manifest'],'PROOF')
    m=p.canonical(body)
    need(m==metadata(proof['day'],proof['base'],proof['head'],base,m['files'],m['delta']),'INDEX')
    if target is not None:
        target.mkdir(mode=0o700)
        local.persisted(target/'manifest.json',m)
    from contextlib import nullcontext
    for name,(size,digest) in sorted(m['delta'].items()):
        p.safe(name)
        need(type(size) is int and 0<=size<=CAP and p.exact(digest),'ENTRY')
        if target is not None:
            out=target/name
            out.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
            p.directory(out.parent)
        with (out.open('xb') if target is not None else nullcontext()) as handle:
            h=hashlib.sha256()
            while size:
                tick()
                block=stream.read(min(size,1048576))
                need(block,'SHORT')
                if handle is not None:
                    need(handle.write(block)==len(block),'WRITE')
                h.update(block)
                size-=len(block)
        need(h.hexdigest()==digest,'DELTA_HASH')
    need(not stream.read(1),'TRAILING')
    return m


def restore(ctx,proof,base,repo,target=None):
    need(ctx.identify(repo)==(proof['repository'],proof['snapshot']) and
         ctx.index(repo,proof['snapshot'])==proof['index'],'RESTIC_INDEX')
    def reader(stream):
        extract(stream,proof,base,ctx.tick,target)
    ctx.execute(repo,['dump',proof['snapshot'],'/'+local.STREAM],reader=reader)


def put(store,key,raw):
    need(key.startswith(DAILY) and key not in store.attempted and 0<len(raw)<=local.LIMIT,'ADDRESS')
    lookup=store.call(store.api.list_objects_v2,Prefix=key,MaxKeys=1)
    need(lookup['KeyCount']==0 and not lookup.get('Contents') and lookup['IsTruncated'] is False,'COLLISION')
    store.attempted.add(key)
    md5=base64.b64encode(hashlib.md5(raw,usedforsecurity=False).digest()).decode()
    options={'IfNoneMatch':'*'} if store.conditional else {}
    result=store.call(store.api.put_object,Key=key,Body=raw,ContentMD5=md5,**options)
    store.object_acl(key,key.endswith('/config') or key.endswith('/verified.json'))
    return [len(raw),result['ETag']]


def get(store,key,size,digest):
    need(0<size<=local.LIMIT,'SIZE')
    result=store.call(store.api.get_object,Key=key)
    stream=result['Body']
    try:
        need(result['ContentLength']==size,'SIZE')
        block=stream.read(size+1)
        need(len(block)==size and sha(block)==digest,'READBACK')
        return block
    finally:
        stream.close()


def check_base(store,cfg,initial,anchor):
    rows=store.rows()
    store.protect(rows)
    prefix=storelib.verify(initial,anchor)
    b1={k:v for k,v in rows.items() if not k.startswith(DAILY)}
    need(storelib.baseline(b1,cfg['repository_id'])==initial['prior']
         and sha(store.bucket.encode())==initial['bucket'],'PRIOR_CHANGED')
    base={prefix+name:v[0] for name,v in initial['index'].items()}
    need({k:v[0] for k,v in rows.items() if k.startswith(local.PREFIX)}==base,'INITIAL_CHANGED')
    for name,(size,digest) in initial['index'].items():
        # All v1 objects were sent with a single MD5-checked PUT. Pin the full listing separately.
        if name=='config' or name.startswith(('keys/','snapshots/','index/')):
            store.object_acl(prefix+name,name=='config')
            get(store,prefix+name,size,digest)
    return rows,storelib.listing_sha({k:v for k,v in rows.items() if k.startswith(local.PREFIX)})


def mirror_check(cfg,store,initial,ledger,inventory,record,execute):
    signer=rootread(HERE/'public.der',44)
    need(len(signer)==44 and signer[:12]==bytes.fromhex('302a300506032b6570032100'),'SIGNER')
    policy=history.Policy(cfg['repository'],initial['proof']['ledger'],initial['proof']['seal'],signer,4102444799)
    mirror=owner.native_mirror(cfg,JAVA.resolve(strict=True),HERE/'classes',policy)
    rows,head=history.parse(policy,ledger)
    ids=record['history']
    need(1<=len(ids)<=len(rows) and set(ids)=={k[len(history.PREFIX):] for k in inventory
        if k.startswith(history.PREFIX)} and len(ids)==len(set(ids)),'MIRROR_INDEX')
    prefix=history.HEADER+b'\n'.join(rows[:len(ids)])+b'\n'
    checkpoint=history.Checkpoint(tuple(ids),sha(prefix),history.parse(policy,prefix)[1])
    need(mirror._audit(checkpoint)[0]==prefix,'MIRROR')
    if execute:
        def read():
            need(backup.read_ledger(ledger_cfg())==ledger,'ROLLBACK')
            return prefix
        for row in rows[len(ids):]:
            store.ctx.tick()
            prefix+=row+b'\n'
            checkpoint=mirror.publish(read,checkpoint,STATE/'history')
            obj=checkpoint.objects[-1]
            store.object_acl(history.PREFIX+obj,True)
        need(mirror._audit(checkpoint)==(ledger,head),'MIRROR_FINAL')
        updated=store.rows()
        change={history.PREFIX+k for k in checkpoint.objects[len(ids):]}
        need(set(updated)==set(inventory)|change and all(updated[k]==v for k,v in inventory.items())
             and all(updated[k][0]==172 for k in change),'HISTORY_DRIFT')
        inventory=updated
    return list(checkpoint.objects),inventory


def publish(store,proof,base,old,ledger,latest,ticket,day):
    ctx=store.ctx
    need(day==proof['day'] and day in DAYS and len(old)+len(proof['index'])+1<storelib.CAP,'DAY')
    prefix=DAILY+day+'/'
    need(not any(k.startswith(prefix) for k in old),'DUPLICATE')
    proof.update(ticket=ticket,history=latest,created=dt.datetime.now(KST).isoformat(),
                 review=(dt.date.fromisoformat(day)+dt.timedelta(days=30)).isoformat())
    data=encode(proof)
    total=proof['bytes']+len(data)
    need(total+len(latest)*172<=CAP and store.rows()==old,'INVENTORY')
    local.persisted(STATE/'days'/day/'pending.json',proof)
    receiver=ctx.work/'receiver'
    receiver.mkdir(mode=0o700)
    (receiver/'locks').mkdir(mode=0o700)
    new={}
    for name in sorted(proof['index'],key=lambda k:(k.startswith('snapshots/'),k)):
        key=prefix+local.item(name)
        size,digest=proof['index'][name]
        blob=p.bounded(ctx.work/'sender'/name,size)
        need(len(blob)==size and sha(blob)==digest,'DRIFT')
        new[key]=put(store,key,blob)
        del blob
        path=receiver/name
        path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with path.open('xb') as file:
            need(file.write(get(store,key,size,digest))==size,'READBACK')
    restore(ctx,proof,base,receiver)
    need(store.rows()==old|new and backup.read_ledger(ledger_cfg())==ledger,'AFTER_DRIFT')
    store.protect(old)
    key=prefix+'verified.json'
    new[key]=put(store,key,data)
    need(get(store,key,len(data),sha(data))==data and store.rows()==old|new,'COMMIT')
    store.protect(old)
    return sha(data),total,storelib.listing_sha(old|new)


def checkpoint(first,day):
    record=first
    for prev in DAYS:
        if prev>=day:
            break
        folder=STATE/'days'/prev
        if os.path.lexists(folder):
            done=p.canonical(rootread(folder/'done.json'))
            need(done['previous']==record['latest'] and done['history'][:len(record['history'])]==record['history']
                 and sha(rootread(folder/'pending.json',8*1024**2))==done['point'],'CHAIN')
            record=done
    return record


def capture(root,execute,day=None,commission=None):
    """Preflight runs a full read-only DB, file, pack and restore exercise before commissioning."""
    import fcntl
    start=time.monotonic()
    cfg=loadcfg()
    with os.fdopen(os.open(LOCK,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        def current():
            return (time.monotonic()-start<1660 and os.path.samestat(os.fstat(lock.fileno()),LOCK.lstat())
                    and (not execute or dt.datetime.now(KST)<dt.datetime.fromisoformat(day+'T23:29:00+09:00')))
        stamp=source()
        addresses=routes(cfg)
        link.preflight(JAVA,HERE/'classes',CLASS)
        need(p.inspect(backup.JAR,lambda:None)[1]==p.APP,'APP')
        meta=p.canonical(rootread(INITIAL/'pending.json',8388608))
        anchor=rootread(HERE/'pending.pin',64).decode()
        need(storelib.verify(meta,anchor) and p.canonical(rootread(INITIAL/'verified.json'))['receipt']==anchor,
             'INITIAL')
        base=base_files(cfg,meta)
        config=ledger_cfg()
        ledger=backup.read_ledger(config)
        head=sha(ledger)
        need(shutil.disk_usage(root).free>5*1024**3,'RESERVE')
        with tempfile.TemporaryDirectory(prefix='capture-',dir=root) as tmp,link._packages():
            work=Path(tmp)
            if execute:
                auth=authority()
                nonce=check_ticket(rootread(frame(day,'ticket'),2048),auth,day,head,work)
                folder=STATE/'days'/day
                folder.mkdir(mode=0o700)
                local.persisted(folder/'claim.json',dict(day=day,ticket=nonce))
                history.sync_dir(folder.parent)
            cover=work/'repo'
            cover.mkdir(mode=0o700)
            store=storelib.native(cfg,cover,current,backup.runtime,backup.restore,seconds=1660)
            orig,index=check_base(store,cfg,meta,anchor)
            hids=sorted(k[len(history.PREFIX):] for k in orig if k.startswith(history.PREFIX))
            first=dict(latest=storelib.listing_sha(orig),initial=index,history=hids,ips=addresses)
            if execute:
                rec=checkpoint(commission,day)
                need(first['latest']==rec['latest'] and addresses==commission['ips'] and index==commission['initial'],
                     'PRIOR')
            else:
                need(len(hids)==1 and len(orig)==1227 and not any(k.startswith(DAILY) for k in orig),'FRESH')
                rec=first
            ids,old=mirror_check(cfg,store,meta,ledger,orig,rec,execute)
            sql,rows,paths=snapshot(work,base,config,ledger,stamp,store.ctx.tick)
            changed=len(paths)
            entries={name:rows[name[6:]] for name in paths}
            paths.update({'database.sql':sql,'exclusions.v1':ledger})
            for name in ('database.sql','exclusions.v1'):
                entries[name]=[len(paths[name]),sha(paths[name])]
            info=metadata(day or DAYS[0],anchor,head,base,rows,entries)
            need(shutil.disk_usage(root).free>=2*sum(v[0] for v in entries.values())+5*1024**3,'SPACE')
            proof=pack(store.ctx,info,paths)
            restore(store.ctx,proof,base,cover/'sender')
            need(current() and source()==stamp and routes(cfg)==addresses
                 and backup.read_ledger(config)==ledger,'LAST')
            summary=dict(objects=len(orig),files=len(rows),changed=changed,tables=len(p.TABLES),delta=proof['bytes'])
            if not execute:
                return first,summary
            point,total,listing=publish(store,proof,base,old,ledger,ids,nonce,day)
        # No successful completion on a failed teardown, even if all objects reached storage.
        need(current() and source()==stamp and backup.read_ledger(config)==ledger,'FINISH')
        local.persisted(folder/'done.json',dict(latest=listing,previous=rec['latest'],history=ids,point=point))
        local.persisted(frame(day,'receipt'),receipt(auth,day,head,nonce,point,total))
        return True


def daily(commission):
    now=dt.datetime.now(KST)
    day=now.date().isoformat()
    need(day in DAYS and now.hour==23 and now.minute==0 and not os.path.lexists(STATE/'days'/day)
         and not os.path.lexists(frame(day,'receipt')),'WINDOW')
    try:
        capture(STATE/'work',True,day,commission)
    except BaseException:
        if not os.path.lexists(frame(day,'receipt')) and dt.datetime.now(KST)<now.replace(minute=30,second=0):
            ticket=head=ZERO
            if frame(day,'ticket').is_file():
                raw=rootread(frame(day,'ticket'),2048)
                ticket=sha(raw)
                head=p.canonical(raw)['data']['head']
            local.persisted(frame(day,'receipt'),receipt(authority(),day,head,ticket))
        raise
