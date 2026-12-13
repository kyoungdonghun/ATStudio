"""WI073. Fixed private WI074 entry only. All evidence is restricted to non-identifying stage codes."""
from datetime import datetime
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import stat
import sys
import time
import uuid

import credential_host as cred
import cutover as ct
import field_service as fs
import point_link as link

d, s, entry = ct.d, ct.s, ct.entry
need, sha = ct.need, ct.sha
FINAL = Path('/var/lib/atstudio-b1-final/attempt')
BASELINE = '5c7768418855c03f17a04cd581aea6284ceb5244191ef878e03715d766b267d5'
CLASS = '5d07a4689b4b76bb90f4557d6295fd2b9e36d8cb0e272ad073b8a0d8398114c9'
FINAL_UNIT = 'atstudio-b1-final.service'
START = {s.APP:'aadd89b35a19f372', s.DB:'3daa5b5df0867eac', s.NGINX:'54e6fb038955b1a1',
         s.MAIL:'b418a20094bac7ed', s.OPERATOR:'5e036f99ae909ea6'}
DAY = '2026-12-13'
EXPIRY, REQUIRED = 4102444799, 1799852400
GRANTS = """SELECT SHA2(u.email,256),u.id,s.id,s.subscription_id,s.started_at,s.expires_at,p.download_per_day,
(SELECT COUNT(*) FROM track_downloads d WHERE d.user_id=u.id AND d.downloaded_at>='2026-12-13'
 AND d.downloaded_at<'2026-12-14') FROM users u JOIN user_subscriptions s ON s.user_id=u.id
 JOIN subscriptions p ON p.id=s.subscription_id WHERE s.started_at='2026-11-23'
 AND s.expires_at='2026-12-22' AND s.status='CANCELLED' AND s.billing_cycle='MONTHLY'
 AND p.download_per_day=5 AND s.pending_subscription_id IS NULL AND s.pending_billing_cycle IS NULL
 ORDER BY u.id"""
EVENTS = frozenset(('start source service roster media mirror prior verified accepted ready-mid ready-b2 '
                    'ready-replay prepared stopped migrated b1-recovered admitted captured bound replay-claim '
                    'replayed witnessed active').split())


def _log(event):
    need(event in EVENTS or re.fullmatch(r'hold-[0-9]+-[0-9]+',event),'EVENT')
    line = 'WI073\t'+datetime.now(s.KST).isoformat(timespec='seconds')+'\t'+event+'\n'
    try:
        os.write(2,line.encode('ascii'))
    except OSError:
        pass


def _json(raw):
    return json.loads(raw.decode('utf-8'),object_pairs_hook=d.guard.strict)


def _read(p,limit=8388608):
    return fs._read(p,limit)


def _source():
    raw = _read(FINAL/'storage-baseline.json')
    need(sha(raw)==BASELINE,'BASELINE')
    prior = _json(raw)
    pinned = prior['b1']['state']
    raw = _read(FINAL/'online-v2.json')
    need(pinned['stage']=='COMPLETE' and sha(raw)==pinned['config_sha256'],'CONFIG_PIN')
    cfg = _json(raw)
    db = cfg['online']
    need(db['schema']==d.SCHEMA and len(db['tables'])==43 and Path(cfg['lock_file'])==ct.LOCK
         and cfg['public_root']==str(fs.SOURCE/'public') and db['mysql_binary']=='/usr/bin/mysql'
         and db['mysqldump_binary']=='/usr/bin/mysqldump','SOURCE')
    for key in ('mysql','mysqldump'):
        need(sha(_read(db[key+'_binary'],128*1024**2))==db[key+'_sha256'],'BINARY')
    link.h.checked_path(cfg['mysql_defaults_file'],private=True)
    work, state = (link.h.checked_path(cfg[n],private=True) for n in ('work_dir','state_dir'))
    manifests = list(work.rglob('manifest.json'))
    journals = list(state.glob('*.json'))
    need(len(manifests)==len(journals)==1,'AMBIGUOUS_STATE')
    raw = _read(manifests[0])
    m = _json(raw)
    j = _json(_read(journals[0]))
    good = j['last_good']
    snaps = prior['original_snapshots']
    need(j['stage']=='COMPLETE' and m['capture_id']==j['capture_id']==good['capture_id']
         and sha(raw)==good['content_manifest_sha256'] and len(set(snaps))==len(snaps)==15
         and j['snapshot_id']==good['snapshot_id']==pinned['snapshot_id'] and j['snapshot_id'] in snaps
         and good['content_verified'] is True and good['inventory_verified'] is True,'SNAPSHOT')
    members = {k:v for k,v in m['members'].items() if k.startswith(cfg['public_root']+'/') and v['type']=='file'}
    media = ct._media(members)
    need(len(members)==423 and sum(n for n,_ in media.values())==10332046007,'MANIFEST')
    ct._space(media)
    for f in media:
        link.p.safe('media/'+f)
    return cfg, sorted(snaps), members


