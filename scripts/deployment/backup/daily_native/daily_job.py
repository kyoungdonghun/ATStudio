"""Finite ATStudio daily service. Only an installed, armed native unit can dispatch."""
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import socket
import errno
import sys
import time

CODE=Path(__file__).resolve().parent
sys.path.insert(0,str(CODE))
import backup_protocol as p
import backup_runtime as rt
import live_service_capture as live
import online_capture as online
import online_scheduled_dispatch as schedule
import outer_recovery as outer
import pilot_capture_inputs as inputs
from daily_observe import BASE, JAR, OLD, OLD_RUN, load, observe, previous_config, require, sha

POLICY="ats-pilot-20261205"
FIRST="2026-12-05"
KST=dt.timezone(dt.timedelta(hours=9))
WORKER="atstudio-daily-backup.service"
WATCH=Path("/run/atstudio-daily-cache")
SPOOL=Path("/var/lib/atstudio-daily-receipts")/POLICY
VAULT=Path("/etc/atstudio/backup-daily")
MAP={"config":"online-v2.json","online_approval":"online-approval.json","attachment":"attachment.json",
     "authority":"attachment-authority.json","pins":"code-pins.json","runtime_proof":"attachment-runtime-proof.json"}


def unique(path,value):
    if not path.exists():
        rt.create_bytes(path,p.encoded(value))
    require(path.read_bytes()==p.encoded(value),"DAILY_IMMUTABLE_CHANGED")


def custody():
    manifest=load(CODE/"custody.json")
    require(all(sha(rt.checked_path(CODE/name,trusted=True))==value for name,value in manifest.items()),"DAILY_CUSTODY")
    require(not any(CODE.rglob("*.pyc")),"DAILY_BYTECODE")
    return sha(CODE/"custody.json")


def config_for_day():
    old,sources=previous_config()
    baseline=dict(version=1,machine_sha256=old["online"]["machine_sha256"],boot_sha256=old["online"]["boot_sha256"],services=sources)
    file=BASE/"source-baseline.json"
    require(file.read_bytes()==p.encoded(baseline),"DAILY_SOURCE_BASELINE_CHANGED")
    old.update(daily_source_baseline=dict(path=str(file),sha256=sha(file)),daily_app_jar=str(JAR),
               pilot_min_start_seconds=1650,hook_binary=str(CODE/"online_capture.py"),hook_sha256=sha(CODE/"online_capture.py"))
    old["recovery_gate"]["owner_unit"]=WORKER
    previous=old["expected_filesystems"]
    for field in ("work_dir","temp_dir","cache_dir"):
        previous.pop(old[field])
        directory=BASE/field
        previous[str(directory)]=directory.stat().st_dev
        old[field]=str(directory)
    require(all(Path(q).stat().st_dev==expected for q,expected in previous.items()),"DAILY_FILESYSTEM_CHANGED")
    return inputs.bind_config(old,CODE,online.DAILY_COST_MODEL)


def capture_scope():
    inv=os.environ.get("INVOCATION_ID","")
    require(re.fullmatch("[0-9a-f]{32}",inv),"DAILY_UNIT_INVOCATION")
    announce=Path("/run/atstudio-daily-worker/invocation")
    announce.write_text(inv);announce.chmod(0o444)
    end=time.monotonic()+12
    observed=WATCH/("armed-"+inv)
    while not observed.is_file() and time.monotonic()<end:
        time.sleep(.1)
    require(observed.is_file() and observed.stat().st_uid==observed.parent.stat().st_uid and not observed.stat().st_mode & 0o022 and
            load(WATCH/("armed-"+inv))=={"scoped_cache":True},"DAILY_SUPERVISION_MISSING")
    s=dict(l.split(":",1) for l in Path("/proc/self/status").read_text().splitlines() if ":" in l)
    caps=sum(1<<k for k in (0,1,2,3))
    require(int(s["CapEff"],16)==int(s["CapBnd"],16)==caps and int(s["NoNewPrivs"])==1
            and int(s["Seccomp"])==2 and Path("/proc/self/cgroup").read_text().strip()=="0::/system.slice/"+WORKER,"DAILY_CONFINEMENT")
    c,b=previous_config()
    masked={l.split()[4] for l in Path("/proc/self/mountinfo").read_text().splitlines()}
    require(all({"/proc/"+str(v["pid"])+"/mem","/proc/"+str(v["pid"])+"/task"}<=masked for v in b.values()),"DAILY_SOURCE_MASKS")
    return inv


def export(config,day):
    subprocess.run([sys.executable,"-s","-B",str(CODE/"daily_receipt.py"),POLICY,day,
                    "--state-dir",config["state_dir"],"--hmac-key",str(VAULT/"hmac.key"),"--out-dir",str(SPOOL)],check=True)


