"""WI076. Preserve one proven empty WI070 staging attempt. No general archival or deletion API."""
import ctypes
from datetime import datetime
import hashlib
import os
from pathlib import Path
import re
import stat

import field_host as f

s,d,ct,entry,fs,need,sha = f.s,f.d,f.ct,f.entry,f.fs,f.need,f.sha
DISK = Path('/var/lib/atstudio-b2-archive-WI076')
RAM = Path('/run/atstudio-b2-archive-WI076')
ROLES = ('replay','mid','b2')
ADMIN,APP,BOX,MYSQL = (0,0),s.USER,(0,entry.GID),(d.UID,d.GID)
JOURNAL = ('stage-claim','staged','stop-claim','owner-prepared','owner-ready-b2',
           'owner-ready-mid','owner-ready-replay')
EVENTS = {'start','source','pilot','staged','checked','quiescent','archived','complete',
          'stop-replay','stop-mid','stop-b2'}


def _log(event):
    need(event in EVENTS or re.fullmatch('hold-[0-9]+-[0-9]+',event),'EVENT')
    try:
        os.write(2,('WI076\t'+datetime.now(s.KST).isoformat(timespec='seconds')+'\t'+event+'\n').encode())
    except OSError:
        pass


def _meta(path,kind,mode,owner):
    info = path.lstat()
    need(kind(info.st_mode) and (info.st_uid,info.st_gid)==owner and stat.S_IMODE(info.st_mode)==mode
         and (kind is stat.S_ISDIR or info.st_nlink==1)
         and path.resolve(strict=True)==path and not os.path.ismount(path)
         and not any(k.startswith('system.posix_acl') for k in os.listxattr(path,follow_symlinks=False)),
         'METADATA')
    return info.st_dev,info.st_ino


def _body(path,owner=ADMIN,mode=0o600,limit=2048):
    _meta(path,stat.S_ISREG,mode,owner)
    return d._read(path,limit)


def _tree(path,spec,dev):
    body,mode,owner = spec
    folder = type(body) is dict
    ident = _meta(path,stat.S_ISDIR if folder else stat.S_ISREG,mode,owner)
    need(ident[0]==dev,'OTHER_DEVICE')
    if folder:
        need({p.name for p in path.iterdir()}==set(body),'EXTRA')
        return ident,tuple((n,_tree(path/n,body[n],dev)) for n in sorted(body))
    before = d.relay._identity(path)
    need(path.lstat().st_size==len(body),'SIZE')
    if body:
        need(d._read(path,len(body))==body,'CONTENT')
    need(d.relay._identity(path)==before,'CHANGED')
    return ident,()


def _folder(children=None,mode=0o700,owner=ADMIN):
    return ({} if children is None else children),mode,owner


def _file(body,mode=0o600,owner=ADMIN):
    return body,mode,owner


def _release(files):
    root = _folder(mode=0o755)
    for name,body in files.items():
        parts = name.split('/')
        need(all(t not in ('','.','..') for t in parts),'RELATIVE')
        here = root[0]
        for token in parts[:-1]:
            here = here.setdefault(token,_folder(mode=0o755))[0]
        need(parts[-1] not in here,'DUPLICATE')
        here[parts[-1]] = _file(body,0o444)
    return root


def _bridge(raw,previous):
    found = re.fullmatch(rb'(/var/lib/atstudio-online-trial/[0-9a-f]{32})/continuity\n'
                        rb'/srv/atstudio-b2/public\n/srv/atstudio-b2/private\n',raw)
    need(found and found[1].decode()+'/mailbox'!=previous,'MAILBOX')
    return found[1].decode()+'/mailbox'


