"""Publish an immutable, minimal signed result for a finite nightly pilot."""
import argparse
import hashlib
import hmac
import json
import os
import secrets
import stat
import uuid
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from backup_protocol import digest, encoded, exact_id, require, timestamp, utc_now
from online_monitor_evidence import released_capture
from scheduled_dispatch import read, safe_path, sync_dir
from status_transfer import verify_artifact

KST = timezone(timedelta(hours=9))
POLICY = "ats-pilot-20261205"
FIRST = date(2026, 12, 5)
DAYS = tuple(FIRST + timedelta(days=i) for i in range(7))
TARGET = "windows-pilot"


def window(day):
    require(day in DAYS, "PILOT_DATE")
    start = datetime.combine(day, time(3), KST).timestamp()
    return start, start + 1800


def run_id(day):
    window(day)
    return digest(encoded([POLICY, day.isoformat(), "daily-online-dispatch"]))[:32]


def daily_packet(day, state, original_raw, claim, scheduled, attached, attachment_claim,
                 hold, secret, exported_at):
    """Bind both locally committed ledgers before projecting the online receipt."""
    since, deadline = window(day)
    run = run_id(day)
    capture = str(uuid.UUID(run))
    require(claim.get("run_id") == run and attachment_claim.get("run_id") == run
            and len(secret) == 32, "WRONG_SCHEDULE_CLAIM")
    if hold is not None:
        require(scheduled is None and attached is None and hold.get("status") == "HOLD", "UNBOUND_HOLD")
        projected = {"attempt": {"stage": "FAILED", "maintenance": False}}
        dispatch_code = "DISPATCH_FAILED"
    else:
        require(scheduled == {"status": "COMPLETE", "run_id": run, "capture_id": capture,
                              "restore_verified": False}, "SCHEDULE_INCOMPLETE")
        require(attached.get("status") == "COMPLETE" and attached.get("run_id") == run
                and attached.get("capture_id") == capture and attached.get("restore_verified") is False
                and attached.get("service_identity_unchanged") is True
                and attached.get("claim_sha256") == digest(encoded(attachment_claim))
                and attached.get("state_sha256") == digest(original_raw)
                and state.get("run_id") == run and exact_id(claim.get("config_sha256")) == state.get("config_sha256"),
                "SOURCE_UNBOUND")
        projected = released_capture(state)
        require(since <= timestamp(projected["last_good"]["captured_at"])
                <= timestamp(state["updated_at"]) <= deadline, "OUTSIDE_CAPTURE_WINDOW")
        dispatch_code = None
    payload = dict(version=1, source=POLICY, target=TARGET, sequence=DAYS.index(day) + 1,
                   exported_at=exported_at, state=projected, dispatch_code=dispatch_code)
    packet = encoded({"payload": payload, "mac": hmac.new(secret, encoded(payload), hashlib.sha256).hexdigest()})
    verify_artifact(packet, secret, POLICY, TARGET, timestamp(exported_at))
    return packet


def trusted(path, private=False):
    path = safe_path(path)
    for item in (path, *path.parents):
        info = item.lstat()
        require(info.st_uid == 0 and not info.st_mode & 0o022, "UNTRUSTED_SOURCE")
    if private:
        require(not path.stat().st_mode & 0o077, "PRIVATE_SOURCE")
    return path


def publish(day, state_dir, key_file, out_dir):
    require(os.name == "posix" and os.geteuid() == 0, "VPS_ROOT_REQUIRED")
    root = trusted(state_dir)
    output = trusted(out_dir)
    require(not key_file.resolve().is_relative_to(output) and not root.is_relative_to(output)
            and not output.is_relative_to(root), "SOURCE_OUTPUT_OVERLAP")
    require(stat.S_ISDIR(output.stat().st_mode) and output.stat().st_mode & stat.S_ISGID, "OUTPUT_GROUP")
    secret = read(trusted(key_file, private=True), 32)
    attempt = "attempt-" + run_id(day)
    sched = root / "online-scheduled-ledger" / attempt
    outer = root / "live-service-ledger" / attempt

    def obj(path, optional=False):
        if optional and not os.path.lexists(path):
            return None
        return json.loads(read(trusted(path)))

    hold = obj(outer / "hold.json", optional=True)
    raw = read(trusted(root / "online-state.json"))
    packet = daily_packet(day, json.loads(raw), raw, obj(sched / "claim.json"),
                          obj(sched / "result.json", True), obj(outer / "result.json", True),
                          obj(outer / "claim.json"), hold, secret, utc_now())
    destination = output / (day.isoformat() + ".json")
    temporary = output / (".pending-" + secrets.token_hex(16))
    try:
        with temporary.open("xb") as stream:
            os.fchmod(stream.fileno(), 0o640)
            stream.write(packet)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, destination, follow_symlinks=False)
        except FileExistsError:
            old = verify_artifact(read(trusted(destination)), secret, POLICY, TARGET, timestamp(utc_now()))
            new = json.loads(packet)["payload"]
            require({**old, "exported_at": new["exported_at"]} == new, "IMMUTABLE_RECEIPT_CONFLICT")
    finally:
        temporary.unlink(missing_ok=True)
        sync_dir(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("policy", choices=[POLICY])
    parser.add_argument("day", type=date.fromisoformat)
    for field in ("state-dir", "hmac-key", "out-dir"):
        parser.add_argument("--" + field, type=Path, required=True)
    args = parser.parse_args()
    publish(args.day, args.state_dir, args.hmac_key, args.out_dir)
