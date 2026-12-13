"""WI083. Single fixed, bounded request from nginx over an accepted Unix socket."""
import base64
from datetime import date, datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

STORE = Path('/var/lib/atstudio-b2-evening')
LEDGER = Path('/var/lib/atstudio-b2-authority/exclusions.v1')
POLICY = 'ats-b2e-20261213'
PREFIX = '/.well-known/atstudio-backup-pilot/'+POLICY+'/'
PROBE = ('ATSMON2 '+POLICY+'\n').encode()
KST = timezone(timedelta(hours=9))
DAYS = tuple(str(date(2026,12,13)+timedelta(days=i)) for i in range(7))
REPORTS = {day+'.json':day for day in DAYS}
NAMES = ('probe','status','ticket',*REPORTS)


class Hold(Exception):
    pass


def need(ok):
    if not ok:
        raise Hold()


def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def decode(raw):
    data = json.loads(raw)
    need(type(data) is dict and canonical(data)==raw)
    return data


def hex64(val):
    return type(val) is str and re.fullmatch('[a-f0-9]{64}',val)


def auth(raw):
    data = decode(raw)
    need(set(data)=={'policy','ticket','receipt','status','password'} and data['policy']==POLICY
         and re.fullmatch('302a300506032b6570032100[a-f0-9]{64}',data['ticket'])
         and re.fullmatch('[A-Za-z0-9_-]{43}',data['password']) and hex64(data['status'])
         and hex64(data['receipt']) and data['status']!=data['receipt'])
    return data


def credential(keys):
    return 'Basic '+base64.b64encode((POLICY+':'+keys['password']).encode()).decode()


def private(path,limit=4096):
    owner = (999,988) if path==LEDGER else (0,0)
    st = path.lstat()
    need(path.resolve(strict=True)==path and stat.S_ISREG(st.st_mode) and st.st_nlink==1
         and (st.st_uid,st.st_gid)==owner and stat.S_IMODE(st.st_mode)==0o600 and 0<st.st_size<=limit)
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        if path==LEDGER:
            import fcntl
            fcntl.lockf(f,fcntl.LOCK_SH|fcntl.LOCK_NB)
        need(os.path.samestat(st,os.fstat(f.fileno())))
        raw = f.read(limit+1)
    after = path.lstat()
    need(len(raw)==st.st_size and os.path.samestat(st,after) and st.st_ctime_ns==after.st_ctime_ns)
    return raw


def head():
    raw = private(LEDGER,1024**2)
    lines = raw.splitlines()
    need(2<=len(lines)<=4097 and lines[0]==b'ATSTUDIO-B2-EXCLUSIONS-V1'
         and raw==b'\n'.join(lines)+b'\n')
    prior = b'0'*64
    seen = set()
    for i,line in enumerate(lines[1:]):
        token,_,tail = line.partition(b' ')
        need(re.fullmatch((b'' if i else b'PILOT:')+b'[a-f0-9]{64}',token) and token not in seen)
        seen.add(token)
        prior = hashlib.sha256(prior+b':'+token).hexdigest().encode()
        need(prior==tail)
    return hashlib.sha256(raw).hexdigest()


