"""WI009 pilot capture. Bind observed native facts and retain the sole operation claim."""
import configparser
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import urllib.parse
import zipfile

import boto3
from botocore.config import Config

BASE = Path("/var/lib/atstudio-backup/wi009-pilot-20261203")
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import backup_protocol as proto
import backup_runtime as rt
import live_service_capture as live
import online_capture as online
import outer_recovery as outer
from pilot_capture_inputs import assemble, stamp

RUN = "d00f37964a464153aa98007f067dc009"
HIST = Path("/var/lib/atstudio-online-trial/c6c509b3d6ed48c09d772e48389a2667/inputs/online-v2.json")
RELEASE = Path("/opt/atstudio/releases/20261123-b1-library")
EXPECTED_JAR = "199465b5b8f6cdb9a61e43916a305ff7a21941dcc9dfd74a04f2ec6370a83033"
EVIDENCE = BASE / "evidence"

def require(v, why):
    if not v:
        raise RuntimeError(why)

def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def run(args, **opts):
    proc=subprocess.run(args,capture_output=True,timeout=40,**opts)
    require(proc.returncode==0,"CHILD_"+Path(args[0]).name)
    return proc.stdout

def evidence(label, value):
    raw=proto.encoded(value)
    p=EVIDENCE/(label+"-"+proto.digest(raw)+".json")
    if not p.exists():rt.create_bytes(p,raw)
    require(p.read_bytes()==raw,"EVIDENCE_MISMATCH")
    return proto.digest(raw)

def tuple_for(un):
    row=live.NativeBackend.show(un); pid=int(row["MainPID"]);p=Path("/proc")/str(pid)
    status=dict(v.split(":",1) for v in (p/"status").read_text().splitlines() if ":" in v)
    return dict(unit=un,pid=pid,start_ticks=int((p/"stat").read_text().rpartition(")")[2].split()[19]),invocation_id=row["InvocationID"],
                cgroup=row["ControlGroup"],exe=str((p/"exe").resolve()),exe_sha256=sha(p/"exe"),cmdline_sha256=sha(p/"cmdline"),
                unit_fragment=row["FragmentPath"],unit_sha256=sha(row["FragmentPath"]),uid=int(status["Uid"].split()[0]),
                gid=int(status["Gid"].split()[0]),netns_inode=(p/"ns/net").stat().st_ino)

