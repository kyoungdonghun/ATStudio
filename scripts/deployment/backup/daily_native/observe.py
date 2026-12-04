"""Fresh internal-object-store and running pilot observations for the seven-night service."""
import configparser
import hashlib
import json
import math
import os
import re
import subprocess
import time
import urllib.parse
import zipfile
from pathlib import Path

import boto3
from botocore import UNSIGNED
from botocore.config import Config
from botocore.exceptions import ClientError

import backup_protocol as protocol
import backup_runtime as runtime
import live_service_capture as live
import outer_recovery as outer
from pilot_capture_inputs import stamp

BASE = Path("/var/lib/atstudio-backup/ats-pilot-20261205")
CODE = Path(__file__).resolve().parent
OLD = Path("/var/lib/atstudio-backup/wi009-pilot-20261203")
RELEASE = Path("/opt/atstudio/releases/20261123-b1-library")
JAR = RELEASE / "app.jar"
JAR_SHA = "199465b5b8f6cdb9a61e43916a305ff7a21941dcc9dfd74a04f2ec6370a83033"
OLD_RUN = "d00f37964a464153aa98007f067dc009"
require = protocol.require


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path):
    return json.loads(Path(path).read_bytes())


def retain(directory, name, value):
    raw = protocol.encoded(value)
    digest = protocol.digest(raw)
    target = directory / (name + "-" + digest + ".json")
    if not target.exists():
        runtime.create_bytes(target, raw)
    require(target.read_bytes() == raw, "DAILY_EVIDENCE_CHANGED")
    return digest


def previous_config():
    marker = load(OLD / "capture.entered")
    require(marker["run"] == OLD_RUN, "DAILY_ORIGINAL_OWNER")
    matches = [p for p in OLD.glob("inputs-*/online-v2.json") if sha(p) == marker["config_sha256"]]
    require(len(matches) == 1, "DAILY_ORIGINAL_CONFIG")
    previous = load(runtime.checked_path(matches[0], private=True))
    attempt = outer.ledger(previous) / ("attempt-" + OLD_RUN)
    require(load(attempt / "claim.json")["online_config_sha256"] == marker["config_sha256"], "DAILY_ORIGINAL_CLAIM")
    return previous, load(attempt / "before.json")


def command(args, env=None, limit=40):
    result = subprocess.run(args, env=env, capture_output=True, timeout=limit)
    require(result.returncode == 0, "DAILY_COMMAND_" + Path(args[0]).name)
    return result.stdout