def _artifacts(service,args):
    render, auth = service.r,service.a
    launcher = s.module('launch_056.py',render.launch['launch_056.py'])
    appdir = lambda children=None:_folder(children,0o700,APP)
    boxdir = lambda children:_folder(children,0o750,BOX)
    appfile = lambda raw:_file(raw,0o600,APP)
    site = render.site(tuple(service.h.read(p) for p in (s.SITE,s.HTTP,s.PROXY)))
    ddl = {'original.sql':args['ddl'],**args['migrations']}
    artifacts = {
        ct.BASE:_folder({'journal':_folder({n:_file(b'WI067\n') for n in JOURNAL}),'db':_folder(),
                         'ddl':_folder({n:_file(data) for n,data in ddl.items()})}),
        entry.HELPER.parent:_folder({entry.HELPER.name:_file(args['helper'],0o444)},0o755),
        Path(s.CONFIG):boxdir({'cutover.lock':_file(b'WI067\n',0o400)}),
        Path(s.RELEASE):_release(render.web),
        Path(s.DOCUMENTS).parent:_folder({'public-policy':_release(auth['policy_docs'])},0o755),
        Path(s.LAUNCH):_release(render.launch),
        Path(s.MAIL_ROOT):_release({n:render.mail[n] for n in ('relay.py',*render.mail_code)}),
        Path(s.SITE+'.wi067-offline'):_file(site),
        Path(s.SYSTEM+s.APP+'.wi067-offline'):_file(render.unit,0o444),
        Path(auth['bridge']).parent:boxdir({
            'mailbox':appdir({k:appdir() for k in ('requests','claims','responses','captures')}),
            'continuity':appdir({'capture.state':appfile(launcher.empty_bytes()),'owner.lock':appfile(b'')})}),
        Path(s.MEDIA):boxdir({'public':appdir(),'private':appdir({'.continuity-owner':appfile(launcher.binding_bytes())})}),
        Path(s.LEDGER).parent:boxdir({'exclusions.v1':appfile(entry.FRESH)})
    }
    for unit in s.ORDER:
        artifacts[Path(s.drop(unit,s.GUARD)+'.wi067-retired')] = _file(s.FENCE,0o444)
    for mode in ('enroll','replay'):
        children = {'claims':appdir(),'scratch':appdir()}
        if mode=='replay':
            children.update(authority=boxdir({}),media=boxdir({'public':appdir(),'private':appdir()}))
        artifacts[entry._paths(mode)[3].parent] = boxdir(children)
    return artifacts


def _kinds(role):
    return 'loader',('reader' if role=='mid' else 'member')


def _db_files():
    children = {k:_folder() for k in ('capture','destination','relay','restore')}
    files = {d.ROOT:_folder(children)}
    for role in ROLES:
        for boot in (True,False):
            files[d.fragment(role,boot)] = _file(d.render(role,boot),0o644)
        root = d.ROOT/role
        group = {'provision.claim':_file(b'')}
        for k in ('admin',*_kinds(role)):
            raw = _body(root/(k+'.cnf'))
            secret = raw.decode('ascii').partition('password=')[2].strip()
            need(re.fullmatch('[0-9a-f]{64}',secret),'CNF')
            if k=='admin':
                expected = ('[client]\nuser=root\nprotocol=socket\nsocket='+
                            str(d.home(role)/'socket/mysqld.sock')+'\npassword='+secret+'\n').encode()
            else:
                expected = d._client(role,k,secret)
            need(raw==expected,'CNF')
            group[k+'.cnf'] = _file(raw)
        children[role] = _folder(group)
    return files


def _db_signature(role,uid):
    schemas = ','.join(sorted((d.SCHEMA,'information_schema','mysql','performance_schema','sys')))
    users = ['mysql.infoschema@localhost','mysql.session@localhost','mysql.sys@localhost','root@localhost']
    users.extend(d._account(role,k)+'@127.0.0.1' for k in _kinds(role))
    return [uid,str(d.PORTS[role]),'127.0.0.1','root@localhost',schemas,','.join(sorted(users)),
            '0','0','0','0','0']


