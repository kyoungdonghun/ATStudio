"""Finite B2 schedule. Publish one immutable PC result and replay prior ledger evidence."""
from datetime import date, timedelta
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import stat

from backup_protocol import digest, encoded, exact_id, require, timestamp, utc_now
from daily_receipt import TARGET, trusted
import live_service_capture as live
from online_monitor_evidence import released_capture
import online_scheduled_dispatch as schedule
import outer_recovery as outer
from pilot_capture_inputs import stamp
from scheduled_dispatch import read, sync_dir
from status_transfer import verify_artifact

VAULT = Path("/etc/atstudio/backup-b2-daily")
SPOOL_ROOT = Path("/var/lib/atstudio-daily-receipts")


def _read(path, limit=131072):
    path = trusted(path)
    require(path.is_file(), "REGULAR_SOURCE")
    return read(path, limit)


def _obj(path):
    raw = _read(path)
    obj = json.loads(raw)
    require(type(obj) is dict and raw == encoded(obj), "NONCANONICAL_RECORD")
    return obj


def _custody(config, policy):
    require(os.name == "posix" and os.geteuid() == 0, "VPS_ROOT_REQUIRED")
    root = trusted(Path(config["state_dir"]), private=True)
    output = trusted(SPOOL_ROOT / policy["policy_id"])
    key = trusted(VAULT / "hmac.key", private=True)
    require(output.is_dir() and output.stat().st_mode & stat.S_ISGID, "OUTPUT_GROUP")
    require(not key.is_relative_to(output) and not root.is_relative_to(output)
            and not output.is_relative_to(root), "SOURCE_OUTPUT_OVERLAP")
    return output, _read(key, 32)


def _mode(fd):
    os.fchmod(fd, 0o640)


def _publish(path, raw, window=None, recheck=None):
    """No replacement. A crash between private and public links requires reconciliation."""
    tmp = path.with_name(".pending-" + secrets.token_hex(16))
    fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            if window:
                _mode(fd)
            stream.write(raw)
            stream.flush()
            os.fsync(fd)
        if recheck:
            recheck()
        if window:
            require(window[0] <= timestamp(utc_now()) <= window[1], "PUBLICATION_WINDOW")
        os.link(tmp, path, follow_symlinks=False)
    finally:
        tmp.unlink()
        sync_dir(path.parent)


def _names(folder):
    require(trusted(folder).is_dir(), "LEDGER_DIRECTORY")
    return {p.name for p in outer.entries(folder)}


def _inputs(saved, policy, day, window, attachment, previous, completed):
    """Replay the local immutable invocation, never a provider check or a fresh approval."""
    run, start, end = window
    base = Path(saved["state_dir"]).parent / "inputs"
    admission = _obj(base / (day + ".json"))
    inv = admission.get("invocation")
    require(type(inv) is str and re.fullmatch(r"[a-f0-9]{32}", inv)
            and admission == dict(invocation=inv, run=run, policy=digest(encoded(policy))), "INPUT_ADMISSION")
    folder = base / inv
    inner = _obj(folder / "online-approval.json")
    request = _obj(folder / "attachment.json")
    authority = _obj(folder / "attachment-authority.json")
    runtime = _obj(folder / "attachment-runtime-proof.json")
    pins = _obj(folder / "code-pins.json")
    require(_read(folder / "online-v2.json") == encoded(saved)
            and request["runtime_proof"]["path"] == str(folder / "attachment-runtime-proof.json")
            and inner["not_before"] == stamp(start) and inner["not_after"] == stamp(end)
            and inner["run_id"] == run
            and all(digest(encoded(value)) == attachment[key + "_sha256"] for key, value in (
                ("online_approval", inner), ("attachment", request), ("authority", authority),
                ("proof", runtime), ("pins", pins))), "INPUT_BINDING")
    observed = timestamp(runtime["observed_at"])
    require(start <= observed < start + policy["start_grace_seconds"], "INPUT_WINDOW")
    live.validate_inputs(saved, inner, request, authority, runtime, pins, observed)
    refs = saved["online"]["proofs"]
    require(set(refs) == {"target", "cost", "repository_acl", "recovery_access"}, "INPUT_PROOFS")
    proofs = {}
    for kind, ref in refs.items():
        path = folder / ("capture-proof-" + kind + ".json")
        require(ref["path"] == str(path), "INPUT_PROOF_PATH")
        proofs[kind] = _obj(path)
        require(digest(encoded(proofs[kind])) == ref["sha256"], "INPUT_PROOF_HASH")
    baseline = saved["b2_baseline"]
    prior = previous["state_sha256"] if previous else saved["b2_authority"]["predecessor_sha256"]
    tip = completed[-1] if completed else baseline["prior_snapshot_id"]
    require(proofs["cost"]["prior_state_sha256"] == exact_id(prior)
            and proofs["target"]["prior_snapshots"] == baseline["original_snapshots"] + completed
            and proofs["recovery_access"]["snapshot_id"] == tip, "INPUT_PREDECESSOR")
    return request["services"], observed, inv


