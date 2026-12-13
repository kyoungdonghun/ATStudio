"""Pure approval and envelope checks plus capture-time integrity gates."""
import datetime as dt
import json
from pathlib import Path
import re
import stat

from backup_protocol import digest, encoded, exact_id, require, timestamp
from backup_runtime import checked_path, restic_environment
from online_restore import bounded_read, MAX_SQL, sql_model

KST = dt.timezone(dt.timedelta(hours=9))
MODEL = "B2_DAILY_INTERNAL_V1"
MINIMUM = dt.date(2026, 12, 13)
MAXIMUMS = dict(source_bytes=11_800_000_000, dump_bytes=MAX_SQL, metadata_bytes=32 * 2**20,
                retrieval_bytes=11_990_000_000, cache_bytes=768 * 2**20, temp_bytes=512 * 2**20,
                upload_kib=32768, download_kib=32768, max_entries=12000)


def authorize(authority):
    """The external arm pins these values. No self-issued default or inherited price."""
    a = authority
    match = re.fullmatch(r"REQ-([0-9]{8})-ATS-([0-9]{3})/WI-([0-9]{8})-ATS-([0-9]{3})", a["approval_ref"])
    first = dt.date.fromisoformat(a["first_day"])
    begin = dt.datetime.combine(first, dt.time(3), KST).timestamp()
    issued = timestamp(a["issued_at"])
    require(match and MINIMUM <= first and first.isoformat() == a["first_day"]
            and MINIMUM - dt.timedelta(days=1) <= dt.datetime.strptime(match[1], "%Y%m%d").date()
            <= dt.datetime.strptime(match[3], "%Y%m%d").date() <= dt.datetime.fromtimestamp(issued, KST).date()
            and int(match[2]) > (6 if match[1] == "20261212" else 0)
            and int(match[4]) > (31 if match[3] == "20261212" else 0)
            and begin - 7 * 86400 <= issued < begin
            and timestamp(a["expires_at"]) == begin + 6 * 86400 + 1800,
            "B2_NEW_DATED_APPROVAL")
    require(set(a) == {"operation", "first_day", "issued_at", "expires_at", "approval_ref",
                       "capture_authorized", "cost_authorized", "internal_transfer_free", "freeze_accepted",
                       "retention_accepted", "estimate_krw", "attempts", "bytes_per_attempt", "terms_sha256",
                       "witness_public_key_sha256", "openssl_sha256", "predecessor_sha256", "trial_ledger", "egress"}
            and a["operation"] == "B2_SEVEN_DAILY_CAPTURES"
            and all(a[key] is True for key in ("capture_authorized", "cost_authorized",
                    "freeze_accepted", "internal_transfer_free", "retention_accepted"))
            and type(a["estimate_krw"]) is int and a["estimate_krw"] > 0
            and a["attempts"] == 7 and a["bytes_per_attempt"] == 12_000_000_000
            and type(a["attempts"]) is type(a["bytes_per_attempt"]) is int, "B2_COST_AUTHORITY")
    for key in ("terms_sha256", "witness_public_key_sha256", "openssl_sha256", "predecessor_sha256"):
        exact_id(a[key])
    return first


def scenario(config):
    a = config["b2_authority"]
    authorize(a)
    route = dict(endpoint="https://kridc.object.iwinv.kr", repository_id=config["repository_id"], lookup="path")
    return dict(approval_ref=a["approval_ref"], new_storage_bytes=12_000_000_000, reference_days=30,
                estimate_krw=a["estimate_krw"], retained_until_review=True, internal_api_and_transfer_free=True,
                max_daily_attempts=7, no_automatic_prune=True, not_a_hard_cap=True,
                route_evidence_sha256=digest(encoded(route)), terms_evidence_sha256=a["terms_sha256"])