def gather(config,inp):
    observed_start=time.time()
    source={k:tuple_for(v) for k,v in {"app":"atstudio.service","db":"atstudio-db.service"}.items()}
    jar=RELEASE/"app.jar"
    require(sha(jar)==EXPECTED_JAR and (RELEASE/"frontend/index.html").is_file(),"WRONG_RELEASE")
    pid=source["app"]["pid"]
    args=Path(f"/proc/{pid}/cmdline").read_bytes().decode().split("\0")
    require(args[args.index("-jar")+1]==str(jar),"WRONG_APP_RELEASE")
    props={k.partition("=")[0].removeprefix("--"):k.partition("=")[2] for k in args if k.startswith("--") and "=" in k}
    mode={k:({"true":True,"false":False}.get(props.get(k),props.get(k))) for k in live.EFFECTIVE_MODE}
    require(mode==live.EFFECTIVE_MODE and props.get("app.listening.pilot-enabled")=="true","WRONG_PILOT_MODE")
    on=config["online"]; gate=config["recovery_gate"]
    on.update(app_uid=source["app"]["uid"],app_gid=source["app"]["gid"],bridge_dir=props["app.storage.capture-control-path"],
              machine_sha256=proto.digest(Path("/etc/machine-id").read_bytes().strip()),
              boot_sha256=proto.digest(Path("/proc/sys/kernel/random/boot_id").read_bytes().strip()))
    require(socket.gethostname()==config["target_host"],"HOST_DRIFT")
    gate.update(owner_unit="atstudio-backup-wi009.service",source_units={k:v["unit"] for k,v in source.items()},
                systemctl_sha256=sha("/usr/bin/systemctl"),python_sha256=sha(sys.executable))
    config.update(release_link=str(BASE/"bound-release"),release_root=str(RELEASE),hook_binary=str(CODE/"online_capture.py"),
                  hook_sha256=sha(CODE/"online_capture.py"),source_revision="WI009:<"+EXPECTED_JAR+">",
                  dirty_disposition="Exact tested pilot release and reviewed WI009 tools pinned",
                  public_root=props["app.storage.public-path"],private_root=props["app.storage.private-path"])
    # Only already approved settings, no new secret enrollment. Old release/tool copies
    # remain in their original snapshot. Capture current active known release directly.
    require(set(config["settings"])=={"/var/lib/atstudio/tmp","/opt/atstudio/releases/wi060-web-20261011","/opt/atstudio/wi067-tools"},"HIST_SETTINGS_CHANGED")
    config["settings"]=["/var/lib/atstudio/tmp"]
    require(Path(config["release_link"]).resolve(strict=True)==RELEASE,"BAD_RELEASE_REF")
    for k in ("work_dir","cache_dir","temp_dir"):
        config[k]=str(BASE/k); (BASE/k).mkdir(mode=0o700,exist_ok=True)
    for k in ("restic","mysql","mysqldump"):
        dest=config if k=="restic" else on
        require(sha(dest[k+"_binary"])==dest[k+"_sha256"],"BINARY_DRIFT")
    require(not any(p.is_file() or p.is_symlink() for p in Path(config["settings"][0]).rglob("*")),"UNEXPECTED_TMP_SOURCE")
    tmp=Path(config["settings"][0]).stat()
    on["source_ownership"]={config["settings"][0]:dict(uid=tmp.st_uid,gid=tmp.st_gid,mode=tmp.st_mode&511,device=tmp.st_dev,inode=tmp.st_ino)}
    paths=[config[k] for k in ("public_root","private_root","release_root","state_dir","work_dir","cache_dir","temp_dir")]+config["settings"]
    config["expected_filesystems"]={p:Path(p).stat().st_dev for p in paths}
    limits=config["limits"]
    limits.update(source_bytes=11_800_000_000,retrieval_bytes=11_990_000_000,dump_bytes=64*2**20,
                  metadata_bytes=32*2**20,temp_bytes=512*2**20,cache_bytes=768*2**20,
                  max_entries=12000,seconds=1800,download_kib=32768,upload_kib=32768,
                  cost_limit_krw=264,projected_cost_krw=264)
    schema=on["schema"];require(re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]*',schema),"DB_IDENTIFIER")
    sqlcmd=[on["mysql_binary"],"--defaults-extra-file="+config["mysql_defaults_file"],"--batch","--raw","--skip-column-names","-e"]
    def sql(q):return run(sqlcmd+["SET SESSION TRANSACTION READ ONLY;START TRANSACTION READ ONLY;"+q+";ROLLBACK;"]).decode().strip()
    rows=[v.split('\t') for v in sql("SELECT TABLE_NAME,TABLE_TYPE,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA='"+schema+"' ORDER BY TABLE_NAME").splitlines()]
    require(len(rows)==43 and all(x[1:]==["BASE TABLE","InnoDB"] for x in rows),"SCHEMA_CHANGED")
    on["tables"]=[x[0] for x in rows]
    require(sql("SELECT count(*) FROM "+schema+".tracks WHERE audio_processing_state IN ('PENDING','PROCESSING') OR pending_audio_file IS NOT NULL OR claimed_audio_file IS NOT NULL")=="0","MEDIA_WORK_IN_PROGRESS")
    run([on["mysqldump_binary"],"--defaults-extra-file="+config["mysql_defaults_file"],"--no-data","--single-transaction","--routines","--events","--triggers","--no-tablespaces",schema])
    hdr=b"ATS-CONTINUITY-1\n-\nEMPTY\n"
    require((Path(props["app.storage.continuity-state-path"])/"capture.state").read_bytes()==hdr+b"SHA256:"+hashlib.sha256(hdr).hexdigest().encode()+b"\nEND\n","JAVA_CAPTURE_STATE_NOT_EMPTY")
    public=Path(config["public_root"]);private=Path(config["private_root"]);mb=Path(on["bridge_dir"])
    owners=[(q.stat().st_uid,q.stat().st_gid,q.stat().st_mode&511) for q in (mb,mb/"requests",mb/"responses",mb/"claims",mb/"captures")]
    require(all(v==(source["app"]["uid"],source["app"]["gid"],0o700) for v in owners),"MAILBOX_OWNERSHIP")
    ids=lambda name:{v.name for v in (mb/name).glob("*.json")}
    require(ids("requests")==ids("responses")==ids("claims"),"MAILBOX_PENDING")
    for p in (mb/"captures").glob("*/state.json"):
        require(json.loads(p.read_bytes()).get("status") in ("RELEASED","ABORTED","ABANDONED"),"CAPTURE_ACTIVE")
    # Other trial processes must not share the service identity. Reject currently open
    # media writers outside the live service's cgroup; deployment and backup share the operation lock.
    competing=0;other_writers=0
    excluded_roots=[str(p.resolve())+"/" for p in (public,private,RELEASE)]
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            uid=proc.stat().st_uid;cg=(proc/"cgroup").read_text()
            if source["app"]["cgroup"] in cg:continue
            competing+=int(uid==source["app"]["uid"])
            for fd in (proc/"fd").iterdir():
                try:
                    target=os.readlink(fd)
                    if any(target.startswith(q) for q in excluded_roots):
                        flag=re.search(r"^flags:\s+(\d+)",(proc/"fdinfo"/fd.name).read_text(),re.M)
                        other_writers+=int(bool(int(flag[1],8)&3))
                except (FileNotFoundError,ProcessLookupError):pass
        except (FileNotFoundError,ProcessLookupError):pass
    require(competing==0 and other_writers==0,"COMPETING_SOURCE_WRITER")
    with zipfile.ZipFile(jar) as zipf:
        names=zipf.namelist()
        expected=["StorageContinuityGuard","StorageCaptureMailbox","StorageCaptureReferences","StorageMutationCoordinator"]
        require(all(any(n.endswith("/"+v+".class") for n in names) for v in expected),"ADMISSION_CODE_MISSING")
    require(sha(CODE/"release-evidence.md")==json.loads((CODE/"custody.json").read_bytes())["release-evidence.md"],"RELEASE_EVIDENCE")
    # NativeBackend independently rechecks unit health, no lifetime bound, real PIDs, cgroup and jar.
    attach={"services":source,"app_jar":str(jar),"app_jar_sha256":EXPECTED_JAR,"systemctl_sha256":gate["systemctl_sha256"]}
    require(live.NativeBackend(config,{},attach,{},{}).observe()==source,"NATIVE_UNIT_COMPARISON")
    S=sum(p.stat().st_size for r in (public,private,RELEASE) for p in r.rglob('*') if p.is_file() and not p.is_symlink())
    N=sum(1 for r in (public,private,RELEASE) for p in r.rglob('*') if p.is_file() and not p.is_symlink())
    require(S<limits["source_bytes"] and (N+3)*0.865+2*S/(32768*1024)+360<1650,"ENVELOPE_HAS_TOO_LITTLE_MARGIN")
    config["pilot_min_start_seconds"]=math.ceil((N+3)*0.865+2*S/(32768*1024)+360)
    route,acl,recovery,snap,repoid=prove_repo(config)
    term=sha(CODE/"terms-evidence.md")
    scenario=dict(approval_ref="REQ-20261203-ATS-002/WI-20261203-ATS-009",new_storage_bytes=12000000000,
                  reference_days=30,estimate_krw=264,retained_until_review=True,internal_api_and_transfer_free=True,
                  one_capture_only=True,no_automatic_prune=True,not_a_hard_cap=True,route_evidence_sha256=route,terms_evidence_sha256=term)
    jar_custody = EXPECTED_JAR.encode() in (CODE/"release-evidence.md").read_bytes() and sha(jar)==EXPECTED_JAR
    mode_ok = mode==live.EFFECTIVE_MODE
    contract = jar_custody and mode_ok and all(any(n.endswith("/"+v+".class") for n in names) for v in expected)
    guard_path = Path(config["lock_file"])
    with rt.operations_lock(guard_path) as observed_lock:
        matched_lock = observed_lock==(guard_path.stat().st_dev,guard_path.stat().st_ino)
    shared_operation = matched_lock and guard_path.is_file() and guard_path.stat().st_uid==0 and guard_path.stat().st_mode&0o022==0
    budget_ok = (N+3)*0.865+2*S/(32768*1024)+360<1650 and limits["seconds"]==1800
    t=dict(app_tuple_matched=attach["services"]==source,sole_app_writer=competing==0,
           all_media_mutations_fenced=contract,schema_release_settings_rotation_fenced=contract and shared_operation,
           no_uncoordinated_file_writers=other_writers==0,no_overlapping_deployment=shared_operation)
    rt_checks=dict(sole_app_writer=t["sole_app_writer"],no_uncoordinated_file_writers=t["no_uncoordinated_file_writers"],
                   no_overlapping_deployment=shared_operation,effective_settings_verified=mode_ok,
                   catalog_admission_verified=contract,audio_worker_admission_verified=contract,
                   private_mailbox_verified=all(v==(source["app"]["uid"],source["app"]["gid"],0o700) for v in owners),
                   catalog_audit_in_dump_verified={"tracks","storage_mutations","admin_operation_audit_logs"}<=set(on["tables"]),
                   reader_impact_and_freeze_bound_accepted=budget_ok and (CODE/"authority.md").is_file())
    ev_target=evidence("target",dict(services=source,mode=mode,jar=EXPECTED_JAR,mailbox=owners,competing_uids=competing,
                                      nonservice_media_writers=other_writers,quiescent_mailbox=len(ids("requests")),
                                      tables=on["tables"],release_evidence_sha256=sha(CODE/"release-evidence.md"),
                                      approval_sha256=sha(CODE/"authority.md"),pilot_maintenance_contract="shared operations lock; no external rollout"))
    ev_cost=evidence("cost",dict(source_bytes=S,file_count=N,scenario=scenario,route=route,authority_sha256=sha(CODE/"authority.md")))
    obs=dict(services=source,effective_mode=mode,app_jar=str(jar),app_jar_sha256=EXPECTED_JAR,scenario=scenario,target_checks=t,
             runtime_checks=rt_checks,repository_id=repoid,machine_sha256=on["machine_sha256"],boot_sha256=on["boot_sha256"],
             private_repository_verified=True,exact_snapshot_read_verified=True,recovery_snapshot_id=snap,
             observed_at=stamp(observed_start),evidence=dict(target=ev_target,repository_acl=acl,recovery_access=recovery,cost=ev_cost,runtime=ev_target))
    return config,obs

