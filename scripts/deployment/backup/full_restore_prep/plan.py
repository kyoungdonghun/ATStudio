"""Offline plan for a co-resident restore rehearsal. No SSH, install or start action."""
import argparse
import base64
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import secrets


GIB = 1024 ** 3
KST = timezone(timedelta(hours=9))
LOGICAL = 11_037_382_803
FILE_COUNT = 667
SNAPSHOT = "dd1a80714b038a3d3c7fd99be51919ebc1248f962c2d16236b88ea691fd06fd0"
RECEIPT = "503ce9e1ad7bff0861eacd13a7d6e24eccabc97f816901a43caf46eb00883a2c"
DISPOSITION = "2e7abe97eef1a092bf50ea5b04877963de046f234f5e7c55288f4a94c37000b6"
JAR = "199465b5b8f6cdb9a61e43916a305ff7a21941dcc9dfd74a04f2ec6370a83033"
RUN = "d00f37964a464153aa98007f067dc009"
ROOT = "/var/lib/atstudio-restore-lab"


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def identifier(name):
    check(isinstance(name,str) and re.fullmatch("[A-Za-z_][A-Za-z0-9_]{0,63}",name),
          "invalid MySQL identifier")
    return name


def clone_schema(name):
    identifier(name)
    check(name.lower() not in {"mysql","sys","information_schema","performance_schema","ndbinfo"},
          "system schema forbidden")
    return name


