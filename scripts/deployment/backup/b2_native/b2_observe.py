"""B2 admission. No dispatch, changes to the source service or signing authority."""
import base64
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

import datetime as dt
import stat

import backup_protocol as protocol
import backup_runtime as runtime
import live_service_capture as live
from online_capture import PROTOCOL, uuid_id
import online_restore as restore
from pilot_capture_inputs import stamp

BASE = Path("/var/lib/atstudio-b2-daily")
COMMISSION = BASE / "commission"
RELEASE = Path("/opt/atstudio/releases/20261212-b2-test")
JAR = RELEASE / "app.jar"
JAR_SHA = "ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75"
FRONTEND_SHA = "6042410106bcc10330e475669315b9291acdc5abdbe07d16eec15d261ab0c903"
SCHEMA_SHA = "582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca"
OPENSSL = Path("/usr/bin/openssl")
KST = dt.timezone(dt.timedelta(hours=9))
LEDGER_MAX = 32 * 1024**2
HEADER = b"ATSTUDIO-B2-EXCLUSIONS-V1\n"
TRIAL_KEY = r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
B2_MODE = {
    "app.listening.enabled": False, "app.listening.pilot-enabled": False,
    "app.auth.password-login.enabled": True, "app.consent.policy.bind-at-signup": True,
    "app.background-tasks.enabled": True, "app.background-tasks.audio-only": False,
    "app.background-tasks.capture-control-only": False, "app.audio.worker-enabled": True,
    "app.storage.capture-control-enabled": True, "app.bootstrap.test-users.enabled": False,
    "app.mail.transport": "smtp", "app.mail.smtp-external-delivery": True,
    "spring.mail.properties.mail.smtp.auth": True, "app.mail.billing.enabled": True,
    "app.mail.billing.dispatch-enabled": True, "spring.sql.init.mode": "never",
    "spring.jpa.hibernate.ddl-auto": "validate",
}


B2_TABLES = ['admin_operation_audit_logs', 'admin_subscription_corrections', 'album_likes',
 'album_tracks', 'albums', 'answers', 'b2_trial_control',
 'b2_trial_file_cleanup', 'b2_trial_members', 'billing_agreements',
 'billing_mail_notices', 'campaign_recipients',
 'company_certification_audit_logs', 'company_certification_documents',
 'company_certifications', 'email_verification_tokens', 'licenses', 'likes',
 'mail_campaigns', 'marketing_choices', 'notice_attachments', 'notices',
 'password_reset_tokens', 'payment_entitlement_corrections',
 'payment_operation_audit_logs', 'payment_orders', 'payment_receipts',
 'payment_reconciliation_incidents', 'payment_refunds',
 'payment_settlement_import_attempts', 'payment_settlements', 'playlist_tracks',
 'playlists', 'question_attachments', 'questions', 'site_settings',
 'social_accounts', 'storage_mutations', 'subscription_payments',
 'subscription_price_changes', 'subscription_price_decisions', 'subscriptions',
 'tags', 'track_downloads', 'track_tags', 'tracks', 'user_consents',
 'user_subscriptions', 'users', 'whitelist_channels',
 'whitelist_export_batches', 'whitelist_export_items']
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
    config = load(runtime.checked_path(COMMISSION / "config.json", private=True))
    source = runtime.checked_path(COMMISSION / "source-baseline.json", private=True)
    require(config["daily_source_baseline"] == {"path":str(source),"sha256":sha(source)},
            "B2_SOURCE_PIN")
    return config, live.baseline_services(config)


def command(config, args, cap, env=None):
    monitor = runtime.LinuxMonitor(config, time.time()+40)
    runner = runtime.LinuxRunner(monitor, env or {"PATH":"/usr/bin:/bin", "LANG":"C.UTF-8"})
    result = runner.run(args, cap)
    require(result.code == 0, "DAILY_COMMAND_" + Path(args[0]).name)
    return result.data


def route_binding(config):
    return dict(endpoint="https://kridc.object.iwinv.kr",
                repository_id=protocol.exact_id(config["repository_id"]), lookup="path")


def inventory(pinned, baseline, snaps):
    original = pinned["original_snapshots"]
    previous = pinned["prior_snapshot_id"]
    completed = baseline["completed_snapshots"]
    require(type(original) is list and type(completed) is list and len(original) == 14
            and len(completed) <= 7 and previous in original
            and baseline == {**pinned, "completed_snapshots": completed}, "B2_BASELINE")
    expected = [protocol.exact_id(x) for x in original + completed]
    require(len(expected) == len(set(expected)) == len(snaps) and set(expected) == set(snaps),
            "B2_SNAPSHOTS")
    return completed[-1] if completed else previous


