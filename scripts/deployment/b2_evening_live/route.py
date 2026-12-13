"""WI083 root-only install. Fixed B2 site pin and existing single-PC allow rule."""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import http.client
import ipaddress
import os
from pathlib import Path
import re
import socket
import ssl
import stat
import subprocess
import sys
import time
import types

SITE = Path('/etc/atstudio/nginx/active-site.conf')
HTTP = SITE.with_name('nginx.conf')
PROXY = SITE.with_name('proxy.conf')
OLD = 'a7fc79276d2a4b59f817f059a59ad194cb9da9cf8dfc2256b51ba45f3b1340ac'
NG = 'ce8c9132b1521ea69514f98d02747611acf4118d00ff80531722cdd216f5f80b'
PX = '5a26ccbb7453119c5acc867f1bb905121e015c586d2dc13d34f2fa3bba07eb1a'
PIN = '9a7cd5049b7978dd0748a4fa207fcd7a58effe9146f170a50aeb7ddc1e99e488'
CODE = Path('/usr/local/lib/atstudio-b2-evening-route')
STORE = Path('/var/lib/atstudio-b2-evening')
UNIT = 'atstudio-b2-evening-route'
SOCKET = UNIT+'.socket'
SOCK = '/run/'+UNIT+'.sock'
UNITS = Path('/etc/systemd/system')
LOCK = Path('/run/atstudio-operations/operations.lock')
SWAP = SITE.with_name('active-site.conf.wi083-exchange')
PREVIOUS = '/.well-known/atstudio-backup-pilot/ats-pilot-20261205/'
KST = timezone(timedelta(hours=9))


class Hold(Exception):
    pass


def need(ok,code):
    if not ok:
        raise Hold(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def trusted(path):
    for p in (*reversed(path.parents),path):
        st = p.lstat()
        need(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022 and
             not any(k.startswith('system.posix_acl') for k in os.listxattr(p,follow_symlinks=False)), 'PARENT')
    need(path.resolve(strict=True)==path, 'DIRECTORY')


def read(path,limit=1024*1024):
    trusted(path.parent)
    s = path.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==0 and
         not s.st_mode&0o022 and 0<s.st_size<=limit and
         not any(k.startswith('system.posix_acl') for k in os.listxattr(path,follow_symlinks=False)), 'FILE')
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        need(os.path.samestat(s,os.fstat(f.fileno())), 'ALIAS')
        data = f.read(limit+1)
    need(len(data)==s.st_size and os.path.samestat(s,path.lstat()) and s.st_ctime_ns==path.stat().st_ctime_ns, 'RACE')
    return data


def sync(path):
    fd = os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write(path,data,mode=0o600):
    trusted(path.parent)
    with path.open('xb') as f:
        need(f.write(data)==len(data), 'WRITE')
        f.flush()
        os.fchmod(f.fileno(),mode)
        os.fsync(f.fileno())
    sync(path.parent)
    need(read(path)==data and stat.S_IMODE(path.stat().st_mode)==mode, 'READBACK')


def mkdir(path):
    path.mkdir(mode=0o700)
    sync(path.parent)
    trusted(path)
    need(stat.S_IMODE(path.stat().st_mode)==0o700, 'DIR_MODE')


def command(*args):
    p = subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                       timeout=40,env=dict(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LANG='C',SYSTEMD_COLORS='0'))
    need(p.returncode==0 and len(p.stdout)<=65536, 'COMMAND')
    return p.stdout.decode().strip()


def ctl(*args):
    return command('/usr/bin/systemctl',*args)


