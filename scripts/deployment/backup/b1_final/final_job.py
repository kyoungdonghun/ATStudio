"""B1 final one-shot library. A separate native owner must supply the authority digest."""
from collections.abc import Callable
import errno
import json
import os
from pathlib import Path
import socket
import sys
import time

import backup_runtime as rt
from backup_protocol import GateError, digest, encoded, exact_id, require, timestamp
import daily_observe as observe
import final_policy as policy
import final_scope
import live_service_capture as live
import online_capture as online
import outer_recovery as outer
import pilot_capture_inputs as inputs
from scheduled_dispatch import read, sync_dir, verify_files

CODE = Path(__file__).resolve().parent
BASE = Path("/var/lib/atstudio-b1-final")
EXTERNAL = Path("/etc/atstudio/backup-b1-final")
GENERATION = "be9994bc8b230c445bdb5472ec7420ef30180267a051bbcaf762e3ff85e47703"
MAP = dict(config="online-v2.json", online_approval="online-approval.json",
           attachment="attachment.json", authority="attachment-authority.json",
           runtime_proof="attachment-runtime-proof.json", pins="code-pins.json")


def record(path: Path, pin: str | None = None) -> dict | list:
    raw = read(rt.checked_path(path, private=True), 1024**2)
    data = json.loads(raw)
    require(path.stat().st_nlink == 1 and encoded(data) == raw
            and (pin is None or digest(raw) == exact_id(pin)), "FINAL_CONTROL")
    return data


def custody(pin: str) -> None:
    """Recheck the closed set. The external loader must pin source before import."""
    raw = read(rt.checked_path(CODE / "custody.json", trusted=True), 65536)
    files = json.loads(raw)
    require(digest(raw) == exact_id(pin) and encoded(files) == raw
            and set(files) == outer.MODULES | {"release-evidence.md"}
            and {p.name for p in CODE.iterdir()} == set(files) | {"custody.json"}, "FINAL_BUNDLE")
    for name, sha in files.items():
        path = rt.checked_path(CODE / name, trusted=True)
        require(path.stat().st_nlink == 1 and observe.sha(path) == exact_id(sha), "FINAL_SOURCE")
    live.validate_source_custody()


def prepare_config(a: dict, ids: list) -> dict:
    previous, _ = observe.previous_config()
    source = previous["online"]
    require(digest(encoded(previous)) == a["config_sha256"]
            and previous["repository_id"] == a["repository_id"]
            and all(source[k] == a[k] for k in ("machine_sha256", "boot_sha256"))
            and previous["release_root"] == str(observe.JAR.parent)
            and observe.JAR_SHA == policy.JAR_SHA == observe.sha(rt.checked_path(observe.JAR, trusted=True))
            and previous["restic_sha256"] == policy.RESTIC_SHA
            and previous["restic_binary"] == "/opt/atstudio-backup/bin/restic-0.19.1-wi069"
            and previous["public_root"] == "/srv/atstudio/public"
            and previous["private_root"] == "/srv/atstudio/private"
            and source["schema"] == "atstudio_prod" and len(source["tables"]) == 43,
            "FINAL_SOURCE_IDENTITY")
    ref = observe.BASE / "release-bindings" / GENERATION / "source-baseline.json"
    require(observe.sha(rt.checked_path(ref, private=True)) == a["baseline_sha256"]
            and Path(previous["release_link"]).resolve(strict=True) == observe.JAR.parent,
            "FINAL_RELEASE")
    previous.update(daily_source_baseline=dict(path=str(ref), sha256=a["baseline_sha256"]),
                    daily_app_jar=str(observe.JAR), pilot_min_start_seconds=1650,
                    source_revision="B1_FINAL:" + policy.JAR_SHA,
                    dirty_disposition="Pinned December 6 B1 release and separate one-shot capsule",
                    hook_binary=str(CODE / "online_capture.py"),
                    hook_sha256=observe.sha(CODE / "online_capture.py"),
                    final_authority=a, final_ids=ids)
    previous["recovery_gate"]["owner_unit"] = policy.WORKER
    previous["limits"].update(projected_cost_krw=a["estimate_krw"], cost_limit_krw=a["estimate_krw"])
    filesystems = previous["expected_filesystems"]
    for key in ("work_dir", "cache_dir", "temp_dir"):
        del filesystems[previous[key]]
        folder = rt.checked_path(BASE / key, private=True)
        require(folder.is_dir() and not any(folder.iterdir()), "FINAL_FRESH_ROOT")
        filesystems[str(folder)] = folder.stat().st_dev
        previous[key] = str(folder)
    require(all(Path(name).stat().st_dev == device for name, device in filesystems.items()),
            "FINAL_MOUNT_CHANGED")
    for binary, cfg in (("hook", previous), ("restic", previous), ("mysql", source),
                        ("mysqldump", source)):
        path = rt.checked_path(cfg[binary + "_binary"], trusted=True)
        require(path.is_file() and path.stat().st_nlink == 1 and os.access(path, os.X_OK)
                and observe.sha(path) == cfg[binary + "_sha256"], "FINAL_BINARY")
    for key in ("password_file", "aws_credentials_file", "mysql_defaults_file"):
        require(rt.checked_path(previous[key], private=True).is_file(), "FINAL_REFERENCE")
    config, _ = inputs.bind_config(previous, CODE, policy.MODEL)
    policy.validate_target(config)
    online.validate_online(config)
    outer.pins(config)
    return config