def _empty(role,uid,mysql):
    command = d._mysql(mysql,d.ROOT/role/'admin.cnf',d.home(role)/'socket/mysqld.sock')
    sql = b"""SET SESSION TRANSACTION READ ONLY; START TRANSACTION READ ONLY;
SELECT @@server_uuid,@@port,@@bind_address,CURRENT_USER(),
(SELECT GROUP_CONCAT(schema_name ORDER BY BINARY schema_name) FROM information_schema.schemata),
(SELECT GROUP_CONCAT(CONCAT(user,'@',host) ORDER BY BINARY user,BINARY host) FROM mysql.user),
(SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='atstudio_prod'),
(SELECT COUNT(*) FROM information_schema.events WHERE event_schema='atstudio_prod'),
(SELECT COUNT(*) FROM information_schema.routines WHERE routine_schema='atstudio_prod'),
(SELECT COUNT(*) FROM information_schema.triggers WHERE trigger_schema='atstudio_prod'),
(SELECT COUNT(*) FROM information_schema.processlist WHERE id<>CONNECTION_ID());
ROLLBACK;"""
    need(d._invoke(command,sql).split('\t')==_db_signature(role,uid),'DATABASE')
    for kind in _kinds(role):
        name = d._account(role,kind)
        stmt = f"SHOW GRANTS FOR '{name}'@'127.0.0.1';".encode()
        d._grants(d._invoke(command,stmt),role,kind)


NAMES = '667f0d9e51d795ae9e686b174cafe365d3f34260aa864bbd92a8fa550a1d649c'
SYSTEM_NAMES = 'f748d49f316989f621d5a0413a45d14cdf8516f48d0f6cb6f2e9ff598583cc43'
SYSTEM = {'mysql','sys','performance_schema'}
INTERNAL = SYSTEM | {'#innodb_temp','#innodb_redo',d.SCHEMA}
CORE = set(('ca.pem auto.cnf undo_002 client-key.pem client-cert.pem #ib_16384_0.dblwr ca-key.pem '
            'server-key.pem ibdata1 undo_001 #ib_16384_1.dblwr private_key.pem server-cert.pem '
            'mysql.ibd ib_buffer_pool public_key.pem').split())


def _names(items):
    return sha('\n'.join(sorted(items)).encode())


def _data(base,live):
    top = {p.name for p in base.iterdir()}
    need(top==CORE|INTERNAL|({'ibtmp1'} if live else set()),'DATADIR')
    info = {}
    parents = [(base,'')]
    while parents:
        folder,prefix = parents.pop()
        for node in folder.iterdir():
            name = prefix+node.name
            st = node.lstat()
            need(len(info)<256 and st.st_dev==base.stat().st_dev,'DATA_COUNT')
            if stat.S_ISDIR(st.st_mode):
                need(name in INTERNAL,'UNEXPECTED_DB')
                info[name] = _meta(node,stat.S_ISDIR,0o750,MYSQL)
                parents.append((node,name+'/'))
            else:
                mode = stat.S_IMODE(st.st_mode)
                need(mode in (0o600,0o640,0o644) and 0<=st.st_size<=256*1024**2,'DATA_MODE')
                ident = _meta(node,stat.S_ISREG,mode,MYSQL)
                if prefix:
                    group = prefix[:-1]
                    need(group in SYSTEM or (group=='#innodb_redo' and re.fullmatch(
                         r'#ib_redo[0-9]+(?:_tmp)?',node.name)) or (live and group=='#innodb_temp'
                         and re.fullmatch(r'temp_[0-9]+\.ibt',node.name)),'UNEXPECTED_FILE')
                if live:
                    info[name] = ident
                else:
                    with node.open('rb') as stream:
                        need(os.path.samestat(os.fstat(stream.fileno()),st),'DATA_DRIFT')
                        info[name] = ident,mode,hashlib.file_digest(stream,'sha256').hexdigest()
    need(_names(k for k in info if k.split('/')[0] in SYSTEM)==SYSTEM_NAMES,'SYS_LAYOUT')
    need(not live or _names(info)==NAMES,'LIVE_LAYOUT')
    return info