def captured_schema(config_bytes, manifest_bytes):
    config = json.loads(config_bytes)
    canonical = json.dumps(config, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    check(sha(canonical) == json.loads(manifest_bytes)["config_sha256"], "wrong original capture configuration")
    schema = clone_schema(config["online"]["schema"])
    tables = config["online"]["tables"]
    check(isinstance(tables,list) and 0 < len(tables) <= 1000 and tables == sorted(set(tables)),
          "invalid captured table list")
    return schema, [identifier(name) for name in tables]


def grants(schema, tables):
    schema = clone_schema(schema)
    # Exact table-level grants avoid database wildcard grant semantics.
    return [f"GRANT SELECT ON `{schema}`.`{identifier(name)}` TO 'atsrestoreapp'@'127.0.0.1';" for name in tables]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fresh_clone_credentials():
    """Return fresh local-only JDBC password and known-key Spring properties in memory."""
    password = secrets.token_urlsafe(32)
    jwt = base64.b64encode(secrets.token_bytes(64)).decode("ascii")
    aes = base64.b64encode(secrets.token_bytes(32)).decode("ascii")
    rows = ["spring.datasource.username=atsrestoreapp", f"spring.datasource.password={password}",
            f"jwt.secret={jwt}", "app.payment.billing.active-key-id=clone",
            "app.payment.billing.encryption-keys[0].id=clone",
            f"app.payment.billing.encryption-keys[0].secret={aes}"]
    return password, ("\n".join(rows) + "\n").encode("ascii")


def check_source(snapshot_id, repository_id, receipt_bytes, disposition_bytes, after_manifest_bytes,
                 release_bytes, completed_bytes, manifest_bytes):
    """Validate a specifically pinned WI010 after a later backup changes last_good.

    The caller supplies metadata from the historical capture and mailbox. This
    function never consults or replaces the running backup ledger or catalog.
    """
    check(snapshot_id == SNAPSHOT and sha(receipt_bytes) == RECEIPT
          and sha(disposition_bytes) == DISPOSITION, "historical identity mismatch")
    receipt = json.loads(receipt_bytes)
    disposition = json.loads(disposition_bytes)
    release = json.loads(release_bytes)
    completed = json.loads(completed_bytes)
    check(disposition["after_sha256"] == sha(after_manifest_bytes)
          and json.loads(after_manifest_bytes)["state_sha256"] == sha(completed_bytes),
          "historical chain mismatch")
    check(receipt["run_id"] == RUN == disposition["run_id"]
          and disposition["status"] == "DISPOSED" and receipt["snapshot_id"] == snapshot_id
          and receipt["repository_id"] == repository_id and re.fullmatch("[0-9a-f]{64}", repository_id)
          and receipt["status"] == "VERIFIED" and receipt["restore_verified"] is False
          and all(receipt[k] is True for k in ("inventory_verified", "content_verified", "helpers_ended")),
          "incomplete historical receipt")
    check(release == {"capture_id": receipt["capture_id"], "receipt_sha256": RECEIPT}
          and completed["stage"] == "COMPLETE" and completed["last_good"] == receipt
          and completed["receipt_sha256"] == RECEIPT and completed["run_id"] == RUN
          and completed["capture_id"] == receipt["capture_id"], "release or historical completion mismatch")
    check(sha(manifest_bytes) == receipt["content_manifest_sha256"], "historical manifest mismatch")
    manifest = json.loads(manifest_bytes)
    check(manifest["version"] == 1 and manifest["protocol"] == "ats-online-v1"
          and manifest["capture_id"] == receipt["capture_id"] and manifest["dump_sha256"] == receipt["dump_sha256"]
          and manifest["manifest_sha256"] == receipt["manifest_sha256"], "manifest identity mismatch")
    members = manifest["members"]
    files = []
    for name, row in members.items():
        path = PurePosixPath(name)
        check(path.is_absolute() and name.startswith("/") and not name.startswith("//")
              and str(path) == name and ".." not in path.parts
              and row["type"] in ("file", "dir"), "invalid member")
        if row["type"] == "file":
            check(type(row["size"]) is int and row["size"] >= 0
                  and re.fullmatch("[a-f0-9]{64}", row["sha256"]), "invalid file metadata")
            files.append(row)
    check(len(files) + 1 == FILE_COUNT and sum(row["size"] for row in files) + len(manifest_bytes) == LOGICAL,
          "archive inventory mismatch")
    check(members["/opt/atstudio/releases/20261123-b1-library/app.jar"]["sha256"] == JAR,
          "release JAR mismatch")
    dump = f"/var/lib/atstudio-backup/wi010-retained/completed/{RUN}/database.sql"
    check(members[dump]["sha256"] == receipt["dump_sha256"], "database dump identity mismatch")
    return snapshot_id


@dataclass(frozen=True)
class Capacity:
    disk_total: int
    disk_available: int
    memory_available: int
    inode_free: int

    def required_free(self):
        # Two simultaneous copies, MySQL 4 GiB, cache 2 GiB, rootfs 2 GiB,
        # logs and manifests 1 GiB, headroom for ongoing production writes 2 GiB.
        return 2 * LOGICAL + 11 * GIB + max((self.disk_total + 4) // 5, 10 * GIB)

    def validate(self):
        check(all(type(x) is int and x > 0 for x in vars(self).values())
              and self.disk_available <= self.disk_total, "invalid measured capacity")
        check(self.disk_available >= self.required_free(), "disk reserve")
        check(self.memory_available >= 5 * GIB, "memory reserve")
        # A minimum only: the full rootfs, DB and staged manifest must also fit.
        check(self.inode_free >= 4 * FILE_COUNT + 4096, "inode reserve")


def allowed_time(now):
    check(now.tzinfo is not None, "timezone required")
    here = now.astimezone(KST)
    for day in (here.date(), here.date() + timedelta(days=1)):
        quiet = datetime.combine(day, time(2), KST)
        check(not (here < quiet + timedelta(hours=2) and here + timedelta(minutes=95) >= quiet),
              "scheduled backup protected window")


def units(trial, schema="atstudio_restore"):
    check(re.fullmatch("[a-f0-9]{32}", trial) is not None, "invalid trial id")
    schema = clone_schema(schema)
    base = f"{ROOT}/{trial}"
    stem = f"atsrestore{trial}"
    slice_name = stem + ".slice"
    db_name = stem + "-db.service"
    clean = "/usr/bin/env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME=/tmp"
    common = [
        f"Slice={slice_name}", f"RootDirectory={base}/rootfs",
        "ExecStartPre=/usr/bin/python3 -I -B /lab/plan.py check-window",
        "MountAPIVFS=yes", "PrivateDevices=yes", "PrivateTmp=yes",
        "PrivateNetwork=yes", "PrivateIPC=yes", "ProtectProc=invisible", "ProcSubset=pid",
        "ProtectSystem=strict", "ProtectHome=yes", "NoNewPrivileges=yes",
        "ProtectKernelTunables=yes", "ProtectKernelModules=yes", "ProtectControlGroups=yes",
        "ProtectClock=yes", "ProtectHostname=yes", "RestrictNamespaces=yes", "RestrictSUIDSGID=yes",
        "CapabilityBoundingSet=", "AmbientCapabilities=", "LockPersonality=yes",
        "RestrictAddressFamilies=AF_INET AF_UNIX", "IPAddressDeny=any", "IPAddressAllow=127.0.0.1/32",
        "TemporaryFileSystem=/run:ro,nosuid,nodev,noexec", "UMask=0077",
        "Restart=no", "RuntimeMaxSec=5400", "TimeoutStopSec=30", "KillMode=control-group",
        "LimitCORE=0", "StandardInput=null", "StandardOutput=null", "StandardError=null",
    ]
    db = [
        "[Unit]", "Description=Offline ATStudio rehearsal database", f"AssertPathExists={base}/admitted",
        "[Service]", *common, "Type=exec", "User=atsrestoredb", "Group=atsrestoredb",
        f"BindPaths={base}/mysql:/lab/mysql", "ReadWritePaths=/lab/mysql",
        "MemoryMax=1G", "TasksMax=96",
        "ExecStart=" + clean + " /usr/sbin/mysqld --no-defaults --datadir=/lab/mysql "
        "--socket=/lab/mysql/clone.sock --pid-file=/lab/mysql/clone.pid --bind-address=127.0.0.1 "
        "--port=19306 --mysqlx=0 --skip-log-bin --event-scheduler=DISABLED --skip-replica-start "
        "--skip-name-resolve --local-infile=0 --secure-file-priv=NULL --max-connections=12 "
        "--innodb-buffer-pool-size=128M --innodb-redo-log-capacity=64M",
    ]
    options = [
        "server.address=127.0.0.1", "server.port=19480",
        "spring.config.location=classpath:/application.yml,file:/lab/clone.properties",
        f"spring.datasource.url=jdbc:mysql://127.0.0.1:19306/{schema}?serverTimezone=Asia/Seoul",
        "spring.datasource.hikari.maximum-pool-size=3", "spring.jpa.hibernate.ddl-auto=validate",
        "spring.sql.init.mode=never", "app.listening.enabled=true", "app.listening.pilot-enabled=true",
        "app.listening.catalog-source=DATABASE", "app.bootstrap.test-users.enabled=false",
        "app.background-tasks.enabled=false", "app.background-tasks.audio-only=false",
        "app.background-tasks.capture-control-only=false", "app.storage.capture-control-enabled=false",
        "app.audio.worker-enabled=false", "app.mail.transport=smtp", "spring.mail.host=127.0.0.1",
        "spring.mail.port=1", "app.mail.smtp-external-delivery=false",
        "app.mail.campaigns.dispatch-enabled=false", "app.mail.billing.enabled=false",
        "app.mail.billing.dispatch-enabled=false", "app.storage.public-path=/lab/public",
        "app.storage.private-path=/lab/private", "app.storage.require-explicit-roots=true",
        "app.storage.integrity.audit-on-startup=false", "app.acceptance.enabled=false",
    ]
    app = [
        "[Unit]", "Description=Offline ATStudio rehearsal API",
        f"AssertPathExists={base}/comparison-passed", f"Requisite={db_name}", f"After={db_name}",
        f"BindsTo={db_name}", f"JoinsNamespaceOf={db_name}",
        "[Service]", *common, "Type=exec", "User=atsrestoreapp", "Group=atsrestoreapp",
        f"BindReadOnlyPaths={base}/serving/app.jar:/lab/app.jar",
        f"BindReadOnlyPaths={base}/serving/public:/lab/public",
        f"BindReadOnlyPaths={base}/serving/private:/lab/private",
        f"BindReadOnlyPaths={base}/clone.properties:/lab/clone.properties",
        "MemoryMax=1G", "TasksMax=128",
        "ExecStart=" + clean + " /usr/bin/java -Xmx448m -XX:MaxMetaspaceSize=216m "
        "-XX:ActiveProcessorCount=1 -Djava.net.preferIPv4Stack=true -jar /lab/app.jar " + " ".join("--" + opt for opt in options),
    ]
    bounds = ["[Unit]", "Description=Aggregate limits for one restore rehearsal", "[Slice]",
              "MemoryHigh=2500M", "MemoryMax=3G", "MemorySwapMax=0", "CPUQuota=100%",
              "IOWeight=20", "TasksMax=256"]
    return {key: "\n".join(lines) + "\n" for key, lines in (
        (slice_name, bounds), (db_name, db), (stem + "-app.service", app))}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("check-window", help="Reject a real start that can overlap the pilot backup")
    render = sub.add_parser("render")
    render.add_argument("trial_id", help="32 lowercase hex characters")
    size = sub.add_parser("capacity")
    for field in ("disk-total", "disk-available", "memory-available", "inode-free"):
        size.add_argument("--" + field, type=int, required=True)
    size.add_argument("--at", required=True, help="ISO timestamp with offset")
    source = sub.add_parser("check-history", help="Check metadata only, from an authorized private copy")
    source.add_argument("--snapshot-id", required=True)
    source.add_argument("--repository-id", required=True)
    paths = ("receipt", "disposition", "after-manifest", "release", "after-state", "manifest")
    for name in paths:
        source.add_argument("--" + name, required=True, type=Path)
    source.add_argument("--capture-config", required=True, type=Path)
    source.add_argument("--render-trial", help="Print candidate units and exact clone table grants for this verified source")
    args = cli.parse_args()
    if args.command == "check-window":
        allowed_time(datetime.now(timezone.utc))
    elif args.command == "render":
        print(json.dumps(units(args.trial_id), indent=2))
    elif args.command == "check-history":
        raw = []
        for name, limit in zip((*paths, "capture-config"), (65536, 65536, 8 * 1024**2, 65536, 65536, 16 * 1024**2, 2 * 1024**2)):
            path = getattr(args, name.replace("-", "_"))
            check(path.is_file() and not path.is_symlink(), "metadata file required")
            with path.open("rb") as stream:
                data = stream.read(limit + 1)
            check(len(data) <= limit, "metadata too large")
            raw.append(data)
        check_source(args.snapshot_id, args.repository_id, *raw[:-1])
        schema, tables = captured_schema(raw[-1], raw[-2])
        if args.render_trial:
            print(json.dumps({"units": units(args.render_trial,schema),"clone_select_grants": grants(schema,tables)},indent=2))
        else:
            print("Historical metadata and original schema matched; repository contents and restoration remain untested.")
    else:
        budget = Capacity(args.disk_total, args.disk_available, args.memory_available, args.inode_free)
        budget.validate()
        allowed_time(datetime.fromisoformat(args.at))
        print(json.dumps({"required_free_bytes": budget.required_free(), "numeric_checks_only": True}))


if __name__ == "__main__":
    main()
