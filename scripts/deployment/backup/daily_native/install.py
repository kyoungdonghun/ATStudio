"""Linux operator actions for the specific seven-night pilot. Never runs capture in stage/arm."""
import base64
import grp
import hashlib
import io
import ipaddress
import json
import os
import re
import socket
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

NAME="ats-pilot-20261205"
ROOT=Path("/var/lib/atstudio-backup")/NAME
LIB=Path("/usr/local/lib/atstudio-backup")/NAME
VAULT=Path("/etc/atstudio/backup-daily")
PUBLIC=Path("/var/lib/atstudio-daily-receipts")/NAME
SITE=Path("/etc/atstudio/nginx/active-site.conf")
NGCONF="/etc/atstudio/nginx/nginx.conf"
UNITS=Path("/etc/systemd/system")
WORKER="atstudio-daily-backup.service"
CONTROL="atstudio-daily-control.service"
WATCH="atstudio-daily-cache.service"
TIMER="atstudio-daily-backup.timer"
UNAMES=(WORKER,WATCH,TIMER)


def need(ok,code):
    if not ok:raise RuntimeError(code)


def command(args):
    res=subprocess.run(args,capture_output=True,timeout=90)
    need(res.returncode==0,"COMMAND_"+Path(args[0]).name)
    return res.stdout.decode().strip()


def prop(unit,key):
    return command(["systemctl","show",unit,"-p",key,"--value"])


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file(path,data,mode=0o600,gid=0):
    # Idempotent staging never overwrites divergent material.
    if not path.exists():
        with path.open("xb") as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        os.chown(path,0,gid);os.chmod(path,mode)
    v=path.lstat()
    need(stat.S_ISREG(v.st_mode) and v.st_uid==0 and v.st_gid==gid and stat.S_IMODE(v.st_mode)==mode
         and path.read_bytes()==data,"EXISTING_CONTENT_"+path.name)


def directory(path,mode=0o700,gid=0):
    if not path.exists():
        path.mkdir(mode=mode);os.chown(path,0,gid);os.chmod(path,mode)
    v=path.lstat()
    need(stat.S_ISDIR(v.st_mode) and not path.is_symlink() and v.st_uid==0 and stat.S_IMODE(v.st_mode)==mode and v.st_gid==gid,"DIRECTORY_"+path.name)


def atomic(path,data):
    p=path.with_name(path.name+".new-"+NAME)
    file(p,data,0o644)
    os.replace(p,path)


def old_config():
    old=Path("/var/lib/atstudio-backup/wi009-pilot-20261203")
    marker=json.loads((old/"capture.entered").read_bytes())
    opts=[p for p in old.glob("inputs-*/online-v2.json") if digest(p.read_bytes())==marker["config_sha256"]]
    need(len(opts)==1 and marker["run"]=="d00f37964a464153aa98007f067dc009","ORIGINAL_CONFIG")
    c=json.loads(opts[0].read_bytes())
    saved=json.loads((Path(c["state_dir"])/"live-service-ledger"/("attempt-"+marker["run"])/"before.json").read_bytes())
    return c,saved


