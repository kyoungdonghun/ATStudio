"""Operator-owned host envelope for one synthetic restore rehearsal. No object-store client."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import sys
import time

GIB = 1024**3
VOLUME_BYTES = 2 * GIB
ROOT = Path("/var/lib/atstudio-restore-lab")
RUNTIME = Path("/run/atstudio-restore-trial")
TIMER = "atstudio-daily-backup.timer"
BACKUP = "atstudio-daily-backup.service"
SOURCES = ("atstudio.service","atstudio-db.service")
JAR = Path("/opt/atstudio/releases/20261123-b1-library/app.jar")
JAR_HASH = "199465b5b8f6cdb9a61e43916a305ff7a21941dcc9dfd74a04f2ec6370a83033"


def need(condition, code):
    if not condition:
        raise RuntimeError(code)


def output(args, timeout=30):
    result = subprocess.run(args, capture_output=True, timeout=timeout)
    need(result.returncode == 0, "COMMAND_" + Path(args[0]).name)
    return result.stdout.decode().strip()


def token(trial):
    need(bool(re.fullmatch("[0-9a-f]{32}",trial)), "TRIAL_ID")
    return trial


def props(name, fields):
    data = output(["systemctl","show",name,"-p",",".join(fields)])
    values = dict(row.split("=",1) for row in data.splitlines())
    need(set(values)==set(fields),"UNIT_PROPERTIES")
    return values


def pilot():
    services = {unit:props(unit,("ActiveState","SubState","MainPID","ControlPID","InvocationID")) for unit in SOURCES}
    for service in services.values():
        need(service["ActiveState"]=="active" and service["SubState"]=="running" and service["ControlPID"]=="0"
             and int(service["MainPID"])>1 and re.fullmatch("[a-f0-9]{32}",service["InvocationID"]),"PILOT_NOT_STABLE")
    timer = props(TIMER,("UnitFileState","ActiveState","NextElapseUSecRealtime"))
    need(timer["ActiveState"]=="active" and timer["UnitFileState"]=="enabled" and bool(timer["NextElapseUSecRealtime"]), "TIMER_STATE")
    worker = props(BACKUP,("ActiveState","MainPID","ControlPID"))
    need(worker=={"MainPID":"0","ControlPID":"0","ActiveState":"inactive"},"BACKUP_ACTIVE")
    return {"sources":services,"timer":timer}


def capacity():
    fs = os.statvfs("/var/lib")
    memory = dict(v.split(":",1) for v in Path("/proc/meminfo").read_text().splitlines())
    return {"disk_free":fs.f_bavail*fs.f_frsize,"disk_total":fs.f_blocks*fs.f_frsize,
            "disk_used":(fs.f_blocks-fs.f_bfree)*fs.f_frsize,
            "disk_reserved":(fs.f_bfree-fs.f_bavail)*fs.f_frsize,
            "inodes_free":fs.f_favail,"memory_available":int(memory["MemAvailable"].split()[0])*1024}


def quiet():
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    need(not 2<=now.hour<4 and not (now.hour==1 and now.minute>=35), "BACKUP_WINDOW")


def admission():
    quiet()
    info=capacity()
    need(info["disk_free"] >= VOLUME_BYTES + 2*GIB + max(10*GIB,info["disk_total"]//5)
         and info["memory_available"] >= 5*GIB and info["inodes_free"]>=8000,"HOST_CAPACITY")
    return info,pilot()


def preflight():
    info,current = admission()
    tools={k:shutil.which(k) for k in ("systemctl","systemd-run","losetup","fallocate","mkfs.ext4","mount","umount","findmnt","mysql","mysqld","java","python3")}
    need(all(tools.values()),"HOST_TOOLS")
    with JAR.open("rb") as f:
        pin=hashlib.file_digest(f,"sha256").hexdigest()
    need(pin==JAR_HASH,"PILOT_JAR_CHANGED")
    print(json.dumps(dict(measured=info,tools=tools,source_jar_matched=True,
          timer=current["timer"],sources={k:v["ActiveState"] for k,v in current["sources"].items()},
          free_loop=output(["losetup","-f"]),java=str(Path(tools["java"]).resolve()),
          python=str(Path(tools["python3"]).resolve()),mysql_version=output(["mysqld","--no-defaults","--version"]),
          apparmor_profile=Path("/etc/apparmor.d/usr.sbin.mysqld").is_file(),systemd=output(["systemctl","--version"]).splitlines()[0],
          active_existing_trials=sum(1 for p in Path("/run/systemd/system").glob("atsrestore*.service"))),sort_keys=True))


def regular_dir(path):
    for directory in (path,*path.parents):
        entry=directory.lstat()
        need(stat.S_ISDIR(entry.st_mode) and entry.st_uid==0 and not entry.st_mode & 0o022,
             "UNTRUSTED_PARENT")


def package_paths(trial):
    problem=RUNTIME/token(trial)
    return problem,problem/"pkg",ROOT/trial,ROOT/(trial+".ext4")


def owner_file(path,value):
    with path.open("xb") as stream:
        stream.write(value)
        stream.flush()
        os.fsync(stream.fileno())


def units_for(trial):
    needle="atsrestore"+token(trial)
    return sorted([p for p in Path("/run/systemd/system").glob(needle+"*")
                   if re.fullmatch(needle+r"(?:[-][a-z0-9-]+[.]service|[.]slice)",p.name)])


def identities_absent(trial):
    import pwd
    for prefix in ("atsd","atsa","atsp"):
        try:pwd.getpwnam(prefix+trial[:8])
        except KeyError:continue
        return False
    return True


def reserve(trial):
    lab,pkg,mount,image=package_paths(trial)
    regular_dir(pkg)
    additional_root=not ROOT.exists()
    ROOT.mkdir(0o700,exist_ok=True)
    regular_dir(ROOT)
    need(not mount.exists() and not image.exists() and not units_for(trial) and identities_absent(trial),"TRIAL_COLLISION")
    if additional_root: owner_file(lab/"created-parent",b"1")
    mount.mkdir(0o700)
    owner_file(lab/"mount-owned",str(mount.stat().st_ino).encode())
    with image.open("xb") as stream:
        owner_file(lab/"image-owned",str(os.fstat(stream.fileno()).st_ino).encode())
        os.posix_fallocate(stream.fileno(),0,VOLUME_BYTES)
        os.fsync(stream.fileno())
    need(image.stat().st_size==VOLUME_BYTES and image.stat().st_blocks*512>=VOLUME_BYTES,"DISK_NOT_RESERVED")
    loop=output(["losetup","--find","--show","--nooverlap",str(image)])
    need(bool(re.fullmatch(r"/dev/loop\d+",loop)),"UNEXPECTED_LOOP")
    owner_file(lab/"loop",loop.encode())
    need(output(["losetup","-n","-O","BACK-FILE",loop])==str(image),"LOOP_OWNERSHIP")
    output(["mkfs.ext4","-q","-F","-m","1","-E","nodiscard,lazy_itable_init=0,lazy_journal_init=0",loop],timeout=60)
    output(["mount","-t","ext4","-o","nodev,nosuid,noatime",loop,str(mount)])
    fs=output(["findmnt","-n","--mountpoint",str(mount),"-o","SOURCE,FSTYPE,OPTIONS"]).split()
    need(fs[:2]==[loop,"ext4"] and {"nosuid","nodev","rw"}<=set(fs[2].split(",")),"DISK_MOUNT")
    # Root directory itself must not be traversable by production users.
    mount.chmod(0o700)
    (mount/"lost+found").rmdir()
    return loop


def teardown(trial):
    lab,pkg,mount,image=package_paths(trial)
    paths=units_for(trial) if (lab/"stage-owned").exists() else []
    if paths:
        # Stop services before their slice, retaining only this UUID's names.
        output(["systemctl","stop",*[p.name for p in sorted(paths,key=lambda q:q.suffix==".slice")]],timeout=100)
        for path in paths:
            active=props(path.name,("ActiveState",))["ActiveState"]
            need(active in ("failed","inactive"),"TRIAL_STILL_RUNNING")
            info=path.lstat()
            need(stat.S_ISREG(info.st_mode) and info.st_uid==0 and not info.st_mode&0o022,"UNIT_CUSTODY")
            path.unlink()
        output(["systemctl","daemon-reload"])
    need(not paths or not units_for(trial),"TRIAL_UNITS_REMAIN")
    need(not (lab/"stage-owned").exists() or identities_absent(trial),"TRANSIENT_IDENTITY_REMAINS")
    device=lab/"loop"
    if device.exists():
        loop=device.read_text()
        need(bool(re.fullmatch(r"/dev/loop\d+",loop)) and
             output(["losetup","-n","-O","BACK-FILE",loop])==str(image),"LOOP_OWNERSHIP")
        if mount.is_mount():
            need(output(["findmnt","-n","--mountpoint",str(mount),"-o","SOURCE"])==loop,"WRONG_MOUNT")
            output(["umount",str(mount)],timeout=45)
        output(["losetup","-d",loop])
    if (lab/"image-owned").exists():
        need(not mount.is_mount() and not subprocess.run(["losetup","-j",str(image)],capture_output=True,check=True).stdout,"DISK_STILL_ATTACHED")
        s=image.lstat()
        need(stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1 and
             s.st_ino==int((lab/"image-owned").read_text()),"IMAGE_CUSTODY")
        image.unlink()
    if (lab/"mount-owned").exists():
        need(not mount.is_mount() and mount.is_dir() and not mount.is_symlink() and
             mount.stat().st_ino==int((lab/"mount-owned").read_text()),"TRIAL_MOUNT_CUSTODY")
        mount.rmdir()
    if (lab/"created-parent").exists() and ROOT.exists() and not any(ROOT.iterdir()):ROOT.rmdir()
    need(not mount.exists() and not image.exists(),"TRIAL_STORAGE_REMAINS")


def watch(trial, child, original, summary, duration):
    cutoff=time.monotonic()+duration
    group=Path("/sys/fs/cgroup")/("atsrestore"+trial+".slice")
    while child.poll() is None:
        need(time.monotonic()<cutoff,"TRIAL_DEADLINE")
        quiet(); host=capacity()
        need(host["memory_available"]>=2*GIB and host["disk_free"]>=2*GIB+max(10*GIB,host["disk_total"]//5),"HOST_FLOOR")
        need(pilot()==original,"PILOT_IDENTITY_CHANGED")
        summary["samples"]+=1
        workspace=package_paths(trial)[2]
        if workspace.is_mount():
            fs=os.statvfs(workspace)
            summary["peak_filesystem_used"]=max(summary.get("peak_filesystem_used",0),(fs.f_blocks-fs.f_bfree)*fs.f_frsize)
        summary["minimum_available_memory"]=min(summary["minimum_available_memory"],host["memory_available"])
        summary["minimum_free_disk"]=min(summary["minimum_free_disk"],host["disk_free"])
        if (group/"memory.current").exists():
            try:
                value=int((group/"memory.current").read_text())
                events=dict(row.split() for row in (group/"memory.events").read_text().splitlines())
                swap=int((group/"memory.swap.current").read_text())
                tasks=int((group/"pids.current").read_text())
                limit=(group/"memory.max").read_text().strip()
                high=int((group/"memory.high").read_text())
                pids=int((group/"pids.max").read_text())
                quota,period=map(int,(group/"cpu.max").read_text().split())
                swap_limit=int((group/"memory.swap.max").read_text())
            except FileNotFoundError:
                continue
            need(limit.isdecimal() and 0<high<=int(limit)<=2*GIB and 0<pids<=256 and
                 0<quota<=period and swap_limit==0 and swap==0 and
                 all(int(events[k])==0 for k in ("oom","oom_kill","max")),"GROUP_LIMIT")
            summary["limits"]={"memory_bytes":int(limit),"memory_high_bytes":high,"pids":pids,
                               "cpu_quota_usec":quota,"cpu_period_usec":period,"swap_bytes":swap_limit}
            summary["group_samples"]+=1
            summary["peak_sampled_memory"]=max(summary["peak_sampled_memory"],value)
            summary["peak_sampled_tasks"]=max(summary["peak_sampled_tasks"],tasks)
            summary["high_events"]=max(summary["high_events"],int(events["high"]))
        time.sleep(.65)
    need(child.returncode==0,"TRIAL_CHILD_EXIT")


def fixture_diagnostics(trial):
    """Retain categories from the isolated log files only; never store DB or JVM configuration."""
    logs=package_paths(trial)[2]/"logs"
    result={}
    for role in ("db","app","probe"):
        path=logs/(role+".log")
        if not path.is_file() or path.is_symlink():continue
        with path.open("rb") as f:
            f.seek(max(0,path.stat().st_size-20000))
            body=f.read(20000).decode(errors="replace")
        names=set(re.findall(r"\b(?:MY-[0-9]+|(?:[A-Z][a-zA-Z]+(?:Exception|Error))|NATIVE_[A-Z_]{3,60})\b",body))
        for label in ("Permission denied","Operation not permitted","No such file or directory","Read-only file system",
                      "Access denied","Address already in use","Unknown database","clone socket not ready","canary refused",
                      "nonempty or unowned clone DB","unexpected fixture schema","clone initialization","wrong database target"):
            if label in body:names.add(label)
        result[role]=sorted(names)[:30]
    return result


def workflow(trial):
    lab,pkg,mount,image=package_paths(trial)
    regular_dir(pkg);initial,source=admission()
    need(os.readlink("/proc/self/ns/mnt")==os.readlink("/proc/1/ns/mnt"),"HOST_MOUNT_NAMESPACE")
    summary={"trial":trial,"initial":initial,"samples":0,"group_samples":0,"peak_sampled_memory":0,
             "peak_sampled_tasks":0,"high_events":0,"minimum_available_memory":initial["memory_available"],
             "minimum_free_disk":initial["disk_free"],"disk_limit":VOLUME_BYTES}
    stage="reserve"
    start=time.monotonic()
    try:
        reserve(trial)
        need(not units_for(trial),"TRIAL_COLLISION")
        owner_file(lab/"stage-owned",trial.encode())
        stage="stage"
        for mode, argv in (("stage",[str(pkg/"native_stage.py"),"stage",trial,str(pkg)]),
                           ("run",[str(pkg/"native_driver.py"),"run",trial])):
            stage=mode
            with (lab/(mode+".log")).open("xb") as log:
                child=subprocess.Popen(["/usr/bin/python3","-I","-B",*argv],stdout=log,stderr=log,start_new_session=True)
                try:watch(trial,child,source,summary,180 if mode=="stage" else 720)
                finally:
                    if child.poll() is None:
                        os.killpg(child.pid,signal.SIGTERM)
                        try:child.wait(timeout=4)
                        except subprocess.TimeoutExpired:
                            os.killpg(child.pid,signal.SIGKILL)
                            child.wait(timeout=5)
        need(summary["group_samples"]>0,"SAMPLE_REQUIRED")
        summary["roundtrip"]="PASS"
    except Exception as exc:
        summary["stage"]=stage
        summary["error"]=str(exc)[:160] if isinstance(exc,RuntimeError) else type(exc).__name__
        summary["roundtrip"]="HOLD"
    finally:
        summary["fixture_diagnostics"]=fixture_diagnostics(trial)
        try:
            teardown(trial)
            summary["clean"]=True
        except Exception as exc:
            summary["clean"]=False
            summary["cleanup_error"]=str(exc)[:100]
        summary["elapsed_seconds"]=round(time.monotonic()-start,2)
        summary["final"]=capacity()
        try:summary["same_pilot"]=pilot()==source
        except Exception:summary["same_pilot"]=False
        owner_file(lab/"result.json",json.dumps(summary,sort_keys=True).encode())
    return 0 if summary["roundtrip"]=="PASS" and summary["clean"] and summary["same_pilot"] else 2


if __name__=="__main__":
    if sys.argv[1]=="preflight":preflight()
    elif sys.argv[1]=="workflow":
        os.umask(0o077)
        raise SystemExit(workflow(token(sys.argv[2])))