def confinement(a: dict, config: dict) -> None:
    """Require worker, cache supervisor and restrictive effective egress before service reads."""
    require(not any("PROXY" in name.upper() or name.upper().startswith("AWS_") for name in os.environ),
            "FINAL_ROUTE_ENV")
    outer.native_owner(config)
    for unit, key in ((policy.WORKER, "unit_sha256"), ("atstudio-b1-final-cache.service", "cache_unit_sha256")):
        fragment = rt.checked_path(Path("/etc/systemd/system") / unit, trusted=True)
        require(observe.sha(fragment) == a[key], "FINAL_UNIT")
        for prop, value in (("NeedDaemonReload", "no"), ("DropInPaths", ""),
                            ("FragmentPath", str(fragment)), ("TriggeredBy", "")):
            actual = observe.command(["/usr/bin/systemctl", "show", unit, "-p", prop, "--value"])
            require(actual.decode().strip() == value, "FINAL_UNIT_DRIFT")
    values = {k: set(observe.command(["/usr/bin/systemctl", "show", policy.WORKER, "-p", k,
                                      "--value"]).decode().split())
              for k in ("IPAddressDeny", "IPAddressAllow", "RuntimeMaxUSec")}
    unit = Path("/etc/systemd/system") / policy.WORKER
    allowed = [line.split("=", 1)[1].split() for line in unit.read_text().splitlines()
               if line.startswith("IPAddressAllow=")]
    require(len(allowed) == 1 and allowed[0] and set(allowed[0]) == values["IPAddressAllow"]
            and values["IPAddressDeny"] == {"0.0.0.0/0", "::/0"}
            and "127.0.0.1/32" not in allowed[0]
            and values["RuntimeMaxUSec"] in ({"30min"}, {"1800s"}), "FINAL_EGRESS")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.sendto(b"", ("127.0.0.1", 443))
    except OSError as exc:
        require(exc.errno in (errno.EACCES, errno.EPERM), "FINAL_EGRESS_UNKNOWN")
    else:
        require(False, "FINAL_EGRESS_UNRESTRICTED")


def tip(config: dict, owner: object) -> dict:
    try:
        return outer.scan(config, owner)
    except (OSError, ValueError, KeyError, TypeError):
        raise GateError("FINAL_INCOMPLETE_LEDGER") from None


def capture_once(rows: dict, backend: object, before: dict, observed: str,
                 after_inventory: Callable, clock: Callable, *, owner=None) -> tuple[dict, dict]:
    """One durable v2 claim. Reconcile any failure separately, never repeat a write here."""
    config, inner = rows["config"], rows["online_approval"]
    a, ids = config["final_authority"], config["final_ids"]
    with outer.gate(config, owner) as owner:
        policy.authorize(a, clock())
        require(config["cost_model"] == policy.MODEL and inner["run_id"] == a["run_id"]
                and timestamp(inner["not_after"]) <= timestamp(a["not_after"])
                and outer.raw_state(config) == encoded(before), "FINAL_CHANGED")
        policy.predecessor(a, ids, before, tip(config, owner))
        verify_files(rows["pins"])
        ctx = outer.require_owner(owner, config)
        ctx["final_run"] = inner["run_id"]
        try:
            result = live.attach_v2(config, inner, rows["attachment"], rows["authority"],
                                    rows["runtime_proof"], rows["pins"], backend, clock, owner=owner)
        finally:
            ctx.pop("final_run", None)
        entry = outer.ledger(config) / ("attempt-" + inner["run_id"])
        outer.attempt_custody(config, inner["run_id"])
        claim, actual = outer.validate_complete(entry)
        state = json.loads(outer.raw_state(config))
        committed = dict(record_sha256=digest(encoded(actual)), state_sha256=result["state_sha256"])
        require(result == actual and result["state_sha256"] == digest(encoded(state))
                and tip(config, owner) == committed, "FINAL_COMMIT")
        capture = Path(config["online"]["bridge_dir"]) / "captures" / result["capture_id"]
        receipt = read(capture / "verified-receipt.json", 65536)
        release = read(capture / "release.json", 65536)
        require(receipt == encoded(state["last_good"]), "FINAL_VERIFIED_BYTES")
        evidence = dict(claim=claim, result=actual, state=state, release=json.loads(release))
        expected = sorted(ids) + [state["snapshot_id"]]
        policy.inventory(expected, expected)
        reported = after_inventory(expected)
        require(tip(config, owner) == committed, "FINAL_COMMIT")
        require(read(capture / "verified-receipt.json", 65536) == receipt
                and read(capture / "release.json", 65536) == release, "FINAL_MAILBOX_CHANGED")
        return policy.bridge(a, ids, observed, before, evidence, reported, clock())


