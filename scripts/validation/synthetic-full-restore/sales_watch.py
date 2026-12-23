"""Offline sales drill. All sources and clock ticks are synthetic, with no transport."""
import re
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "deployment" / "backup"))
from backup_protocol import GateError, digest, encoded, require, timestamp
from online_monitor_evidence import released_capture
from status_transfer import decode

POLICY = "sales-drill-only-v1"
REPOSITORY = digest(b"synthetic-sales-repository")
FIRST = datetime(2000, 1, 1, 23, tzinfo=timezone(timedelta(hours=9)))
SLOTS = tuple(FIRST + timedelta(days=i) for i in range(7))
MINUTE = timedelta(minutes=1)
TICKS = tuple(slot + 40 * MINUTE for slot in SLOTS)
ISO_TIME = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?"
                      r"(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", re.ASCII)


def evidence_time(value):
    # fromisoformat otherwise truncates precision and normalizes invalid UTC offsets.
    require(isinstance(value, str) and ISO_TIME.fullmatch(value), "INVALID_TIME")
    return timestamp(value)


def identity(slot):
    day = slot.date().isoformat()
    run = digest(encoded([POLICY, day, "daily-online-dispatch"]))[:32]
    return dict(policy=POLICY, day=day, run_id=run, repository_id=REPOSITORY)


def fixture(slot):
    """One worker record and three simulated independent views."""
    scope = identity(slot)
    run = scope["run_id"]
    artifacts = {key: digest(encoded([key, run])) for key in
                 ("snapshot_id", "manifest_sha256", "dump_sha256", "content_manifest_sha256")}
    good = dict(artifacts, version=1, protocol="ats-online-v1", status="VERIFIED",
                capture_id=str(uuid.UUID(run)), repository_id=REPOSITORY, run_id=run,
                captured_at=(slot + 5 * MINUTE).isoformat(), verified_at=(slot + 9 * MINUTE).isoformat(),
                content_verified=True, inventory_verified=True, helpers_ended=True, restore_verified=False)
    state = dict(artifacts, version=1, stage="COMPLETE", last_good=good, run_id=run,
                 capture_id=good["capture_id"], receipt_sha256=digest(encoded(good)),
                 updated_at=(slot + 10 * MINUTE).isoformat())
    binding = dict(scope, **artifacts, receipt_sha256=state["receipt_sha256"])
    return {
        "worker": dict(scope, state=state),
        "inventory": dict(binding, status="PRESENT", at=(slot + 12 * MINUTE).isoformat()),
        "release": dict(binding, status="RELEASED", at=(slot + 11 * MINUTE).isoformat()),
        "observer": dict(binding, status="RECEIVED", at=(slot + 37 * MINUTE).isoformat()),
    }


def verify(slot, records, seen):
    require(set(records) == {"worker", "inventory", "release", "observer"}, "MISSING_OR_EXTRA")
    worker = records["worker"].copy()
    state = worker.pop("state")
    require(worker == identity(slot), "SALES_SCOPE")
    point = released_capture(state)["last_good"]["snapshot_id"]
    good = state["last_good"]
    require(type(state["version"]) is int and type(good["version"]) is int, "INVALID_VERSION")
    content = {"snapshot_id", "manifest_sha256", "dump_sha256", "content_manifest_sha256"}
    require(set(state) == content | {"version", "stage", "last_good", "run_id", "capture_id",
                                     "receipt_sha256", "updated_at"}
            and set(good) == content | {"version", "protocol", "status", "capture_id", "repository_id",
                                       "run_id", "captured_at", "verified_at", "content_verified",
                                       "inventory_verified", "helpers_ended", "restore_verified"}
            and state["content_manifest_sha256"] == good["content_manifest_sha256"], "STATE_SHAPE")
    require(good["run_id"] == worker["run_id"] and good["repository_id"] == REPOSITORY,
            "WRONG_SOURCE")
    updated = evidence_time(state["updated_at"])
    require(slot.timestamp() <= evidence_time(good["captured_at"]) <= evidence_time(good["verified_at"])
            <= updated <= (slot + 30 * MINUTE).timestamp(), "STALE_CAPTURE")
    identifiers = {good[field] for field in content}
    require("0" * 64 not in identifiers, "PLACEHOLDER_ID")
    require(len(identifiers) == len(content), "ARTIFACT_ALIAS")
    require(point not in seen, "POINT_REPLAY")
    binding = dict(worker, snapshot_id=point, receipt_sha256=state["receipt_sha256"],
                   manifest_sha256=good["manifest_sha256"], dump_sha256=good["dump_sha256"],
                   content_manifest_sha256=good["content_manifest_sha256"])
    latest = updated
    for source, status in (("release", "RELEASED"), ("inventory", "PRESENT"), ("observer", "RECEIVED")):
        record = records[source].copy()
        at = evidence_time(record.pop("at"))
        require(record == dict(binding, status=status), source.upper() + "_MISMATCH")
        if source == "observer":
            require(max(latest, (slot + 35 * MINUTE).timestamp()) <= at <= (slot + 40 * MINUTE).timestamp(),
                    "STALE_OBSERVER")
        else:
            require(updated <= at <= (slot + 30 * MINUTE).timestamp(), "STALE_EVIDENCE")
            latest = max(latest, at)
    return point


class Watch:
    """An independent clock supplies each review time even when the worker is silent."""

    def __init__(self):
        self.seen = set()
        self.manifests = set()
        self.journal = {}

    def _record_gaps(self, end):
        for slot in SLOTS[len(self.journal):end]:
            self.journal[slot.date()] = "MISSED_TICK"

    def tick(self, now, packet):
        require(len(self.journal) < len(SLOTS), "EXHAUSTED")
        require(now in TICKS[len(self.journal):], "UNEXPECTED_TICK")
        index = TICKS.index(now)
        self._record_gaps(index)
        slot = SLOTS[index]
        try:
            require(packet is not None, "NO_REPORT")
            records = decode(packet)
            point = verify(slot, records, self.seen)
            # online_capture.transfer_verify_release includes capture_id and captured_at in this document.
            manifest = records["worker"]["state"]["content_manifest_sha256"]
            require(manifest not in self.manifests, "CONTENT_MANIFEST_REPLAY")
        except GateError as error:
            outcome = str(error)
        except (KeyError, AttributeError, TypeError, ValueError, OverflowError, OSError):
            outcome = "MALFORMED"
        else:
            self.seen.add(point)
            self.manifests.add(manifest)
            outcome = "VERIFIED"
        self.journal[slot.date()] = outcome
        return outcome

    def finish(self):
        """Close the simulated week, including any trailing gaps without a later tick."""
        self._record_gaps(len(SLOTS))
        return self.summary()

    def summary(self):
        return dict(synthetic=True, verified=len(self.seen), hold=len(self.seen) != len(SLOTS),
                    restore_verified=False, alerts={str(day): result for day, result in self.journal.items()
                                                    if result != "VERIFIED"})


if __name__ == "__main__":
    watch = Watch()
    for slot in SLOTS:
        print(slot.date(), watch.tick(slot + 40 * MINUTE, encoded(fixture(slot))))
    result = watch.finish()
    print(result)
    raise SystemExit(int(result["hold"]))