def units(code,c,saved,scope):
    sources=scope.split()
    need(all(ipaddress.ip_network(s).prefixlen in (32,128) for s in sources),"IP_SCOPE")
    masks=[s for v in saved.values() for s in (f"/proc/{v['pid']}/mem",f"/proc/{v['pid']}/task")]
    area=[ROOT/n for n in ("work_dir","temp_dir","cache_dir","inputs","preflight")]
    area.extend((Path(c["state_dir"]),Path(c["online"]["bridge_dir"]),Path(c["lock_file"]),PUBLIC))
    common=["NoNewPrivileges=yes","ProtectSystem=strict","ProtectHome=yes","PrivateTmp=yes","MemorySwapMax=0","Restart=no","KillMode=control-group","UMask=0077"]
    runner=["Description=ATStudio private daily online backup","Wants="+WATCH,"[Service]","Type=exec",*common,"User=root","Group=root",
       "RuntimeDirectory=atstudio-daily-worker","RuntimeDirectoryMode=0755","RuntimeMaxSec=1800","TimeoutStopSec=5","MemoryHigh=768M","MemoryMax=1G","TasksMax=128","CPUQuota=100%","Nice=10","IOWeight=25","IOSchedulingClass=best-effort","IOSchedulingPriority=7","LimitCORE=0","Delegate=no","ProtectControlGroups=yes",
       "CapabilityBoundingSet=CAP_CHOWN CAP_DAC_OVERRIDE CAP_DAC_READ_SEARCH CAP_FOWNER","SystemCallFilter=~ptrace process_vm_readv process_vm_writev","SystemCallErrorNumber=EPERM",
       "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6","IPAddressDeny=any","IPAddressAllow="+scope,"InaccessiblePaths="+" ".join(masks),"ReadWritePaths="+" ".join(map(str,area)),
       "Environment=GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1","ExecStart=/usr/bin/python3 -s -B "+str(code/"daily_job.py")]
    blocked=["/etc/atstudio","/opt/atstudio","/srv/atstudio","/var/lib/atstudio","/var/lib/atstudio-online-trial","/var/lib/atstudio-backup","/var/lib/mysql",
             *[c[k] for k in ("aws_credentials_file","password_file","mysql_defaults_file","public_root","private_root","state_dir")]]
    cache=["Description=ATStudio single cgroup cache observer","After="+WORKER,"RefuseManualStart=yes","[Service]","Type=exec",*common,"DynamicUser=yes","PrivateDevices=yes","PrivateNetwork=yes","ProtectProc=invisible","ProtectControlGroups=yes","IPAddressDeny=any","RestrictAddressFamilies=AF_UNIX",
       "RuntimeMaxSec=1810","TimeoutStopSec=5","MemoryHigh=48M","MemoryMax=96M","CPUQuota=15%","TasksMax=16","CapabilityBoundingSet=",
       "RuntimeDirectory=atstudio-daily-cache","RuntimeDirectoryMode=0700","RuntimeDirectoryPreserve=yes","InaccessiblePaths="+" ".join("-"+s for s in sorted(set(blocked))),
       "OpenFile=/sys/fs/cgroup/system.slice/"+WORKER+"/memory.reclaim:cache-reclaim","ExecStart=/usr/bin/python3 -s -B "+str(code/"daily_watch.py")]
    timer=["Description=Seven ATStudio pilot backups at 03:00 Korea time","[Timer]","Unit="+WORKER,"Persistent=false","AccuracySec=1s",
           *["OnCalendar=2026-12-"+str(i).zfill(2)+" 03:00:00 Asia/Seoul" for i in range(5,12)],"[Install]","WantedBy=timers.target"]
    return {k:("[Unit]\n"+"\n".join(v)+"\n").encode() for k,v in zip(UNAMES,(runner,cache,timer))}


def approved_address(value):
    addr=ipaddress.IPv4Address(value)
    need(addr.is_global and not addr.is_multicast and str(addr)==value,"PC_IPV4")
    return str(addr)