def mode_properties(args):
    props = {}
    seen = set()
    for arg in args[args.index("-jar") + 2:]:
        name, sep, value = arg[2:].partition("=")
        compact = name.lower().replace("-", "").replace("_", "")
        require(arg.startswith("--") and sep and compact not in seen, "B2_AMBIGUOUS_OPTION")
        seen.add(compact)
        props[name] = value
    require(all(props.get(k) == str(v).lower() for k, v in B2_MODE.items()), "B2_MODE")
    return props


def verify_release(config):
    require(Path(config["release_root"]) == RELEASE and
            sha(runtime.checked_path(JAR, trusted=True)) == JAR_SHA, "B2_JAR")
    assets = {}
    for item in RELEASE.rglob("*"):
        runtime.checked_path(item, trusted=True)
        if item.is_dir() or item == JAR:
            continue
        require(item.is_file() and item.stat().st_nlink == 1 and
                item.is_relative_to(RELEASE / "frontend"), "B2_RELEASE_EXTRA")
        assets[item.relative_to(RELEASE / "frontend").as_posix()] = sha(item)
    rows = "".join(f"{assets[name]}  {name}\n" for name in sorted(assets))
    require(len(assets) == 152 and protocol.digest(rows.encode()) == FRONTEND_SHA, "B2_FRONTEND")
    with zipfile.ZipFile(JAR) as archive:
        prefix = "BOOT-INF/classes/"
        classes = {Path(n).name for n in archive.namelist() if n.startswith(prefix)}
        require(prefix+"atstudio-b2-test" in archive.namelist() and
                protocol.digest(archive.read(prefix+"schema.sql")) == SCHEMA_SHA and
                all(name+".class" in classes for name in ("StorageContinuityGuard",
                    "StorageCaptureMailbox", "StorageCaptureReferences", "StorageMutationCoordinator",
                    "B2TrialWorkGate", "B2TrialExclusions", "B2TestRelease")), "B2_GUARDS")
    return True


def database_reader(config):
    on = config["online"]
    require(re.fullmatch("[A-Za-z_][A-Za-z0-9_]{0,63}", on["schema"]), "B2_SCHEMA")
    def query(sql):
        statement = "START TRANSACTION READ ONLY; " + sql + "; ROLLBACK"
        return command(config, [on["mysql_binary"], "--defaults-extra-file="+config["mysql_defaults_file"],
                        "--batch", "--skip-column-names", "--execute="+statement],
                       restore.MAX_SQL).decode().rstrip("\r\n")
    return query


def verify_tables(tables, actual):
    require(tables == B2_TABLES and actual == [t+"\tBASE TABLE\tInnoDB" for t in B2_TABLES],
            "B2_TABLES")


def preflight_dump(config):
    # Same argv as online_capture. Re-check the actual dump inside the frozen capture.
    on = config["online"]
    args = [on["mysqldump_binary"], "--defaults-extra-file=" + config["mysql_defaults_file"],
            "--single-transaction", "--quick", "--hex-blob", "--routines", "--events", "--triggers",
            "--set-gtid-purged=OFF", "--no-tablespaces", "--skip-extended-insert", "--skip-add-drop-table",
            "--tz-utc", "--default-character-set=utf8mb4", "--databases", on["schema"]]
    monitor = runtime.LinuxMonitor(config, time.time()+40)
    runner = runtime.LinuxRunner(monitor, {"PATH":"/usr/bin:/bin", "LANG":"C.UTF-8"})
    reply = runner.run(args, min(config["limits"]["dump_bytes"], restore.MAX_SQL))
    require(reply.code == 0, "B2_DUMP")
    verify_dump_erasure(config, restore.sql_model(reply.data, on["schema"], B2_TABLES))
    monitor.tick(force=True)
    return len(reply.data)


