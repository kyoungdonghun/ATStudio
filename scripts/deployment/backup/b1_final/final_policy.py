"""Fail closed over one independently authorized B1 attempt and the WI036 handoff."""
from datetime import datetime, timedelta, timezone
import re

from backup_protocol import digest, encoded, exact_id, require, timestamp
from backup_runtime import restic_environment
from online_monitor_evidence import released_capture
import b1_cutover


KST = timezone(timedelta(hours=9))
MODEL = "B1_FINAL_INTERNAL_V1"
JAR_SHA = "d467986d176b78d8eec14994dac578ef93b07bce4cb3b9c59c9a9336c6998bb3"
RESTIC_SHA = "20d4142678d0d95ec11a4759def1b73fd9190abc9ca19e4b62d067c0b387e639"
WORKER = "atstudio-b1-final.service"
PINS = {"custody_sha256", "unit_sha256", "cache_unit_sha256", "terms_sha256",
        "baseline_sha256", "historical_sha256", "prior_state_sha256", "prior_result_sha256",
        "machine_sha256", "boot_sha256", "repository_id", "config_sha256"}
ASSENTS = {"one_capture_only", "capture_authorized", "freeze_accepted", "cost_authorized",
           "internal_transfer_free", "retained_until_review", "no_automatic_prune"}
LIMITS = dict(source_bytes=11_800_000_000, dump_bytes=64 * 2**20, metadata_bytes=32 * 2**20,
              retrieval_bytes=11_990_000_000, max_entries=12000, cache_bytes=768 * 2**20,
              temp_bytes=512 * 2**20, upload_kib=32768, download_kib=32768, seconds=1800)


def authorize(a: dict, now: float) -> None:
    """Reject expired pilot approval, self-issued defaults and generic cost claims."""
    require(set(a) == PINS | ASSENTS | {"operation", "approval_ref", "issued_at", "not_before",
                                       "not_after", "run_id", "attempts", "estimate_krw"}
            and a["operation"] == "B1_FINAL_ONCE" and type(a["attempts"]) is int
            and a["attempts"] == 1 and all(a[k] is True for k in ASSENTS)
            and type(a["estimate_krw"]) is int and a["estimate_krw"] > 0
            and re.fullmatch("[a-f0-9]{32}", a["run_id"]), "FINAL_AUTHORITY")
    for key in PINS:
        exact_id(a[key])
    ref = re.fullmatch(r"REQ-(\d{8})-ATS-(\d{3})/WI-(\d{8})-ATS-(\d{3})",
                       a["approval_ref"], re.ASCII) if isinstance(a["approval_ref"], str) else None
    require(ref and "20261213" <= ref[1] <= ref[3] and int(ref[2]) > 0 and int(ref[4]) > 0,
            "FINAL_APPROVAL_REF")
    issued, start, end = (timestamp(a[k]) for k in ("issued_at", "not_before", "not_after"))
    try:
        request_day, work_day = (datetime.strptime(ref[i], "%Y%m%d").date() for i in (1, 3))
    except ValueError:
        require(False, "FINAL_APPROVAL_REF")
    require(request_day <= work_day <= datetime.fromtimestamp(issued, KST).date()
            and start - 86400 <= issued <= start <= now < end <= start + 1800,
            "FINAL_WINDOW")


def scenario(a: dict, route: str) -> dict:
    """The pricing estimate must come from the new authority, never from B1 history."""
    return dict(approval_ref=a["approval_ref"], new_storage_bytes=12_000_000_000,
                reference_days=30, estimate_krw=a["estimate_krw"], retained_until_review=True,
                internal_api_and_transfer_free=True, one_capture_only=True, no_automatic_prune=True,
                not_a_hard_cap=True, route_evidence_sha256=exact_id(route),
                terms_evidence_sha256=exact_id(a["terms_sha256"]))


def verify_pilot_cost(config: dict, cost: dict) -> None:
    a = config["final_authority"]
    authorize(a, timestamp(cost["observed_at"]))
    validate_target(config)
    require(config["cost_model"] == cost["cost_model"] == MODEL
            and a["run_id"] == cost["run_id"]
            and a["prior_state_sha256"] == cost["prior_state_sha256"]
            and encoded(cost["scenario"]) == encoded(scenario(a, config["final_listing_sha256"]))
            and not {"upper_bound_krw", "new_bytes_bound", "retrieval_bytes_bound",
                     "approved_limit_krw", "unknown_components"}.intersection(cost), "FINAL_COST")


def validate_target(config: dict) -> None:
    a, limits = config["final_authority"], config["limits"]
    require(config["cost_model"] == MODEL
            and all(type(limits[k]) is int and limits[k] == v for k, v in LIMITS.items())
            and limits["projected_cost_krw"] == limits["cost_limit_krw"] == a["estimate_krw"],
            "FINAL_COST")
    require(re.fullmatch(r"s3:https://kridc\.object\.iwinv\.kr/[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]",
                         config["repository"])
            and config["repository_id"] == a["repository_id"]
            and config["repository_layout"] == "existing-bucket-root"
            and config["s3_bucket_lookup"] == "path"
            and not any("proxy" in k.lower() for k in restic_environment(config)), "FINAL_ROUTE")


def inventory(expected: list, actual: list) -> None:
    """Compare complete lower-case IDs including uniqueness. Never infer from a count."""
    require(type(expected) is list and type(actual) is list and len(expected) in (14, 15)
            and len(set(expected)) == len(expected) and all(exact_id(x) for x in expected)
            and sorted(expected) == sorted(actual), "FINAL_INVENTORY")


def predecessor(a: dict, ids: list, prior: dict, tip: dict) -> None:
    require(len(ids) == 14 and digest(encoded(sorted(ids))) == a["historical_sha256"],
            "FINAL_HISTORY")
    inventory(ids, ids)
    released_capture(prior)
    require(prior["last_good"]["repository_id"] == a["repository_id"]
            and prior["snapshot_id"] in ids and digest(encoded(prior)) == a["prior_state_sha256"]
            and tip == dict(record_sha256=a["prior_result_sha256"],
                            state_sha256=a["prior_state_sha256"])
            and timestamp(prior["updated_at"]) <= timestamp(a["issued_at"]), "FINAL_PREDECESSOR")


def bridge(a: dict, ids: list, observed: str, before: dict, evidence: dict,
           after: list, now: float) -> tuple[dict, dict]:
    """Return private data for WI036 and the three independent B1 pins. No new authority."""
    state = evidence["state"]
    tip = state["snapshot_id"]
    predecessor(a, ids, before, evidence["claim"]["predecessor"])
    authorize(a, timestamp(observed))
    require(a["run_id"] == state["run_id"] and state["last_good"]["repository_id"] == a["repository_id"]
            and timestamp(observed) <= timestamp(state["captured_at"])
            <= timestamp(state["updated_at"]) <= now < timestamp(a["not_after"]), "FINAL_SEQUENCE")
    baseline = dict(original_snapshots=sorted(ids) + [tip], prior_snapshot_id=tip, b1=evidence)
    inventory(b1_cutover.original(baseline), after)
    pins = dict(historical_observed_at=observed, historical_sha256=a["historical_sha256"],
                predecessor_sha256=digest(encoded(state)), b1_result_sha256=digest(encoded(evidence["result"])))
    return baseline, pins
