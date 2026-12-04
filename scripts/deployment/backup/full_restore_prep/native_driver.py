"""Operate only pre-staged WI003 synthetic units, subject to the ops watchdog."""
import hashlib
import json
import os
from pathlib import Path
import pwd
import subprocess
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_stage as stage


def require(value,reason):
    if not value:
        raise RuntimeError(reason)


def ctl(*args,timeout=15):
    res=subprocess.run(["/usr/bin/systemctl",*args],capture_output=True,text=True,timeout=timeout)
    require(res.returncode==0,"systemctl "+args[0]+" failed")
    return res.stdout.strip()


def show(unit,prop):
    return ctl("show",unit,"-p",prop,"--value")


def wait_db(base, n):
    until=time.monotonic()+125
    assigned=False
    while time.monotonic()<until:
        active=show(n["db"],"ActiveState")
        require(active not in ("failed","inactive"),"DB unit stopped")
        if not assigned:
            try:
                dbuser=pwd.getpwnam(n["dbuser"])
            except KeyError:
                time.sleep(.1)
                continue
            require(61184 <= dbuser.pw_uid <= 65519,"unexpected dynamic user")
            for key in ("mysql","mysql-run"):
                p=base/key
                info=p.lstat()
                require(p.is_dir() and not p.is_symlink() and info.st_uid==0 and
                        p.stat().st_dev==base.stat().st_dev and not any(p.iterdir()),"unexpected database target")
                os.chown(p, dbuser.pw_uid, dbuser.pw_gid)
            assigned=True
        if active=="active" and assigned:
            return
        time.sleep(.25)
    raise RuntimeError("DB ready deadline")


def instance(unit):
    return show(unit,"InvocationID"),show(unit,"MainPID")


def group(proc):
    return Path(proc,"cgroup").read_text().strip()


def effective(unit, pid, base, bindings, disk_limit=2*1024**3):
    proc=Path("/proc")/pid
    require(instance(unit)[1]==pid and pid.isdecimal() and int(pid)>1,"unknown service instance")
    require((proc/"root").samefile(base/"rootfs"),"wrong isolated root")
    fields=dict(l.split(":",1) for l in (proc/"status").read_text().splitlines() if ":" in l)
    require(int(fields["Uid"].split()[1])>=61184 and int(fields["NoNewPrivs"])==1
            and int(fields["CapEff"],16)==0 and int(fields["CapBnd"],16)==0,"clone privilege drift")
    mountinfo=[l.split() for l in (proc/"mountinfo").read_text().splitlines()]
    for dest,origin,mode in bindings:
        rows=[r for r in mountinfo if r[4]==dest]
        require(any(mode in r[5].split(",") for r in rows) and (proc/"root"/dest.lstrip("/")).samefile(base/origin),
                "wrong clone bind "+dest)
    role="app" if dest_is_app(unit) else "db"
    for loc,prefix in (("tmp","tmp"),("var/tmp","vartmp")):
        scratch=proc/"root"/loc
        selected=os.statvfs(scratch)
        require(scratch.samefile(base/f"{prefix}-{role}") and scratch.stat().st_dev==base.stat().st_dev
                and 0<selected.f_blocks*selected.f_frsize<=disk_limit
                and selected.f_files==os.statvfs(base).f_files, "scratch not bounded "+loc)
    for forbidden in ("srv/atstudio","opt/atstudio","etc/atstudio","var/lib/atstudio-backup",
                      "run/dbus/system_bus_socket","run/docker.sock","root/.ssh"):
        require(not (proc/"root"/forbidden).exists(),"forbidden path exposed")
    if dest_is_app(unit):
        p=proc/"root/var/lib/mysql"
        require(not any(p.iterdir()) and not (proc/"root/run/mysqld/mysqld.sock").exists(),
                "clone DB filesystem exposed to API")
    return os.readlink(proc/"ns/net"),int(fields["Uid"].split()[1])


def dest_is_app(unit):
    return unit.endswith("-app.service")


def listener_set(proc):
    tcp=(proc/"net/tcp").read_text().splitlines()[1:]
    tcp6=proc/"net/tcp6"
    require(not tcp6.exists() or all(r.split()[3]!="0A" for r in tcp6.read_text().splitlines()[1:]),"IPv6 listener")
    return {r.split()[1].upper() for r in tcp if r.split()[3]=="0A"}


def safe_metrics(base,n):
    for key in ("db","app","probe"):
        unit=n[key]
        rows=dict(state=show(unit,"ActiveState"),result=show(unit,"Result"),status=show(unit,"ExecMainStatus"))
        log=base/"logs"/(key+".log")
        if log.exists():
            raw=log.read_bytes()[-8192:].decode(errors="replace")
            # Only nonsecret fixture assertions, bounded error numbers and fixed diagnostic categories.
            import re
            rows["diagnostics"]=re.findall(r"(?:MY-[0-9]{6}|ERROR [0-9]{1,5}|NATIVE_[A-Z_]+|RuntimeError: [A-Za-z0-9 /_-]{1,90}|PermissionError: \[Errno [0-9]+\]|No such file or directory|OutOfMemoryError|ClassNotFoundException|BeanCreationException|UnsupportedClassVersionError|Access denied for user|SQLException|Unable to determine Dialect)",raw)[-12:]
        print(key,json.dumps(rows),flush=True)