def stage(bundle,auth,client_ip,approved_peer):
    os.umask(0o077)
    need(not (ROOT/"armed.json").exists(),"ARMED")
    need(client_ip==approved_address(approved_peer),"PC_IP_CHANGED")
    directory(ROOT)
    file(ROOT/"monitor-ipv4",approved_peer.encode("ascii"))
    for p in ("work_dir","temp_dir","cache_dir","inputs","preflight"):
        directory(ROOT/p)
    if not LIB.parent.exists():directory(LIB.parent,0o755)
    if not LIB.exists():directory(LIB,0o755)
    code=LIB/digest(bundle);directory(code,0o755)
    directory(ROOT/"preflight"/code.name)
    z=zipfile.ZipFile(io.BytesIO(bundle))
    names=z.namelist()
    need(len(names)==len(set(names))<=55 and all(re.fullmatch("[a-zA-Z0-9_-]+\\.(py|json|md)",n) for n in names),"PACKAGE_NAMES")
    for name in names:
        file(code/name,z.read(name),0o555 if name=="online_capture.py" else 0o444)
    ww=grp.getgrnam("www-data").gr_gid
    directory(VAULT,0o750,ww)
    file(VAULT/"hmac.key",bytes.fromhex(auth["hmac_key_hex"]))
    need(len((VAULT/"hmac.key").read_bytes())==32 and auth["basic_username"]=="atstudio-monitor"
         and re.fullmatch("[A-Za-z0-9_-]{40,64}",auth["basic_password"]),"MONITOR_ENROLLMENT")
    verifier=base64.b64encode(hashlib.sha1(auth["basic_password"].encode()).digest()).decode()

    directory(PUBLIC.parent,0o750,ww)
    file(PUBLIC.parent/"http.passwd",("atstudio-monitor:{SHA}"+verifier+"\n").encode(),0o640,ww)
    directory(PUBLIC,0o2750,ww)
    file(PUBLIC/"probe",b"ATSMON1\n",0o640,ww)
    c,saved=old_config()
    # Persist the original privileged source observation, only after checking it
    # against the independently archived WI010 recovery manifest.
    att=Path(c["state_dir"])/"live-service-ledger"/("attempt-d00f37964a464153aa98007f067dc009")
    expected=digest((att/"before.json").read_bytes())
    archive=[p for p in att.parent.rglob("manifest.json") if "before" in p.parts]
    need(any(json.loads(p.read_bytes()).get("immutable",{}).get(str(att/"before.json"),{}).get("sha256")==expected for p in archive),"UNBOUND_SOURCE_BASELINE")
    baseline=dict(version=1,machine_sha256=c["online"]["machine_sha256"],boot_sha256=c["online"]["boot_sha256"],services=saved)
    sys.path.insert(0,str(code))
    import backup_protocol
    file(ROOT/"source-baseline.json",backup_protocol.encoded(baseline))
    state=Path(c["state_dir"])/"online-scheduled-ledger";directory(state)
    ips={ipaddress.ip_address(v[4][0]) for v in socket.getaddrinfo("kridc.object.iwinv.kr",443)}
    dns={ipaddress.ip_address(x.split()[1]) for x in Path("/etc/resolv.conf").read_text().splitlines() if x.startswith("nameserver ")}
    need(dns and all(x.is_loopback for x in dns) and 1<=len(ips)<=4,"DAILY_EGRESS")
    scope=" ".join(sorted(str(v)+"/"+str(v.max_prefixlen) for v in dns|ips))
    rows=units(code,c,saved,scope)
    # A replacement before arm is restricted to the same local staging owner.
    stage_record=ROOT/"unit-pins.json"
    prior=json.loads(stage_record.read_bytes()) if stage_record.exists() else {}
    for n,data in rows.items():
        path=UNITS/n
        if path.exists() and path.read_bytes()!=data:
            need(prior.get(n)==digest(path.read_bytes()) and prop(WORKER,"ActiveState") not in ("active","activating") and
                 prop(TIMER,"ActiveState") not in ("active","activating"),"UNIT_CUSTODY_CHANGED")
            atomic(path,data)
        else:file(path,data,0o644)
    pins={n:digest(data) for n,data in rows.items()}
    record=ROOT/"unit-pins.next";file(record,backup_protocol.encoded(pins));os.replace(record,stage_record)
    command(["systemd-analyze","verify",*(str(UNITS/n) for n in UNAMES)])
    command(["systemctl","daemon-reload"])
    current=ROOT/"active-stage.next";file(current,code.name.encode());os.replace(current,ROOT/"active-stage")
    obsolete=UNITS/CONTROL
    if obsolete.exists():
        prev=obsolete.read_bytes()
        need(digest(prev)=="86e095f3976357ad910e14108694c3944a35f3282a7e939b78e70fc9e5a978dc" and not prop(CONTROL,"WantedBy") and not prop(CONTROL,"TriggeredBy") and prop(CONTROL,"ActiveState") in ("failed","inactive"),"OBSOLETE_UNIT_CUSTODY")
        file(ROOT/"superseded-control.unit",prev);obsolete.unlink();command(["systemctl","daemon-reload"])
    old_verifier=VAULT/"http.passwd"
    if old_verifier.exists():
        need(old_verifier.is_file() and not old_verifier.is_symlink() and old_verifier.read_bytes()==(PUBLIC.parent/"http.passwd").read_bytes(),"OLD_VERIFIER")
        old_verifier.unlink()
    print("DAILY_UNITS_STAGED",flush=True)


