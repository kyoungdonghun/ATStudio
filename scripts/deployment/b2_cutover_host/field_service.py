"""WI069. Sensitive in-memory host inputs, one fenced copy and loopback-only probes."""
import base64
from contextlib import closing
import hashlib
import hmac
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import ssl
import stat
import sys
import time

if __package__:
    from . import services as service
    from . import services_render as renderer
    from . import services_linux as host
else:
    import services as service
    import services_render as renderer
    import services_linux as host

need,sha,pin=renderer.need,renderer.sha,renderer.pin
SOURCE=Path('/srv/atstudio')
TARGET=Path(service.MEDIA)
ROUTING=Path('/etc/atstudio/routing-pins')
TOSS_REFS={'TOSS_CLIENT_KEY':'toss-test-client.sha256','TOSS_SECRET_KEY':'toss-test-secret.sha256'}
CONFIG=(renderer.AUTH-{'pins','nginx_sha256'})|{'toss_pins','contact','contact_sha256','smtp_sha256','policy_sha256'}
FILES=423
MAX=12_000_000_000
CHUNK=1024**2
HOST='atmusic.co.kr'
LIST='/api/tracks?page=1&size=20'
CAPS='/api/utils/public-capabilities'


def _linux():
    import resource
    need(sys.platform=='linux' and sys.flags.isolated and sys.flags.dont_write_bytecode
         and not sys.flags.optimize and os.geteuid()==os.getuid()==0
         and resource.getrlimit(resource.RLIMIT_CORE)==(0,0),'LINUX')


def _read(name,maximum,mode=None):
    path=Path(name)
    host.trusted(path.parent)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        s=os.fstat(fd)
        need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=maximum and s.st_uid==0
             and not s.st_mode&0o022 and (mode is None or stat.S_IMODE(s.st_mode)==mode),'HOST_INPUT')
        data=f.read(s.st_size+1)
        need(len(data)==s.st_size and os.path.samestat(s,path.lstat()),'CHANGED_INPUT')
        return data


def _same(raw,expected):
    need(hmac.compare_digest(sha(raw),pin(expected)),'INDEPENDENT_PIN')


def _credentials(config):
    need(set(config['toss_pins'])==set(TOSS_REFS),'TEST_PAIR')
    for name in ('contact_sha256','policy_sha256','service_sha256','encrypted_sha256','smtp_sha256'):
        pin(config[name])
    _same(config['contact'].encode(),config['contact_sha256'])
    _same(_read(service.SECRET,16384,0o600),config['encrypted_sha256'])
    check_pair=any(os.path.lexists(ROUTING/file) for file in TOSS_REFS.values())
    for key,file in TOSS_REFS.items():
        expected=pin(config['toss_pins'][key])
        if check_pair:
            need(hmac.compare_digest(_read(ROUTING/file,128).decode('ascii').strip().lower(),expected),'TEST_PIN')
    service_pin=ROUTING/'service.sha256'
    if os.path.lexists(service_pin):
        need(hmac.compare_digest(_read(service_pin,128).decode('ascii').strip().lower(),
                                 config['service_sha256']),'SENDER_PIN')
    hop=_read(service.MAIL_CONF+'/smtp-auth',43,0o600)
    _same(hop,config['smtp_sha256'])
    need(re.fullmatch(rb'[A-Za-z0-9_-]{43}',hop),'SMTP_HOP')
    return hop.decode('ascii')


def build(config):
    """Existing owners supply independent pins. B1 contains no billing key material to carry forward."""
    _linux()
    need(type(config) is dict and set(config)==CONFIG,'FIELDS')
    smtp=_credentials(config)
    keyid='b2-test-01'
    private=dict(APP_MAIL_BILLING_CONTACT_EMAIL=config['contact'],MAIL_PASSWORD=smtp,
                 PAYMENT_BILLING_KEY_ACTIVE_KEY_ID=keyid,PAYMENT_BILLING_KEY_0_ID=keyid,
                 PAYMENT_BILLING_KEY_0_SECRET=secrets.token_hex(32),
                 JWT_SECRET=base64.b64encode(secrets.token_bytes(64)).decode('ascii'))
    pins={k:sha(v.encode()) for k,v in private.items() if k!='JWT_SECRET'}
    pins.update(config['toss_pins'],policy=config['policy_sha256'])
    auth={k:config[k] for k in renderer.AUTH-{'pins','nginx_sha256'}}
    auth.update(pins=pins,nginx_sha256=renderer.NGINX_SHA)
    candidate=renderer.Render(auth)
    candidate.policy.relay_policy(config['contact'],approved_contact_sha=config['contact_sha256'])
    candidate.site(tuple(_read(path,1024**2) for path in (service.SITE,service.HTTP,service.PROXY)))
    return auth,private


def _attrs(path):
    return os.listxattr(path,follow_symlinks=False)


def _stat(path,directory):
    info=path.lstat()
    need(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink==1,'TYPE')
    need((info.st_uid,info.st_gid)==host.USER and stat.S_IMODE(info.st_mode)==(0o700 if directory else 0o600)
         and not any(k.startswith('system.posix_acl') for k in _attrs(path))
         and path.resolve(strict=True)==path,'METADATA')
    return info