def storage(config, evidence_dir, baseline):
    url = urllib.parse.urlsplit(config["repository"].removeprefix("s3:"))
    bucket = url.path.strip("/")
    require(url.hostname == "kridc.object.iwinv.kr" and url.scheme == "https" and bucket and "/" not in bucket
            and config["s3_bucket_lookup"] == "path", "DAILY_STORAGE_ENDPOINT")
    credentials = configparser.ConfigParser(interpolation=None)
    credentials.read(runtime.checked_path(config["aws_credentials_file"], private=True))
    creds = credentials["default"]
    def client(anonymous=False):
        kw = {} if anonymous else dict(aws_access_key_id=creds["aws_access_key_id"], aws_secret_access_key=creds["aws_secret_access_key"])
        return boto3.client("s3", endpoint_url="https://kridc.object.iwinv.kr", region_name=config["region"], verify=True,
                            config=Config(signature_version=UNSIGNED if anonymous else "s3v4", s3={"addressing_style":"path"},
                                          retries={"max_attempts":0}, read_timeout=10, connect_timeout=5), **kw)
    api = client()
    entries = []
    for page in api.get_paginator("list_objects_v2").paginate(Bucket=bucket, PaginationConfig={"PageSize":1000}):
        entries.extend((r["Key"], r["Size"], r["ETag"]) for r in page.get("Contents", []))
        require(len(entries) <= 25000, "DAILY_STORAGE_INVENTORY_LIMIT")
    rows = dict((k, (n,e)) for k,n,e in entries)
    require(len(rows) == len(entries) and not any(k.startswith("locks/") for k in rows), "DAILY_STORAGE_LOCK")
    snaps = sorted(k[10:] for k in rows if k.startswith("snapshots/"))
    expected = baseline["original_snapshots"] if baseline else snaps
    require(set(expected) <= set(snaps) and 7 <= len(snaps) <= 14, "DAILY_SNAPSHOT_BASELINE")
    listing = {"objects":len(rows), "bytes":sum(r[0] for r in rows.values()), "snapshots":snaps,
               "listing_sha256":protocol.digest(protocol.encoded(sorted(entries)))}
    route = retain(evidence_dir, "internal-storage", listing)
    def owner_grants(acl):
        return bool(acl["Grants"]) and all(g["Grantee"].get("Type") == "CanonicalUser" and
                    g["Grantee"].get("ID") == acl["Owner"]["ID"] for g in acl["Grants"])
    require(owner_grants(api.get_bucket_acl(Bucket=bucket)), "DAILY_BUCKET_ACL")
    try:
        api.get_bucket_policy(Bucket=bucket)
        raise protocol.GateError("DAILY_BUCKET_POLICY_CHANGED")
    except ClientError as exc:
        require(exc.response["Error"]["Code"] == "NoSuchBucketPolicy", "DAILY_BUCKET_POLICY_UNKNOWN")
    public = client(True)
    for name in ("config", next(k for k in rows if k.startswith("data/"))):
        require(owner_grants(api.get_object_acl(Bucket=bucket, Key=name)), "DAILY_OBJECT_ACL")
        try:
            public.head_object(Bucket=bucket, Key=name)
            raise protocol.GateError("DAILY_OBJECT_EXPOSED")
        except ClientError as exc:
            require(exc.response["ResponseMetadata"]["HTTPStatusCode"] == 403, "DAILY_OBJECT_ACL_UNKNOWN")
    acl = retain(evidence_dir, "private-acl", {"route":route,"bucket_policy_absent":True,"object_samples":2,"anonymous_denied":2})
    prefix = [config["restic_binary"], "--no-lock", "--cache-dir", config["cache_dir"], "--limit-download", "32768", "-o", "s3.bucket-lookup=path"]
    env = runtime.restic_environment(config)
    rid = json.loads(command(prefix+["cat","config"],env))["id"]
    require(rid == config["repository_id"], "DAILY_REPOSITORY_ID")
    good = load(Path(config["state_dir"]) / "online-state.json")["last_good"]
    sid = good["snapshot_id"]
    require(sid in snaps and good["repository_id"] == rid, "DAILY_PRIOR_SNAPSHOT")
    nodes = (json.loads(line) for line in command(prefix+["ls","--json",sid],env).splitlines())
    member = next(row for row in nodes if row.get("type") == "file" and 0 < row.get("size",0) < 65536)
    sample = command(prefix+["dump",sid,member["path"]],env)
    require(len(sample) == member["size"], "DAILY_PRIOR_MEMBER")
    prior = retain(evidence_dir, "prior-read", {"repository":rid,"snapshot":sid,"bytes":len(sample),"member_sha256":protocol.digest(sample)})
    return listing,route,acl,prior,sid


def guarded_media(config, app):
    # The two private 0700 roots grant access only to the audited service UID. Other
    # processes with that UID (including any grant via real/effective/saved/fs UID)
    # make the deployment ineligible. Administrators operate under the common lock.
    protected_roots=[]
    for root in (Path(config["public_root"]),Path(config["private_root"])):
        st = root.stat()
        require(not root.is_symlink() and root.resolve(strict=True) == root and st.st_mode & 0o777 == 0o700
                and st.st_uid == app["uid"] and st.st_gid == app["gid"]
                and not any(x.startswith("system.posix_acl") for x in os.listxattr(root)), "DAILY_MEDIA_ADMISSION")
        protected_roots.append((st.st_dev,st.st_ino))
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            rows = (proc/"status").read_text().splitlines()
            users = next(row for row in rows if row.startswith("Uid:")).split()[1:]
            if str(app["uid"]) in users:
                require((proc/"cgroup").read_text().splitlines() == ["0::"+app["cgroup"]], "DAILY_OTHER_MEDIA_WRITER")
        except (ProcessLookupError, FileNotFoundError):
            continue


    return len(set(protected_roots))==2