def _record(config, policy, day, window, previous, completed, current):
    run = window[0]
    root = Path(config["state_dir"])
    sched = root / "online-scheduled-ledger" / ("attempt-" + run)
    entry = outer.ledger(config) / sched.name
    identity = {"policy_sha256": digest(encoded(policy))}
    claim, attachment = _obj(sched / "claim.json"), _obj(entry / "claim.json")
    saved = _obj(entry / "config.json")
    require(set(claim) == {"identity", "run_id", "config_sha256", "approval_sha256"}
            and claim["identity"] == identity and claim["run_id"] == run == attachment["run_id"]
            and claim["config_sha256"] == digest(encoded(saved)) == attachment["online_config_sha256"]
            and (not current or encoded(saved) == encoded(config))
            and schedule.online.config_subject(saved) == policy["config_subject_sha256"]
            and exact_id(claim["approval_sha256"]) == attachment["online_approval_sha256"]
            and attachment["pins_sha256"] == policy["pins_sha256"], "CLAIM_BINDING")
    require(attachment["predecessor"] == previous, "LEDGER_PREDECESSOR")
    services, observed, inv = _inputs(saved, policy, day, window, attachment, previous, completed)
    files = _names(entry)
    fixed = {"claim.json", "config.json", "owner.json"}
    stages = {"before.json", "capture-call.json", "after.json"}
    require(fixed <= files, "ATTACHMENT_FILES")
    owner = _obj(entry / "owner.json")
    require(owner["version"] == 2 and owner["properties"]["InvocationID"] == inv
            and owner["unit"] == saved["recovery_gate"]["owner_unit"]
            and all(owner[k] == saved["online"][k] for k in ("machine_sha256", "boot_sha256"))
            and encoded({k: v["process"] for k, v in owner["source"].items()}) == encoded(services),
            "OWNER_BINDING")
    evidence = {name: _obj(entry / name) for name in files & stages}
    outer.attempt_custody(saved, run)
    binding = dict(claim=digest(encoded(claim)), attachment=digest(encoded(attachment)),
                   stages=digest(encoded(evidence)))
    if "before.json" in evidence:
        require(encoded(evidence["before.json"]) == encoded(services), "SERVICE_CHANGED")
    if os.path.lexists(entry / "hold.json"):
        hold = _obj(entry / "hold.json")
        stage = hold.get("failed_stage")
        # A failure during a durable write can leave the current stage's evidence absent.
        # Earlier stages are mandatory, and later stages must never already exist.
        order = ("before.json", "capture-call.json", "after.json")
        index = {"OBSERVE_BEFORE": 0, "CAPTURE": 1, "OBSERVE_AFTER": 2}.get(stage)
        require(current and _names(sched) == {"claim.json"}
                and index is not None and files in (fixed | {"hold.json"} | set(order[:index]),
                                                    fixed | {"hold.json"} | set(order[:index + 1]))
                and set(hold) == {"status", "restore_verified", "online_outcome", "failed_stage"}
                and hold.get("status") == "HOLD" and hold.get("restore_verified") is False
                and hold.get("online_outcome") == "RECONCILE_SEPARATELY",
                "UNCERTAIN_HOLD")
        return None, dict(binding, hold=hold), observed
    require(_names(sched) == {"claim.json", "result.json"}
            and files == fixed | stages | {"result.json"}, "ATTACHMENT_FILES")
    schedule.validate_previous(sched, claim, _obj(sched / "result.json"), identity)
    result = _obj(entry / "result.json")
    outer.validate_complete(entry)
    require(set(result) == {"status", "run_id", "capture_id", "claim_sha256", "state_sha256",
                            "restore_verified", "service_identity_unchanged"}
            and result["service_identity_unchanged"] is True
            and encoded(evidence["after.json"]) == encoded(services), "SERVICE_CHANGED")
    record = dict(record_sha256=digest(encoded(result)), state_sha256=exact_id(result["state_sha256"]),
                  config_sha256=claim["config_sha256"])
    return record, dict(binding, result=record["record_sha256"]), observed