def block(peer,endpoint,put):
    method = 'PUT' if put else 'GET'
    return f"""    location = {endpoint} {{
        limit_except {method} {{ deny all; }}
        satisfy all;
        allow {peer};
        deny all;
        access_log off;
        error_log /dev/null crit;
        add_header Cache-Control "private, no-store" always;
        client_max_body_size 4096;
        client_body_timeout 5s;
        proxy_buffering off;
        proxy_cache off;
        proxy_next_upstream off;
        proxy_http_version 1.0;
        proxy_pass_request_headers off;
        proxy_set_header Host atmusic.co.kr;
        proxy_set_header Connection close;
        proxy_set_header Content-Length $content_length;
        proxy_set_header Content-Type $http_content_type;
        proxy_set_header Authorization $http_authorization;
        proxy_set_header X-AT-Nonce $http_x_at_nonce;
        proxy_connect_timeout 2s;
        proxy_send_timeout 5s;
        proxy_read_timeout 8s;
        proxy_pass http://unix:{SOCK};
    }}
"""


def render(body,api):
    need(sha(body)==OLD,'SITE_PIN')
    old = body.decode('utf8')
    marker = '    location = '+PREVIOUS+'probe {'
    peers = re.findall('^        allow ([0-9.]+);$',old,re.M)
    need(len(peers)==8 and len(set(peers))==1 and old.count(marker)==1 and old.count(PREVIOUS)==8
         and api.PREFIX not in old, 'PRIOR')
    ip = ipaddress.IPv4Address(peers[0])
    need(ip.is_global and not ip.is_multicast and str(ip)==peers[0], 'PEER')
    sections = ''.join(block(ip,api.PREFIX+n,n=='ticket') for n in api.NAMES)
    return old.replace(marker,sections+marker).encode()


def units(group):
    need(re.fullmatch('[a-z_][a-z0-9_-]{0,31}',group) and group!='root','WORKER')
    listener = f"""[Unit]
Description=ATStudio B2 evening local ticket listener
[Socket]
ListenStream={SOCK}
SocketMode=0660
SocketGroup={group}
Accept=yes
RemoveOnStop=yes
MaxConnections=8
[Install]
WantedBy=sockets.target
"""
    service = f"""[Unit]
Description=ATStudio B2 evening one request
[Service]
Type=exec
ExecStart=/usr/bin/python3 -I -B -S {CODE}/route_handler.py
StandardInput=socket
StandardOutput=socket
StandardError=null
UMask=0077
NoNewPrivileges=yes
CapabilityBoundingSet=CAP_DAC_READ_SEARCH
ProtectHome=yes
ProtectSystem=strict
ReadWritePaths={STORE}/tickets
InaccessiblePaths=-/etc/atstudio -/etc/atstudio-b2-launch -/etc/credstore.encrypted -/srv -/var/lib/atstudio-b2-cutover -/var/lib/atstudio-b2-db-owner -/var/lib/atstudio-b2-mysql -/var/lib/atstudio-b1-final -/etc/letsencrypt
RestrictAddressFamilies=AF_UNIX
IPAddressDeny=any
PrivateDevices=yes
PrivateTmp=yes
PrivateNetwork=yes
ProtectClock=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectProc=invisible
RestrictNamespaces=yes
RestrictSUIDSGID=yes
LockPersonality=yes
LimitCORE=0
TasksMax=4
MemoryMax=96M
RuntimeMaxSec=9s
"""
    return {UNITS/(UNIT+'@.service'):service.encode(),UNITS/SOCKET:listener.encode()}


def nginx():
    command('/usr/sbin/nginx','-t','-q','-c',str(HTTP))


def swap(original,candidate):
    import ctypes
    need(read(SITE)==original and read(SWAP)==candidate,'SITE_CHANGED')
    need(ctypes.CDLL(None,use_errno=True).renameat2(-100,os.fsencode(SITE),-100,os.fsencode(SWAP),2)==0,'EXCHANGE')
    sync(SITE.parent)
    need(read(SITE)==candidate and read(SWAP)==original,'SITE_SWAP')


def services():
    result = []
    for unit in ('nginx.service','atstudio.service','atstudio-b2-db.service','atstudio-restricted-mail.service'):
        raw = ctl('show',unit,'-p','ActiveState,MainPID,NeedDaemonReload,InvocationID')
        fields = dict(line.split('=',1) for line in raw.splitlines())
        need(fields['ActiveState']=='active' and fields['NeedDaemonReload']=='no'
             and int(fields['MainPID'])>1 and re.fullmatch('[a-f0-9]{32}',fields['InvocationID']), 'HEALTH')
        result.append(fields)
    return result


