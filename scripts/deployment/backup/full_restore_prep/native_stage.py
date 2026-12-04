"""Prepare only the fixed small synthetic rehearsal on a pre-mounted bounded lab filesystem."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import plan

ROOT = Path(plan.ROOT)
SYSTEM = Path("/run/systemd/system")
JAR = Path("/opt/atstudio/releases/20261123-b1-library/app.jar")
SCHEMA = "atstudio_restore"
FILES = ("plan.py","native_stage.py","native_driver.py","native_worker.py","native_fixture.py")


def check(ok, code):
    if not ok:
        raise RuntimeError(code)


def identifiers(trial):
    check(re.fullmatch(r"[a-f0-9]{32}",trial), "invalid id")
    stem = "atsrestore"+trial
    return dict(slice=stem+".slice",db=stem+"-db.service",app=stem+"-app.service",probe=stem+"-probe.service",
                dbuser="atsd"+trial[:8],appuser="atsa"+trial[:8],probeuser="atsp"+trial[:8])


def newdir(path,mode=0o755):
    path.mkdir(exist_ok=False)
    path.chmod(mode)


def content(path, body, mode=0o444):
    with path.open("xb") as out:
        out.write(body)
        out.flush()
    path.chmod(mode)


def sha(path):
    with path.open("rb") as infile:
        return hashlib.file_digest(infile,"sha256").hexdigest()


def stage_inputs(base, pkg):
    spec = importlib.util.spec_from_file_location("ats_native_fixture",pkg/"native_fixture.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.build_inputs(base)
    # The private parent is traversed only by systemd's root mount setup.
    # Exposed synthetic inputs must themselves be readable by their service user.
    for section in ("serving/public","serving/private"):
        origin = base/section
        for p in [origin,*origin.rglob("*")]:
            check(not p.is_symlink(), "unsupported fixture symlink")
            if p.is_dir(): p.chmod(0o555)
            elif p.is_file(): p.chmod(0o666 if p.name=="ro-probe" else 0o444)
            else: raise RuntimeError("non-regular fixture")
    check(sha(JAR) == plan.JAR and JAR.resolve() == JAR, "source release JAR")
    target = base/"serving/app.jar"
    with JAR.open("rb") as src, target.open("xb") as dst:
        shutil.copyfileobj(src,dst,1024*1024)
    check(sha(target)==plan.JAR,"copied release changed")
    target.chmod(0o444)
    with zipfile.ZipFile(target) as archive:
        entry = archive.getinfo("BOOT-INF/classes/schema.sql")
        check(0 < entry.file_size < 2_000_000, "embedded schema size")
        ddl = archive.read(entry)
    pwd, props = plan.fresh_clone_credentials()
    content(base/"clone.properties",props)
    content(base/"read.cnf",f"[client]\nprotocol=tcp\nhost=127.0.0.1\nport=19306\nuser=atsrestoreapp\npassword={pwd}\ndatabase={SCHEMA}\n".encode())
    admin_pwd = secrets.token_urlsafe(32)
    dml = (base/"seed.sql").read_bytes()
    check(len(dml)<32768,"fixture size")
    tables=sorted(re.findall(r"^CREATE TABLE ([A-Za-z0-9_]+)",ddl.decode("utf-8"),re.M))
    check(len(tables)==len(set(tables))==43,"unexpected fixture schema")
    tail = "\n".join([f"CREATE USER 'atsrestoreapp'@'127.0.0.1' IDENTIFIED BY '{pwd}';",
                       *plan.grants(SCHEMA,tables),f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{admin_pwd}';"])
    content(base/"seed-all.sql",b"CREATE DATABASE atstudio_restore CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;\nUSE atstudio_restore;\n"+ddl+b"\n"+dml+b"\n"+tail.encode())


def skeleton(base,pkg, *, extra_bin=()):
    root = base/"rootfs"
    newdir(root)
    for name in ("tmp","run","root","home","dev","proc","sys","etc","lab","usr","usr/bin","usr/sbin","usr/lib",
                 "usr/lib64","var","var/tmp","var/lib","var/lib/mysql","var/log","var/log/mysql","run/mysqld","lab/public","lab/private"):
        newdir(root/name)
    (root/"tmp").chmod(0o1777)
    for name,dst in (("bin","usr/bin"),("sbin","usr/sbin"),("lib","usr/lib"),("lib64","usr/lib64"),
                     ("usr/bin/python3","python3.12"),("usr/bin/java","/usr/lib/jvm/java-17-openjdk-amd64/bin/java"),
                     ("usr/lib64/ld-linux-x86-64.so.2","/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2")):
        (root/name).symlink_to(dst)
    for name,body in {"passwd":"root:x:0:0:root:/root:/bin/false\nnobody:x:65534:65534:nobody:/:/bin/false\n",
                      "group":"root:x:0:\nnogroup:x:65534:\n",
                      "hosts":"127.0.0.1 localhost\n", "nsswitch.conf":"passwd: files\ngroup: files\nhosts: files\n",
                      "os-release":"ID=ubuntu\nVERSION_ID=24.04\n"}.items():
        content(root/"etc"/name,body.encode())
    tools = ["/usr/bin/env","/usr/bin/python3.12","/usr/bin/mysql","/usr/sbin/mysqld",
             "/usr/lib/python3.12","/usr/lib/x86_64-linux-gnu","/usr/lib/jvm/java-17-openjdk-amd64",
             "/usr/share/zoneinfo","/etc/java-17-openjdk"]
    tools.extend(extra_bin)
    for optional in ("/usr/share/mysql","/usr/share/mysql-8.0","/usr/lib/mysql","/usr/share/java/timezone.jar",
                     "/etc/ssl/certs/java/cacerts","/usr/lib/locale"):
        if Path(optional).exists():tools.append(optional)
    for path in tools:
        host = Path(path)
        check(host.exists() and host.stat().st_uid == 0 and not (host.stat().st_mode & 0o022),"untrusted packaged OS input")
        dest = root/path[1:];dest.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
        if host.is_dir():dest.mkdir(mode=0o755)
        else:content(dest,b"")
    for name in ("plan.py","native_worker.py","native_fixture.py"):
        content(root/"lab"/name,(pkg/name).read_bytes())
    content(root/"lab/access-sentinel",b"ATS_FIXTURE_CONTROL\n")
    for name in ("app.jar","clone.properties","seed-all.sql","read.cnf"):
        content(root/"lab"/name,b"")
    # Parents created by mkdir(parents=True) must allow traversal within the empty rootfs.
    for directory in root.rglob("*"):
        if directory.is_dir() and not directory.is_symlink() and directory!=root/"tmp":
            directory.chmod(0o755)
    return tools


def definitions(base,trial,tools, schema=SCHEMA):
    n=identifiers(trial)
    old=plan.units(trial,schema)
    shared=[f"BindReadOnlyPaths={s}" for s in tools]
    shared.extend(["DynamicUser=yes","TimeoutStartSec=150","TimeoutStopSec=12","RuntimeMaxSec=420",
                   "LogRateLimitIntervalSec=10s","LogRateLimitBurst=10"])
    def edited(role,lines):
        skip=("AssertPathExists=","User=","Group=","ReadWritePaths=","BindPaths=","RuntimeMaxSec=",
              "TimeoutStopSec=","StandardOutput=","StandardError=","PrivateTmp=","TemporaryFileSystem=")
        lines=[s for s in lines if not s.startswith(skip)]
        start=next(i for i,s in enumerate(lines) if s.startswith("ExecStart="))
        insert=[f"User={n[role+'user']}",*shared,
                f"BindPaths={base}/tmp-{role}:/tmp",f"BindPaths={base}/vartmp-{role}:/var/tmp",
                f"ExecStartPre=/usr/bin/python3 -I -B /lab/native_worker.py scratch-{role} {trial}",
                f"StandardOutput=append:{base}/logs/{role}.log",
                f"StandardError=append:{base}/logs/{role}.log",f"LimitFSIZE={'256M' if role=='db' else '32M'}"]
        lines[start:start]=insert
        return lines
    db=edited("db",old[n["db"]].splitlines())
    ix=next(i for i,s in enumerate(db) if s.startswith("ExecStart="))
    db[ix:ix+1]=[f"BindPaths={base}/mysql:/var/lib/mysql", f"BindPaths={base}/mysql-run:/run/mysqld",
                  "ReadWritePaths=+/var/lib/mysql +/run/mysqld",f"BindReadOnlyPaths={base}/seed-all.sql:/lab/seed-all.sql",
                  f"ExecStartPre=/usr/bin/python3 -I -B /lab/native_worker.py init {trial}",
                  db[ix].replace("/lab/mysql/clone.sock","/run/mysqld/mysqld.sock").replace("/lab/mysql/clone.pid","/run/mysqld/mysqld.pid").replace("--datadir=/lab/mysql","--datadir=/var/lib/mysql"),
                  f"ExecStartPost=/usr/bin/python3 -I -B /lab/native_worker.py seed {trial}"]
    app=edited("app",old[n["app"]].splitlines())
    ix=next(i for i,s in enumerate(app) if s.startswith("ExecStart="))
    app.insert(ix,f"ExecStartPre=/usr/bin/python3 -I -B /lab/native_fixture.py access app {trial}")
    probe=edited("probe",old[n["app"]].splitlines())
    probe=[s for s in probe if not s.startswith(("BindReadOnlyPaths="+str(base), "Type=", "ExecStart=", "MemoryMax=", "TasksMax="))]
    # Let systemd create a task-specific subgroup and CPU-period counters. It
    # remains active only for the HTTP/access probes and bounded throttle proof.
    probe.extend(["Type=oneshot","MemoryMax=96M","TasksMax=16","CPUQuota=10%","CPUQuotaPeriodSec=100ms",
                  f"BindReadOnlyPaths={base}/read.cnf:/lab/read.cnf",
                  f"ExecStart=/usr/bin/python3 -I -B /lab/native_worker.py check {trial}"])
    bounds=old[n["slice"]].replace("MemoryHigh=2500M","MemoryHigh=1800M").replace("MemoryMax=3G","MemoryMax=2G")
    return {n["slice"]:bounds,**{n[k]:"\n".join(v)+"\n" for k,v in (("db",db),("app",app),("probe",probe))}}


def stage(trial,pkg):
    n=identifiers(trial);base=ROOT/trial
    check(os.geteuid()==0 and base.resolve()==base and os.path.ismount(base),"isolated mounted workspace required")
    fs=os.statvfs(base)
    check(512*1024**2 <= fs.f_blocks*fs.f_frsize <= 2*1024**3 and base.stat().st_uid==0
          and not base.stat().st_mode&0o077,"scratch budget or owner")
    check(pkg.resolve()==pkg and all((pkg/f).is_file() and not (pkg/f).is_symlink() for f in FILES),"missing reviewed package")
    check(not set(x.name for x in base.iterdir())-{"lost+found"},"scratch not fresh")
    check(all(not (SYSTEM/n[k]).exists() for k in ("db","app","probe","slice")),"occupied runtime units")
    plan.allowed_time(plan.datetime.now(plan.timezone.utc))
    for name in ("mysql","mysql-run","logs"):
        newdir(base/name,0o700)
    for role in ("db","app","probe"):
        for prefix in ("tmp","vartmp"):
            newdir(base/f"{prefix}-{role}",0o1777)
    stage_inputs(base,pkg)
    tools=skeleton(base,pkg)
    rows=definitions(base,trial,tools)
    for name,data in rows.items():
        content(SYSTEM/name,data.encode(),0o644)
    content(base/"unit-pins.json",json.dumps({k:sha(SYSTEM/k) for k in rows}).encode(),0o600)
    subprocess.run(["/usr/bin/systemd-analyze","verify",*[str(SYSTEM/k) for k in rows]],check=True,timeout=45)
    subprocess.run(["/usr/bin/systemctl","daemon-reload"],check=True,timeout=45)
    print("NATIVE_FIXTURE_STAGED",json.dumps(n),flush=True)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="names":
        print(json.dumps(identifiers(sys.argv[2])))
    elif len(sys.argv)==4 and sys.argv[1]=="stage":
        stage(sys.argv[2],Path(sys.argv[3]))
    else:
        raise SystemExit("expected names TRIAL or stage TRIAL PACKAGE")