def _home(path,uid,pid=0):
    ident = _meta(path,stat.S_ISDIR,0o710,(0,d.GID))
    need({p.name for p in path.iterdir()}=={'bootstrap-complete','socket','data'},'HOME')
    data,sock = path/'data',path/'socket'
    for item in (data,sock):
        need(_meta(item,stat.S_ISDIR,0o700,MYSQL)[0]==ident[0],'MOUNT')
    need(_body(path/'bootstrap-complete',mode=0o444)==uid.encode() and
         _body(data/'auto.cnf',MYSQL,0o640)==('[auto]\nserver-uuid='+uid+'\n').encode(),'UUID')
    if pid:
        need({p.name for p in sock.iterdir()}=={'mysqld.sock','mysqld.sock.lock','mysqld.pid'},'SOCKET')
        _meta(sock/'mysqld.sock',stat.S_ISSOCK,0o777,MYSQL)
        _meta(sock/'mysqld.sock.lock',stat.S_ISREG,0o600,MYSQL)
        need(_body(sock/'mysqld.pid',MYSQL,0o640).strip()==str(pid).encode(),'PID')
    else:
        need(not any(sock.iterdir()),'SOCKET_HELD')
    return ident,_data(data,bool(pid))


def _instance(role,uid,mysql):
    need(d._service(role,True,False)==0,'BOOTSTRAP')
    pid = d._service(role,False,True)
    need(pid>1 and Path('/proc',str(pid),'cgroup').read_bytes()==
         ('0::/system.slice/'+d.unit(role)+'\n').encode(),'RUNNING')
    pid_scope = _home(d.home(role),uid,pid)
    _empty(role,uid,mysql)
    need(d._service(role,False,True)==pid,'RESTARTED')
    return pid,pid_scope


def _verified(files,roots):
    need(len(roots)==27 and len(set(roots))==27,'ROOT_COUNT')
    devices = {area:area.parent.stat().st_dev for area in (RAM,DISK)}
    result = {}
    for root in roots:
        entry._root(root.parent)
        dev = devices[_area(root)]
        need(root.lstat().st_dev==dev,'FILESYSTEM')
        if root in files:
            result[root] = _tree(root,files[root],dev)
    return result


def _area(path):
    return RAM if path.is_relative_to('/run') else DISK


def _move(source,dest,identity):
    need(not os.path.lexists(dest) and d._id(source)==identity and
         identity[0]==dest.parent.stat().st_dev,'RENAME')
    rc = ctypes.CDLL(None,use_errno=True).renameat2(-100,os.fsencode(source),-100,os.fsencode(dest),1)
    need(rc==0 and d._id(dest)==identity and not os.path.lexists(source),'MOVE')
    d._sync(source.parent)
    d._sync(dest.parent)


def _guard(service,source,cfg,held):
    need(held() is True and service._observe() is True and f._identity(cfg)==source,'B1')
    f._pilot(f.START)
    for unit in s.ORDER:
        service.h.absent(s.drop(unit,s.GUARD))
    for name in ('routing-view','sales-policy.json','sales-artifacts.json'):
        service.h.absent(s.MAIL_CONF+'/'+name)
    for name in service.r.drops:
        service.h.absent(s.drop(s.MAIL,name))


def _probes():
    for probe in ('previous-sender','previous-app','previous-nginx'):
        need(fs.health(probe) is True,'HEALTH')