def health(api):
    for path,code in (('/',200),('/api/tracks?page=1&size=20',200),(api.PREFIX+'probe',403)):
        c = http.client.HTTPSConnection('atmusic.co.kr',timeout=6,context=ssl.create_default_context())
        c._create_connection = lambda *_:socket.create_connection(('127.0.0.1',443),6)
        try:
            c.request('GET',path)
            with c.getresponse() as reply:
                need(reply.status==code and len(reply.read(262145))<262145,'NGINX_HEALTH')
        finally:
            c.close()


def local_probe(api,keys):
    need(ctl('is-active',SOCKET)=='active','LISTENER')
    for name in ('probe','status'):
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
            s.settimeout(8)
            s.connect(SOCK)
            nonce = os.urandom(32).hex()
            request = (f'GET {api.PREFIX}{name} HTTP/1.0\r\nHost: atmusic.co.kr\r\nConnection: close\r\n'
                       f'Authorization: {api.credential(keys)}\r\nX-AT-Nonce: {nonce}\r\n\r\n')
            s.sendall(request.encode())
            with http.client.HTTPResponse(s) as reply:
                reply.begin()
                need(reply.status==200,'LOCAL')
                body = reply.read(4097)
                need(len(body)<=4096,'REPLY')
        if name=='probe':
            need(body==api.PROBE,'PROBE')
        else:
            value = api.decode(body)
            need(value['data']['nonce']==nonce and value['data']['head']==api.head() and
                 hmac.compare_digest(api._mac(value['data'],keys),value['mac']), 'STATUS')


def crypto(api):
    # RFC 8032 Ed25519 test 2 (one-byte message). Only public verification data.
    key = bytes.fromhex('302a300506032b6570032100'+'3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c')
    sig = bytes.fromhex('92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da'
                        '085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00')
    api.verify(key,b'\x72',sig)
    try:
        api.verify(key,b'\x73',sig)
    except api.Hold:
        return
    raise Hold('BAD_VERIFIER')


def _recovered(bodies,public,source,candidate,test):
    """Admit only a separately requested retry of a complete, inert staged set."""
    need(not os.path.lexists(SOCK),'SOCKET')
    for path,names in ((CODE,{'route_handler.py','candidate-http.conf'}),
                       (STORE,{'auth.json','tickets','receipts'}),(STORE/'tickets',set()),(STORE/'receipts',set())):
        trusted(path)
        need(stat.S_IMODE(path.stat().st_mode)==0o700 and {p.name for p in path.iterdir()}==names,'PRIOR')
    for path,value in {**bodies,STORE/'auth.json':public,CODE/'route_handler.py':source,
                       CODE/'candidate-http.conf':test,SWAP:candidate}.items():
        need(read(path)==value and (path in bodies or path==SWAP or not path.stat().st_mode&0o077),'STAGED')
    state = dict(v.split('=',1) for v in ctl('show',SOCKET,'-p','ActiveState,UnitFileState').splitlines())
    need(state=={'ActiveState':'inactive','UnitFileState':'disabled'},'ACTIVE')


