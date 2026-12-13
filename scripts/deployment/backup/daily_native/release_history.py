"""Pin prior calendar claims without rewriting their identities or consuming another slot."""
from pathlib import Path
import hashlib
import json
import re


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def inspect_history(root, identity, days, previous):
    """days maps run id to policy digest; caller derives it from signed/finished dates."""
    from online_scheduled_dispatch import validate_previous
    rows={}
    require(root.is_dir() and not root.is_symlink(), "HISTORY_ROOT")
    entries={p.name for p in root.iterdir()}
    require(entries=={"identity.json"}|{"attempt-"+run for run in days},"HISTORY_COVERAGE")
    require((root/"identity.json").read_bytes()==encoded(identity),"HISTORY_ANCHOR")
    for run, expected in days.items():
        p=root/("attempt-"+run)
        require(re.fullmatch("[a-f0-9]{32}",run) and not p.is_symlink()
                and set(x.name for x in p.iterdir())=={"claim.json","result.json"},"HISTORY_ATTEMPT")
        raw=[(p/n).read_bytes() for n in ("claim.json","result.json")]
        claim,result=map(json.loads,raw)
        require(all(not (p/n).is_symlink() for n in ("claim.json","result.json")),"HISTORY_SYMLINK")
        validate_previous(p,claim,result,{"policy_sha256":expected})
        rows[run]={"policy_sha256":expected,"claim_sha256":sha(raw[0]),"result_sha256":sha(raw[1])}
        if run in previous:
            require(previous[run]==rows[run],"PAST_HISTORY_CHANGED")
    require(set(previous)<=set(rows),"PAST_HISTORY_LOST")
    return rows


def prior_identity(config, ledger, entry, active):
    line=config["daily_release_history"]
    if entry is None:
        return line["anchor"]
    old=line["attempts"].get(entry.name.removeprefix("attempt-"))
    if old is None:
        return active
    require(all(sha((entry/n).read_bytes())==old[key] for n,key in
                (("claim.json","claim_sha256"),("result.json","result_sha256"))),"PAST_CLAIM_DRIFT")
    return {"policy_sha256":old["policy_sha256"]}
