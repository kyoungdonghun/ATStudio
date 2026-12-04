"""Pin, stage and validate the offline database/application after verified historical intake."""
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native_stage as native
import plan

MODULES = ("full_worker.py","online_restore.py","backup_protocol.py","backup_runtime.py")
DISK = 32 * 1024**3


def definitions(base, trial, tools, schema):
    names = native.identifiers(trial)
    units = native.definitions(base, trial, tools, schema)
    for role in ("db","app","probe"):
        unit = names[role]
        lines = []
        for line in units[unit].splitlines():
            if "/lab/native_fixture.py access app" in line: continue
            line = line.replace("native_worker.py scratch-","full_worker.py scratch-")
            line = line.replace("/lab/native_worker.py seed ","/lab/full_worker.py import ")
            line = line.replace("/lab/native_worker.py check ","/lab/full_worker.py probe ")
            if role=="db" and line.startswith("BindReadOnlyPaths=") and line.endswith(":/lab/seed-all.sql"):
                lines.extend([f"BindReadOnlyPaths={base}/restored.sql:/lab/restored.sql",
                              f"BindReadOnlyPaths={base}/setup.sql:/lab/setup.sql"])
                continue
            if role=="probe" and line.startswith("ExecStart="):
                lines.append(f"BindReadOnlyPaths={base}/serving/public:/lab/public")
            lines.append(line)
        units[unit]="\n".join(lines)+"\n"
    units[names["slice"]]=plan.units(trial,schema)[names["slice"]]
    return units


def permitted_decoder_target(lib, library_root, target):
    return (lib in ("blas","lapack") and target.parent==library_root/lib and
            re.fullmatch(r"lib"+lib+r"\.so\.3(?:\.[0-9]+)+",target.name) is not None)


def decoder_library_target(lib, library_root, first):
    intermediate=library_root/lib/("lib"+lib+".so.3")
    if first==intermediate:
        native.check(first.is_symlink() and first.lstat().st_uid==0,"decoder package intermediate")
        next_hop=first.readlink()
        first=next_hop if next_hop.is_absolute() else first.parent/next_hop
    native.check(permitted_decoder_target(lib,library_root,first),"decoder package filename")
    return first


def ffmpeg_alternatives(root, library_root=Path("/usr/lib/x86_64-linux-gnu"), alternatives=Path("/etc/alternatives")):
    # Ubuntu resolves two SONAMEs through /etc/alternatives. Mirror the verified
    # relative-to-root relationship without mounting the host alternatives directory.
    for lib in ("blas","lapack"):
        soname=f"lib{lib}.so.3"
        entry=library_root/soname
        alias=alternatives/(soname+"-x86_64-linux-gnu")
        native.check(entry.is_symlink() and entry.readlink()==alias and alias.is_symlink(),"decoder library alias")
        native.check(alias.lstat().st_uid==0 and entry.lstat().st_uid==0,"decoder alias custody")
        dest=decoder_library_target(lib,library_root,alias.readlink())
        native.check(dest.resolve()==dest and dest.is_file() and
                     dest.stat().st_uid==0 and not dest.stat().st_mode&0o022,"decoder package target")
        copied=root/"etc/alternatives"/alias.name
        copied.parent.mkdir(mode=0o755,parents=True,exist_ok=True)
        copied.parent.chmod(0o755)
        copied.symlink_to("/usr/lib/x86_64-linux-gnu/"+lib+"/"+dest.name)


def stage(trial, pkg):
    n=native.identifiers(trial)
    base=native.ROOT/trial
    require=native.check
    require(os.geteuid()==0 and base.resolve()==base and base.is_mount() and base.stat().st_uid==0
            and not base.stat().st_mode&0o077, "restore workspace")
    fs=os.statvfs(base)
    require(31*1024**3 < fs.f_blocks*fs.f_frsize <= DISK, "workspace size")
    plan.allowed_time(plan.datetime.now(plan.timezone.utc))
    for file in (*MODULES,*native.FILES):
        p=pkg/file
        require(p.is_file() and p.resolve()==p and p.stat().st_uid==0 and not p.stat().st_mode&0o022, "module custody")
    require(all(not (native.SYSTEM/n[k]).exists() for k in ("db","app","probe","slice")), "unit collision")
    meta=json.loads((base/"restored-input.json").read_bytes())
    schema=plan.clone_schema(meta["schema"])
    tables=[plan.identifier(s) for s in meta["tables"]]
    require(tables==sorted(set(tables)) and {"tracks","site_settings","users"}<=set(tables)
            and len(tables)==43 and meta["snapshot_id"]==plan.SNAPSHOT
            and re.fullmatch("[0-9a-f]{64}",meta["manifest_sha256"]), "source identity")
    dump=base/"restored.sql"
    require(dump.resolve()==dump and dump.is_file() and dump.stat().st_uid==0 and dump.stat().st_nlink==1
            and 0<dump.stat().st_size<=16*1024**2 and native.sha(dump)==meta["dump_sha256"], "dump binding")
    jar=base/"serving/app.jar"
    require(jar.resolve()==jar and jar.is_file() and native.sha(jar)==plan.JAR, "release binding")
    for name in ("mysql","mysql-run","logs"):
        native.newdir(base/name,0o700)
    for role in ("db","app","probe"):
        for prefix in ("tmp","vartmp"):
            native.newdir(base/f"{prefix}-{role}",0o1777)
    tools=native.skeleton(base,pkg,extra_bin=["/usr/bin/mysqldump"]+(["/usr/bin/ffmpeg"] if Path("/usr/bin/ffmpeg").is_file() else []))
    if "/usr/bin/ffmpeg" in tools: ffmpeg_alternatives(base/"rootfs")
    lab=base/"rootfs/lab"
    for file in MODULES: native.content(lab/file,(pkg/file).read_bytes())
    native.content(lab/"input.json",json.dumps({k:meta[k] for k in ("schema","tables","dump_sha256")}).encode())
    for file in ("restored.sql","setup.sql"): native.content(lab/file,b"")
    # root-owned volume is mode 0700; only PID1 binds these fresh credentials into their respective roles.
    pwd, props=plan.fresh_clone_credentials()
    native.content(base/"clone.properties",props)
    native.content(base/"read.cnf",f"[client]\nprotocol=tcp\nhost=127.0.0.1\nport=19306\nuser=atsrestoreapp\npassword={pwd}\ndatabase={schema}\n".encode())
    setup=[f"CREATE USER 'atsrestoreapp'@'127.0.0.1' IDENTIFIED BY '{pwd}';",*plan.grants(schema,tables),
           f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{secrets.token_urlsafe(32)}';","SET GLOBAL super_read_only=ON;"]
    native.content(base/"setup.sql","\n".join(setup).encode())
    rows=definitions(base,trial,tools,schema)
    for name,data in rows.items(): native.content(native.SYSTEM/name,data.encode(),0o644)
    native.content(base/"unit-pins.json",json.dumps({k:native.sha(native.SYSTEM/k) for k in rows}).encode(),0o600)
    subprocess.run(["/usr/bin/systemd-analyze","verify",*[str(native.SYSTEM/k) for k in rows]],check=True,timeout=45)
    subprocess.run(["/usr/bin/systemctl","daemon-reload"],check=True,timeout=45)
    print("FULL_RESTORE_STAGED",flush=True)


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[1]!="stage": raise SystemExit("expected stage TRIAL PACKAGE")
    stage(sys.argv[2],Path(sys.argv[3]))