def _archive(roots,files,ids,pins,held):
    # Create a durable second copy of every volatile unit before any rename.
    for index,root in enumerate(roots):
        if _area(root)==RAM:
            body = files[root][0]
            need(root in {d.fragment(role,boot) for role in ROLES for boot in (True,False)},'FRAGMENT')
            permanent = DISK/f'fragment-{index:02d}'
            d._exclusive(permanent,body)
            need(d._read(permanent,8192)==body,'PRESERVE')
    for index,root in enumerate(roots):
        dest = _area(root)/f'part-{index:02d}'
        need(held() is True,'OWNER')
        _move(root,dest,pins[root][0])
        if root in files:
            now = _tree(dest,files[root],dest.parent.stat().st_dev)
        else:
            now = _home(dest,ids[root])
        need(now==pins[root],'ARCHIVED_CONTENT')
        d._exclusive(DISK/f'saved-{index:02d}')
    need(not any(os.path.lexists(path) for path in roots),'STALE')


def _run(root,execute):
    need(type(execute) is bool and isinstance(root,Path) and root.is_absolute(),'INPUT')
    owner = f._owner(root)
    cfg,_,_ = f._source()
    _log('source')
    with ct._exclusive(cfg,owner) as held:
        for p in (RAM,DISK):
            entry._root(p.parent)
            need(not os.path.lexists(p),'PRIOR_CLAIM')
        args = f._inputs(root,cfg)
        auth = args['auth']
        marker = Path(s.MEDIA)/'private/.continuity-owner'
        auth['bridge'] = _bridge(_body(marker,APP),auth['previous'])
        temp = root/'archive-check'
        temp.mkdir(mode=0o700)
        srv = s.Services(temp,auth,authority=held,health=fs.health,approved_open=lambda:False)
        source = f._identity(cfg)
        _guard(srv,source,cfg,held)
        _probes()
        _log('pilot')
        files = _artifacts(srv,args)
        files.update(_db_files())
        ids = {d.home(role):d._auto(role) for role in ROLES}
        need(len(set(ids.values())|{source})==4,'ALIAS')
        roots = sorted([*files,*ids],key=str)
        pins = _verified(files,roots)
        mysql = cfg['online']['mysql_binary']
        active = {r:_instance(r,ids[d.home(r)],mysql) for r in ROLES}
        need(len({p[0] for p in active.values()})==3 and held() is True,'INSTANCES')
        _log('staged')
        _guard(srv,source,cfg,held)
        _log('checked')
        if not execute:
            return dict(stage='archive-verified',databases=3,roots=len(roots))
        # Never reuse this claim. Stop only after all sources have been positively identified.
        d._directory(DISK)
        d._exclusive(DISK/'claimed')
        d._directory(RAM)
        for role in ROLES:
            _guard(srv,source,cfg,held)
            home = d.home(role)
            need(_instance(role,ids[home],mysql)==active[role],'INSTANCE_CHANGED')
            _log('stop-'+role)
            d._sys('stop',d.unit(role))
            need(d._service(role,False,False)==0 and d.PORTS[role] not in srv.h.ports(),'STOP')
            pins[home] = _home(home,ids[home])
            need(pins[home][0]==active[role][1][0],'REPLACED')
        _log('quiescent')
        _guard(srv,source,cfg,held)
        need(_verified(files,roots)=={r:pins[r] for r in files},'STAGE_DRIFT')
        _archive(roots,files,ids,pins,held)
        _log('archived')
        d._sys('daemon-reload')
        for r in ROLES:
            for boot in (True,False):
                need(d._sys('show','--value','--property=LoadState',d.unit(r,boot))=='not-found','LOADED')
        _guard(srv,source,cfg,held)
        _probes()
        need(not srv.h.ports().intersection(d.PORTS.values()) and held() is True,'RESIDUAL')
        d._exclusive(DISK/'complete')
        _log('complete')
        return dict(stage='archived',databases=3,roots=len(roots))


def main(root,execute):
    _log('start')
    try:
        return _run(root,execute)
    except BaseException as exc:
        line = at = 0
        tb = exc.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_filename==__file__:
                at = tb.tb_lineno
            line = tb.tb_lineno
            tb = tb.tb_next
        _log(f'hold-{at}-{line}')
    raise RuntimeError('WI076_HOLD')