def _run(root,execute,lock,recovery):
    import pwd,grp
    trusted(root)
    need(stat.S_IMODE(root.stat().st_mode)==0o700,'ROOT')
    source = read(root/'route_handler.py')
    need(sha(source)==PIN,'CODE_PIN')
    api = types.ModuleType('wi083')
    exec(compile(source,'wi083','exec'),api.__dict__)
    public = read(root/'auth.json',4096)
    need(stat.S_IMODE((root/'auth.json').stat().st_mode)==0o600, 'AUTH_MODE')
    keys = api.auth(public)
    need(sha(read(HTTP))==NG and sha(read(PROXY))==PX,'CORE')
    users = re.findall(r'^user ([a-z_][a-z0-9_-]*);$',read(HTTP).decode(),re.M)
    need(len(users)==1,'NGINX_USER')
    user = pwd.getpwnam(users[0])
    group = grp.getgrgid(user.pw_gid)
    need(user.pw_uid>0 and group.gr_gid>0,'NGINX_OWNER')
    bodies = units(group.gr_name)
    original = read(SITE)
    candidate = render(original,api)
    template = read(HTTP)
    include = b'include '+os.fsencode(SITE)+b';'
    need(template.count(include)==1,'INCLUDE')
    test = template.replace(include,b'include '+os.fsencode(SWAP)+b';')
    if recovery:
        _recovered(bodies,public,source,candidate,test)
    else:
        for path in (CODE,STORE,*bodies,SWAP,Path(SOCK)):
            trusted(path.parent)
            need(not os.path.lexists(path),'OCCUPIED')
        for unit in (SOCKET,UNIT+'@wi083.service'):
            need(ctl('show',unit,'--value','-p','LoadState')=='not-found','LOADED')
    pilot = services()
    nginx()
    api.head()
    crypto(api)
    need(datetime.now(KST).date().isoformat()==api.DAYS[0],'DATE')
    if not execute:
        return dict(stage='route-verified',locations=len(api.NAMES))
    need(os.path.samestat(lock,LOCK.lstat()) and services()==pilot and read(SITE)==original,'DRIFT')
    if not recovery:
        mkdir(CODE)
        write(CODE/'route_handler.py',source,0o400)
        write(CODE/'candidate-http.conf',test)
        mkdir(STORE)
        for name in ('tickets','receipts'):
            mkdir(STORE/name)
        write(STORE/'auth.json',public)
        write(SWAP,candidate,stat.S_IMODE(SITE.stat().st_mode))
        for path,data in bodies.items():
            write(path,data,0o644)
    ctl('daemon-reload')
    try:
        command('/usr/sbin/nginx','-t','-q','-c',str(CODE/'candidate-http.conf'))
        for path,data in bodies.items():
            instance = path.name.replace('@.service','@wi083.service')
            fields = dict(v.split('=',1) for v in ctl('show',instance,'--all','-p','LoadState,FragmentPath,DropInPaths').splitlines())
            need(fields==dict(LoadState='loaded',FragmentPath=str(path),DropInPaths='') and read(path)==data,'UNIT')
        ctl('enable','--now',SOCKET)
        local_probe(api,keys)
        need(os.path.samestat(lock,LOCK.lstat()) and services()==pilot,'DRIFT')
        swap(original,candidate)
        nginx()
        ctl('reload','nginx.service')
        time.sleep(1)
        health(api)
        need(services()==pilot and read(SITE)==candidate and read(SWAP)==original,'RELOAD')
    except BaseException:
        try:
            if read(SITE)==candidate and read(SWAP)==original:
                swap(candidate,original)
                nginx()
                ctl('reload','nginx.service')
        finally:
            if read(UNITS/SOCKET)==bodies[UNITS/SOCKET]:
                ctl('disable','--now',SOCKET)
        raise
    return dict(stage='route-installed',locations=len(api.NAMES))


def _main(root,execute,recovery):
    import fcntl,resource
    need(sys.platform=='linux' and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
         and not sys.flags.optimize and os.getuid()==os.geteuid()==0 and type(execute) is bool, 'HOST')
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    os.umask(0o077)
    trusted(LOCK.parent)
    with os.fdopen(os.open(LOCK,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as lock:
        held = os.fstat(lock.fileno())
        need(stat.S_ISREG(held.st_mode) and held.st_uid==0 and held.st_nlink==1 and not held.st_mode&0o077, 'LOCK')
        fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        return _run(root,execute,held,recovery)


def main(root,execute=False):
    return _main(root,execute,False)


def resume(root,execute=False):
    return _main(root,execute,True)
