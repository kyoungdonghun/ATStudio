"""WI080 operator. Commission a closed seven-date KST calendar after a local capture rehearsal."""
import datetime as dt
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import traceback

ROOT=Path('/usr/local/lib/atstudio-b2-evening')
STATE=Path('/var/lib/atstudio-b2-evening')
UNIT=Path('/etc/systemd/system')
NAME='atstudio-b2-evening'
TIMER=NAME+'.timer'
SERVICE=NAME+'.service'
COMMISSION=ROOT/'commission.json'


def need(ok):
    if not ok:
        raise ValueError('INSTALL')


def material(root):
    entries={}
    for rel in ('server_worker.py','server.py','classes/HistoryCrypto.class','pending.pin','public.der'):
        entries[rel]=root/rel
    for area in ('backup','b2_initial','b2_history','b2_cutover_host'):
        folder=root/'src'/area
        for file in folder.rglob('*.py'):
            name=file.relative_to(root).as_posix()
            if area=='b2_cutover_host' and file.name not in ('point_link.py','point_owner.py'):
                continue
            entries[name]=file
    need(15<=len(entries)<=48)
    out={}
    for name,file in entries.items():
        info=file.lstat()
        need(re.fullmatch('[a-zA-Z0-9_./-]+',name) and '..' not in name and file.resolve(strict=True)==file
             and stat.S_ISREG(info.st_mode) and info.st_uid==0 and info.st_nlink==1
             and not info.st_mode&0o022 and 0<info.st_size<=2097152)
        out[name]=file.read_bytes()
    return out


def units(w,record):
    need(len(record['ips'])==2)
    address=' '.join(ip+'/32' for ip in record['ips'])
    need(re.fullmatch('[ 0-9./]+',address))
    worker=f"""[Unit]
Description=ATStudio B2 seven evening recoverable captures
After=network-online.target atstudio.service atstudio-b2-db.service
RefuseManualStart=yes

[Service]
Type=exec
User=root
Group=root
ExecStart=/usr/bin/python3 -I -S -B {ROOT}/server.py
Restart=no
RuntimeMaxSec=1750
TimeoutStopSec=10
KillMode=control-group
UMask=0077
NoNewPrivileges=yes
LimitCORE=0
MemoryMax=1G
MemorySwapMax=0
CPUQuota=100%
TasksMax=128
Nice=10
IOWeight=25
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectControlGroups=yes
ProtectKernelModules=yes
ProtectKernelTunables=yes
RestrictSUIDSGID=yes
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6 AF_NETLINK
CapabilityBoundingSet=CAP_DAC_READ_SEARCH
SystemCallFilter=~ptrace process_vm_readv process_vm_writev
IPAddressDeny=any
IPAddressAllow=127.0.0.1/32 127.0.0.53/32 {address}
ReadWritePaths={STATE}/days {STATE}/history {STATE}/work {STATE}/receipts
"""
    rules=''.join('OnCalendar='+d+' 23:00:00 Asia/Seoul\n' for d in w.DAYS)
    timer=f"""[Unit]
Description=ATStudio B2 seven evenings KST
[Timer]
Unit={SERVICE}
AccuracySec=1s
Persistent=false
{rules}
[Install]
WantedBy=timers.target
"""
    return {SERVICE:worker.encode(),TIMER:timer.encode()}


def ctl(*args):
    result=subprocess.run(['/usr/bin/systemctl',*args],timeout=20,capture_output=True)
    need(result.returncode==0)
    return result.stdout.decode().strip()