def _identity(s):
    return s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns


def _binding(root,mailbox):
    need(re.fullmatch('/var/lib/atstudio-online-trial/[a-f0-9]{32}/mailbox',mailbox),'BRIDGE')
    folder=root/'private'
    _stat(folder,True)
    owner=folder/'.continuity-owner'
    need(list(folder.iterdir())==[owner],'PRIVATE_INVENTORY')
    expected=(mailbox.removesuffix('mailbox')+'continuity\n'+str(root/'public')+'\n'+str(folder)+'\n').encode()
    info=_stat(owner,False)
    need(info.st_size==len(expected) and owner.read_bytes()==expected and
         _identity(info)==_identity(_stat(owner,False)),'CONTINUITY_OWNER')


def _scan(root,box,tick):
    host.trusted(root)
    _binding(root,box)
    tree={}
    def visit(p,relative):
        tick()
        need(len(tree)<50000 and len(relative.parts)<=24,'BOUNDS')
        directory=stat.S_ISDIR(p.lstat().st_mode)
        info=_stat(p,directory)
        need(info.st_dev==root.stat().st_dev and not os.path.ismount(p),'MOUNT')
        tree[relative]=(directory,_identity(info))
        if directory:
            for child in sorted(p.iterdir()):
                n=child.name
                need(n.isprintable() and not any(x in n for x in ('\\',':')) and not n.endswith((' ','.')),'NAME')
                visit(child,relative/n)
    visit(root/'public',Path('public'))
    return tree


def _metadata(info,digest):
    return dict(uid=host.USER[0],gid=host.USER[1],mode=0o600,sha256=digest,size=info[2],type='file')


def _check(tree,members):
    names={str(SOURCE/rel):identity for rel,(directory,identity) in tree.items() if not directory}
    need(type(members) is dict and len(members)==FILES and set(members)==set(names),'MEMBERS')
    total=0
    for name,identity in names.items():
        row=members[name]
        need(row==_metadata(identity,pin(row['sha256'])) and type(row['size']) is int
             and 0<row['size']<=MAX,'MANIFEST')
        total+=row['size']
    need(0<total<=MAX,'SIZE')
    return total


def _transfer(path,info,tick,out=None):
    need(_identity(_stat(path,False))==info and 0<info[2]<=MAX,'PRE_READ')
    h=hashlib.sha256()
    flags=os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0)
    with os.fdopen(os.open(path,flags),'rb') as stream:
        need(_identity(os.fstat(stream.fileno()))==info,'READ_PATH')
        count=0
        while part:=stream.read(CHUNK):
            tick()
            count+=len(part)
            need(count<=info[2],'GROWTH')
            h.update(part)
            if out is not None:
                need(out.write(part)==len(part),'WRITE')
        need(count==info[2] and _identity(os.fstat(stream.fileno()))==info,'CHANGED_FD')
    need(_identity(_stat(path,False))==info,'CHANGED')
    return h.hexdigest()


def _fast(service):
    need(service.fast_fence() is True,'WRITER')


def inventory(previous):
    """Read-only B1 comparison for private use only. Independent authority is still required."""
    _linux()
    tick=lambda:None
    tree=_scan(SOURCE,previous,tick)
    need(sum(info[2] for directory,info in tree.values() if not directory)<=MAX,'SIZE')
    result={str(SOURCE/r):_metadata(i,_transfer(SOURCE/r,i,tick)) for r,(d,i) in tree.items() if not d}
    _check(tree,result)
    need(tree==_scan(SOURCE,previous,tick),'SOURCE_DRIFT')
    return result


def _mkdir(path):
    path.mkdir(mode=0o700)
    os.chown(path,*host.USER,follow_symlinks=False)
    os.chmod(path,0o700)
    host.flush(path.parent)
    _stat(path,True)


def _write(path,origin,info,tick,digest):
    flags=os.O_EXCL|os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW
    with os.fdopen(os.open(path,flags,0o600),'wb') as file:
        need(_transfer(origin,info,tick,file)==digest,'COPY_HASH')
        file.flush()
        os.fchmod(file.fileno(),0o600)
        os.fchown(file.fileno(),*host.USER)
        os.fsync(file.fileno())
    host.flush(path.parent)
    _stat(path,False)


def _trees(service,expected,tick):
    need(service.fenced() is True and service.storage==service._identities(),'WRITER')
    a=service.a
    before=_scan(SOURCE,a['previous'],tick)
    total=_check(before,expected)
    after=_scan(TARGET,a['bridge'],tick)
    need(not {i[:2] for d,i in before.values()}.intersection(i[:2] for d,i in after.values()),'ALIASED')
    return before,after,total


