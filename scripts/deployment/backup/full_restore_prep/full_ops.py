"""Native supervisor for one pinned full restore, outside the disposable workload slice."""
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_ops as ops
import plan

need=ops.need
VOLUME=32*ops.GIB


def write(path,body,mode=0o444):
    if isinstance(body,str):body=body.encode()
    ops.owner_file(path,body);path.chmod(mode)


def prerequisites():
    details,sources=ops.admission()
    plan.allowed_time(plan.datetime.now(plan.timezone.utc))
    need(details["disk_free"]>=VOLUME+2*ops.GIB+max(10*ops.GIB,details["disk_total"]//5)
         and details["inodes_free"]>=8000,"FULL_DISK_BUDGET")
    return details,sources


def region(base,lab,trial):
    scope=lab/"reader-os"
    scope.mkdir(0o755);scope.chmod(0o755)
    for s in ("dev","proc","sys","tmp","root","run","operator","lab","etc/ssl/certs","usr/bin","usr/lib64",
              "usr/lib/x86_64-linux-gnu","usr/lib/python3.12",str(base).lstrip("/")):
        (scope/s).mkdir(parents=True,exist_ok=True)
    for p in [q for q in scope.rglob("*") if q.is_dir()]:
        p.chmod(0o755)
    for n,dest in (("bin","usr/bin"),("lib","usr/lib"),("lib64","usr/lib64"),
                   ("usr/bin/python3","python3.12"),("usr/lib64/ld-linux-x86-64.so.2","/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2")):
        (scope/n).symlink_to(dest)
    bindings=("/usr/bin/python3.12","/usr/lib/x86_64-linux-gnu","/usr/lib/python3.12","/etc/ssl/certs/ca-certificates.crt")
    for b in bindings:
        entry=Path(b)
        need(entry.is_file() or entry.is_dir(),"OS_COMPONENT")
        dst=scope/b[1:]
        if entry.is_file():write(dst,b"")
    for name in ("full_reader.py","historical_intake.py","plan.py"):
        write(scope/"lab"/name,(lab/"pkg"/name).read_bytes())
    ips=sorted({str(ipaddress.ip_address(row[4][0])) for row in socket.getaddrinfo("kridc.object.iwinv.kr",443,family=socket.AF_INET)})
    need(1<=len(ips)<=4 and all(not ipaddress.ip_address(ip).is_loopback for ip in ips),"STORAGE_ADDRESS")
    write(scope/"etc/hosts","127.0.0.1 localhost\n"+"".join(ip+" kridc.object.iwinv.kr\n" for ip in ips))
    write(scope/"etc/nsswitch.conf","hosts: files\npasswd: files\ngroup: files\n")
    write(scope/"etc/passwd","root:x:0:0:root:/root:/bin/false\n")
    write(scope/"etc/group","root:x:0:\n")
    gate=lab/"gate";gate.mkdir(mode=0o700)
    tmp=base/"reader-tmp";tmp.mkdir(mode=0o700)
    stem="atsrestore"+trial;unit=stem+"-reader.service";sl=stem+".slice"
    conf=plan.units(trial)[sl]
    rows=["[Unit]","Description=Read one approved ATStudio restore point","[Service]","Type=exec","Slice="+sl,
          "RootDirectory="+str(scope),"MountAPIVFS=yes","ProtectSystem=strict","ProtectHome=yes","ProtectProc=invisible",
          "PrivateDevices=yes","PrivateIPC=yes","ProtectKernelModules=yes","ProtectKernelTunables=yes","ProtectControlGroups=yes",
          "NoNewPrivileges=yes","User=root","Group=root","CapabilityBoundingSet=","AmbientCapabilities=","UMask=0077",
          "PrivateTmp=no","RestrictSUIDSGID=yes","LockPersonality=yes","RestrictNamespaces=yes","RestrictAddressFamilies=AF_UNIX AF_INET",
          "IPAddressDeny=any","IPAddressAllow="+" ".join(ip+"/32" for ip in ips),
          "MemoryHigh=2100M","MemoryMax=2600M","MemorySwapMax=0","TasksMax=64","CPUQuota=90%","Nice=10","IOWeight=20",
          "RuntimeMaxSec=4200","TimeoutStopSec=10","KillMode=control-group","Restart=no","LimitCORE=0",
          *["BindReadOnlyPaths="+b for b in bindings],"BindPaths="+str(base)+":"+str(base),
          "ReadWritePaths=+"+str(base)+" +/tmp","BindPaths="+str(tmp)+":/tmp","BindReadOnlyPaths="+str(base/"reader-input")+":"+str(base/"reader-input"),
          "BindReadOnlyPaths="+str(gate)+":/operator","StandardOutput=append:"+str(lab/"reader.log"),
          "StandardError=append:"+str(lab/"reader.log"),"ExecStart=/usr/bin/python3 -I -B /lab/full_reader.py "+trial]
    unit_root=Path("/run/systemd/system")
    files={sl:conf,unit:"\n".join(rows)+"\n"}
    for n,txt in files.items():write(unit_root/n,txt,0o644)
    ops.output(["systemd-analyze","verify",*[str(unit_root/n) for n in files]],timeout=50)
    ops.output(["systemctl","daemon-reload"])
    return unit,sl,ips,files


def announce(trial,lab,unit,ips):
    folder="/sys/fs/cgroup/atsrestore"+trial+".slice/"+unit
    for _ in range(75):
        cg=Path(folder)
        if cg.is_dir():
            values=ops.props(unit,("InvocationID","MainPID","ControlGroup","IPAddressAllow","IPAddressDeny","ActiveState"))
            if (int(values["MainPID"])>1 and values["ControlGroup"]==folder.removeprefix("/sys/fs/cgroup") and
                set(values["IPAddressAllow"].split())=={s+"/32" for s in ips} and
                set(values["IPAddressDeny"].split())=={"::/0","0.0.0.0/0"}):
                ps=json.loads(ops.output(["bpftool","-j","cgroup","show",folder,"effective"]))
                kinds={p["attach_type"] for p in ps if p["name"] in {"sd_fw_ingress","sd_fw_egress"}}
                need(kinds=={"cgroup_inet_ingress","cgroup_inet_egress"},"NATIVE_BPF")
                inv=values["InvocationID"];need(bool(re.fullmatch("[0-9a-f]{32}",inv)),"INVOCATION")
                write(lab/"gate"/(inv+".ok"),trial,0o400)
                return
        time.sleep(.1)
    raise RuntimeError("READER_STARTUP")


def cleanup_unit_files(names, keep=()):
    unitroot=Path("/run/systemd/system")
    for name,txt in names.items():
        if name in keep:continue
        path=unitroot/name
        need(path.read_text()==txt,"UNIT_CUSTODY")
        ops.output(["systemctl","stop",name],timeout=30)
        path.unlink()
    ops.output(["systemctl","daemon-reload"])


def sample(summary,trial,source):
    ops.quiet();now=ops.capacity()
    need(now["memory_available"]>=2*ops.GIB and now["disk_free"]>=2*ops.GIB+max(10*ops.GIB,now["disk_total"]//5),"RESERVE")
    need(ops.pilot()==source,"PRODUCTION_CHANGED")
    summary["samples"]+=1
    summary["min_available_ram"]=min(summary["min_available_ram"],now["memory_available"])
    summary["min_free_disk"]=min(summary["min_free_disk"],now["disk_free"])
    volume=ops.ROOT/trial
    if volume.is_mount():
        fs=os.statvfs(volume)
        summary["peak_volume_used"]=max(summary["peak_volume_used"],(fs.f_blocks-fs.f_bfree)*fs.f_frsize)
    g=Path("/sys/fs/cgroup")/("atsrestore"+trial+".slice")
    if (g/"memory.current").is_file():
        try:
            used=int((g/"memory.current").read_text());peak=int((g/"memory.peak").read_text())
            tasks=int((g/"pids.current").read_text())
            limit=int((g/"memory.max").read_text());high=int((g/"memory.high").read_text())
            events=dict(l.split() for l in (g/"memory.events").read_text().splitlines())
            swap=int((g/"memory.swap.max").read_text());cpu=(g/"cpu.max").read_text().split()
            task_limit=int((g/"pids.max").read_text())
        except FileNotFoundError:return
        need(0<high<=limit<=3*ops.GIB and swap==0 and 0<int(cpu[0])<=int(cpu[1]) and 0<task_limit<=256
             and all(int(events[k])==0 for k in ("max","oom","oom_kill")),"SLICE_LIMIT")
        summary["slice_samples"]+=1;summary["peak_memory"]=max(summary["peak_memory"],peak,used)
        summary["peak_tasks"]=max(summary["peak_tasks"],tasks);summary["high_events"]=max(summary["high_events"],int(events["high"]))


def supervised(args,log,trial,source,summary,seconds):
    end=time.monotonic()+seconds
    with log.open("xb") as stream:
        child=subprocess.Popen(args,stdout=stream,stderr=stream,start_new_session=True)
        try:
            while child.poll() is None:
                need(time.monotonic()<end,"PHASE_TIMEOUT")
                sample(summary,trial,source);time.sleep(1)
            need(child.returncode==0,"PHASE_FAILED")
        finally:
            if child.poll() is None:
                os.killpg(child.pid,signal.SIGTERM)
                try:child.wait(timeout=4)
                except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5)


def read_snapshot(lab,base,trial,source,summary):
    unit,sl,ips,units=region(base,lab,trial)
    ops.output(["systemctl","start","--no-block",unit])
    announce(trial,lab,unit,ips)
    started=time.monotonic()
    while True:
        row=ops.props(unit,("ActiveState","SubState","Result","ExecMainStatus"))
        if row["ActiveState"] not in ("activating","active"):break
        need(time.monotonic()-started<4200,"READER_DEADLINE")
        sample(summary,trial,source)
        time.sleep(2)
    summary["reader_seconds"]=round(time.monotonic()-started,1)
    need(row["Result"]=="success" and row["ExecMainStatus"]=="0" and (base/"restored-input.json").is_file(),"READER_FAILED")
    cleanup_unit_files(dict(sorted(units.items(),key=lambda kv:kv[0].endswith(".slice"))))


def safe_diagnosis(lab,base):
    results={}
    for f in [lab/"history.log",lab/"reader.log",*lab.glob("stage-*.log"),*lab.glob("run-*.log"),
              base/"logs/db.log",base/"logs/app.log",base/"logs/probe.log"]:
        if not f.is_file() or f.is_symlink():continue
        with f.open("rb") as stream:
            stream.seek(max(0,f.stat().st_size-16384))
            data=stream.read(16384).decode(errors="replace")
        causes=set(re.findall(r'FULL_CHECK_FAILED ([A-Z_0-9]{3,65})\b|"(?:reason)": "([A-Z0-9_]+|[A-Za-z]+Error)"',data))
        code=[a or b for a,b in sorted(causes)]
        for x in ("Permission denied","Read-only file system","No such file or directory","unit collision",
                  "native network attestation absent","missing network restriction","slice limit","reader cgroup",
                  "TimeoutError","ValueError","AssertionError","FileNotFoundError","PermissionError","RuntimeError"):
            if x in data:code.append(x)
        for m in re.finditer(r'(?:\.py", line |"line": )(\d+)',data):code.append("line-"+m.group(1))
        results[f.name]=code[-16:]
    return results


def rollback_clone_units(trial):
    files=ops.units_for(trial)
    if files:
        ops.output(["systemctl","stop",*[f.name for f in sorted(files,key=lambda f:f.suffix==".slice")]],timeout=90)
        for f in files:
            need(f.is_file() and not f.is_symlink() and f.stat().st_uid==0 and
                 ops.props(f.name,("ActiveState",))["ActiveState"] in ("inactive","failed"),"RETRY_UNIT_OWNERSHIP")
            f.unlink()
        ops.output(["systemctl","daemon-reload"])
    need(ops.identities_absent(trial),"RETRY_UID")


def run_clone(lab,base,trial,source,summary,pkg,attempt):
    for phase,command,limit in (("stage",["full_stage.py","stage",trial,str(pkg)],140),
                                ("run",["full_driver.py","run",trial],720)):
        supervised(["/usr/bin/python3","-I","-B",str(pkg/command[0]),*command[1:]],
                   lab/(phase+"-"+str(attempt)+".log"),trial,source,summary,limit)
    result=[json.loads(l.split(" ",1)[1]) for l in (lab/("run-"+str(attempt)+".log")).read_text().splitlines()
            if l.startswith("FULL_RESTORE_PASS ")]
    need(len(result)==1,"NO_VERIFIED_RESTORE")
    tested=result[0]
    summary["sql"]={key:int(tested["sql"][key]) for key in ("verified_tables","verified_rows")}
    summary["checks"]=[{k:int(item[k]) for k in ("catalog_page_items","detail_matches","ranges_verified","read_only_user","pcm_samples_8khz") if k in item}
                       for item in tested["checks"]]
    need(any(r.get("ranges_verified")==3 and r.get("pcm_samples_8khz")==2000 for r in summary["checks"]),"MEDIA_CHECKS")


def clone(lab,base,trial,source,summary):
    protected={p.name for p in base.iterdir()}
    pkg=lab/"pkg"
    for attempt in range(1,4):
        try:
            run_clone(lab,base,trial,source,summary,pkg,attempt)
            return
        except Exception as exc:
            rollback_clone_units(trial)
            d=safe_diagnosis(lab,base)
            write(lab/("clone-hold-"+str(attempt)),json.dumps(d))
            if attempt>=3:raise
            limit=time.monotonic()+1200
            decision=lab/("retry-"+str(attempt))
            while not decision.is_file():
                sample(summary,trial,source)
                if (lab/"end-request").exists() or time.monotonic()>=limit:raise exc
                time.sleep(3)
            digest=decision.read_text()
            need(bool(re.fullmatch("[a-f0-9]{64}",digest)),"RETRY_PACKAGE")
            pkg=lab/"generations"/digest
            ops.regular_dir(pkg)
            for p in base.iterdir():
                if p.name in protected:continue
                need(not p.is_symlink() and p.stat().st_dev==base.stat().st_dev and not p.is_mount(),"RETRY_WORKSPACE")
                if p.is_dir():shutil.rmtree(p)
                else:p.unlink()
    raise RuntimeError("CLONE_ATTEMPTS")


def run(trial):
    ops.token(trial);ops.VOLUME_BYTES=VOLUME
    lab,pkg,base,image=ops.package_paths(trial)
    ops.regular_dir(pkg);initial,source=prerequisites()
    need(os.readlink("/proc/self/ns/mnt")==os.readlink("/proc/1/ns/mnt"),"MOUNT_NAMESPACE")
    summary={"initial":initial,"min_available_ram":initial["memory_available"],"min_free_disk":initial["disk_free"],
             "samples":0,"slice_samples":0,"peak_memory":0,"peak_tasks":0,"high_events":0,"peak_volume_used":0,
             "trial":trial,"volume_bytes":VOLUME}
    start=time.monotonic();phase="reserve"
    try:
        ops.reserve(trial)
        fs=os.statvfs(base);need(fs.f_bavail*fs.f_frsize>=2*plan.LOGICAL+9*ops.GIB,"ACTUAL_VOLUME_CAPACITY")
        write(lab/"stage-owned",trial,0o400)
        phase="history";write(lab/"phase-history",b"1")
        supervised(["/usr/bin/python3","-I","-B",str(pkg/"historical_intake.py"),"prepare",trial],lab/"history.log",trial,source,summary,100)
        phase="reader";write(lab/"phase-reader",b"1")
        read_snapshot(lab,base,trial,source,summary)
        summary["payload_verified"]=(base/"intake-archive-complete").read_text()==plan.SNAPSHOT
        summary["historical_members"]=plan.FILE_COUNT;summary["historical_bytes"]=plan.LOGICAL
        phase="clone";write(lab/"phase-clone",b"1")
        clone(lab,base,trial,source,summary)
        summary["status"]="PASS"
    except Exception as exc:
        summary["status"]="HOLD";summary["stage"]=phase
        summary["error"]=str(exc)[:100] if isinstance(exc,RuntimeError) else type(exc).__name__
    finally:
        summary["transfer_started"]=(base/"intake-transfer-started").is_file()
        summary["archive_complete"]=(base/"intake-archive-complete").is_file()
        summary["diagnostics"]=safe_diagnosis(lab,base)
        try:
            ops.teardown(trial);summary["clean"]=True
        except Exception as exc:
            summary["clean"]=False;summary["cleanup_error"]=str(exc)[:90]
        summary["elapsed_seconds"]=round(time.monotonic()-start,2);summary["final"]=ops.capacity()
        try:summary["same_pilot"]=ops.pilot()==source
        except Exception:summary["same_pilot"]=False
        ops.owner_file(lab/"result.json",json.dumps(summary,sort_keys=True).encode())
    return 0 if summary["status"]=="PASS" and summary["clean"] and summary["same_pilot"] else 2


if __name__=="__main__":
    os.umask(0o077)
    raise SystemExit(run(sys.argv[1]))