def exclusive(file,data):
    fd=os.open(file,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as out:
        need(out.write(data)==len(data))
        out.flush()
        os.fchmod(fd,0o400)
        os.fsync(fd)
    need(file.read_bytes()==data)
    fd=os.open(file.parent,os.O_RDONLY|os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def worker(root):
    need(sys.platform=='linux' and sys.flags.isolated and sys.flags.no_site and not sys.flags.optimize
         and sys.flags.dont_write_bytecode and os.getuid()==os.geteuid()==0
         and Path(__file__)==root/'server.py')
    import resource
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    os.umask(0o077)
    sys.path.insert(0,str(root))
    w=importlib.import_module('server_worker')
    need(Path(w.__file__)==root/'server_worker.py' and w.STATE==STATE)
    return w


def identity(files):
    return {k:hashlib.sha256(v).hexdigest() for k,v in files.items()}


def report(exc):
    frames=traceback.extract_tb(exc.__traceback__)
    ident=' '.join(str(Path(t.filename).name)+':'+str(t.lineno) for t in frames[-7:])
    tag=str(exc)
    tag=tag if re.fullmatch('[A-Z0-9_]{2,48}',tag) else type(exc).__name__
    print('WI080 HOLD',tag,ident,getattr(exc,'errno',None),file=sys.stderr,flush=True)


def main(root,execute=False):
    try:
        return _main(root,execute)
    except BaseException as exc:
        report(exc)
        raise RuntimeError('WI080_HOLD') from None


def _main(root,execute):
    need(type(execute) is bool)
    files=material(root)
    w=worker(root)
    need(dt.datetime.now(w.KST).date()==w.FIRST and dt.datetime.now(w.KST).hour<22)
    for obj in (ROOT.parent,UNIT):
        w.backup.runtime.checked_path(obj,trusted=True)
    need(not os.path.lexists(ROOT))
    for unit in (SERVICE,TIMER):
        need(not os.path.lexists(UNIT/unit) and not os.path.lexists(UNIT/(unit+'.d'))
             and ctl('show','--value','-p','LoadState',unit)=='not-found')
    record,result=w.capture(root,False)
    rendered=units(w,record)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        paths=[]
        for unit,data in rendered.items():
            path=Path(tmp)/unit
            exclusive(path,data)
            paths.append(str(path))
        proc=subprocess.run(['/usr/bin/systemd-analyze','verify',*paths],timeout=25,capture_output=True)
        need(proc.returncode==0)
    need(material(root)==files)
    if not execute:
        return dict(stage='verified',**result)
    need(dt.datetime.now(w.KST).date()==w.FIRST and dt.datetime.now(w.KST).hour<22)
    for folder in (STATE,STATE/'tickets',STATE/'receipts'):
        w.backup.runtime.checked_path(folder,private=True)
        need(folder.is_dir())
    auth=w.authority()
    need(files['public.der'].hex()!=auth['ticket'])
    record.update(files=identity(files),units=identity(rendered),auth=w.sha(w.encode(auth)))
    for name in ('days','work','history'):
        (STATE/name).mkdir(mode=0o700)
    ROOT.mkdir(mode=0o700)
    for rel,data in files.items():
        (ROOT/rel).parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        exclusive(ROOT/rel,data)
    exclusive(COMMISSION,w.encode(record))
    need(material(ROOT)==files)
    for unit,data in rendered.items():
        exclusive(UNIT/unit,data)
    ctl('daemon-reload')
    for name in (SERVICE,TIMER):
        need(ctl('show','--value','-p','LoadState',name)=='loaded'
             and ctl('show','--value','-p','FragmentPath',name)==str(UNIT/name)
             and not ctl('show','--value','-p','DropInPaths',name)
             and ctl('show','--value','-p','ActiveState',name)=='inactive')
    ctl('enable','--now',TIMER)
    need(ctl('is-enabled',TIMER)=='enabled' and ctl('is-active',TIMER)=='active'
         and ctl('show','--value','-p','SubState',TIMER)=='waiting'
         and ctl('show','--value','-p','NextElapseUSecRealtime',TIMER))
    return dict(stage='installed',**result)


if __name__=='__main__':
    try:
        need(len(sys.argv)==1 and Path(__file__)==ROOT/'server.py')
        active=json.loads(COMMISSION.read_bytes())
        need(active['files']==identity(material(ROOT)))
        w=worker(ROOT)
        need(w.rootread(COMMISSION)==w.encode(active)
             and active['auth']==w.sha(w.encode(w.authority()))
             and active['units']==identity(units(w,active))
             and all(w.rootread(UNIT/k)==data for k,data in units(w,active).items()))
        w.daily(active)
        print('WI080 VERIFIED',flush=True)
    except BaseException as exc:
        report(exc)
        sys.exit(78)
