"""Receive only the bounded WI009 code bundle and start the pinned scope."""
from pathlib import Path
import hashlib
import io
import ipaddress
import json
import os
import re
import socket
import subprocess
import sys
import time
import zipfile

base=Path("/var/lib/atstudio-backup/wi009-pilot-20261203")
act,digest=sys.argv[1:]
assert act in ("preflight","execute","status") and re.fullmatch("[0-9a-f]{64}",digest)
code=base/("code-"+digest)
os.umask(0o077)
if act=="status":
    print("entered",(base/"capture.entered").is_file(),flush=True)
    raise SystemExit(0)
assert not (base/"capture.entered").exists()
if act=="preflight":
    data=sys.stdin.buffer.read(800001)
    assert 0<len(data)<=800000 and hashlib.sha256(data).hexdigest()==digest
    base.mkdir(mode=0o700,parents=True,exist_ok=True)
    for p in [base,*base.parents]:
        assert not p.is_symlink() and p.stat().st_uid==0 and not p.stat().st_mode&0o022
    for n in ("evidence","work_dir","cache_dir","temp_dir"):
        (base/n).mkdir(exist_ok=True,mode=0o700)
    link=base/"bound-release";release=Path("/opt/atstudio/releases/20261123-b1-library")
    if not link.is_symlink():link.symlink_to(release)
    assert link.resolve(strict=True)==release
    z=zipfile.ZipFile(io.BytesIO(data));names=z.namelist();assert len(names)==len(set(names)) and all(re.fullmatch(r"[a-z0-9_-]+\.(?:json|py|md)",n) for n in names)
    code.mkdir(mode=0o700,exist_ok=True)
    for n in names:
        raw=z.read(n);q=code/n
        if not q.is_file():
            with q.open("xb") as f:f.write(raw)
            q.chmod(0o500 if n.endswith(".py") else 0o400)
        assert q.read_bytes()==raw
    p=subprocess.run(["/usr/bin/python3","-s","-B",str(code/"prepare.py"),"--prepare-only"])
    if p.returncode==0:(code/".ready").touch(mode=0o400)
    raise SystemExit(p.returncode)
assert act=="execute" and (code/".ready").is_file()
hist=Path("/var/lib/atstudio-online-trial/c6c509b3d6ed48c09d772e48389a2667/inputs/online-v2.json");c=json.loads(hist.read_bytes())
unit="atstudio-backup-wi009.service"
def pid(u):return int(subprocess.check_output(["systemctl","show",u,"-p","MainPID","--value"],text=True).strip())
app,db=pid("atstudio.service"),pid("atstudio-db.service")
assert min(app,db)>1
args=Path(f"/proc/{app}/cmdline").read_bytes().decode().split("\0");bridge=Path(next(x.split("=",1)[1] for x in args if x.startswith("--app.storage.capture-control-path=")))
assert bridge.name=="mailbox" and bridge.is_dir() and bridge.parent==Path(c["state_dir"]).parent
mask=[s for p in (app,db) for s in (f"/proc/{p}/mem",f"/proc/{p}/task")]
allowed={ipaddress.ip_address(v[4][0]) for v in socket.getaddrinfo("kridc.object.iwinv.kr",443)}
resolvers=[ipaddress.ip_address(x.split()[1]) for x in Path("/etc/resolv.conf").read_text().splitlines() if x.startswith("nameserver ")]
assert resolvers and all(x.is_loopback for x in resolvers) and 1<=len(allowed)<=4
ips=sorted(str(v)+"/"+str(v.max_prefixlen) for v in set(resolvers)|allowed)
props=["Type=exec","User=root","Group=root","NoNewPrivileges=yes","ProtectControlGroups=yes","ProtectSystem=strict","ProtectHome=yes","PrivateTmp=yes","Restart=no","Delegate=no","KillMode=control-group","RuntimeMaxSec=1800","TimeoutStopSec=5","MemoryHigh=768M","MemoryMax=1G","MemorySwapMax=0","TasksMax=128","CPUQuota=100%","Nice=10","IOWeight=25","IOSchedulingClass=best-effort","IOSchedulingPriority=7","LimitCORE=0","UMask=0077","IPAddressDeny=any","IPAddressAllow="+" ".join(ips),"RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6","CapabilityBoundingSet=CAP_CHOWN CAP_DAC_OVERRIDE CAP_DAC_READ_SEARCH CAP_FOWNER CAP_SYS_PTRACE","SystemCallFilter=~ptrace process_vm_readv process_vm_writev","SystemCallErrorNumber=EPERM","InaccessiblePaths="+" ".join(mask),"ReadWritePaths="+" ".join(map(str,(base,Path(c["state_dir"]),bridge,Path(c["lock_file"]).parent))),"ReadOnlyPaths="+str(code),"Environment=GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1 WI009_START_MONOTONIC="+str(time.monotonic())]
# One elevated service activation only across all retryable native read-only preflights.
(base/"helper.started").touch(mode=0o400,exist_ok=False)
p=subprocess.run(["systemd-run","--unit="+unit,*["--property="+s for s in props],"--","/usr/bin/python3","-s","-B",str(code/"prepare.py"),"--execute"])
if p.returncode==0:
    import datetime
    for i in range(12):
        invoke=subprocess.check_output(["systemctl","show",unit,"--property=InvocationID","--value"],text=True).strip()
        cg=subprocess.check_output(["systemctl","show",unit,"--property=ControlGroup","--value"],text=True).strip()
        if cg=="/system.slice/"+unit and re.fullmatch(r"[a-f0-9]{32}",invoke):
            rr=subprocess.run(["/usr/sbin/bpftool","-j","cgroup","show","/sys/fs/cgroup"+cg,"effective"],capture_output=True)
            if rr.returncode==0 and rr.stdout.strip().startswith(b'['):
                attach={str(i["attach_type"]) for i in json.loads(rr.stdout)}
                ingress=bool(attach & {"ingress","cgroup_inet_ingress"});egress=bool(attach & {"egress","cgroup_inet_egress"})
                if ingress and egress:
                    with (base/("egress-"+invoke+".json")).open("x") as f:json.dump({"ingress":True,"egress":True},f)
                    print("HELPER_EFFECTIVE_BPF",flush=True);break
        time.sleep(0.25)
raise SystemExit(p.returncode)
