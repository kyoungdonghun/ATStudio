"""WI009. Bind reviewed observations to one ordinary live-service capture without launching it."""
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys

from backup_protocol import digest, encoded, exact_id, linux_path, require, timestamp
from backup_runtime import checked_path, hash_file
import live_service_capture as live
import online_capture as online
import outer_recovery as outer


TARGET_CHECKS = {"app_tuple_matched", "sole_app_writer", "all_media_mutations_fenced",
                 "schema_release_settings_rotation_fenced", "no_uncoordinated_file_writers",
                 "no_overlapping_deployment"}


def stamp(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat()


def checked_flags(values, expected):
    require(isinstance(values, dict) and set(values) == set(expected)
            and all(value is True for value in values.values()), "UNVERIFIED_OBSERVATION")
    return values


def bind_config(config, code_dir, model):
    """Produce the stable config subject and pins used to arm a finite policy."""
    require(model in online.INTERNAL_PILOT_MODELS, "PILOT_COST_MODEL")
    config = copy.deepcopy(config)
    code = checked_path(linux_path(str(code_dir)), trusted=True)
    config["cost_model"] = model
    module_hashes = {name: digest(outer.read(code / name, 8*1024**2)) for name in outer.MODULES}
    config["online"]["module_sha256"] = module_hashes
    require(Path(config["hook_binary"]) == code / "online_capture.py" and
            config["hook_sha256"] == module_hashes["online_capture.py"], "PILOT_HOOK")
    pins = {str(code / k): v for k, v in module_hashes.items()}
    python = Path(sys.executable).resolve()
    pins[str(python)] = digest(outer.read(python, 32*1024**2))
    require(pins[str(python)] == config["recovery_gate"]["python_sha256"], "PILOT_PYTHON")
    return config, pins


def assemble(config, observation, code_dir, inputs_dir, run_id, now, *, max_not_after, schedule=None):
    """Both directories are trusted root-owned staging. Return payloads only."""
    directory = checked_path(linux_path(str(inputs_dir)), private=True)
    observed = timestamp(observation["observed_at"])
    require(now - 450 <= observed <= now, "STALE_NATIVE_OBSERVATION")
    require(set(observation["evidence"]) == {"target", "repository_acl", "recovery_access", "cost", "runtime"},
            "SOURCE_EVIDENCE_SET")
    evidence = {k: exact_id(v) for k, v in observation["evidence"].items()}
    require(observation.get("repository_id") == config["repository_id"] and
            all(observation.get(k) == config["online"][k] for k in ("machine_sha256", "boot_sha256")),
            "PILOT_OBSERVATION_TARGET")
    require(observation.get("private_repository_verified") is True and
            observation.get("exact_snapshot_read_verified") is True, "REPOSITORY_OBSERVATIONS")
    target = checked_flags(observation["target_checks"], TARGET_CHECKS)
    checks = checked_flags(observation["runtime_checks"], live.REQUIRED_ASSERTIONS)
    mode = observation["effective_mode"]
    require(encoded(mode) == encoded(live.EFFECTIVE_MODE), "PILOT_RUNTIME_MODE")
    require(outer.enabled(config) and config["limits"]["seconds"] == 1800, "PILOT_OUTER_GATE")
    require(Path(config["state_dir"]).joinpath("online-state.json").is_file(), "PILOT_PREDECESSOR")
    predecessor = outer.raw_state(config)
    require(bool(predecessor), "PILOT_PREDECESSOR")
    model = online.DAILY_COST_MODEL if schedule is not None else online.PILOT_COST_MODEL
    config, pins = bind_config(config, code_dir, model)
    subject = online.config_subject(config)
    rows = {}
    config["online"]["proofs"] = {}
    for kind in ("target", "repository_acl", "recovery_access", "cost"):
        proof = dict(version=1, kind=kind, scope="ONE_ONLINE_CAPTURE", subject_sha256=subject,
                     repository_id=config["repository_id"], machine_sha256=config["online"]["machine_sha256"],
                     boot_sha256=config["online"]["boot_sha256"], source_evidence_sha256=evidence[kind],
                     observed_at=observation["observed_at"], expires_at=stamp(observed + 3600))
        if kind == "target":
            proof.update(target)
        elif kind == "repository_acl":
            proof.update(access="PRIVATE_VERIFIED")
        elif kind == "recovery_access":
            proof.update(operation="EXACT_SNAPSHOT_READ_VERIFIED", snapshot_id=exact_id(observation["recovery_snapshot_id"]))
        else:
            # Independent cost and route evidence must establish these conditions.
            scenario = observation["scenario"]
            proof.update(cost_model=model, run_id=run_id,
                         prior_state_sha256=digest(predecessor), scenario=scenario)
            online.verify_pilot_cost(config, proof)
        name = "capture-proof-" + kind + ".json"
        rows[name] = proof
        config["online"]["proofs"][kind] = dict(path=str(directory / name), sha256=digest(encoded(proof)))
    if schedule is not None:
        import online_scheduled_dispatch as sched
        expected_run, start, cutoff = sched.window(schedule, now)
        require(run_id == expected_run and cutoff <= max_not_after, "DAILY_SERVICE_DEADLINE")
        begin, end = stamp(start), stamp(cutoff)
    else:
        require(0 < max_not_after - now <= 1740.01, "PILOT_SERVICE_DEADLINE")
        begin, end = stamp(now), stamp(max_not_after)
    inner = dict(operation="online-capture", run_id=run_id, config_sha256=digest(encoded(config)),
                 not_before=begin, not_after=end, release_authorized=True)
    online.verify_pilot_window(config, inner, now)
    jar = checked_path(observation["app_jar"], trusted=True)
    jar_hash = hash_file(jar, lambda: None, 256*1024**2)[1]
    require(jar_hash == exact_id(observation["app_jar_sha256"]), "PILOT_RELEASE_IDENTITY")
    attachment = dict(version=1, configured=True, services=observation["services"],
                      online_config_sha256=inner["config_sha256"], online_approval_sha256=digest(encoded(inner)),
                      pins_sha256=digest(encoded(pins)), app_jar=str(jar), app_jar_sha256=jar_hash,
                      systemctl_sha256=config["recovery_gate"]["systemctl_sha256"])
    runtime = dict(version=1, kind="live-service-runtime", scope="ONE_EXISTING_SERVICE_CAPTURE",
                   subject_sha256=live.subject(attachment), run_id=run_id,
                   machine_sha256=config["online"]["machine_sha256"], boot_sha256=config["online"]["boot_sha256"],
                   services_sha256=digest(encoded(attachment["services"])), source_evidence_sha256=evidence["runtime"],
                   observed_at=observation["observed_at"], expires_at=stamp(observed + 3600), effective_mode=mode, **checks)
    attachment["runtime_proof"] = dict(path=str(directory / "attachment-runtime-proof.json"), sha256=digest(encoded(runtime)))
    authority = dict(version=1, operation="live-service-capture", max_attempts=1, run_id=run_id,
                     attachment_sha256=digest(encoded(attachment)), service_control_authorized=False, not_before=begin, not_after=end)
    live.validate_inputs(config, inner, attachment, authority, runtime, pins, now)
    if schedule is not None:
        sched.validate_inputs(config, inner, schedule, pins, now)
    rows.update({"online-v2.json":config, "online-approval.json":inner, "attachment.json":attachment,
                 "attachment-authority.json":authority, "attachment-runtime-proof.json":runtime, "code-pins.json":pins})
    return rows