def _sql(cfg,query):
    # Caller provides only GRANTS, instance checks and guard.visible's fixed SELECTs.
    stmt = query.strip().removesuffix(';')
    need(stmt.startswith('SELECT ') and ';' not in stmt,'QUERY')
    source = cfg['online']
    command = d._mysql(source['mysql_binary'],cfg['mysql_defaults_file'])+[d.SCHEMA]
    raw = ('SET SESSION TRANSACTION READ ONLY; START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY; '
           +stmt+'; ROLLBACK;').encode()
    return d._invoke(command,raw)


def _identity(cfg):
    values = _sql(cfg,'SELECT @@server_uuid,@@port,DATABASE(),@@global.time_zone,@@system_time_zone,'
                      '@@session.time_zone,@@lower_case_table_names,@@collation_database,@@version').split('\t')
    need(len(values)==9 and values[1:8]==['13306',d.SCHEMA,'+00:00','KST','+00:00','0','utf8mb4_unicode_ci']
         and re.fullmatch(r'8\.0\.46(?:[-+].+)?',values[8]),'DB_ID')
    return d._uuid(values[0])


def _grants(roster,rows):
    need(type(roster) is list and len(roster)==30 and all(fs.pin(p) for p in roster)
         and sorted(set(roster))==roster,'ROSTER')
    data = [row.split('\t') for row in rows.splitlines()]
    need(len(data)==30 and all(len(row)==8 and re.fullmatch('[0-5]',row[7])
         and row[4:7]==['2026-11-23','2026-12-22','5']
         and all(re.fullmatch('[1-9][0-9]{0,18}',v) and int(v)<2**63 for v in row[1:4])
         for row in data),'GRANTS')
    ids = [int(row[1]) for row in data]
    need(sorted(row[0] for row in data)==roster and ids==sorted(set(ids))
         and len(set(row[2] for row in data))==30 and len(set(row[3] for row in data))==1,'ISSUANCE')
    a = ('B1-ISSUANCE-V1\n'+''.join(f'{n}\n' for n in ids)).encode()
    b = ('B1-GRANTS-V1,'+DAY+'\n'+''.join(','.join(row[1:])+'\n' for row in data)).encode()
    return a,sha(a),b,sha(b)


def _props(unit,fields):
    need(unit in START or unit==FINAL_UNIT,'UNIT')
    result = d._sys('show','--all','--property='+fields,unit)
    return dict(line.split('=',1) for line in result.splitlines() if '=' in line)


def _pilot(units):
    for unit in units:
        props = _props(unit,'MainPID,InvocationID,ActiveState')
        stamp = props['InvocationID']+'-'+props['MainPID']
        need(props['ActiveState']=='active' and sha(stamp.encode())[:16]==START[unit],'PILOT_DRIFT')


def _progress(event):
    # Provisioning can take minutes. Re-bind every original instance immediately before stop.
    if event=='prepared':
        _pilot(START)
    _log(event)


def _route(cfg):
    link.owner.storage.route(cfg)
    addresses = {row[4][0] for row in socket.getaddrinfo('kridc.object.iwinv.kr',443,type=socket.SOCK_STREAM)}
    rule = _props(FINAL_UNIT,'ActiveState,IPAddressAllow')
    allowed = rule['IPAddressAllow'].split()
    need(rule['ActiveState']=='inactive' and len(addresses)==2 and all(
        ipaddress.ip_address(ip).version==4 and ip+'/32' in allowed for ip in addresses),'ROUTE')
    for ip in addresses:
        rows = json.loads(d._invoke(['/usr/sbin/ip','-json','route','get',ip]))
        need(len(rows)==1 and ipaddress.ip_address(rows[0]['prefsrc']).is_private,'NETWORK')
    need(sha(_read(cfg['restic_binary'],180*1024**2))==cfg['restic_sha256']==link.owner.storage.RESTIC,
         'RESTIC')