def _payload(config, policy, seq, run, start, exported, record, state, seen, observed):
    end = timestamp(exported)
    require(start <= observed <= end <= start + 1800, "PUBLICATION_WINDOW")
    if record is None:
        projected = {"attempt": {"stage": "FAILED", "maintenance": False}}
        code = "DISPATCH_FAILED"
    else:
        require(digest(encoded(state)) == record["state_sha256"] and state["run_id"] == run
                and state["config_sha256"] == record["config_sha256"], "SOURCE_UNBOUND")
        projected = released_capture(state)
        good = state["last_good"]
        require(good["repository_id"] == exact_id(config["repository_id"]), "REPOSITORY_MISMATCH")
        require(type(state["version"]) is type(good["version"]) is int
                and state.get("captured_at", good["captured_at"]) == good["captured_at"]
                and observed <= timestamp(good["captured_at"]) <= timestamp(state["updated_at"]) < start + 1740
                and timestamp(state["updated_at"]) <= end, "RELEASE_WINDOW")
        require(good["snapshot_id"] not in seen, "SNAPSHOT_REUSED")
        code = None
    return dict(version=1, source=policy["policy_id"], target=TARGET, sequence=seq,
                exported_at=exported, state=projected, dispatch_code=code)


def _ledgers(config, policy, windows, publish):
    ledger = Path(config["state_dir"]) / "online-scheduled-ledger"
    names = _names(ledger)
    if windows:
        require(_obj(ledger / "identity.json") == {"policy_sha256": digest(encoded(policy))},
                "POLICY_IDENTITY_CHANGED")
        names.remove("identity.json")
    locked = "dispatch.lock" in names
    if locked:
        require(not _names(ledger / "dispatch.lock"), "DISPATCH_LOCK")
        names.remove("dispatch.lock")
    require((publish or not locked) and names == {"attempt-" + row[0] for row in windows},
            "SCHEDULER_HISTORY")
    attached = outer.ledger(config)
    actual = _names(attached)
    if windows:
        require(actual == names | {"operation.guard", "attachment.lock"}
                and _read(attached / "operation.guard") == b"" and not _names(attached / "attachment.lock"),
                "ATTACHMENT_HISTORY")
    else:
        require(not actual or (actual == {"operation.guard"} and _read(attached / "operation.guard") == b""),
                "ATTACHMENT_HISTORY")
    return locked


def _spool(config, policy):
    output, secret = _custody(config, policy)
    require(len(secret) == 32 and _read(output / "probe") ==
            ("ATSMON2 " + policy["policy_id"] + "\n").encode("ascii"), "SPOOL_IDENTITY")
    return output, secret