def configure_https():
    source=ROOT/"monitor-ipv4"
    need(source.resolve()==source and source.is_file() and source.stat().st_uid==0
         and not source.stat().st_mode&0o077,"MONITOR_SOURCE_CUSTODY")
    approved_peer=approved_address(source.read_text(encoding="ascii"))
    root=ROOT/"web";directory(root)
    original=root/"original.conf";updated=root/"applied.conf"
    current=SITE.read_bytes()
    old_verified=updated.exists() and current==updated.read_bytes()
    if original.exists():need(old_verified or original.read_bytes()==current,"SITE_CHANGED")
    else:file(original,current)
    template=original.read_bytes()
    anchor=b"    location = / { return 302 /tracks; }"
    need(template.count(anchor)==1,"SITE_CATALOG_ANCHOR")
    # Exact URL matches exclude directory indexes, extra dates and neighboring routes.
    routes=[]
    for n in ["probe",*["2026-12-"+str(i).zfill(2)+".json" for i in range(5,12)]]:
        routes+=["    location = /.well-known/atstudio-backup-pilot/"+NAME+"/"+n+" {",
             "        limit_except GET { deny all; }","        satisfy all;","        allow "+approved_peer+";","        deny all;",
             '        auth_basic "ATStudio backup monitor";',"        auth_basic_user_file "+str(PUBLIC.parent/"http.passwd")+";",
             '        add_header Cache-Control "private, no-store" always;',"        default_type application/octet-stream;",
             "        alias "+str(PUBLIC/n)+";","    }"]
    result=template.replace(anchor,("\n".join(routes)+"\n").encode()+anchor)
    if current==result:return
    if updated.exists():
        need(old_verified,"OLD_ROUTE_DRIFT");file(root/("previous-"+digest(current)+".conf"),current)
        updated.unlink()
    file(updated,result)
    atomic(SITE,result)
    try:
        command(["/usr/sbin/nginx","-t","-c",NGCONF])
        command(["systemctl","reload","nginx"])
    except Exception:
        atomic(SITE,current);command(["/usr/sbin/nginx","-t","-c",NGCONF])
        command(["systemctl","reload","nginx"]);raise