def verify_dump_erasure(config, model):
    """Check the actual consistent snapshot, even if live cleanup finished before our next query."""
    ledger = read_ledger(config)
    head, excluded = ledger_head(ledger)
    rows = model["rows"]
    control = [b"(", b"1", b",", b"NULL", b",", f"'{head}'".encode(), b")"]
    require(rows["b2_trial_control"] == {protocol.encoded([x.hex() for x in control]): 1}
            and not rows["b2_trial_file_cleanup"], "B2_DUMP_ERASURE_OR_PENDING")
    def values(table, columns):
        for entry, count in rows[table].items():
            fields = [bytes.fromhex(t) for t in json.loads(entry)]
            require(count == 1 and len(fields) == columns*2+1 and fields[0] == b"(" and fields[-1] == b")"
                    and fields[2:-1:2] == [b","] * (columns-1), "B2_DUMP_COLUMNS")
            yield fields[1:-1:2]
    for fields in values("storage_mutations", 13):
        require(fields[7] == b"'DONE'", "B2_DUMP_MUTATION_PENDING")
    seen = set()
    # --skip-extended-insert and WI020's twelve columns, in schema order.
    for fields in values("b2_trial_members", 12):
        require(fields[3] == b"NULL" and re.fullmatch(b"[1-9][0-9]*", fields[0])
                and re.fullmatch(b"'" + TRIAL_KEY.encode() + b"'", fields[1].lower())
                and (fields[2] == b"'SIGNUP'" or
                     (fields[2] == b"'PILOT'" and ledger.startswith(HEADER + b"PILOT:"))),
                "B2_DUMP_MEMBER")
        fingerprint = protocol.digest(b"trial-key:" + fields[1][1:-1].lower())
        require(fingerprint not in excluded and fingerprint not in seen, "B2_DUMP_EXCLUDED")
        seen.add(fingerprint)


def ledger_head(raw):
    require(len(raw) <= LEDGER_MAX and raw.startswith(HEADER) and raw.endswith(b"\n"), "B2_LEDGER_HEADER")
    head = "0"*64
    excluded = set()
    for i, line in enumerate(raw[len(HEADER):].decode("ascii").split("\n")[:-1]):
        event, _, supplied = line.partition(" ")
        if not (i == 0 and re.fullmatch("PILOT:[a-f0-9]{64}", event)):
            require(re.fullmatch("[a-f0-9]{64}", event) and event not in excluded, "B2_LEDGER_EVENT")
            excluded.add(event)
        head = protocol.digest((head+":"+event).encode())
        require(head == supplied, "B2_LEDGER_CHAIN")
    return head, excluded


