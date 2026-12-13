"""One date in, one verified pair out. This process owns no mirror updates."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sys
import time

BUNDLE = Path("/usr/local/lib/atstudio-evening-witness/b2-witness.zip")
PIN = "8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb"
APPROVALS = Path("/etc/atstudio/b2-witness-heads")


def check(ok):
    if not ok:
        raise ValueError("HOLD")


def request(raw):
    day = dt.date.fromisoformat(raw.decode("ascii").strip())
    check(raw == (day.isoformat() + "\n").encode("ascii"))
    return day


def load_signer():
    # Check custody before any ZIP code executes. The CLI uses a fresh isolated process.
    for path in (*BUNDLE.parents, BUNDLE):
        info = path.lstat()
        check(not path.is_symlink() and info.st_uid == 0 and not info.st_mode & 0o022)
    check(BUNDLE.is_file() and BUNDLE.stat().st_nlink == 1 and BUNDLE.stat().st_size == 28853)
    check(hashlib.sha256(BUNDLE.read_bytes()).hexdigest() == PIN)
    sys.path.insert(0, str(BUNDLE))
    import b2_witness
    return b2_witness


def snapshot(w, day):
    root = w.ROOT
    w.checked_path(root, private=True)
    w.checked_path(APPROVALS, private=True)
    policy = w.bounded_read(w.protected(root / "policy.json"), 4096)
    ledger = w.bounded_read(w.protected(root / "latest.ledger"), w.observer.LEDGER_MAX)
    head, _ = w.observer.ledger_head(ledger)
    expected = dict(day=day, policy_sha256=w.digest(policy), ledger_sha256=w.digest(ledger),
                    erasure_head=head)
    pin = w.bounded_read(w.protected(APPROVALS / (day + ".json")), 4096)
    check(pin == w.encoded(expected))
    return policy, expected


def issue(w, date):
    day = date.isoformat()
    started = time.time()
    w.observer.witness_issued(day, w.observer.stamp(started))
    policy, expected = snapshot(w, day)
    first = dt.date.fromisoformat(json.loads(policy)["first_day"])
    check(0 <= (date - first).days < 7)
    for path in (w.ROOT / "archive" / (day + ".ledger"), w.ROOT / "out" / (day + ".json"),
                 w.ROOT / "out" / (day + ".json.sig")):
        try:
            path.lstat()
        except FileNotFoundError:
            continue
        raise ValueError("HOLD")
    # The original exclusive archive creation is the durable claim even on later failure.
    # The pinned ZIP independently chooses its claim date from its clock.
    # Guard each sample in this single-use process without altering system time.
    class ApprovedClock:
        @staticmethod
        def time():
            now = time.time()
            check(now >= started)
            w.observer.witness_issued(day, w.observer.stamp(now))
            return now

    original = w.time
    try:
        w.time = ApprovedClock
        w.issue()
    finally:
        w.time = original
    data = w.bounded_read(w.protected(w.ROOT / "out" / (day + ".json")), 4096)
    sig = w.bounded_read(w.protected(w.ROOT / "out" / (day + ".json.sig")), 64)
    record = json.loads(data)
    check(len(sig) == 64 and data == w.encoded(record) and b"\n" not in data)
    check(all(record[k] == expected[k] for k in ("day", "erasure_head", "ledger_sha256")))
    # Revalidate the entire signed prefix including the newly archived day.
    saved = w.previous_history(json.loads(policy), w.ROOT / "archive", w.ROOT / "out", first,
                               date + dt.timedelta(days=1), w.protected(w.ROOT / "witness.pem"))
    check(w.digest(saved) == expected["ledger_sha256"] and snapshot(w, day) == (policy, expected))
    check(data == w.bounded_read(w.protected(w.ROOT / "out" / (day + ".json")), 4096))
    check(sig == w.bounded_read(w.protected(w.ROOT / "out" / (day + ".json.sig")), 64))
    ended = time.time()
    check(ended >= started)
    w.observer.witness_issued(day, w.observer.stamp(ended))
    return data + b"\n" + sig


def main():
    try:
        check(sys.platform == "linux" and os.geteuid() == 0 and sys.flags.isolated
              and sys.dont_write_bytecode and sys.flags.no_site and not sys.flags.optimize
              and len(sys.argv) == 1 and not sys.stdout.isatty())
        os.umask(0o077)
        date = request(sys.stdin.buffer.read(12))
        frame = issue(load_signer(), date)
        check(os.write(1, frame) == len(frame))
    except Exception:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