def _inputs(root,cfg):
    helper = _read(root/'helper.jar',1024**2)
    ddl = _read(root/'ddl/original.sql')
    steps = {name:_read(root/'ddl'/name) for name,_ in d.guard.STEPS}
    ct._guard_files(helper,ddl,steps)
    policy = _json(_read(root/'policy.json',2*1024**2))
    need(set(policy)=={'consent','manifest','policy_pins','policy_sha256','contact','contact_sha256',
                       'service_sha256','toss_pins'} and policy['manifest']['effective']==DAY
         and set(policy['policy_pins'])=={'terms.html','privacy.html'},'POLICY')
    pins = [policy['toss_pins'][role] for role in cred.ROLES]
    cred.preflight(pins)
    need(cred.state(pins)=='VERIFIED','TEST')
    bridge = '/var/lib/atstudio-online-trial/'+uuid.uuid4().hex+'/mailbox'
    policy.update(previous=cfg['online']['bridge_dir'],bridge=bridge,bundle=root/'bundle',builder=root/'builder',
                  policy_docs={n:_read(root/'docs'/n,1024**2) for n in policy['policy_pins']},
                  encrypted_sha256=sha(_read(cred.PATH,16384)),
                  smtp_sha256=sha(_read(s.MAIL_CONF+'/smtp-auth',256)))
    auth,private = fs.build(policy)
    return dict(helper=helper,ddl=ddl,migrations=steps,auth=auth,private=private)


def _check_services(work,auth,private,authority):
    srv = s.Services(work,auth,authority=authority,approved_open=lambda:False,health=fs.health)
    need(srv._observe() is True and set(private)==(srv.r.runtime.PRIVATE-fs.renderer.TOSS)|{'JWT_SECRET'},
         'SERVICES')
    _pilot(START)
    for path in (ct.BASE,d.ROOT,entry.HELPER.parent,s.CONFIG,s.LAUNCH,s.RELEASE,s.parent(s.DOCUMENTS),
                 s.MAIL_ROOT,s.MEDIA,s.parent(s.LEDGER),s.parent(auth['bridge']),s.SITE+'.wi067-offline',
                 s.SYSTEM+s.APP+'.wi067-offline',s.MAIL_CONF+'/routing-view',s.MAIL_CONF+'/sales-policy.json',
                 s.MAIL_CONF+'/sales-artifacts.json',*[entry._paths(m)[3].parent for m in ('enroll','replay')]):
        srv.h.absent(path)
    for unit in s.ORDER:
        srv.h.absent(s.drop(unit,s.GUARD))
        srv.h.absent(s.drop(unit,s.GUARD)+'.wi067-retired')
    need(not srv.h.ports().intersection(d.PORTS.values()),'PORT')
    for role in d.PORTS:
        srv.h.absent(d.home(role))
        for boot in (True,False):
            srv.h.absent(d.fragment(role,boot))
            need(d._sys('show','--value','--property=LoadState',d.unit(role,boot))=='not-found','EXISTS')
    need(int(re.search(r'MemAvailable:\s+(\d+)',Path('/proc/meminfo').read_text())[1])>4100000,'RAM')
    for probe in ('previous-sender','previous-app','previous-nginx'):
        need(fs.health(probe) is True,'PROBE')


def _crypto(cfg,classes):
    # The domain is disjoint from any issuer's ledger. No object method is invoked.
    policy = link.h.Policy(cfg['repository'],'0'*64,'1'*64,bytes(44),EXPIRY)
    mirror = link.owner.native_mirror(cfg,entry.JAVA.resolve(strict=True),classes,policy)
    sample = [bytes(range(144))]
    wrapped = mirror.crypt('seal',1,sample)
    need(len(wrapped)==1 and len(wrapped[0])==172 and mirror.crypt('open',1,wrapped)==sample,'CRYPTO')


def _prior(cfg,work,classes,snapshots,authority):
    link.preflight(entry.JAVA,classes,CLASS)
    with link._packages():
        store = link.owner.storage
        target = store.native(cfg,work,authority,link.h.observer.runtime,link.h.observer.restore,seconds=170)
        _crypto(cfg,classes)
        _log('mirror')
        rows = target.rows()
        prior = store.baseline(rows,target.rid)
        need(snapshots==prior['snapshots'] and len(rows)==639 and not any(
             k.startswith(('b2-initial-v1/','b2-history-v1/')) for k in rows)
             and target.pristine(prior)==rows,'PRIOR')
        return prior