def copy_media(service,expected):
    """Single claim. The owner retains incomplete copies for review after any failure."""
    _linux()
    tick=lambda:_fast(service)
    before,after,total=_trees(service,expected,tick)
    need(set(after)=={Path('public')} and shutil.disk_usage(TARGET).free>=total+4*1024**3,'DESTINATION')
    service.h.stamp('media-claim')
    for rel,(directory,info) in before.items():
        tick()
        if rel==Path('public'):
            continue
        name=TARGET/rel
        _stat(name.parent,True)
        if directory:
            _mkdir(name)
        else:
            _write(name,SOURCE/rel,info,tick,expected[str(SOURCE/rel)]['sha256'])
    _verify(service,expected,tick,before)
    service.h.stamp('media-verified')
    return True


def _verify(service,expected,tick,before=None):
    source,after,_=_trees(service,expected,tick)
    need((before is None or before==source) and set(source)==set(after),'TREE_DRIFT')
    _check(after,expected)
    for rel,(directory,info) in after.items():
        need(source[rel][0]==directory,'ENTRY_TYPE')
        if not directory:
            expected_sha=expected[str(SOURCE/rel)]['sha256']
            need(_transfer(TARGET/rel,info,tick)==expected_sha,'READBACK')
            if before is None:
                need(_transfer(SOURCE/rel,source[rel][1],tick)==expected_sha,'SOURCE_HASH')
    need(_trees(service,expected,tick)[:2]==(source,after),'DRIFT')
    return True


def verify_media(service,expected):
    _linux()
    return _verify(service,expected,lambda:_fast(service))


def _smtp():
    # No AUTH, envelope, billing request or submission.
    with socket.create_connection(('127.0.0.1',19125),timeout=2) as channel:
        with channel.makefile('rb') as reader:
            need(reader.readline(128)==b'220 localhost ATStudio\r\n','BANNER')
            channel.sendall(b'EHLO localhost\r\n')
            for line in (b'250-localhost',b'250-AUTH PLAIN',b'250 SIZE 32768'):
                need(reader.readline(128)==line+b'\r\n','EHLO')
            channel.sendall(b'QUIT\r\n')
            need(reader.readline(128)==b'221 Bye\r\n','QUIT')


def _http(tls,path):
    # Always connect to the numeric local address. Retain normal TLS chain and SNI verification.
    port=443 if tls else 18081
    with closing(http.client.HTTPConnection('127.0.0.1',port,timeout=3)) as conn:
        sock=socket.create_connection(('127.0.0.1',port),timeout=3)
        conn.sock=sock
        if tls:
            conn.sock=ssl.create_default_context().wrap_socket(sock,server_hostname=HOST)
        conn.request('GET',path,headers={'Host':HOST,'Connection':'close','Accept-Encoding':'identity'})
        with conn.getresponse() as response:
            raw=response.read(1024**2+1)
            need(len(raw)<=1024**2,'PROBE_SIZE')
            return response.status,response.headers,raw


def _json(tls,path):
    status,headers,raw=_http(tls,path)
    need(status==200 and headers.get('Content-Type','').lower().startswith('application/json'),'JSON')
    return json.loads(raw)


def _probe(probe):
    old=probe.startswith('previous-')
    name=probe.removeprefix('previous-')
    if name=='sender':
        _smtp()
        return
    tls=name=='nginx'
    if tls:
        status,headers,raw=_http(True,'/')
        if old:
            need(status==302 and headers.get('Location') in ('/tracks','https://'+HOST+'/tracks'),'B1_ROOT')
        else:
            need(status==200 and raw==_read(service.RELEASE+'/frontend/index.html',1024**2),'B2_ROOT')
            for kind in ('terms','privacy'):
                status,headers,raw=_http(True,'/trial/'+kind)
                need(status==200 and 'no-store' in headers.get('Cache-Control','')
                     and raw==_read(service.DOCUMENTS+'/'+kind+'.html',1024**2),'PUBLIC_POLICY')
    tracks=_json(tls,LIST)['dataList']
    need(type(tracks) is list and 0<len(tracks)<=20 and len({t['id'] for t in tracks})==len(tracks)
         and all(type(t['id']) is int and t['id']>0 for t in tracks),'CATALOG')
    if not old:
        capabilities=_json(tls,CAPS)['data']
        need(capabilities['passwordLoginEnabled'] is True and capabilities['testUsersEnabled'] is False
             and all(capabilities[k]==dict(enabled=True,deliveryMode='REMOTE_SMTP')
                     for k in ('emailVerification','passwordReset')),'CAPABILITIES')
        proof=json.loads(_read(service.CONFIG+'/approval.json',2*1024**2,0o440))
        expected=proof['manifest']['versions']
        docs=capabilities['signupPolicies']
        need(set(docs)==set(expected)=={'terms','privacy','marketing'},'POLICY_KEYS')
        for name,doc in docs.items():
            need(doc['version']==expected[name] and sha(doc['text'].encode())==expected[name].split('@')[1],
                 'POLICY_VERSION')


def health(probe):
    _linux()
    need(probe in ('sender','app','nginx','previous-sender','previous-app','previous-nginx'),'PROBE')
    deadline=time.monotonic()+(110 if probe.endswith('app') else 15)
    while True:
        try:
            _probe(probe)
            return True
        except (ConnectionRefusedError,TimeoutError,http.client.RemoteDisconnected):
            need(time.monotonic()<deadline,'NOT_READY')
            time.sleep(.5)
