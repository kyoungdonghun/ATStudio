"""Independent Linux archive side only. No network, install or source-host signing."""
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import b2_observe as observer
from backup_protocol import digest, encoded, exact_id, require
from backup_runtime import checked_path, create_bytes
from scheduled_dispatch import sync_dir
from online_restore import bounded_read

ROOT = Path("/var/lib/atstudio-independent-witness")
OPENSSL = Path("/usr/bin/openssl")
MACHINE = Path("/etc/machine-id")


def protected(path):
    path = checked_path(path, private=True)
    require(path.is_file() and path.stat().st_nlink == 1, "WITNESS_FILE")
    return path


def openssl(*args):
    result = subprocess.run([str(OPENSSL), *args], stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=10, env={"PATH":"/usr/bin:/bin", "LANG":"C"})
    require(result.returncode == 0, "WITNESS_SIGNATURE")
    return result.stdout


def previous_history(policy, archive, out, first, date, pub):
    """Replay every signed prefix back to the independently pinned initial ledger."""
    anchor = bounded_read(protected(archive/"initial.ledger"), observer.LEDGER_MAX)
    require(digest(anchor) == exact_id(policy["initial_sha256"]), "WITNESS_INITIAL")
    observer.ledger_head(anchor)
    for delta in range((date-first).days):
        day = (first + dt.timedelta(days=delta)).isoformat()
        prior = protected(out/(day+".json"))
        signature = protected(prior.with_suffix(".json.sig"))
        data = bounded_read(prior, 4096)
        sig = bounded_read(signature, 64)
        require(len(sig) == 64, "WITNESS_PRIOR_SIGNATURE")
        openssl("pkeyutl", "-verify", "-pubin", "-inkey", pub, "-rawin", "-in", prior,
                "-sigfile", signature)
        saved = bounded_read(protected(archive/(day+".ledger")), observer.LEDGER_MAX)
        head, _ = observer.ledger_head(saved)
        issued = json.loads(data)["issued_at"]
        observer.witness_issued(day, issued)
        expected = dict(version=1, day=day, issued_at=issued, approval_ref=policy["approval_ref"],
                        repository_id=policy["repository_id"], machine_sha256=policy["machine_sha256"],
                        ledger_sha256=digest(saved), erasure_head=head)
        require(saved.startswith(anchor) and data == encoded(expected) == bounded_read(prior, 4096)
                and sig == bounded_read(signature, 64), "WITNESS_PRIOR")
        anchor = saved
    return anchor


def issue():
    """Read the separately maintained mirror and archive exact bytes before signing."""
    checked_path(ROOT, private=True)
    policy_raw = bounded_read(protected(ROOT/"policy.json"), 4096)
    policy = json.loads(policy_raw)
    exact_id(policy["repository_id"])
    now = time.time()
    local = dt.datetime.fromtimestamp(now, observer.KST)
    first = dt.date.fromisoformat(policy["first_day"])
    date = local.date()
    day = date.isoformat()
    require(first <= date < first + dt.timedelta(days=7) and local.hour == 2 and local.minute >= 51,
            "WITNESS_WINDOW")
    machine = exact_id(policy["machine_sha256"])
    require(machine != digest(MACHINE.read_bytes().strip()), "WITNESS_SOURCE_HOST")
    require(observer.sha(checked_path(OPENSSL, trusted=True)) == exact_id(policy["signer_openssl_sha256"]),
            "WITNESS_TOOL")
    key = protected(ROOT/"ed25519.key")
    pub = protected(ROOT/"witness.pem")
    der = observer.public_key(pub, policy["witness_public_key_sha256"])
    require(openssl("pkey", "-in", key, "-pubout", "-outform", "DER") == der, "WITNESS_KEY")
    archive = checked_path(ROOT/"archive", private=True)
    out = checked_path(ROOT/"out", private=True)
    anchor = previous_history(policy, archive, out, first, date, pub)
    current = protected(ROOT/"latest.ledger")
    raw = bounded_read(current, observer.LEDGER_MAX)
    head, _ = observer.ledger_head(raw)
    require(raw.startswith(anchor), "WITNESS_HISTORY")
    saved = archive/(day+".ledger")
    create_bytes(saved, raw)
    sync_dir(archive)
    require(bounded_read(saved, observer.LEDGER_MAX) == raw, "WITNESS_ARCHIVE")
    data = encoded(dict(version=1,day=day,issued_at=observer.stamp(now),
                        approval_ref=policy["approval_ref"], repository_id=exact_id(policy["repository_id"]),
                        machine_sha256=machine, ledger_sha256=digest(raw), erasure_head=head))
    target = out/(day+".json")
    create_bytes(target, data)
    signature = openssl("pkeyutl", "-sign", "-inkey", key, "-rawin", "-in", target)
    require(len(signature) == 64 and bounded_read(current, observer.LEDGER_MAX) == raw
            and bounded_read(target, 4096) == data and observer.sha(pub) == policy["witness_public_key_sha256"]
            and bounded_read(protected(ROOT/"policy.json"), 4096) == policy_raw, "WITNESS_CHANGED")
    observer.witness_issued(day, observer.stamp(time.time()))
    create_bytes(target.with_suffix(".json.sig"), signature)
    sync_dir(out)
    openssl("pkeyutl", "-verify", "-pubin", "-inkey", pub, "-rawin", "-in", target,
            "-sigfile", target.with_suffix(".json.sig"))
    require(bounded_read(target, 4096) == data and bounded_read(target.with_suffix(".json.sig"),64) == signature
            and bounded_read(current, observer.LEDGER_MAX) == raw
            and bounded_read(saved, observer.LEDGER_MAX) == raw, "WITNESS_CHANGED")


if __name__ == "__main__":
    try:
        require(sys.platform == "linux" and os.geteuid() == 0 and sys.flags.isolated
                and sys.dont_write_bytecode and not sys.flags.optimize and len(sys.argv) == 1, "WITNESS_RUNTIME")
        os.umask(0o077)
        issue()
    except Exception:
        print("WITNESS_HOLD")
        raise SystemExit(2)
    print("WITNESS_READY")