def observe(config, evidence_dir, baseline, operations_identity):
    begin=time.time()
    source=live.daily_services(config,str(JAR))
    require(sha(JAR)==JAR_SHA, "DAILY_RELEASE_ID")
    args=Path("/proc",str(source["app"]["pid"]),"cmdline").read_bytes().decode().split("\0")
    props={v.partition("=")[0][2:]:v.partition("=")[2] for v in args if v.startswith("--") and "=" in v}
    mode={k:{"true":True,"false":False}.get(props.get(k),props.get(k)) for k in live.EFFECTIVE_MODE}
    require(mode==live.EFFECTIVE_MODE and props.get("app.listening.pilot-enabled")=="true","DAILY_PILOT_MODE")
    require(props["app.storage.capture-control-path"]==config["online"]["bridge_dir"] and
            props["app.storage.public-path"]==config["public_root"] and props["app.storage.private-path"]==config["private_root"],"DAILY_MEDIA_LOCATION")
    solo_writer=guarded_media(config,source["app"])
    hdr=b"ATS-CONTINUITY-1\n-\nEMPTY\n"
    require((Path(props["app.storage.continuity-state-path"])/"capture.state").read_bytes()==hdr+b"SHA256:"+hashlib.sha256(hdr).hexdigest().encode()+b"\nEND\n","DAILY_APP_HELD")
    mb=Path(config["online"]["bridge_dir"])
    mailbox_restricted=all((p.stat().st_uid,p.stat().st_gid,p.stat().st_mode&0o777)==(source["app"]["uid"],source["app"]["gid"],0o700)
                for p in (mb,*(mb/n for n in ("requests","claims","responses","captures"))))
    require(mailbox_restricted, "DAILY_MAILBOX")
    require({p.name for p in (mb/"requests").glob("*.json")}=={p.name for p in (mb/"claims").glob("*.json")}==
            {p.name for p in (mb/"responses").glob("*.json")}, "DAILY_PENDING_COMMAND")
    require(all(load(p).get("status") in {"RELEASED","ABORTED","ABANDONED"} for p in (mb/"captures").glob("*/state.json")), "DAILY_ACTIVE_CAPTURE")
    lock=Path(config["lock_file"]).stat()
    shared=operations_identity==(lock.st_dev,lock.st_ino) and lock.st_uid==0 and not lock.st_mode&0o022
    with zipfile.ZipFile(JAR) as archive:
        admitted={Path(n).name for n in archive.namelist()}
    audited=JAR_SHA.encode() in (CODE/"release-evidence.md").read_bytes() and all(n+".class" in admitted for n in (
        "StorageContinuityGuard","StorageCaptureMailbox","StorageCaptureReferences","StorageMutationCoordinator"))
    require(audited and shared,"DAILY_GUARDED_RELEASE")
    on=config["online"];schema=on["schema"]
    require(re.fullmatch("[A-Za-z_][A-Za-z0-9_]*",schema) is not None,"DAILY_SCHEMA")
    def query(statement):
        return command([on["mysql_binary"],"--defaults-extra-file="+config["mysql_defaults_file"],"--batch","--skip-column-names","--execute=SET SESSION TRANSACTION READ ONLY; START TRANSACTION READ ONLY; "+statement+"; ROLLBACK"]).decode().strip()
    tables=query("SELECT TABLE_NAME,TABLE_TYPE,COALESCE(ENGINE,'') FROM information_schema.TABLES WHERE TABLE_SCHEMA='"+schema+"' ORDER BY TABLE_NAME").splitlines()
    require(tables==[t+"\tBASE TABLE\tInnoDB" for t in on["tables"]], "DAILY_SCHEMA_CHANGED")
    require(query("SELECT COUNT(*) FROM "+schema+".tracks WHERE audio_processing_state IN ('PENDING','PROCESSING') OR pending_audio_file IS NOT NULL OR claimed_audio_file IS NOT NULL")=="0","DAILY_MEDIA_BUSY")
    # An explicit read-only eligibility check for the real dump program's access.
    command([on["mysqldump_binary"],"--defaults-extra-file="+config["mysql_defaults_file"],"--no-data","--single-transaction","--routines","--events","--triggers","--no-tablespaces",schema])
    require(config["settings"]==["/var/lib/atstudio/tmp"] and all(p.is_dir() and not p.is_symlink() for p in runtime.checked_setting_source(config,config["settings"][0]).rglob("*")), "DAILY_SETTING_SCOPE")
    files=[p for k in ("public_root","private_root","release_root") for p in Path(config[k]).rglob("*") if p.is_file() and not p.is_symlink()]
    size=sum(p.stat().st_size for p in files)
    estimate=math.ceil((len(files)+3)*.865 + 2*size/(32768*1024) + 360)
    require(estimate<=config["pilot_min_start_seconds"] and size < config["limits"]["source_bytes"],"DAILY_ENVELOPE")
    repo,route,acl,prior,sid=storage(config,evidence_dir,baseline)
    evidence=retain(evidence_dir,"live-source",dict(services=source,jar=JAR_SHA,mode=mode,db_tables=len(tables),files=len(files),
                bytes=size,window_estimate=estimate,admission="stable singleton, app-owned 0700 media roots, known private Java mailbox, shared administrative operations lock"))
    scenario=dict(approval_ref="REQ-20261203-ATS-002/WI-20261204-ATS-001",new_storage_bytes=12_000_000_000,
                  reference_days=30,estimate_krw=264,retained_until_review=True,internal_api_and_transfer_free=True,
                  max_daily_attempts=7,no_automatic_prune=True,not_a_hard_cap=True,route_evidence_sha256=route,terms_evidence_sha256=sha(CODE/"terms-evidence.md"))
    cost=retain(evidence_dir,"storage-scenario",dict(repo_bytes=repo['bytes'],scenario=scenario))
    subject=dict(app_tuple_matched=(source==live.daily_services(config,str(JAR))),sole_app_writer=solo_writer,
                 all_media_mutations_fenced=audited,schema_release_settings_rotation_fenced=audited and shared,
                 no_uncoordinated_file_writers=solo_writer and shared,no_overlapping_deployment=shared)
    checks=dict(sole_app_writer=solo_writer,no_uncoordinated_file_writers=subject["no_uncoordinated_file_writers"],
                no_overlapping_deployment=shared,effective_settings_verified=(mode==live.EFFECTIVE_MODE),
                catalog_admission_verified=audited,audio_worker_admission_verified=audited,private_mailbox_verified=mailbox_restricted,
                catalog_audit_in_dump_verified={"tracks","storage_mutations","admin_operation_audit_logs"}<=set(on["tables"]),
                reader_impact_and_freeze_bound_accepted=config["limits"]["seconds"]==1800 and (CODE/"native-authority.md").is_file())
    require(all(subject.values()) and set(checks)==set(live.REQUIRED_ASSERTIONS) and all(checks.values()), "DAILY_RUNTIME_EVIDENCE")
    return repo,dict(services=source,effective_mode=mode,app_jar=str(JAR),app_jar_sha256=JAR_SHA,scenario=scenario,target_checks=subject,runtime_checks=checks,
              repository_id=config["repository_id"],machine_sha256=on["machine_sha256"],boot_sha256=on["boot_sha256"],private_repository_verified=True,
              exact_snapshot_read_verified=True,recovery_snapshot_id=sid,observed_at=stamp(begin),evidence=dict(target=evidence,runtime=evidence,cost=cost,
              repository_acl=acl,recovery_access=prior))