def read_ledger(config):
    import fcntl
    on = config["online"]
    path = runtime.checked_path(config["b2_authority"]["trial_ledger"])
    excluded = [BASE, RELEASE, on["bridge_dir"], config["public_root"], config["private_root"],
                *config["settings"]]
    require(path.resolve(strict=True) == path and all(not path.is_relative_to(p) for p in excluded),
            "B2_LEDGER_OVERLAP")
    runtime.checked_path(path.parent, trusted=True)
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o600
            and (info.st_uid,info.st_gid) == (on["app_uid"],on["app_gid"]), "B2_LEDGER_OWNER")
    # POSIX record lock interoperates with FileChannel.tryLock. Never append or repair.
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
        fcntl.lockf(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
        # Never reopen a POSIX record-locked file. Closing another descriptor can release its locks.
        before = os.fstat(stream.fileno())
        require(os.path.samestat(info, before) and before.st_size <= LEDGER_MAX, "B2_LEDGER_REPLACED")
        raw = stream.read(LEDGER_MAX+1)
        after = path.lstat()
        require(os.path.samestat(before, after) and before.st_size == after.st_size == len(raw)
                and info.st_ctime_ns == before.st_ctime_ns == after.st_ctime_ns, "B2_LEDGER_CHANGED")
    return raw


def public_key(path, expected):
    pem = restore.bounded_read(path, 4096)
    lines = pem.splitlines()
    require(protocol.digest(pem) == protocol.exact_id(expected) and len(lines) >= 3 and
            lines[0] == b"-----BEGIN PUBLIC KEY-----" and lines[-1] == b"-----END PUBLIC KEY-----",
            "B2_WITNESS_PIN")
    der = base64.b64decode(b"".join(lines[1:-1]), validate=True)
    require(len(der) == 44 and der.startswith(bytes.fromhex("302a300506032b6570032100")), "B2_ED25519")
    return der


def witness_issued(day, issued):
    epoch = protocol.timestamp(issued)
    local = dt.datetime.fromtimestamp(epoch, KST)
    require(local.date().isoformat() == day and local.hour == 2 and local.minute >= 51
            and issued == stamp(epoch), "B2_WITNESS_WINDOW")
    return epoch


def witness(config, raw, head):
    auth = config["b2_authority"]
    key = runtime.checked_path(COMMISSION / "witness.pem", private=True)
    public_key(key, auth["witness_public_key_sha256"])
    require(sha(runtime.checked_path(OPENSSL, trusted=True)) == protocol.exact_id(auth["openssl_sha256"]),
            "B2_WITNESS_PIN")
    now = time.time()
    day = dt.datetime.fromtimestamp(now, KST).date().isoformat()
    path = runtime.checked_path(BASE / "witnesses" / (day+".json"), private=True)
    signature = runtime.checked_path(path.with_suffix(".json.sig"), private=True)
    data = restore.bounded_read(path, 4096)
    signed = json.loads(data)
    issued = signed["issued_at"]
    expected = dict(version=1, day=day, issued_at=issued, approval_ref=auth["approval_ref"],
                    repository_id=config["repository_id"], machine_sha256=config["online"]["machine_sha256"],
                    ledger_sha256=protocol.digest(raw), erasure_head=head)
    sig = restore.bounded_read(signature, 64)
    require(data == protocol.encoded(expected) and 0 <= now - witness_issued(day, issued) <= 2400
            and len(sig) == 64, "B2_STALE_WITNESS")
    result = subprocess.run([str(OPENSSL), "pkeyutl", "-verify", "-pubin", "-inkey", str(key), "-rawin",
             "-in", str(path), "-sigfile", str(signature)], timeout=10, stdin=subprocess.DEVNULL,
             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={"PATH":"/usr/bin:/bin", "LANG":"C"})
    require(result.returncode == 0, "DAILY_COMMAND_openssl")
    require(restore.bounded_read(path, 4096) == data and sha(key) == auth["witness_public_key_sha256"]
            and restore.bounded_read(signature, 64) == sig and 0 <= time.time()-protocol.timestamp(issued) <= 2400,
            "B2_WITNESS_CHANGED")
    return protocol.digest(data)


def verify_erasure(config):
    query = database_reader(config)
    schema = config["online"]["schema"]
    raw = read_ledger(config)
    head, excluded = ledger_head(raw)
    attestation = witness(config, raw, head)
    # Return only one-way fingerprints. No member identifiers in evidence.
    rows = query(f"SELECT id, erasure_head, closed_at IS NULL, "
                 f"(SELECT COUNT(*) FROM {schema}.b2_trial_file_cleanup), "
                 f"(SELECT COUNT(*) FROM {schema}.b2_trial_members WHERE closing_at IS NOT NULL "
                 f"OR NOT REGEXP_LIKE(LOWER(trial_key),'^{TRIAL_KEY}$','c') OR user_id <= 0 "
                 f"OR (source='PILOT' AND {int(not raw.startswith(HEADER+b'PILOT:'))}=1)) "
                 f"FROM {schema}.b2_trial_control; "
                 f"SELECT SHA2(CONCAT('trial-key:',LOWER(trial_key)),256) FROM {schema}.b2_trial_members"
                 ).splitlines()
    require(rows and rows[0] == f"1\t{head}\t1\t0\t0" and
            all(protocol.exact_id(x) not in excluded for x in rows[1:]) and
            len(rows[1:]) == len(set(rows[1:])), "B2_ERASURE_OR_PENDING")
    require(raw == read_ledger(config), "B2_LEDGER_DRIFT")
    return attestation


def storage_grace(config, baseline):
    first = dt.date.fromisoformat(config["b2_authority"]["first_day"])
    n = len(baseline["completed_snapshots"])
    local = dt.datetime.fromtimestamp(time.time(), KST)
    started = float(os.environ["ATSTUDIO_BACKUP_STARTED_MONOTONIC"])
    require(0 <= n < 7 and local.date() == first + dt.timedelta(days=n)
            and local.hour == 3 and local.minute == 0 and 0 <= time.monotonic()-started < 60,
            "B2_STORAGE_GRACE")


def storage(config, evidence_dir, baseline):
    storage_grace(config, baseline)
    import boto3
    from botocore import UNSIGNED
    from botocore.config import Config
    from botocore.exceptions import ClientError

    url = urllib.parse.urlsplit(config["repository"].removeprefix("s3:"))
    bucket = url.path.strip("/")
    require(config["repository"] == "s3:https://kridc.object.iwinv.kr/"+bucket and re.fullmatch("[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]",bucket)
            and config["s3_bucket_lookup"] == "path", "DAILY_STORAGE_ENDPOINT")
    credentials = configparser.ConfigParser(interpolation=None)
    credentials.read_string(restore.bounded_read(
        runtime.checked_path(config["aws_credentials_file"], private=True), 65536).decode())
    creds = credentials["default"]
    require(creds["aws_access_key_id"] and creds["aws_secret_access_key"], "DAILY_STORAGE_CREDENTIALS")
    def client(anonymous=False):
        kw = {} if anonymous else dict(aws_access_key_id=creds["aws_access_key_id"], aws_secret_access_key=creds["aws_secret_access_key"])
        return boto3.client("s3", endpoint_url="https://kridc.object.iwinv.kr", region_name=config["region"], verify=True,
                            config=Config(signature_version=UNSIGNED if anonymous else "s3v4", s3={"addressing_style":"path"},
                                          retries={"max_attempts":0}, proxies={}, read_timeout=10, connect_timeout=5), **kw)
    api = client()
    entries = []
    more = True
    pages = api.get_paginator("list_objects_v2").paginate(Bucket=bucket, PaginationConfig={"PageSize":1000})
    def guarded_pages():
        iterator = iter(pages)
        while True:
            storage_grace(config, baseline)
            page = next(iterator, None)
            if page is None:
                return
            yield page
    for i, page in enumerate(guarded_pages()):
        require(i < 26 and more and type(page.get("IsTruncated")) is bool
                and page.get("KeyCount", len(page.get("Contents", []))) == len(page.get("Contents", [])),
                "DAILY_STORAGE_PAGE")
        more = page["IsTruncated"]
        entries.extend((r["Key"], r["Size"], r["ETag"]) for r in page.get("Contents", []))
        require(len(entries) <= 25000, "DAILY_STORAGE_INVENTORY_LIMIT")
    rows = dict((k, (n,e)) for k,n,e in entries)
    require(not more and "config" in rows and all(type(n) is int and n > 0 and isinstance(e, str) and e
            for n, e in rows.values()), "DAILY_STORAGE_INCOMPLETE")
    require(len(rows) == len(entries) and not any(k.startswith("locks/") for k in rows), "DAILY_STORAGE_LOCK")
    snaps = sorted(k[10:] for k in rows if k.startswith("snapshots/"))
    expected_prior = inventory(config["b2_baseline"], baseline, snaps)
    listing = {"objects":len(rows), "bytes":sum(r[0] for r in rows.values()), "snapshots":snaps,
               "listing_sha256":protocol.digest(protocol.encoded(sorted(entries)))}
    inventory_sha = retain(evidence_dir, "internal-storage", listing)
    route = retain(evidence_dir, "internal-route", route_binding(config))
    storage_grace(config, baseline)
    bucket_acl = api.get_bucket_acl(Bucket=bucket)
    owner = bucket_acl["Owner"]["ID"]
    def owner_grants(acl):
        return (isinstance(owner, str) and bool(owner.strip()) and acl["Owner"]["ID"] == owner
                and bool(acl["Grants"]) and all(g["Grantee"].get("Type") == "CanonicalUser"
                and g["Grantee"].get("ID") == owner for g in acl["Grants"]))
    require(owner_grants(bucket_acl), "DAILY_BUCKET_ACL")
    try:
        storage_grace(config, baseline)
        api.get_bucket_policy(Bucket=bucket)
        raise protocol.GateError("DAILY_BUCKET_POLICY_CHANGED")
    except ClientError as exc:
        require(exc.response["Error"]["Code"] == "NoSuchBucketPolicy", "DAILY_BUCKET_POLICY_UNKNOWN")
    public = client(True)
    for name in ("config", next(k for k in rows if k.startswith("data/"))):
        storage_grace(config, baseline)
        require(owner_grants(api.get_object_acl(Bucket=bucket, Key=name)), "DAILY_OBJECT_ACL")
        try:
            storage_grace(config, baseline)
            public.head_object(Bucket=bucket, Key=name)
            raise protocol.GateError("DAILY_OBJECT_EXPOSED")
        except ClientError as exc:
            require(exc.response["ResponseMetadata"]["HTTPStatusCode"] == 403, "DAILY_OBJECT_ACL_UNKNOWN")
    acl = retain(evidence_dir, "private-acl", {"route":route,"inventory":inventory_sha,"bucket_policy_absent":True,"object_samples":2,"anonymous_denied":2})
    env = runtime.restic_environment(config)
    def read_prior(args, cap):
        storage_grace(config, baseline)
        argv = runtime.restic_command(config, args)
        return command(config, [argv[0], "--no-lock", *argv[1:]], cap, env)
    repo = json.loads(read_prior(["cat","config"], 65536))
    rid = repo["id"]
    require(rid == config["repository_id"] and repo["version"] == 2, "DAILY_REPOSITORY_ID")
    good = load(Path(config["state_dir"]) / "online-state.json")["last_good"]
    sid = good["snapshot_id"]
    require(sid == expected_prior and good["repository_id"] == rid, "DAILY_PRIOR_SNAPSHOT")
    nodes = protocol.snapshot_nodes(read_prior(["ls","--json",sid],config["limits"]["metadata_bytes"]), sid)
    member = next(row for row in nodes.values() if row.get("type") == "file" and
                  type(row.get("size")) is int and 0 < row["size"] < 65536)
    sample = read_prior(["dump",sid,protocol.linux_path(member["path"])], member["size"])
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


def check_continuity(path, phase="EMPTY", capture="-", refs=None):
    """Match StorageContinuityGuard.persist including the exact set of present file pins."""
    require(phase in ("EMPTY", "FROZEN", "PINNED") and
            (capture == "-" if phase == "EMPTY" else uuid_id(capture) == capture),
            "B2_CONTINUITY_PHASE")
    raw = restore.bounded_read(Path(path)/"capture.state", 16*1024**2)
    body, sep, trailer = raw.rpartition(b"SHA256:")
    require(sep and body.endswith(b"\n") and trailer == protocol.digest(body).encode()+b"\nEND\n",
            "B2_CONTINUITY_CHECKSUM")
    lines = body[:-1].decode("ascii").split("\n")
    require(lines[:3] == ["ATS-CONTINUITY-1", capture, phase], "B2_CONTINUITY_STATE")
    expected = set()
    if phase == "PINNED":
        require(type(refs) is list, "B2_CONTINUITY_REFS")
        for item in refs:
            require(item["root"] in ("PUBLIC", "PRIVATE") and type(item["present"]) is bool
                    and type(item["required"]) is bool and (item["present"] or not item["required"]),
                    "B2_CONTINUITY_REFERENCE")
            if item["present"]:
                token = item["root"]+":"+base64.urlsafe_b64encode(item["key"].encode()).decode().rstrip("=")
                require(token not in expected, "B2_CONTINUITY_DUPLICATE")
                expected.add(token)
    require(len(lines)-3 == len(expected) and set(lines[3:]) == expected, "B2_CONTINUITY_PINS")
    return True


def mailbox_history(root, app):
    """Check the Java request/claim/response triplets and actual terminal markers."""
    def directory(path):
        info = runtime.checked_path(path).stat()
        require(stat.S_ISDIR(info.st_mode) and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode))
                == (app["uid"], app["gid"], 0o700), "DAILY_MAILBOX")

    def names(path):
        directory(path)
        result = set()
        with os.scandir(path) as entries:
            for item in entries:
                require(len(result) < 4096 and not item.is_symlink(), "DAILY_MAILBOX_ENTRY")
                result.add(item.name)
        return result

    directory(root)
    requests = names(root/"requests")
    require(requests == names(root/"claims") == names(root/"responses"), "DAILY_PENDING_COMMAND")
    captures = names(root/"captures")
    completed, started = {}, set()
    status = {"FREEZE":{"FROZEN"}, "REFERENCES":{"FROZEN"}, "SEAL":{"PINNED"},
              "STATUS":{"EMPTY","FROZEN","PINNED"}, "RELEASE":{"RELEASED"}, "ABORT":{"ABORTED"}}
    for name in requests:
        require(name.endswith(".json"), "DAILY_PENDING_COMMAND")
        rid = uuid_id(name[:-5])
        raw = restore.bounded_read(root/"requests"/name, 65536)
        command = json.loads(raw)
        reply = json.loads(restore.bounded_read(root/"responses"/name, 65536))
        action = command["action"]
        cid = rid if action == "FREEZE" else uuid_id(command["capture_id"])
        require(raw == restore.bounded_read(root/"claims"/name, 65536)
                and all(row["version"] == 1 and row["protocol"] == PROTOCOL and row["request_id"] == rid
                        for row in (command, reply))
                and reply["request_sha256"] == protocol.digest(raw) and reply["capture_id"] == cid
                and reply["status"] in status.get(action, set()), "B2_MAILBOX_RESPONSE")
        if action != "STATUS" or reply["status"] != "EMPTY":
            require(cid in captures, "DAILY_ACTIVE_CAPTURE")
        if action == "FREEZE":
            started.add(cid)
        if action in ("RELEASE", "ABORT"):
            receipt = protocol.exact_id(reply["receipt_sha256"])
            require(receipt == command["receipt_sha256"]
                    and completed.setdefault(cid, (action, receipt)) == (action, receipt),
                    "B2_MAILBOX_RECEIPT")
    require(started == captures == set(completed), "DAILY_ACTIVE_CAPTURE")
    for cid, (action, receipt) in completed.items():
        folder = root/"captures"/cid
        directory(folder)
        released = action == "RELEASE"
        expected = {"release.json" if released else "abort.json"}
        require(names(folder).intersection({"abort.json","release.json"}) == expected, "B2_MAILBOX_MARKER")
        marker = json.loads(restore.bounded_read(folder/(action.lower()+".json"), 65536))
        blob = restore.bounded_read(folder/("verified-receipt.json" if released else "abandon-receipt.json"), 65536)
        row = json.loads(blob)
        require(marker == dict(capture_id=cid, receipt_sha256=receipt)
                and protocol.digest(blob) == receipt and row["capture_id"] == cid
                and row["version"] == 1 and row["protocol"] == PROTOCOL and row["helpers_ended"] is True
                and row["status"] == ("VERIFIED" if released else "ABANDONED"), "B2_MAILBOX_RECEIPT")
        if released:
            seal = dict(capture_id=cid, manifest_sha256=protocol.exact_id(row["manifest_sha256"]),
                        dump_sha256=protocol.exact_id(row["dump_sha256"]))
            require(json.loads(restore.bounded_read(folder/"seal.json", 65536)) == seal
                    and row["inventory_verified"] is True and row["content_verified"] is True
                    and row["restore_verified"] is False, "B2_MAILBOX_SEAL")
        else:
            require(row["readers_ended"] is True, "B2_MAILBOX_ABORT")
    return True