def bind_observation(owner: object, original: dict, listing: dict, config: dict) -> None:
    """Narrow the same lock capability to fresh proofs and the observed listing only."""
    context = outer.require_owner(owner, original)
    expected = dict(original, final_listing_sha256=digest(encoded(listing)))
    require(context["attempt"] is None and "final_listing_sha256" not in original
            and online.config_subject(config) == online.config_subject(expected)
            and set(config["online"]["proofs"]) == {"target", "repository_acl", "recovery_access", "cost"},
            "FINAL_CONFIG_DRIFT")
    context["config"] = digest(encoded(config))
    outer.require_owner(owner, config)


def run_once(authority_sha256: str) -> dict:
    """Callable only in an externally provisioned Linux owner. This library never arms itself."""
    require(sys.platform == "linux" and os.geteuid() == 0 and sys.flags.isolated
            and sys.dont_write_bytecode and not sys.flags.optimize, "FINAL_NATIVE_ONLY")
    started = time.monotonic()
    os.environ["ATSTUDIO_BACKUP_STARTED_MONOTONIC"] = str(started)
    os.umask(0o077)
    a = record(EXTERNAL / "authority.json", exact_id(authority_sha256))
    policy.authorize(a, time.time())
    custody(a["custody_sha256"])
    require(observe.sha(rt.checked_path(EXTERNAL / "terms.md", private=True)) == a["terms_sha256"],
            "FINAL_TERMS")
    ids = record(EXTERNAL / "historical.json", a["historical_sha256"])
    policy.inventory(ids, ids)
    require(len(ids) == 14 and ids == sorted(ids), "FINAL_HISTORY")
    config = prepare_config(a, ids)
    confinement(a, config)
    final_scope.capture_scope()
    deadline = min(timestamp(a["not_after"]), time.time() + 1740 - (time.monotonic() - started))
    monitor = online.DailyMonitor(config, deadline)
    folder = rt.checked_path(BASE, private=True) / "attempt"
    folder.mkdir(mode=0o700)
    sync_dir(BASE)
    with outer.gate(config) as owner:
        before = json.loads(outer.raw_state(config))
        policy.predecessor(a, ids, before, tip(config, owner))
        lock = outer.require_owner(owner, config)["operations"]
        listing, obs = observe.observe(config, folder, {"original_snapshots": ids},
                                       (lock["device"], lock["inode"]))
        policy.inventory(ids, listing["snapshots"])
        require(obs["recovery_snapshot_id"] == before["snapshot_id"], "FINAL_PRIOR_READ")
        return _assemble_and_capture(owner, config, before, listing, obs, folder, monitor, started, deadline)


def _assemble_and_capture(owner, original, before, listing, obs, folder, monitor, started, deadline):
    a = original["final_authority"]
    candidate = dict(original, final_listing_sha256=digest(encoded(listing)))
    now = time.time()
    require(0 <= time.monotonic() - started < 60, "FINAL_START_GRACE")
    complete = inputs.assemble(candidate, obs, CODE, folder, a["run_id"], now, max_not_after=deadline)
    bind_observation(owner, original, listing, complete[MAP["config"]])
    for name, obj in complete.items():
        rt.create_bytes(folder / name, encoded(obj))
    sync_dir(folder)
    rows = {key: complete[name] for key, name in MAP.items()}
    paths = {key: folder / name for key, name in MAP.items()}
    config, inner = rows["config"], rows["online_approval"]
    online.verify_proofs(config, time.time(), a["run_id"], a["prior_state_sha256"], before["updated_at"])
    backend = live.NativeBackend(config, inner, rows["attachment"], paths, rows)
    custody(a["custody_sha256"])
    monitor.tick(force=True, projected=True)
    require(0 <= time.monotonic() - started < 60, "FINAL_START_GRACE")

    def after(expected: list) -> list:
        report = observe.storage(config, folder, {"original_snapshots": expected})
        require(report[-1] == expected[-1], "FINAL_POST_READ")
        return report[0]["snapshots"]

    baseline, pins = capture_once(rows, backend, before, obs["observed_at"], after, time.time, owner=owner)
    monitor.tick(force=True)
    for name, obj in (("storage-baseline.json", baseline), ("b1-pins.json", pins)):
        outer.require_owner(owner, config)
        rt.create_bytes(folder / name, encoded(obj))
    sync_dir(folder)
    require(record(folder / "storage-baseline.json") == baseline
            and record(folder / "b1-pins.json") == pins, "FINAL_READBACK")
    outer.require_owner(owner, config)
    monitor.tick(force=True)
    policy.authorize(a, time.time())
    return dict(status="REVIEW_REQUIRED", original=14, added=1, restore_verified=False)