def verify_pilot_cost(config, cost):
    """Existing proof API, restricted here to the B2 model."""
    expected = scenario(config)
    a = config["b2_authority"]
    require(config["cost_model"] == MODEL and encoded(config["b2_cost"]) == encoded(expected)
            and encoded(cost["scenario"]) == encoded(expected)
            and timestamp(a["issued_at"]) <= timestamp(cost["observed_at"]) < timestamp(a["expires_at"])
            and not {"upper_bound_krw", "new_bytes_bound", "retrieval_bytes_bound",
                     "approved_limit_krw", "unknown_components"}.intersection(cost), "B2_COST_SCENARIO")
    uri = config["repository"]
    require(re.fullmatch(r"s3:https://kridc\.object\.iwinv\.kr/[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", uri)
            and config["repository_layout"] == "existing-bucket-root"
            and config["s3_bucket_lookup"] == "path"
            and not any("proxy" in k.lower() for k in restic_environment(config)), "B2_ROUTE")
    limits = config["limits"]
    require(limits["projected_cost_krw"] == limits["cost_limit_krw"] == a["estimate_krw"]
            and limits["seconds"] == 1800
            and all(type(limits[k]) is int and 0 < limits[k] <= v for k, v in MAXIMUMS.items())
            and sum(limits[k] for k in ("source_bytes", "dump_bytes", "metadata_bytes"))
            <= expected["new_storage_bytes"], "B2_BOUNDS")


def check_dump(config, path, expected):
    from b2_observe import verify_dump_erasure
    raw = bounded_read(path, min(MAX_SQL, config["limits"]["dump_bytes"]))
    require(digest(raw) == expected, "B2_DUMP_CHANGED")
    verify_dump_erasure(config, sql_model(raw, config["online"]["schema"], config["online"]["tables"]))


def check_supervisor_file(path):
    parent = path.parent.lstat()
    info = path.lstat()
    require(stat.S_ISDIR(parent.st_mode) and parent.st_uid > 0 and not parent.st_mode & 0o077
            and stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == parent.st_uid
            and not info.st_mode & 0o077 and 0 < info.st_size <= 128, "B2_SUPERVISOR_CUSTODY")


def target(config):
    ref = config["online"]["proofs"]["target"]
    raw = bounded_read(checked_path(Path(ref["path"]), private=True), 65536)
    require(digest(raw) == ref["sha256"], "B2_TARGET_CHANGED")
    return json.loads(raw)


def check_witness(config):
    from b2_observe import verify_erasure
    require(verify_erasure(config) == exact_id(target(config)["erasure_sha256"]), "B2_WITNESS_CHANGED")


def continuity(config, phase="EMPTY", capture="-", refs=None):
    from b2_observe import check_continuity
    check_continuity(target(config)["continuity_state_dir"], phase, capture, refs)


def transition(config, tick):
    """Revalidate after potentially slow reads, immediately before a mailbox mutation."""
    check_witness(config)
    tick()


def check_binding(mailbox, capture, manifest, dump, receipt=None):
    root = mailbox.directory / "captures" / capture
    seal = dict(capture_id=capture, manifest_sha256=manifest, dump_sha256=dump)
    require(digest(bounded_read(root / "manifest.json", 16 * 1024**2)) == manifest
            and json.loads(bounded_read(root / "seal.json", 65536)) == seal, "B2_SEAL_MARKER")
    if receipt is not None:
        require(json.loads(bounded_read(root / "release.json", 65536)) ==
                dict(capture_id=capture, receipt_sha256=receipt)
                and digest(bounded_read(root / "verified-receipt.json", 65536)) == receipt, "B2_RELEASE_MARKER")


def check_new_snapshot(config, snapshot):
    prior = target(config)["prior_snapshots"]
    require(14 <= len(prior) <= 20 and len({exact_id(x) for x in prior}) == len(prior)
            and prior[:14] == config["b2_baseline"]["original_snapshots"] and exact_id(snapshot) not in prior,
            "B2_REUSED_SNAPSHOT")
