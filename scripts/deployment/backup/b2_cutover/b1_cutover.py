"""Validate an independently approved one-off B1 attachment and its daily successors."""
if __name__ == "__main__":
    raise SystemExit(2)

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from backup_protocol import digest, encoded, exact_id, require, timestamp
from online_monitor_evidence import released_capture

KST = timezone(timedelta(hours=9))
HISTORICAL = 14
WINDOWS = 7


def _claim(claim: dict, state: dict) -> None:
    """Accept only the credential-free original fields from attach_v2."""
    pins = {"owner_sha256", "online_config_sha256", "online_approval_sha256",
            "attachment_sha256", "authority_sha256", "proof_sha256", "pins_sha256"}
    identities = {"ledger_identity", "guard_identity", "lock_identity"}
    require(set(claim) == pins | identities | {"version", "run_id", "predecessor"}
            and type(claim["version"]) is int and claim["version"] == 2
            and all(exact_id(claim[k]) for k in pins)
            and claim["run_id"] == state["run_id"]
            and claim["online_config_sha256"] == state["config_sha256"], "B1_CLAIM")
    for key in identities:
        identity = claim[key]
        require(set(identity) == {"device", "inode", "mode", "uid", "gid"}
                and all(type(n) is int and n >= 0 for n in identity.values()), "B1_IDENTITY")
    previous = claim["predecessor"]
    if previous is not None:
        require(set(previous) == {"record_sha256", "state_sha256"}
                and all(exact_id(x) for x in previous.values()), "B1_PREDECESSOR")


def original(baseline: dict) -> list[str]:
    """Require the actual release and attachment records, even during replay."""
    require(set(baseline) == {"original_snapshots", "prior_snapshot_id", "b1"}
            and set(baseline["b1"]) == {"claim", "result", "state", "release"}, "B1_BASELINE")
    ids, evidence = baseline["original_snapshots"], baseline["b1"]
    require(type(ids) is list and len(ids) == HISTORICAL + 1
            and len({exact_id(x) for x in ids}) == len(ids)
            and ids[-1] == baseline["prior_snapshot_id"], "B1_INVENTORY")
    state, claim = evidence["state"], evidence["claim"]
    released_capture(state)
    good = state["last_good"]
    shared = {"version", "run_id", "capture_id", "snapshot_id", "manifest_sha256",
              "dump_sha256", "captured_at"}
    require(set(state) == shared | {"stage", "updated_at", "config_sha256",
                                    "last_good", "receipt_sha256"}
            and set(good) == shared | {"protocol", "status", "repository_id", "verified_at",
                                      "content_manifest_sha256", "inventory_verified",
                                      "helpers_ended", "content_verified", "restore_verified"}
            and type(state["version"]) is type(good["version"]) is int
            and state["snapshot_id"] == ids[-1]
            and state["captured_at"] == good["captured_at"]
            and evidence["release"] == dict(capture_id=state["capture_id"],
                                            receipt_sha256=state["receipt_sha256"]), "B1_RELEASE")
    _claim(claim, state)
    expected = dict(status="COMPLETE", run_id=state["run_id"], capture_id=state["capture_id"],
                    claim_sha256=digest(encoded(claim)), state_sha256=digest(encoded(state)),
                    restore_verified=False, service_identity_unchanged=True)
    require(encoded(evidence["result"]) == encoded(expected), "B1_RESULT")
    return ids


def approved(baseline: dict, authority: dict, repository: str) -> list[str]:
    """Compare to independent pins, including a pre-capture observation of all 14 IDs."""
    ids = original(baseline)
    b1 = baseline["b1"]
    state = b1["state"]
    require(digest(encoded(sorted(ids[:-1]))) == authority["historical_sha256"]
            and state["last_good"]["repository_id"] == exact_id(repository)
            and digest(encoded(state)) == authority["predecessor_sha256"]
            and digest(encoded(b1["result"])) == authority["b1_result_sha256"]
            and timestamp("2026-12-12T00:00:00+09:00")
            <= timestamp(authority["historical_observed_at"]) <= timestamp(state["captured_at"])
            and timestamp(state["updated_at"]) <= timestamp(authority["issued_at"]),
            "B1_AUTHORITY")
    return ids


def inventory(pinned: dict, baseline: dict, snaps: list[str]) -> str:
    """Match the entire live listing against the approved set and signed daily history."""
    completed = baseline["completed_snapshots"]
    require(type(completed) is list and len(completed) < WINDOWS
            and baseline == dict(pinned, completed_snapshots=completed), "B2_BASELINE")
    expected = original(pinned) + [exact_id(x) for x in completed]
    require(type(snaps) is list and len(expected) == len(set(expected))
            and sorted(expected) == sorted(snaps), "B2_SNAPSHOTS")
    return expected[-1]


def check_attempt(config: dict, target: dict, snapshot: str) -> None:
    """Tie the pre-transfer count to the observed KST day, including day seven."""
    from b2_receipt import _obj

    authority = config["b2_authority"]
    ids = approved(config["b2_baseline"], authority, config["repository_id"])
    prior = target["prior_snapshots"]
    observed = datetime.fromtimestamp(timestamp(target["observed_at"]), KST)
    first = date.fromisoformat(authority["first_day"])
    index = (observed.date() - first).days
    require(0 <= index < WINDOWS and observed.hour == 3 and observed.minute == 0
            and type(prior) is list and len(prior) == len(ids) + index
            and prior[:len(ids)] == ids and len({exact_id(x) for x in prior}) == len(prior)
            and exact_id(snapshot) not in prior, "B2_REUSED_SNAPSHOT")
    for i, expected in enumerate(prior[len(ids):]):
        day = (first + timedelta(days=i)).isoformat()
        state = _obj(Path(config["state_dir"]) / ("b2-" + day + ".json"))
        released_capture(state)
        require(state["snapshot_id"] == expected
                and state["last_good"]["repository_id"] == config["repository_id"],
                "B2_PRIOR_RECEIPT")


def retained(config: dict, folder: Path, pins: dict, completed: list[str],
             read: Callable[[Path], dict]) -> None:
    """Follow the content-addressed ACL, full list and read evidence on disk."""
    def load(name: str, pin: str) -> dict:
        value = read(folder / (name + "-" + exact_id(pin) + ".json"))
        require(digest(encoded(value)) == pin, "B2_STORAGE_EVIDENCE")
        return value

    acl = load("private-acl", pins["repository_acl"])
    listing = load("internal-storage", acl["inventory"])
    prior = load("prior-read", pins["recovery_access"])
    pinned = config["b2_baseline"]
    tip = inventory(pinned, dict(pinned, completed_snapshots=completed), listing["snapshots"])
    require(acl["route"] == config["b2_cost"]["route_evidence_sha256"]
            and acl["bucket_policy_absent"] is True
            and acl["object_samples"] == acl["anonymous_denied"] == 2
            and exact_id(listing["listing_sha256"])
            and prior["repository"] == config["repository_id"] and prior["snapshot"] == tip
            and type(prior["bytes"]) is int and 0 < prior["bytes"] < 65536
            and exact_id(prior["member_sha256"]), "B2_STORAGE_EVIDENCE")