def _lock():
    import fcntl
    fs.host.trusted(ct.LOCK.parent)
    fd = os.open(ct.LOCK,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        need(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid==0 and
             not info.st_mode&0o077 and os.path.samestat(info,ct.LOCK.lstat()),'LOCK')
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return info
    finally:
        os.close(fd)


def _owner(root):
    link._platform()
    fs.host.trusted(root)
    need(root.resolve(strict=True)==root and stat.S_IMODE(root.stat().st_mode)==0o700,'ROOT')
    status = Path('/proc/self/status').read_text().splitlines()
    need('NoNewPrivs:\t1' in status and 'Umask:\t0077' in status,'LIMITS')
    held,slot = _lock(),root.lstat()
    deadline = time.monotonic()+5580

    def owner():
        return (time.monotonic()<deadline and os.path.samestat(slot,root.lstat())
                and os.path.samestat(held,ct.LOCK.lstat()) and datetime.now(s.KST).date().isoformat()==DAY)
    need(owner() is True,'OWNER')
    return owner


def _prepare(root,owner):
    cfg, snapshots, members = _source()
    _route(cfg)
    source_uuid = _identity(cfg)
    _log('source')
    args = _inputs(root,cfg)
    auth = args['auth']
    work = root/'offline'
    work.mkdir(mode=0o700)
    _check_services(work,auth,args['private'],owner)
    _log('service')
    roster = _json(_read(root/'roster.json',8192))

    def grants():
        need(owner() is True and _identity(cfg)==source_uuid and
             d.guard.visible(lambda q:_sql(cfg,q))==210,'ORIGINAL')
        return _grants(roster,_sql(cfg,GRANTS))

    def resume():
        # ct._pristine independently requires a positive stopped fence plus no seal or claim.
        _pilot((s.DB,s.OPERATOR))
        return (owner() is True and _identity(cfg)==source_uuid and
                fs.inventory(auth['previous'])==members and owner() is True)

    grants()
    _log('roster')
    need(fs.inventory(auth['previous'])==members,'B1_MEDIA')
    _log('media')
    prior = _prior(cfg,work,root/'classes',snapshots,owner)
    _log('prior')
    launcher = s.module('launch_056.py',fs.renderer.Render(auth).launch['launch_056.py'])
    publisher = link.publisher(config=cfg,prior=prior,members=members,marker=launcher.binding_bytes(),
                               java=entry.JAVA,classes=root/'classes',class_sha256=CLASS,expiry=EXPIRY,
                               required_until=REQUIRED,reader=sys.stdin.buffer,writer=sys.stdout.buffer,seconds=4800)
    # The plan crosses only the WI074 private channel. Never log or persist its fields.
    verified = dict(stage='verified',prior=prior,repository=cfg['repository'],expiry=EXPIRY,required_until=REQUIRED)
    args.update(cfg=cfg,source_uuid=source_uuid,roster=grants,publish=publisher,authority=owner,
                resume_ok=resume,members=members,progress=_progress)
    return verified,args


def _dispatch(root,execute):
    need(type(execute) is bool and isinstance(root,Path) and root.is_absolute(),'MODE')
    owner = _owner(root)
    verified,args = _prepare(root,owner)
    need(owner() is True,'LIMITS')
    _log('verified')
    if not execute:
        return verified
    import field_receiver
    need(field_receiver.confirm(verified) is True and owner() is True,'PEER')
    _pilot(START)
    _lock()
    _log('accepted')
    result = ct.run(approval=ct.APPROVE,**args)
    need(type(result.get('epoch')) is int and result['epoch']==1 and fs.pin(result['receipt']),'RECEIPT')
    _log('active')
    return {'stage':'active','receipt':result['receipt'],'epoch':1}


def main(root, execute):
    """Only the authenticated WI074 receiver calls this procedure. No CLI or caller-selected SQL."""
    _log('start')
    try:
        return _dispatch(root,execute)
    except BaseException as error:
        trace = error.__traceback__
        at = line = 0
        while trace is not None:
            if trace.tb_frame.f_code.co_filename==__file__:
                at = trace.tb_lineno
            line = trace.tb_lineno
            trace = trace.tb_next
        _log(f'hold-{at}-{line}')
    raise RuntimeError('WI073_HOLD')
