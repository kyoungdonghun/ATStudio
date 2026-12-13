"""One-time, finite pilot worker rebind; the original service/DB and timer are never controlled here."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT=Path("/var/lib/atstudio-backup/ats-pilot-20261205")
LIB=Path("/usr/local/lib/atstudio-backup/ats-pilot-20261205")
UNITS=Path("/etc/systemd/system")
WORKER="atstudio-daily-backup.service"
WATCH="atstudio-daily-cache.service"
TIMER="atstudio-daily-backup.timer"
ORIGINAL="d234459eea7e0eef5ab26bd10a0bf493baa7e1c920190a240c553e9365712237"
PACKAGES={"candidate":"be9994bc8b230c445bdb5472ec7420ef30180267a051bbcaf762e3ff85e47703",
          "rollback":"c4e2d3f47e4b30e82c393d55d7a4ce5b97565ea53a05d561c628248694c8e2e9",
          "fallback":"682ee6fe77413f38e268081be2b43438edb797819dcfcc1a4483c3f52350fef0"}
ROLES={"candidate":"d467986d176b78d8eec14994dac578ef93b07bce4cb3b9c59c9a9336c6998bb3",
       "rollback":"199465b5b8f6cdb9a61e43916a305ff7a21941dcc9dfd74a04f2ec6370a83033",
       "fallback":"199465b5b8f6cdb9a61e43916a305ff7a21941dcc9dfd74a04f2ec6370a83033"}
JAR=Path("/opt/atstudio/releases/20261123-b1-library/app.jar")
KST=dt.timezone(dt.timedelta(hours=9))
SPOOL=Path("/var/lib/atstudio-daily-receipts/ats-pilot-20261205")
def need(ok,code):
    if not ok:raise ValueError(code)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def hashfile(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def read(p):return json.loads(p.read_bytes())
def run(args,limit=20):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=limit)
    need(p.returncode==0,"COMMAND_"+Path(args[0]).name)
    return p.stdout.decode().strip()
def prop(unit,key):return run(["systemctl","show","-p",key,"--value",unit])
def own(path,private=False):
    for p in [*reversed(path.parents),path]:
        st=p.lstat();need(not stat.S_ISLNK(st.st_mode) and st.st_uid==0 and not st.st_mode&0o022,"PATH_CUSTODY")
    if private:need(not path.stat().st_mode&0o077,"PRIVATE_PATH")
def fsyncdir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def exact_file(p,raw,mode=0o600):
    if not p.exists():
        with p.open("xb") as f:
            f.write(raw);f.flush();os.fchmod(f.fileno(),mode);os.fsync(f.fileno())
        fsyncdir(p.parent)
    own(p)
    need(p.is_file() and p.stat().st_nlink==1 and stat.S_IMODE(p.stat().st_mode)==mode and p.read_bytes()==raw,"FILE_"+p.name)
def mkdir(p,mode):
    if not p.exists():
        p.mkdir(mode=mode);p.chmod(mode);fsyncdir(p.parent)
    own(p);need(p.is_dir() and stat.S_IMODE(p.stat().st_mode)==mode,"DIRECTORY_"+p.name)
def ready_time():
    now=dt.datetime.now(KST)
    need(now.date()==dt.date(2026,12,6) and now.hour>=4 or
         now.date()==dt.date(2026,12,7) and now.hour<2,"OUTSIDE_MAINTENANCE_WINDOW")
    need(prop(TIMER,"ActiveState")=="active" and run(["systemctl","is-enabled",TIMER])=="enabled","TIMER_INACTIVE")
    need(prop(WORKER,"ActiveState") in {"inactive","failed"} and prop(WATCH,"ActiveState") in {"inactive","failed"},
         "BACKUP_IN_FLIGHT")
def source_row(live,expected):
    row=live.NativeBackend.show(expected["unit"])
    need(row["ActiveState"]=="active" and row["SubState"]=="running" and row["ControlPID"]=="0","SERVICE_NOT_RUNNING")
    pid=int(row["MainPID"]);pr=Path("/proc")/str(pid);exe=(pr/"exe").resolve(strict=True)
    fragment=Path(row["FragmentPath"]);own(exe);own(fragment)
    status=dict(x.split(":",1) for x in (pr/"status").read_text().splitlines() if ":" in x)
    u=list(map(int,status["Uid"].split()));g=list(map(int,status["Gid"].split()))
    need(len(set(u))==len(set(g))==1 and (pr/"cgroup").read_text().strip()=="0::"+row["ControlGroup"],"PROCESS_OWNERSHIP")
    start=lambda:int((pr/"stat").read_text().rpartition(")")[2].split()[19])
    ticks=start()
    value=dict(unit=expected["unit"],pid=pid,start_ticks=ticks,invocation_id=row["InvocationID"],cgroup=row["ControlGroup"],
               exe=str(exe),exe_sha256=hashfile(exe),cmdline_sha256=hashfile(pr/"cmdline"),unit_fragment=str(fragment),
               unit_sha256=hashfile(fragment),uid=u[0],gid=g[0],netns_inode=(pr/"ns/net").stat().st_ino)
    need(live.NativeBackend.show(expected["unit"])==row and start()==ticks,"SOURCE_CHANGED_DURING_READ")
    live.validate_service(value)
    return value
def worker_code(unit_content):
    lines=unit_content.decode().splitlines()
    start=[s for s in lines if s.startswith("ExecStart=")]
    need(len(start)==1,"WORKER_START")
    a=start[0].removeprefix("ExecStart=/usr/bin/python3 -s -B ")
    p=Path(a)
    need(p.parent.parent==LIB and p.name=="daily_job.py" and p.parent.name in {ORIGINAL,*PACKAGES.values()},"UNEXPECTED_WORKER")
    return p.parent

def active_code():return worker_code((UNITS/WORKER).read_bytes())

def allowed_predecessor(role,predecessor):
    return predecessor in {"candidate":{ORIGINAL,PACKAGES["rollback"]},
                           "rollback":{ORIGINAL,PACKAGES["candidate"]},
                           "fallback":{PACKAGES["rollback"],PACKAGES["candidate"]}}[role]

def signed_days(module):
    keypath=Path("/etc/atstudio/backup-daily/hmac.key");own(keypath,private=True)
    secret=keypath.read_bytes();need(len(secret)==32,"MONITOR_KEY")
    rows={}
    for seq,d in enumerate((5,6),1):
        day=dt.date(2026,12,d);path=SPOOL/(day.isoformat()+".json")
        own(path);need(path.stat().st_nlink==1 and path.stat().st_size<=65536,"MONITOR_PACKET")
        packet=path.read_bytes()
        value=module.verify_artifact(packet,secret,module.POLICY,module.TARGET,time.time())
        need(value["sequence"]==seq and value["dispatch_code"] is None and value["state"].get("last_good"),
             "MONITOR_HISTORY_UNVERIFIED")
        rows[day.isoformat()]=sha(packet)
    return rows

def immutable_old(active,saved_worker=None):
    gen=ROOT if active.name==ORIGINAL else ROOT/"release-bindings"/active.name
    pins=read(gen/"unit-pins.json")
    need(set(pins)=={WORKER,WATCH,TIMER},"UNIT_SET")
    need(all((sha(saved_worker) if saved_worker is not None and k==WORKER else hashfile(UNITS/k))==v for k,v in pins.items()),"PRIOR_UNIT_DRIFT")
    policy=read(gen/"policy.json");armed=read(gen/"armed.json")
    need(armed=={"policy_sha256":sha(enc(policy)),"custody_sha256":hashfile(active/"custody.json")},"PRIOR_ARM_ID")
    oldmanifest=read(active/"custody.json")
    need(all(hashfile(active/n)==v for n,v in oldmanifest.items()),"PRIOR_PACKAGE_DRIFT")
    if active.name==ORIGINAL:need(armed["custody_sha256"]=="f58b1887f84c3c3f884e6b6bd13b7a1fc86f241cb1f6899aa262e8a2250d702b","ORIGINAL_CUSTODY")
    return gen,pins,armed
def unpack(zpath,code):
    own(zpath)
    need(hashfile(zpath)==code.name,"PACKAGE_DIGEST")
    mkdir(code,0o755)
    with zipfile.ZipFile(zpath) as z:
        names=z.namelist();need(len(names)==len(set(names))<=55,"PACKAGE_SIZE")
        for name in names:
            need(re.fullmatch("[a-zA-Z0-9_-]+\\.(py|json|md)",name),"PACKAGE_NAME")
            exact_file(code/name,z.read(name),0o555 if name=="online_capture.py" else 0o444)
    need(set(p.name for p in code.iterdir())==set(names),"PACKAGE_MEMBERS")
def setup(role,code,zpath):
    import sys
    ready_time()
    need(hashfile(JAR)==ROLES[role] and JAR.resolve(strict=True)==JAR,"JAR_ID")
    active=active_code()
    need(allowed_predecessor(role,active.name),"WRONG_PREDECESSOR")
    # A candidate dry-run may fail before arming. Its recorded predecessor is still authoritative.
    active_gen=ROOT if active.name==ORIGINAL else ROOT/"release-bindings"/active.name
    if not (active_gen/"armed.json").exists():
        need(role in {"rollback","fallback"} and active.name==PACKAGES["candidate"] and
             hashfile(UNITS/WORKER)==read(active_gen/"unit-pins.json")[WORKER],"UNARMED_PREDECESSOR")
        saved=(active_gen/"previous-worker.service").read_bytes()
        prior=worker_code(saved)
        need(allowed_predecessor("candidate",prior.name),"UNARMED_CANDIDATE_LINEAGE")
        hist_gen,_,prev_arm=immutable_old(prior,saved_worker=saved)
    else:
        prior=active;hist_gen,_,prev_arm=immutable_old(active)
    unpack(zpath,code)
    sys.path.insert(0,str(code))
    import daily_job as job, live_service_capture as live, release_history as hist
    import daily_receipt
    mkdir(ROOT/"release-bindings",0o700);gen=ROOT/"release-bindings"/code.name;mkdir(gen,0o700)
    oldbaseline=read(ROOT/"source-baseline.json")
    for f,pathname in (("machine_sha256","/etc/machine-id"),("boot_sha256","/proc/sys/kernel/random/boot_id")):
        need(sha(Path(pathname).read_bytes().strip())==oldbaseline[f],"HOST_DRIFT")
    services={k:source_row(live,v) for k,v in oldbaseline["services"].items()}
    need(services["db"]==oldbaseline["services"]["db"],"DB_DRIFT")
    before=oldbaseline["services"]["app"];after=services["app"]
    need(all(after[k]==v for k,v in before.items() if k not in {"pid","start_ticks","invocation_id","netns_inode"}),"APP_CONFIG_DRIFT")
    need(after["invocation_id"]!=before["invocation_id"] and after["netns_inode"]==before["netns_inode"],"APP_INVOCATION_OR_NETWORK")
    exact_file(gen/"source-baseline.json",enc({**oldbaseline,"services":services}))
    c,_=job.previous_config()
    need(Path(c["release_link"]).resolve(strict=True)==JAR.parent==Path(c["release_root"]),"RELEASE_LINK")
    ledger=Path(c["state_dir"])/"online-scheduled-ledger";own(ledger,True)
    anchor=read(ledger/"identity.json")
    need(anchor=={"policy_sha256":read(ROOT/"armed.json")["policy_sha256"]},"LEDGER_ANCHOR")
    previous=read(hist_gen/"history.json")["attempts"] if prior.name!=ORIGINAL else {}
    dates=[dt.date(2026,12,j) for j in (5,6)]
    days={}
    for day in dates:
        rid=daily_receipt.run_id(day)
        days[rid]=previous.get(rid,{}).get("policy_sha256",prev_arm["policy_sha256"])
    history=hist.inspect_history(ledger,anchor,days,previous)
    exact_file(gen/"history.json",enc({"anchor":anchor,"attempts":history}))
    exact_file(gen/"monitor-history.json",enc(signed_days(daily_receipt)))
    prev=(UNITS/WORKER).read_bytes()
    updated=prev.replace(str(active/"daily_job.py").encode(),str(code/"daily_job.py").encode())
    need(updated!=prev and prev.count(str(active/"daily_job.py").encode())==1,"WORKER_EXEC_BINDING")
    active_mask=read(active_gen/"source-baseline.json")["services"]["app"]["pid"]
    for n in ("mem","task"):
        old=f"/proc/{active_mask}/{n}".encode()
        need(updated.count(old)==1,"PREVIOUS_PROC_MASK")
        updated=updated.replace(old,f"/proc/{after['pid']}/{n}".encode())
    exact_file(gen/"previous-worker.service",prev)
    exact_file(gen/"atstudio-daily-backup.service",updated)
    pins={k:(sha(updated) if k==WORKER else hashfile(UNITS/k)) for k in (WORKER,TIMER,WATCH)}
    exact_file(gen/"unit-pins.json",enc(pins))
    cfg,pins2=job.config_for_day()
    computed=job.schedule.make_daily_policy(job.POLICY,job.FIRST,cfg,pins2)
    priorpol=read(hist_gen/"policy.json")
    need(all(computed[k]==priorpol[k] for k in computed if k not in {"config_subject_sha256","pins_sha256"}),"SCHEDULE_SCOPE_CHANGED")
    exact_file(gen/"expected-policy.json",enc(computed));mkdir(ROOT/"preflight"/code.name,0o700)
    run(["systemd-analyze","verify",str(gen/WORKER)],60)
    return gen

def activate(role,gen):
    ready_time()
    need(hashfile(JAR)==ROLES[role] and (UNITS/WORKER).read_bytes()==(gen/"previous-worker.service").read_bytes(),"ACTIVATE_CAS")
    fd,tmp=tempfile.mkstemp(dir=UNITS,prefix=".atstudio-rebind-")
    with os.fdopen(fd,"wb") as f:
        f.write((gen/WORKER).read_bytes());f.flush();os.fchmod(f.fileno(),0o644);os.fsync(f.fileno())
    os.replace(tmp,UNITS/WORKER);fsyncdir(UNITS)
    run(["systemctl","daemon-reload"])
    need(active_code().name==gen.name and str(LIB/gen.name/"daily_job.py") in prop(WORKER,"ExecStart"),"MANAGER_EXEC_BINDING")

def check_schedule(code):
    pins=read(ROOT/"release-bindings"/code.name/"unit-pins.json")
    need(all(hashfile(UNITS/k)==v for k,v in pins.items()),"UNIT_CHECKSUM")
    need(active_code()==code and str(code/"daily_job.py") in prop(WORKER,"ExecStart")
         and prop(TIMER,"ActiveState")=="active" and run(["systemctl","is-enabled",TIMER])=="enabled","EFFECTIVE_SERVICE")
    expected=int(dt.datetime(2026,12,7,3,tzinfo=KST).timestamp())
    next_epoch=int(run(["date","--date="+prop(TIMER,"NextElapseUSecRealtime"),"+%s"]))
    need(next_epoch==expected,"SCHEDULE_DRIFT")

def probe(role,code):
    ready_time();check_schedule(code)
    gen=ROOT/"release-bindings"/code.name
    need(not (gen/"armed.json").exists() and hashfile(JAR)==ROLES[role],"ALREADY_ARMED_OR_WRONG_RELEASE")
    pre=ROOT/"preflight"/code.name
    run(["systemctl","start","--no-block",WORKER])
    kernel=False;since=time.monotonic();inv=None
    while time.monotonic()-since<110:
        state=prop(WORKER,"ActiveState")
        if state in ("active","activating"):
            live=prop(WORKER,"InvocationID")
            if re.fullmatch("[a-f0-9]{32}",live):
                if inv:need(inv==live,"PROBE_RESTART")
                inv=live
                q=subprocess.run(["/usr/sbin/bpftool","-j","cgroup","show","/sys/fs/cgroup/system.slice/"+WORKER,"effective"],capture_output=True)
                attached=json.loads(q.stdout or b"[]") if q.returncode==0 else []
                kinds={x["attach_type"] for x in attached}
                kernel=kernel or ({"cgroup_inet_ingress","cgroup_inet_egress"}<=kinds
                                   and all(x.get("name") in {"sd_fw_ingress","sd_fw_egress"} for x in attached))
        if inv and state in ("inactive","failed"):break
        time.sleep(.1)
    need(kernel and prop(WORKER,"ActiveState")=="inactive" and prop(WORKER,"Result")=="success","NATIVE_READONLY_PROBE_FAILED")
    need((pre/"invocation").read_text()==inv and (pre/"policy.json").read_bytes()==(gen/"expected-policy.json").read_bytes(),"PROBE_BINDING")
    verify=read(pre/"commissioned.json")
    need(verify=={"custody_sha256":hashfile(code/"custody.json"),"policy_sha256":hashfile(pre/"policy.json")},"PROBE_CUSTODY")
    # At no point does commissioning create a scheduled claim or dispatch a backup.
    sys.path.insert(0,str(code))
    import daily_job as job, release_history as hist, daily_receipt
    cfg,_=job.config_for_day();line=cfg["daily_release_history"];old=line["attempts"]
    hist.inspect_history(Path(cfg["state_dir"])/"online-scheduled-ledger",line["anchor"],
                         {rid:x["policy_sha256"] for rid,x in old.items()},old)
    need(read(gen/"monitor-history.json")==signed_days(daily_receipt),"MONITOR_RECEIPT_DRIFT")
    exact_file(gen/"probe.json",enc({"invocation":inv,"bpf":kernel,"unit_sha256":hashfile(UNITS/WORKER),"seconds":round(time.monotonic()-since,2)}))
    exact_file(gen/"policy.json",(pre/"policy.json").read_bytes())
    exact_file(gen/"armed.json",enc(verify));check_schedule(code)
    return {"armed":True,"completedPriorClaims":len(old),"probeSeconds":read(gen/"probe.json")["seconds"],"next":"2026-12-07T03:00:00+09:00"}

if __name__=="__main__":
    sys.dont_write_bytecode=True
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["prepare","activate","probe","status"])
    p.add_argument("role",choices=sorted(PACKAGES))
    p.add_argument("--bundle",type=Path)
    args=p.parse_args();os.umask(0o077)
    try:
        need(os.geteuid()==0 and sys.platform=="linux","NATIVE_ROOT")
        code=LIB/PACKAGES[args.role];gen=ROOT/"release-bindings"/code.name
        if args.action=="prepare":setup(args.role,code,args.bundle)
        if args.action=="activate":activate(args.role,gen)
        if args.action=="probe":print(json.dumps(probe(args.role,code)))
        if args.action=="status":
            check_schedule(code)
            sys.path.insert(0,str(code))
            import daily_job as current, daily_receipt
            cfg,ps=current.config_for_day()
            policy=current.schedule.make_daily_policy(current.POLICY,current.FIRST,cfg,ps)
            need(hashfile(JAR)==ROLES[args.role] and read(gen/"armed.json")==
                 {"policy_sha256":sha(enc(policy)),"custody_sha256":current.custody()}
                 and read(gen/"policy.json")==policy and signed_days(daily_receipt)==read(gen/"monitor-history.json"),"ARMED_STATE")
        print("PASS",args.action,args.role)
    except Exception as e:
        print("HOLD",str(e) if isinstance(e,ValueError) else type(e).__name__)
        raise SystemExit(2)