def verify(key,msg,sig):
    need(len(key)==44 and len(sig)==64 and 0<len(msg)<=2048)
    # All inputs are public. Temporary descriptors avoid switchable filename inputs.
    fds = []
    try:
        for body in (key,msg,sig):
            fd = os.memfd_create('wi083')
            fds.append(fd)
            need(os.write(fd,body)==len(body))
            os.lseek(fd,0,0)
        pub,data,signature = ('/proc/self/fd/'+str(fd) for fd in fds)
        proc = subprocess.run(['/usr/bin/openssl','pkeyutl','-verify','-pubin','-rawin','-keyform',
                               'DER','-inkey',pub,'-in',data,'-sigfile',signature],pass_fds=tuple(fds),
                              timeout=3,env=dict(PATH='/usr/bin:/bin',LANG='C',OPENSSL_CONF='/dev/null'),
                              stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        need(proc.returncode==0)
    finally:
        for fd in fds:
            os.close(fd)


def _mac(data,keys):
    return hmac.new(bytes.fromhex(keys[data['kind']]),canonical(data),'sha256').hexdigest()


def ticket(raw,day,keys,clock):
    obj = decode(raw)
    data = obj['data']
    need(set(obj)=={'data','signature'} and re.fullmatch('[a-f0-9]{128}',obj['signature'])
         and type(data) is dict and set(data)=={'kind','policy','at','nonce','head','day'}
         and data['policy']==POLICY and data['kind']=='ticket' and data['day']==day and hex64(data['nonce'])
         and type(data['at']) is int and data['head']==head())
    start = int(datetime.fromisoformat(day).replace(hour=22,minute=51,tzinfo=KST).timestamp())
    end = start + 9*60
    entered = clock()
    need(start<=data['at']<end and start<=entered<end and -5<=entered-data['at']<30)
    verify(bytes.fromhex(keys['ticket']),canonical(data),bytes.fromhex(obj['signature']))
    path = STORE/'tickets'/(day+'.json')
    need(head()==data['head'] and entered<=clock()<min(end,data['at']+30))
    with path.open('xb') as f:
        need(f.write(raw)==len(raw))
        f.flush()
        os.fsync(f.fileno())
    fd = os.open(path.parent,os.O_DIRECTORY|os.O_NOFOLLOW|os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    need(private(path)==raw and entered<=clock()<end)
    return 201,raw


def receipt(name,keys,now):
    day = REPORTS[name]
    start = int(datetime.fromisoformat(day).replace(hour=23,tzinfo=KST).timestamp())
    if now<start+1800:
        return 404,b''
    try:
        raw = private(STORE/'receipts'/name)
    except FileNotFoundError:
        return 404,b''
    obj = decode(raw)
    data = obj['data']
    need(set(obj)=={'data','mac'} and hex64(obj['mac']) and type(data) is dict
         and set(data)=={'policy','kind','day','at','head','outcome','point','bytes','ticket'}
         and data['kind']=='receipt' and data['policy']==POLICY and data['day']==day
         and hex64(data['ticket']) and hex64(data['point']) and hex64(data['head'])
         and type(data['at']) is int and start<=data['at']<=start+1800
         and data['outcome'] in ('OK','FAIL') and type(data['bytes']) is int and 0<=data['bytes']<=12000000000
         and hmac.compare_digest(obj['mac'],_mac(data,keys)))
    return 200,raw


def handle(stream,keys,clock=time.time):
    line = stream.readline(256)
    need(line.endswith(b' HTTP/1.0\r\n') and len(line)<256)
    method,path,version = line.decode('ascii').split(' ')
    name = path[len(PREFIX):]
    need(method in ('GET','PUT') and path==PREFIX+name and name in NAMES and (method=='PUT')==(name=='ticket'))
    headers = {}
    for _ in range(9):
        line = stream.readline(512)
        if line==b'\r\n':
            break
        need(line.endswith(b'\r\n') and len(line)<512)
        key,val = line[:-2].decode('ascii').split(': ',1)
        key = key.lower()
        need(key in ('host','connection','content-length','content-type','authorization','x-at-nonce')
             and key not in headers and val.isprintable())
        headers[key] = val
    else:
        raise Hold()
    need(headers.get('host')=='atmusic.co.kr' and headers.get('connection')=='close'
         and hmac.compare_digest(headers.get('authorization',''),credential(keys)))
    now = int(clock())
    day = datetime.fromtimestamp(now,KST).date().isoformat()
    if name=='ticket':
        need(day in DAYS and headers.get('content-type')=='application/json'
             and re.fullmatch('[1-9][0-9]{0,3}',headers.get('content-length','')) and 'x-at-nonce' not in headers)
        size = int(headers['content-length'])
        need(size<=4096)
        body = stream.read(size)
        need(len(body)==size)
        return ticket(body,day,keys,clock)
    need(headers.get('content-length','0')=='0' and DAYS[0]<=day<='2027-01-12')
    if name=='probe':
        return 200,PROBE
    if name=='status':
        nonce = headers.get('x-at-nonce')
        need(day in DAYS and hex64(nonce))
        data = dict(policy=POLICY,kind='status',at=now,head=head(),nonce=nonce,day=day)
        return 200,canonical(dict(data=data,mac=_mac(data,keys)))
    return receipt(name,keys,now)


def serve():
    try:
        need(sys.platform=='linux' and os.getuid()==os.geteuid()==0 and sys.flags.no_site
             and sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize)
        os.umask(0o077)
        code,data = handle(sys.stdin.buffer,auth(private(STORE/'auth.json')))
    except Exception:
        code,data = 403,b''
    reason = {200:'OK',201:'Created',403:'Forbidden',404:'Not Found'}[code]
    headers = (f'HTTP/1.0 {code} {reason}\r\nContent-Length: {len(data)}\r\n'
               'Connection: close\r\nContent-Type: application/octet-stream\r\n\r\n')
    sys.stdout.buffer.write(headers.encode()+data)
    sys.stdout.buffer.flush()


if __name__=='__main__':
    serve()