def run(trial, *, full=False):
    disk_limit=(32 if full else 2)*1024**3
    n=stage.identifiers(trial);base=stage.ROOT/trial
    require(os.geteuid()==0 and base.resolve()==base and os.path.ismount(base),"bounded root required")
    pins=json.loads((base/"unit-pins.json").read_bytes())
    require(set(pins)=={n[k] for k in ("db","app","probe","slice")},"unexpected definitions")
    for unit,digest in pins.items():
        require(stage.sha(stage.SYSTEM/unit)==digest and show(unit,"FragmentPath")==str(stage.SYSTEM/unit)
                and not show(unit,"DropInPaths") and show(unit,"NeedDaemonReload")=="no"
                and show(unit,"ActiveState")=="inactive","unit custody "+unit)
    require(not (base/"started.claim").exists(),"trial already consumed")
    stage.plan.allowed_time(stage.plan.datetime.now(stage.plan.timezone.utc))
    stage.content(base/"started.claim",trial.encode(),0o400)
    original={unit:instance(unit) for unit in ("atstudio.service","atstudio-db.service")}
    try:
        ctl("start","--no-block",n["db"])
        wait_db(base,n)
        ctl("start","--no-block",n["app"])
        ready=False
        until=time.monotonic()+130
        while time.monotonic()<until:
            require(show(n["app"],"ActiveState") not in ("failed","inactive"),"API unit stopped")
            pid=show(n["app"],"MainPID")
            if pid and pid!="0":
                p=Path("/proc")/pid
                if p.exists() and "0100007F:4C18" in listener_set(p):
                    ready=True
                    break
            time.sleep(.35)
        require(ready,"API listen deadline")
        dbpid=show(n["db"],"MainPID");apppid=show(n["app"],"MainPID")
        dbnet,dbuid=effective(n["db"],dbpid,base,[("/var/lib/mysql","mysql","rw"),("/run/mysqld","mysql-run","rw")],disk_limit)
        appnet,appuid=effective(n["app"],apppid,base,[("/lab/app.jar","serving/app.jar","ro"),
                            ("/lab/public","serving/public","ro"),("/lab/private","serving/private","ro"),
                            ("/lab/clone.properties","clone.properties","ro")],disk_limit)
        require(dbnet==appnet and dbnet!=os.readlink("/proc/1/ns/net") and dbuid!=appuid,"isolation mismatch")
        for role,pid in (("app",apppid),("db",dbpid)):
            proc=Path("/proc")/pid
            require(group(proc)=="0::/"+n["slice"]+"/"+n[role],"clone group mismatch")
            require([x.split(":")[0].strip() for x in (proc/"net/dev").read_text().splitlines()[2:]]==["lo"],"clone interface")
            require(listener_set(proc)=={"0100007F:4C18","0100007F:4B6A"},"unexpected clone listeners")
        for unit,(_,pid) in original.items():
            proc=Path("/proc")/pid
            require(os.readlink(proc/"ns/net")!=dbnet,"source shares clone namespace")
        ctl("start",n["probe"],timeout=160)
        require(show(n["probe"],"Result")=="success" and show(n["probe"],"ExecMainStatus")=="0","fixture check")
        validated=(base/"logs/probe.log").read_text()
        outputs=[json.loads(l) for l in validated.splitlines() if l.startswith("{")]
        require(any(row.get("ranges_verified")==3 for row in outputs) and
                (any(row.get("read_only_user") is True for row in outputs) if full else
                 any(row.get("throttled_periods",0)>0 for row in outputs)),"missing fixture evidence")
        require(original=={unit:instance(unit) for unit in original},"source unit identity changed")
        check_limit=subprocess.run(["/usr/bin/python3","-I","-B",str(Path(__file__).parent/"native_fixture.py"),
                                    "limits",trial],capture_output=True,text=True,timeout=10,check=True)
        resource=json.loads(check_limit.stdout)
        require(resource["memory_max"]<=(3 if full else 2)*1024**3 and resource["memory_high"]<=(2500 if full else 1800)*1024**2,
                "aggregate group limits")
        if full:
            db_log=(base/"logs/db.log").read_text(errors="replace")
            rows=[json.loads(l) for l in db_log.splitlines() if l.startswith('{"verified_tables":')]
            require(len(rows)==1 and rows[0]["verified_tables"]>0 and rows[0]["verified_rows"]>0,"missing SQL comparison evidence")
            print("FULL_RESTORE_PASS",json.dumps({"checks":outputs,"group":resource,"sql":rows[0]}),flush=True)
        else:
            print("NATIVE_FIXTURE_PASS",json.dumps({"checks":outputs,"group":resource}),flush=True)
    finally:
        if full:
            for role in ("app","db","probe"):
                print(role, show(n[role],"Result"), show(n[role],"ExecMainStatus"), flush=True)
        else:
            safe_metrics(base,n)


if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1]!="run": raise SystemExit("expected run TRIAL")
    run(sys.argv[2])