def prove_repo(c):
    ptr=urllib.parse.urlsplit(c["repository"].removeprefix("s3:"))
    require(ptr.hostname=="kridc.object.iwinv.kr" and ptr.scheme=="https" and c["s3_bucket_lookup"]=="path","UNVERIFIED_NETWORK")
    bucket=ptr.path.strip("/");require(bucket and "/" not in bucket,"BAD_REPOSITORY_LAYOUT")
    settings=configparser.ConfigParser(interpolation=None);settings.read(c["aws_credentials_file"]);cred=settings["default"]
    api=boto3.client("s3",endpoint_url="https://kridc.object.iwinv.kr",region_name=c["region"],verify=True,
                     aws_access_key_id=cred["aws_access_key_id"],aws_secret_access_key=cred["aws_secret_access_key"],
                     config=Config(signature_version="s3v4",s3={"addressing_style":"path"},retries={"max_attempts":0}))
    res=api.list_objects_v2(Bucket=bucket,MaxKeys=1000);require(not res["IsTruncated"],"INVENTORY_TRUNCATED")
    rows=sorted((v["Key"],v["Size"],v["ETag"]) for v in res["Contents"])
    identity=hashlib.sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest()
    require(identity=="f466e3636e84b7da69e1128bcfe22d08d6f81fd5559852dd67c9b9fd07584e8b","REPOSITORY_CHANGED")
    route=evidence("route",dict(endpoint=ptr.hostname,path_style=True,verified_tls=True,objects=len(rows),size=sum(v[1] for v in rows),inventory_sha256=identity))
    acl=api.get_bucket_acl(Bucket=bucket);owner=acl["Owner"]["ID"];grants=acl["Grants"]
    require(grants and all(g["Grantee"].get("Type")=="CanonicalUser" and g["Grantee"].get("ID")==owner for g in grants),"REPOSITORY_NOT_PRIVATE")
    from botocore import UNSIGNED
    from botocore.exceptions import ClientError
    try:
        api.get_bucket_policy(Bucket=bucket)
        raise RuntimeError("UNREVIEWED_BUCKET_POLICY")
    except ClientError as ex:
        require(ex.response["Error"]["Code"]=="NoSuchBucketPolicy","BUCKET_POLICY_INDETERMINATE")
    public_client=boto3.client("s3",endpoint_url="https://kridc.object.iwinv.kr",region_name=c["region"],verify=True,
                               config=Config(signature_version=UNSIGNED,s3={"addressing_style":"path"},retries={"max_attempts":0}))
    for key in ("config",next(k for k,_,_ in rows if k.startswith("data/"))):
        try:
            public_client.head_object(Bucket=bucket,Key=key)
            raise RuntimeError("UNAUTHENTICATED_ACCESS")
        except ClientError as ex:
            require(ex.response["ResponseMetadata"]["HTTPStatusCode"]==403,"ANON_PROBE_INDETERMINATE")
        a=api.get_object_acl(Bucket=bucket,Key=key)
        require(a["Grants"] and all(g["Grantee"].get("Type")=="CanonicalUser" and g["Grantee"].get("ID")==owner for g in a["Grants"]),"OBJECT_ACL_CHANGED")
    priv=evidence("acl",dict(grants=len(grants),owner_only=True,sample_head_anonymous_denied=2,owner_only_object_acls=2,bucket_policy_absent=True,permissions=sorted(g["Permission"] for g in grants),route=route))
    args=[c["restic_binary"],"--no-lock","--cache-dir",c["cache_dir"],"--limit-download","32768","-o","s3.bucket-lookup=path"]
    env=rt.restic_environment(c)
    rid=json.loads(run(args+["cat","config"],env=env))["id"];require(rid==c["repository_id"],"REPO_ID_CHANGED")
    snaps=json.loads(run(args+["snapshots","--json"],env=env));require(len(snaps)==6,"BASELINE_CHANGED")
    sid=max(snaps,key=lambda v:v["time"])["id"]
    entries=[json.loads(l) for l in run(args+["ls","--json",sid],env=env).splitlines()]
    member=next(n for n in entries if n.get("type")=="file" and 0<n.get("size",0)<65536)
    contents=run(args+["dump",sid,member["path"]],env=env);require(len(contents)==member["size"],"RECOVERY_MEMBER_MISMATCH")
    access=evidence("previous-snapshot",dict(snapshot_id=sid,repository_id=rid,size=len(contents),member_sha256=proto.digest(contents)))
    return route,priv,access,sid,rid