def main():
    mode=sys.argv[1];os.umask(0o077)
    if mode=="stage":
        payload=json.loads(sys.stdin.buffer.read(1_800_000));archive=base64.b64decode(payload["package"],validate=True)
        need(digest(archive)==sys.argv[2],"PACKAGE_DIGEST")
        stage(archive,payload["enrollment"],sys.argv[3],payload["approved_peer"]);return
    need(mode in ("probe","https","arm","disable","status","diagnose"),"OPERATION")
    if mode=="diagnose":
        for unit in (WORKER,WATCH):
            print(unit,prop(unit,"ActiveState"),prop(unit,"Result"),prop(unit,"ExecMainStatus"))
            latest=subprocess.run(["journalctl","-b","-u",unit,"--no-pager","-o","cat","-n","14"],capture_output=True)
            for line in latest.stdout.decode(errors="replace").splitlines():
                if re.match(r"^(DAILY_|RuntimeError: DAILY_|AssertionError|PermissionError|OSError:|FileNotFoundError:|NameError:|ModuleNotFoundError:)",line):
                    print(line[:200])
        return
    if mode=="probe":
        need(not (ROOT/"armed.json").exists() and prop(TIMER,"ActiveState")=="inactive","ARMED")
        command(["systemctl","start","--no-block",WORKER])
        import time
        for _ in range(50):
            invocation=prop(WORKER,"InvocationID")
            r=subprocess.run(["/usr/sbin/bpftool","-j","cgroup","show","/sys/fs/cgroup/system.slice/"+WORKER,"effective"],capture_output=True)
            ps=json.loads(r.stdout or b"[]") if r.returncode==0 else []
            kinds={x["attach_type"] for x in ps}
            if re.fullmatch("[a-f0-9]{32}",invocation) and {"cgroup_inet_ingress","cgroup_inet_egress"}<=kinds and all(x.get("name") in {"sd_fw_ingress","sd_fw_egress"} for x in ps):
                file(ROOT/("probe-bpf-"+invocation+".json"),json.dumps(dict(unit_sha256=digest((UNITS/WORKER).read_bytes()),types=sorted(kinds)),sort_keys=True).encode())
                print("DAILY_BPF_VERIFIED",flush=True);return
            time.sleep(.1)
        raise RuntimeError("NATIVE_BPF_UNVERIFIED")
    if mode=="https":configure_https();return
    if mode=="disable":
        command(["systemctl","disable","--now",TIMER]);return
    if mode=="arm":
        preflight=ROOT/"preflight"/(ROOT/"active-stage").read_text()
        policy=json.loads((preflight/"policy.json").read_bytes());v=json.loads((preflight/"commissioned.json").read_bytes())
        import datetime as dt
        need(dt.datetime.now(dt.timezone.utc) < dt.datetime.fromisoformat(policy["not_before"]),"FIRST_WINDOW_PASSED")
        need(digest((preflight/"policy.json").read_bytes())==v["policy_sha256"] and prop(WORKER,"ActiveState")=="inactive" and prop(WORKER,"Result")=="success","PREFLIGHT_INCOMPLETE")
        need(all(digest((UNITS/n).read_bytes())==d for n,d in json.loads((ROOT/"unit-pins.json").read_bytes()).items()),"UNIT_DRIFT")
        need(SITE.read_bytes()==(ROOT/"web/applied.conf").read_bytes(),"RECEIPT_ROUTE_MISSING")
        need(json.loads((ROOT/("probe-bpf-"+(preflight/"invocation").read_text()+".json")).read_bytes())["unit_sha256"]==digest((UNITS/WORKER).read_bytes()),"BPF_UNIT_DRIFT")
        for n in ("policy.json","commissioned.json","storage-baseline.json"):
            file(ROOT/n,(preflight/n).read_bytes())
        file(ROOT/"armed.json",(ROOT/"commissioned.json").read_bytes())
        command(["systemctl","enable","--now",TIMER])
    print("scheduled",prop(TIMER,"ActiveState"),prop(TIMER,"NextElapseUSecRealtime"),"worker",prop(WORKER,"ActiveState"),prop(WORKER,"Result"),"watch",prop(WATCH,"ActiveState"),
          "native-preflight",(ROOT/"preflight"/(ROOT/"active-stage").read_text()/"commissioned.json").exists(),"armed",(ROOT/"armed.json").exists())


if __name__=="__main__":
    try:main()
    except Exception as exc:
        import traceback
        row=traceback.extract_tb(exc.__traceback__)[-1]
        print("DAILY_INSTALL_STOP",str(exc)[:95] if isinstance(exc,RuntimeError) else type(exc).__name__,Path(row.filename).name,row.lineno)
        raise SystemExit(2)