def _check(config, policy, day, publish):
    first = date.fromisoformat(policy["not_before"][:10])
    expected = schedule.make_daily_policy(policy["policy_id"], first.isoformat(), config, {})
    expected["pins_sha256"] = exact_id(policy["pins_sha256"])
    dates = [(first + timedelta(days=i)).isoformat() for i in range(7)]
    require(first >= date(2026, 12, 13) and encoded(expected) == encoded(policy)
            and day in dates, "SUCCESSOR_POLICY")
    index = dates.index(day)
    start = timestamp(policy["not_before"])
    now = utc_now()
    if not publish:
        require(schedule.window(policy, timestamp(now))[1] == start + index * 86400, "WRONG_DAY")
    output, secret = _spool(config, policy)
    baseline = config["b2_baseline"]["original_snapshots"]
    seen = {exact_id(item) for item in baseline}
    require(type(baseline) is list and len(baseline) == len(seen) == 14
            and config["b2_baseline"]["prior_snapshot_id"] in seen, "BASELINE_INVENTORY")
    root = Path(config["state_dir"])
    windows = [schedule.window(policy, start + i * 86400) for i in range(index + int(publish))]
    locked = _ledgers(config, policy, windows, publish)
    prior = {d + ".json" for d in dates[:index]}
    published = _names(output) - {"probe"}
    private_names = _names(root) - {"live-service-ledger", "online-scheduled-ledger", "online-state.json"}
    require((published == prior or (publish and published == prior | {day + ".json"}))
            and private_names == {"b2-" + Path(name).stem + ext for name in published
                                  for ext in (".json", ".seal")}, "RECEIPT_HISTORY")
    previous, completed = None, []
    for i, (run, since, _) in enumerate(windows):
        current = dates[i] == day
        record, binding, observed = _record(config, policy, dates[i], windows[i], previous, completed, current)
        if current:
            require(locked == (record is None), "UNCERTAIN_DISPATCH")
        filename = dates[i] + ".json"
        private, public = root / ("b2-" + filename), output / filename
        seal = private.with_suffix(".seal")
        existing = filename in published
        exported = now
        if existing:
            packet = _read(public)
            signed = verify_artifact(packet, secret, policy["policy_id"], TARGET, timestamp(now))
            exported = signed["exported_at"]
        if current:
            require(since <= timestamp(now) <= since + 1800, "PUBLICATION_WINDOW")
            state = _obj(outer.state_path(config)) if record else {}
        else:
            state = _obj(private)
        payload = _payload(config, policy, i + 1, run, since, exported, record, state, seen, observed)
        if existing:
            require(encoded(signed) == encoded(payload) and (not current or _read(private) == encoded(state)),
                    "IMMUTABLE_RECEIPT_CONFLICT")
        else:
            packet = encoded(dict(payload=payload, mac=hmac.digest(secret, encoded(payload), "sha256").hex()))
            verify_artifact(packet, secret, policy["policy_id"], TARGET, timestamp(now))
        # The minimal PC payload intentionally omits the repository and most of the
        # release. Keep a separate authenticated commitment to the exact publication.
        raw = encoded(state)
        subject = encoded(dict(binding, state=digest(raw), packet=digest(packet)))
        mac = hmac.digest(secret, b"ATS-B2-PRIVATE-V1\0" + subject, "sha256")
        if existing:
            require(hmac.compare_digest(_read(seal, 32), mac), "PRIVATE_RECEIPT_CONFLICT")
        else:
            _publish(private, raw)
            _publish(seal, mac)

            def recheck():
                if record:
                    from b2_checks import check_witness
                    check_witness(config)
                spool, key = _spool(config, policy)
                require(spool == output and hmac.compare_digest(key, secret), "SPOOL_CHANGED")
                require(_ledgers(config, policy, windows, True) == locked
                        and _record(config, policy, day, windows[-1], previous, completed, True)
                        == (record, binding, observed), "LEDGER_CHANGED")
                require(_read(private) == raw and hmac.compare_digest(_read(seal, 32), mac),
                        "PRIVATE_RECEIPT_CONFLICT")
                if record:
                    require(_read(outer.state_path(config)) == raw, "TIP_CHANGED")

            _publish(public, packet, (timestamp(now), since + 1800), recheck)
        if record:
            completed.append(state["snapshot_id"])
            seen.add(state["snapshot_id"])
            previous = {k: record[k] for k in ("record_sha256", "state_sha256")}
    if not publish and previous:
        require(digest(_read(outer.state_path(config))) == previous["state_sha256"], "TIP_CHANGED")
    return completed


def guard(config, policy, day):
    """Return only verified predecessor IDs for the independent repository listing check."""
    return _check(config, policy, day, False)


def export(config, policy, day):
    """Run after dispatch, including on an exception. A missing result never implies success."""
    _check(config, policy, day, True)