def estimate_seconds(config, files, size):
    limits = config["limits"]
    # Budget both the reference copy and the generated content manifest.
    volume = size + limits["dump_bytes"] + min(16 * 1024**2, limits["metadata_bytes"]) + limits["metadata_bytes"]
    estimate = math.ceil((files+3)*.865 + 360 + sum(
        volume/(limits[k]*1024) for k in ("upload_kib", "download_kib")))
    require(estimate <= config["pilot_min_start_seconds"] == 1650 and 0 < files <= limits["max_entries"]-2
            and 0 < size <= limits["source_bytes"] and volume <= limits["retrieval_bytes"], "DAILY_ENVELOPE")
    return estimate


def check_media_idle(query, schema):
    require(query(f"SELECT COUNT(*) FROM {schema}.tracks WHERE audio_processing_state IN ('PENDING','PROCESSING')"
                  " OR pending_audio_file IS NOT NULL OR claimed_audio_file IS NOT NULL OR audio_claim_token IS NOT NULL;"
                  f" SELECT COUNT(*) FROM {schema}.storage_mutations WHERE state <> 'DONE'").splitlines()
            == ["0", "0"], "DAILY_MEDIA_BUSY")


def observe(config, evidence_dir, baseline, operations_identity):
    begin=time.time()
    source=live.daily_services(config,str(JAR))
    require(source["app"]["uid"] == config["online"]["app_uid"] and
            source["app"]["gid"] == config["online"]["app_gid"], "B2_SOURCE_OWNER")
    audited = verify_release(config)
    args=Path("/proc",str(source["app"]["pid"]),"cmdline").read_bytes().decode().rstrip("\0").split("\0")
    props = mode_properties(args)
    mode = B2_MODE
    require(props["app.b2.trial-ledger"] == config["b2_authority"]["trial_ledger"], "B2_LEDGER_LOCATION")
    require(props["app.storage.capture-control-path"]==config["online"]["bridge_dir"] and
            props["app.storage.public-path"]==config["public_root"] and props["app.storage.private-path"]==config["private_root"],"DAILY_MEDIA_LOCATION")
    solo_writer=guarded_media(config,source["app"])
    continuity = protocol.linux_path(props["app.storage.continuity-state-path"])
    binding = "\n".join((continuity, config["public_root"], config["private_root"], ""))
    require(restore.bounded_read(Path(config["private_root"])/".continuity-owner", 16384)
            == binding.encode(), "B2_CONTINUITY_BINDING")
    check_continuity(continuity)
    mb=Path(config["online"]["bridge_dir"])
    mailbox_restricted=mailbox_history(mb, source["app"])
    lock=Path(config["lock_file"]).stat()
    shared=operations_identity==(lock.st_dev,lock.st_ino) and lock.st_uid==0 and not lock.st_mode&0o022
    require(shared,"DAILY_GUARDED_RELEASE")
    on=config["online"];schema=on["schema"]
    query = database_reader(config)
    tables=query("SELECT TABLE_NAME,TABLE_TYPE,COALESCE(ENGINE,'') FROM information_schema.TABLES WHERE TABLE_SCHEMA='"+schema+"' ORDER BY TABLE_NAME").splitlines()
    verify_tables(on["tables"], tables)
    check_media_idle(query, schema)
    erasure = verify_erasure(config)
    preflight_dump(config)
    require(config["settings"]==["/var/lib/atstudio/tmp"] and all(p.is_dir() and not p.is_symlink() for p in runtime.checked_setting_source(config,config["settings"][0]).rglob("*")), "DAILY_SETTING_SCOPE")
    files=[p for k in ("public_root","private_root","release_root") for p in Path(config[k]).rglob("*") if p.is_file() and not p.is_symlink()]
    size=sum(p.stat().st_size for p in files)
    estimate=estimate_seconds(config,len(files),size)
    repo,route,acl,prior,sid=storage(config,evidence_dir,baseline)
    require(erasure == verify_erasure(config), "B2_WITNESS_DRIFT")
    evidence=retain(evidence_dir,"live-source",dict(services=source,erasure_sha256=erasure,frontend=FRONTEND_SHA,jar=JAR_SHA,mode=mode,db_tables=len(tables),files=len(files),
                bytes=size,window_estimate=estimate,admission="stable singleton, app-owned 0700 media roots, known private Java mailbox, shared administrative operations lock"))
    scenario = config["b2_cost"]
    require(scenario["route_evidence_sha256"] == route and
            scenario["terms_evidence_sha256"] == config["b2_authority"]["terms_sha256"] ==
            sha(runtime.checked_path(COMMISSION / "terms-evidence.md", private=True)), "B2_COST_BINDING")
    cost=retain(evidence_dir,"storage-scenario",dict(repo_bytes=repo['bytes'],scenario=scenario))
    subject=dict(app_tuple_matched=(source==live.daily_services(config,str(JAR))),sole_app_writer=solo_writer,
                 all_media_mutations_fenced=audited,schema_release_settings_rotation_fenced=audited and shared,
                 no_uncoordinated_file_writers=solo_writer and shared,no_overlapping_deployment=shared)
    checks=dict(sole_app_writer=solo_writer,no_uncoordinated_file_writers=subject["no_uncoordinated_file_writers"],
                no_overlapping_deployment=shared,effective_settings_verified=(mode==live.EFFECTIVE_MODE),
                catalog_admission_verified=audited,audio_worker_admission_verified=audited,private_mailbox_verified=mailbox_restricted,
                catalog_audit_in_dump_verified={"tracks","storage_mutations","admin_operation_audit_logs"}<=set(on["tables"]),
                reader_impact_and_freeze_bound_accepted=config["limits"]["seconds"]==1800 and config["b2_authority"]["approval_ref"] == scenario["approval_ref"])
    require(all(subject.values()) and set(checks)==set(live.REQUIRED_ASSERTIONS) and all(checks.values()), "DAILY_RUNTIME_EVIDENCE")
    return repo,dict(services=source,continuity_state_dir=continuity,erasure_sha256=erasure,effective_mode=mode,app_jar=str(JAR),app_jar_sha256=JAR_SHA,scenario=scenario,target_checks=subject,runtime_checks=checks,
              repository_id=config["repository_id"],machine_sha256=on["machine_sha256"],boot_sha256=on["boot_sha256"],private_repository_verified=True,
              exact_snapshot_read_verified=True,recovery_snapshot_id=sid,observed_at=stamp(begin),evidence=dict(target=evidence,runtime=evidence,cost=cost,
              repository_acl=acl,recovery_access=prior))