def main():
    os.umask(0o077)
    for name in ("evidence",):
        require((BASE/name).is_dir(),"MISSING_STAGE")
    require(not (BASE/"capture.entered").exists(),"ATTEMPT_ALREADY_ENTERED")
    for name,digest in json.loads((CODE/"custody.json").read_bytes()).items():
        require(sha(CODE/name)==digest,"STAGE_SOURCE_CHANGED")
    inp=BASE/("inputs-"+str(time.time_ns()))
    inp.mkdir(mode=0o700)
    cfg,obs=gather(json.loads(HIST.read_bytes()),inp)
    now=math.floor(time.time())
    age=time.monotonic()-float(os.environ["WI009_START_MONOTONIC"]) if sys.argv[1:]==["--execute"] else 0.0
    require(0<=age<105,"CAPTURE_START_MARGIN")
    rows=assemble(cfg,obs,CODE,inp,RUN,now,max_not_after=now+1740-age)
    # Previously written inputs cannot be silently refreshed.
    for name,value in rows.items():rt.create_bytes(inp/name,proto.encoded(value))
    config=rows["online-v2.json"];inner=rows["online-approval.json"]
    state=rt.read_json(Path(config["state_dir"])/"online-state.json")
    online.validate_online(config)
    online.verify_proofs(config,time.time(),RUN,proto.digest(outer.raw_state(config)),state.get("updated_at"))
    with outer.gate(config) as owner:
        outer.scan(config,owner)
    if sys.argv[1:]==["--prepare-only"]:
        print("NATIVE_PREFLIGHT_COMPLETE",flush=True)
        return
    require(sys.argv[1:]==["--execute"],"INVALID_OPERATION")
    outer.native_owner(config)
    rt.LinuxMonitor(config,time.time()+1700).tick(force=True,projected=True)
    approval=BASE/("egress-"+os.environ["INVOCATION_ID"]+".json")
    end=time.monotonic()+8
    while not approval.exists() and time.monotonic()<end:time.sleep(0.2)
    require(approval.is_file() and approval.stat().st_uid==0 and json.loads(approval.read_bytes())=={"ingress":True,"egress":True},"BPF_NOT_ATTESTED")
    mounts={l.split()[4] for l in Path("/proc/self/mountinfo").read_text().splitlines()}
    for v in obs["services"].values():
        pid=v["pid"]
        require({f"/proc/{pid}/mem",f"/proc/{pid}/task"}<=mounts,"SOURCE_MEM_MASK_NOT_MOUNTED")
        try:
            require(not any(Path(f"/proc/{pid}/task").iterdir()),"SOURCE_TASK_MASK_NOT_EMPTY")
        except PermissionError:
            pass
    elapsed=time.monotonic()-float(os.environ["WI009_START_MONOTONIC"])
    require(0<elapsed<105,"CAPTURE_START_MARGIN")
    online.verify_pilot_window(config,inner,time.time())
    entered=BASE/"capture.entered";rt.create_bytes(entered,proto.encoded(dict(run=RUN,config_sha256=proto.digest(proto.encoded(config)))))
    command=[sys.executable,"-s","-B",str(CODE/"live_service_capture.py"),"--execute","--config",str(inp/"online-v2.json"),
             "--online-approval",str(inp/"online-approval.json"),"--attachment",str(inp/"attachment.json"),
             "--authority",str(inp/"attachment-authority.json"),"--pins",str(inp/"code-pins.json")]
    os.execv(sys.executable,command)

if __name__=="__main__":
    try:main()
    except Exception as ex:
        import traceback
        line=traceback.extract_tb(ex.__traceback__)[-1]
        print("PREFLIGHT_STOP",type(ex).__name__,str(ex)[:90] if isinstance(ex,(proto.GateError,RuntimeError)) else "check failed",Path(line.filename).name,line.lineno,flush=True)
        sys.exit(2)
