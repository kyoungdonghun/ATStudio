"""Finite native B2 worker. No setup, re-arm, manual dates or catch-up mode."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time

CODE = Path(__file__).resolve().parent
ARM = Path("/etc/atstudio/backup-b2-daily/armed.json")


def bootstrap():
    """Check the external custody anchor before importing adjacent code."""
    if (sys.platform != "linux" or os.geteuid() or len(sys.argv) != 1
            or Path(__file__) != Path("/usr/local/lib/atstudio-b2-daily/b2_job.py")
            or sys.pycache_prefix is not None
            or not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize):
        raise ValueError
    for entry in (ARM, *ARM.parents, CODE, *CODE.parents, *CODE.iterdir()):
        info = entry.lstat()
        if entry.is_symlink() or info.st_uid or info.st_mode & 0o022:
            raise ValueError
        if entry == ARM or entry.parent == CODE:
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > 8 * 1024**2
                    or (entry.suffix == ".py" and entry.stem in sys.modules)
                    or (entry != ARM and entry.suffix != ".py" and entry.name != "custody.json")):
                raise ValueError
    raw = (CODE / "custody.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != json.loads(ARM.read_bytes())["custody_sha256"]:
        raise ValueError
    if json.loads(raw) != {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in CODE.iterdir() if p.name != "custody.json"}:
        raise ValueError


if __name__ == "__main__":
    try:
        bootstrap()
    except Exception:
        print("B2_HOLD")
        raise SystemExit(2)
sys.path.insert(0, str(CODE))
import backup_runtime as rt
from backup_protocol import digest, encoded, exact_id, require
import daily_scope as native
import live_service_capture as live
import online_capture as online
import online_scheduled_dispatch as schedule
import outer_recovery as outer
import pilot_capture_inputs as inputs
from scheduled_dispatch import sync_dir
from b2_observe import BASE, JAR, B2_TABLES, observe, previous_config, sha
import b2_checks as checks
import b2_receipt as receipt
import b2_units as units

COMMISSION = BASE / "commission"
UNITS = (native.WORKER, "atstudio-b2-daily-cache.service", "atstudio-b2-daily-backup.timer")
INPUTS = ("source-baseline.json", "storage-baseline.json", "unit-pins.json", "config.json",
          "authority.json", "terms-evidence.md", "witness.pem")


def private(path):
    target = rt.checked_path(path, private=True)
    require(target.is_file() and target.stat().st_nlink == 1 and 0 < target.stat().st_size <= 1024**2,
            "B2_PRIVATE_FILE")
    return target


def material():
    """Compute the subject for independent approval. Never write or issue authority."""
    manifest = rt.read_json(rt.checked_path(CODE / "custody.json", trusted=True))
    require({p.name for p in CODE.iterdir()} == set(manifest) | {"custody.json"}, "B2_CAPSULE_CONTENT")
    custody = native.custody()
    for path in (BASE, COMMISSION, BASE / "inputs"):
        require(rt.checked_path(path, private=True).is_dir(), "B2_PRIVATE_DIRECTORY")
    refs = {name: sha(private(COMMISSION / name)) for name in INPUTS}
    pins = rt.read_json(COMMISSION / "unit-pins.json")
    require(set(pins) == set(UNITS) and all(
        sha(rt.checked_path(Path("/etc/systemd/system") / name, trusted=True)) == pins[name]
        for name in UNITS), "B2_UNIT_DRIFT")
    a = rt.read_json(COMMISSION / "authority.json")
    first = checks.authorize(a)
    require(refs["terms-evidence.md"] == a["terms_sha256"]
            and refs["witness.pem"] == a["witness_public_key_sha256"], "B2_EXTERNAL_EVIDENCE")
    config, services = previous_config()
    expected_units = units.render(config, services, first, a["egress"])
    require(CODE == Path(units.CODE) and pins == {k: digest(v) for k, v in expected_units.items()},
            "B2_CONFINEMENT")
    baseline = rt.read_json(COMMISSION / "storage-baseline.json")
    original = baseline["original_snapshots"]
    require(len(original) == len({exact_id(x) for x in original}) == 14
            and baseline["prior_snapshot_id"] in original and "completed_snapshots" not in baseline,
            "B2_PREDECESSORS")
    require(config["release_root"] == str(JAR.parent) and config["online"]["tables"] == B2_TABLES
            and config["recovery_gate"]["owner_unit"] == native.WORKER
            and config["state_dir"] == str(BASE / "state")
            and all(config[x] == str(BASE / x) for x in ("work_dir", "temp_dir", "cache_dir")),
            "B2_RUNTIME_SCOPE")
    for name in ("state_dir", "work_dir", "temp_dir", "cache_dir"):
        require(rt.checked_path(config[name], private=True).is_dir(), "B2_RUNTIME_DIRECTORY")
    mounts = {config[k] for k in ("public_root", "private_root", "release_root", "state_dir",
                                 "work_dir", "temp_dir", "cache_dir")} | set(config["settings"])
    require(mounts <= set(config["expected_filesystems"]) and all(
        rt.checked_path(path).stat().st_dev == dev
        for path, dev in config["expected_filesystems"].items()), "B2_FILESYSTEM")
    config.update(b2_authority=a, b2_baseline=baseline, daily_app_jar=str(JAR), pilot_min_start_seconds=1650,
                  hook_binary=str(CODE / "online_capture.py"), hook_sha256=sha(CODE / "online_capture.py"))
    config["b2_cost"] = checks.scenario(config)
    # No prior pilot proof is consumed. These descriptors are replaced by assemble before any dispatch.
    config["online"]["proofs"] = {kind: dict(path=str(COMMISSION / "authority.json"), sha256=refs["authority.json"])
                                  for kind in ("target", "cost", "repository_acl", "recovery_access")}
    config, code_pins = inputs.bind_config(config, CODE, online.DAILY_COST_MODEL)
    online.validate_online(config)
    checks.verify_pilot_cost(config, dict(scenario=config["b2_cost"], observed_at=a["issued_at"]))
    policy = schedule.make_daily_policy("ats-pilot-" + first.strftime("%Y%m%d"), first.isoformat(), config, code_pins)
    expected = dict(operation="ARM_B2_DAILY", custody_sha256=custody, policy_sha256=digest(encoded(policy)),
                    files=refs, approval_ref=a["approval_ref"])
    return config, policy, expected


def commissioned():
    arm = private(ARM).read_bytes()
    config, policy, expected = material()
    require(arm == encoded(expected), "B2_ARM_MISMATCH")
    return config, policy


def begin(config, policy, day, run, inv):
    completed = receipt.guard(config, policy, day)
    prior = private(outer.state_path(config))
    if not completed:
        require(sha(prior) == config["b2_authority"]["predecessor_sha256"], "B2_PREDECESSOR_CHANGED")
    last = rt.read_json(prior)
    receipt.released_capture(last)
    tip = completed[-1] if completed else config["b2_baseline"]["prior_snapshot_id"]
    good = last["last_good"]
    require(last["stage"] == "COMPLETE" and last["snapshot_id"] == good["snapshot_id"] == tip
            and good["repository_id"] == config["repository_id"] and good["status"] == "VERIFIED"
            and last["receipt_sha256"] == digest(encoded(good)), "B2_PRIOR_STATE")
    with outer.gate(config) as owner:
        outer.pins(config)
        require(bool(outer.scan(config, owner)) == bool(completed), "B2_HISTORY")
    root = rt.checked_path(BASE / "inputs", private=True)
    # Preflight can read paid storage. Burn today's single opportunity before those reads.
    rt.create_bytes(root / (day + ".json"), encoded(dict(invocation=inv, run=run, policy=digest(encoded(policy)))))
    sync_dir(root)
    folder = root / inv
    folder.mkdir(mode=0o700)
    sync_dir(root)
    return folder, dict(config["b2_baseline"], completed_snapshots=completed)


def execute(config, policy, inv, started):
    now = time.time()
    run, start, end = schedule.window(policy, now)
    day = dt.datetime.fromtimestamp(start, checks.KST).date().isoformat()
    checks.verify_pilot_cost(config, dict(scenario=config["b2_cost"], observed_at=inputs.stamp(now)))
    folder, baseline = begin(config, policy, day, run, inv)
    monitor = online.DailyMonitor(config, start + 1730)
    with rt.operations_lock(Path(config["lock_file"])) as held:
        require(schedule.window(policy, time.time()) == (run, start, end)
                and time.monotonic() - started < 60, "B2_GRACE")
        _, observation = observe(config, folder, baseline, held)
    monitor.tick(force=True, projected=True)
    observation["prior_snapshots"] = baseline["original_snapshots"] + baseline["completed_snapshots"]
    now = time.time()
    require(schedule.window(policy, now) == (run, start, end) and time.monotonic() - started < 60, "B2_GRACE")
    rows = inputs.assemble(config, observation, CODE, folder, run, now, max_not_after=start + 1800, schedule=policy)
    for name, value in rows.items():
        rt.create_bytes(folder / name, encoded(value))
    sync_dir(folder)
    c = rows["online-v2.json"]
    online.verify_proofs(c, now, run, digest(outer.raw_state(c)), rt.read_json(outer.state_path(c))["updated_at"])
    paths = {k: folder / n for k, n in native.MAP.items()}
    values = {k: rows[n] for k, n in native.MAP.items()}
    backend = live.NativeBackend(c, values["online_approval"], values["attachment"], paths, values)
    fresh, current = commissioned()
    require(encoded(fresh) == encoded(config) and encoded(current) == encoded(policy), "B2_CHANGED")
    checks.check_witness(c)
    try:
        result = schedule.dispatch_attached(Path(c["state_dir"]) / "online-scheduled-ledger", c,
                    values["online_approval"], policy, values["pins"], values["attachment"],
                    values["authority"], values["runtime_proof"], backend, time.time(), clock=time.time)
    except Exception:
        # Never export a successful record from an uncertain exception path.
        ledger = Path(c["state_dir"]) / "online-scheduled-ledger"
        if (ledger / "dispatch.lock").is_dir() and not os.path.lexists(ledger / ("attempt-" + run) / "result.json"):
            receipt.export(c, policy, day)
        raise
    require(result.get("status") == "COMPLETE", "B2_DISPATCH")
    checks.check_witness(c)
    receipt.export(c, policy, day)


def main():
    started = time.monotonic()
    os.umask(0o077)
    os.environ["ATSTUDIO_BACKUP_STARTED_MONOTONIC"] = str(started)
    config, policy = commissioned()
    schedule.window(policy, time.time())
    outer.pins(config)
    live.validate_source_custody()
    schedule.validate_source_custody()
    for name in ("password_file", "aws_credentials_file", "mysql_defaults_file"):
        private(config[name])
    for path in config["settings"]:
        rt.checked_setting_source(config, path)
    inv = native.capture_scope()
    units.verify_running(inv)
    native.preflight(config)
    execute(config, policy, inv, started)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("B2_HOLD", flush=True)
        raise SystemExit(2)
    print("B2_RELEASE_AND_RECEIPT", flush=True)