def main():
    started=time.monotonic()
    os.environ["ATSTUDIO_BACKUP_STARTED_MONOTONIC"]=str(started)
    os.umask(0o077)
    inv=capture_scope()
    package=custody()
    config,pins=config_for_day()
    outer.native_owner(config)
    online.validate_online(config)
    for binary,definition in (("hook",config),("restic",config),("mysql",config["online"]),("mysqldump",config["online"])):
        path=rt.checked_path(definition[binary+"_binary"],trusted=True)
        require(os.access(path,os.X_OK) and sha(path)==definition[binary+"_sha256"],"DAILY_BINARY_CUSTODY")
    require(Path(config["release_link"]).resolve(strict=True)==Path(config["release_root"]),"DAILY_RELEASE_DRIFT")
    subprocess.run([sys.executable,"-s","-B",str(CODE/"daily_receipt.py"),"--help"],stdout=subprocess.DEVNULL,check=True)
    unit=Path("/etc/systemd/system")/WORKER
    require(sha(unit)==load(BASE/"unit-pins.json")[WORKER],"DAILY_UNIT_DRIFT")
    values={k:subprocess.check_output(["systemctl","show",WORKER,"-p",k,"--value"],text=True).split() for k in ("IPAddressDeny","IPAddressAllow")}
    configured=next(l.split("=",1)[1].split() for l in unit.read_text().splitlines() if l.startswith("IPAddressAllow="))
    require(set(configured)==set(values["IPAddressAllow"]) and set(values["IPAddressDeny"])=={"0.0.0.0/0","::/0"} and "127.0.0.1/32" not in configured,"DAILY_EGRESS_DRIFT")
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as probe:probe.sendto(b"",("127.0.0.1",443))
    except OSError as exc:
        require(exc.errno in (errno.EACCES,errno.EPERM),"DAILY_EGRESS_DENIAL_UNKNOWN")
    else:raise p.GateError("DAILY_EGRESS_UNRESTRICTED")
    day=dt.datetime.now(KST).date().isoformat()
    policy=schedule.make_daily_policy(POLICY,FIRST,config,pins)
    commissioning=not (BASE/"armed.json").exists()
    if not commissioning:
        require(load(BASE/"armed.json")=={"policy_sha256":p.digest(p.encoded(policy)),"custody_sha256":package}
                and load(BASE/"policy.json")==policy, "DAILY_ARM_CHANGED")
        run,start,end=schedule.window(policy,time.time())
    folder=BASE/"inputs"/inv
    folder.mkdir(mode=0o700)
    rt.LinuxMonitor(config,time.time()+1730).tick(force=True,projected=True)
    preflight=BASE/"preflight"/CODE.name if commissioning else BASE
    baseline=load(preflight/"storage-baseline.json") if (preflight/"storage-baseline.json").exists() else None
    require(commissioning or baseline is not None,"DAILY_STORAGE_BASELINE_MISSING")
    with rt.operations_lock(Path(config["lock_file"])) as held:
        listing,observations=observe(config,folder,baseline,held)
    online.verify_pilot_cost(config,{"scenario":observations["scenario"],"observed_at":observations["observed_at"]})
    with outer.gate(config) as holder:
        outer.pins(config)
        outer.scan(config,holder)
    if commissioning:
        require(time.monotonic()-started<policy["start_grace_seconds"],"DAILY_START_GRACE")
        require(len(listing["snapshots"])==7,"DAILY_ARM_BASELINE_COUNT")
        unique(preflight/"storage-baseline.json",dict(original_snapshots=listing["snapshots"],bytes=listing["bytes"],listing_sha256=listing["listing_sha256"]))
        (preflight/"invocation").write_text(inv)
        unique(preflight/"policy.json",policy)
        unique(preflight/"commissioned.json",dict(policy_sha256=p.digest(p.encoded(policy)),custody_sha256=package))
        print("DAILY_ARM_PREFLIGHT_PASS",round(time.monotonic()-started,2),"seconds",flush=True)
        return
    # Revalidate the real clock after live reads. No late or manual catch-up.
    now=time.time()
    require(schedule.window(policy,now)==(run,start,end) and time.monotonic()-started<60,"DAILY_START_GRACE")
    rows=inputs.assemble(config,observations,CODE,folder,run,now,max_not_after=start+1800,schedule=policy)
    for n,value in rows.items():unique(folder/n,value)
    c=rows["online-v2.json"]
    online.verify_proofs(c,now,run,p.digest(outer.raw_state(c)),load(Path(c["state_dir"])/"online-state.json").get("updated_at"))
    paths={k:folder/n for k,n in MAP.items()}
    values={k:rows[n] for k,n in MAP.items()}
    backend=live.NativeBackend(c,values["online_approval"],values["attachment"],paths,values)
    state=Path(c["state_dir"])/"online-scheduled-ledger"
    try:
        result=schedule.dispatch_attached(state,c,values["online_approval"],policy,values["pins"],values["attachment"],
                   values["authority"],rows["attachment-runtime-proof.json"],backend,time.time())
    except Exception:
        try:export(c,day)
        except Exception:pass  # The independent client still diagnoses a missed receipt.
        raise
    require(result.get("status")=="COMPLETE","DAILY_DISPATCH_INCOMPLETE")
    export(c,day)
    print("DAILY_VERIFIED_RELEASE_AND_RECEIPT",day,flush=True)


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        import traceback
        line=traceback.extract_tb(exc.__traceback__)[-1]
        print("DAILY_HOLD",str(exc)[:85] if isinstance(exc,p.GateError) else type(exc).__name__,Path(line.filename).name,line.lineno,flush=True)
        raise SystemExit(2)
