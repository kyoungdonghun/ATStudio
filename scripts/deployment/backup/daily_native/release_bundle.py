"""Derive a reviewed daily worker bundle for the in-place pilot JAR transition."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import manage

OLD_PACKAGE="d234459eea7e0eef5ab26bd10a0bf493baa7e1c920190a240c553e9365712237"
OLD_JAR="199465b5b8f6cdb9a61e43916a305ff7a21941dcc9dfd74a04f2ec6370a83033"
NEW_JAR="d467986d176b78d8eec14994dac578ef93b07bce4cb3b9c59c9a9336c6998bb3"
HERE=Path(__file__).resolve().parent


def replace_one(raw,old,new):
    if raw.count(old)!=1:
        raise ValueError("REVIEWED_SOURCE_CHANGED")
    return raw.replace(old,new)


def package(role,release_evidence):
    old=manage.package()
    if hashlib.sha256(old).hexdigest()!=OLD_PACKAGE or role not in ("candidate","rollback","fallback"):
        raise ValueError("ORIGINAL_BUNDLE_OR_ROLE")
    proof=json.loads(release_evidence)
    if proof.get("source")!=OLD_JAR or proof.get("release")!=NEW_JAR:
        raise ValueError("RELEASE_BUILD_EVIDENCE")
    with zipfile.ZipFile(io.BytesIO(old)) as z:
        files={k:z.read(k) for k in z.namelist()}
    files.pop("custody.json")
    files["release-evidence.md"]+=b"\nWI006 local artifact derivation:\n"+release_evidence
    if role=="fallback":
        # Distinct custody and generation for a *new* instance of the same old
        # app, should the candidate fail after an earlier rollback was armed.
        files["release-evidence.md"]+=b"\nWI006 second restored pilot invocation.\n"
    files["release_history.py"]=(HERE/"release_history.py").read_bytes().replace(b"\r\n",b"\n")
    observer=files["daily_observe.py"].decode()
    observer=replace_one(observer,'JAR_SHA = "'+OLD_JAR+'"','JAR_SHA = "'+(NEW_JAR if role=="candidate" else OLD_JAR)+'"')
    # Keep the historical inspection for machine/DB invariants. Only use a new
    # privileged process baseline that matches the actually running release.
    observer=replace_one(observer,'return previous, load(attempt / "before.json")',
        '''historical = load(attempt / "before.json")
    gen = BASE / "release-bindings" / CODE.name
    fresh = load(runtime.checked_path(gen / "source-baseline.json", private=True))
    require(fresh["services"]["db"] == historical["db"], "REBOUND_DATABASE_DRIFT")
    require(fresh["machine_sha256"] == previous["online"]["machine_sha256"]
            and fresh["boot_sha256"] == previous["online"]["boot_sha256"], "REBOUND_HOST_DRIFT")
    return previous, fresh["services"]''')
    files["daily_observe.py"]=observer.encode()
    job=files["daily_job.py"].decode()
    job=replace_one(job,'POLICY="ats-pilot-20261205"','GEN=BASE/"release-bindings"/CODE.name\nPOLICY="ats-pilot-20261205"')
    for name in ("source-baseline","unit-pins","armed","policy"):
        job=job.replace('BASE/"'+name+'.json"','GEN/"'+name+'.json"')
    job=replace_one(job,'return inputs.bind_config(old,CODE,online.DAILY_COST_MODEL)',
        '''old["daily_release_history"]=load(rt.checked_path(GEN/"history.json",private=True))
    return inputs.bind_config(old,CODE,online.DAILY_COST_MODEL)''')
    job=replace_one(job,'preflight=BASE/"preflight"/CODE.name if commissioning else BASE',
                    'preflight=BASE/"preflight"/CODE.name')
    job=replace_one(job,'baseline=load(preflight/"storage-baseline.json") if (preflight/"storage-baseline.json").exists() else None',
                    'baseline=load(rt.checked_path(BASE/"storage-baseline.json",private=True))')
    job=replace_one(job,'require(len(listing["snapshots"])==7,"DAILY_ARM_BASELINE_COUNT")',
                    '''require(set(baseline["original_snapshots"]) <= set(listing["snapshots"]), "REBOUND_SNAPSHOT_BASELINE")''')
    # Dry-run reads the existing immutable baseline, never re-baselines it.
    job=replace_one(job,'unique(preflight/"storage-baseline.json",dict(original_snapshots=listing["snapshots"],bytes=listing["bytes"],listing_sha256=listing["listing_sha256"]))',
                    'unique(preflight/"storage-observation.json",listing)')
    files["daily_job.py"]=job.encode()
    mod=files["online_scheduled_dispatch.py"].decode()
    mod=replace_one(mod,"from pathlib import Path","from pathlib import Path\nfrom release_history import prior_identity")
    mod=replace_one(mod,'require(load(root / "identity.json") == identity,','require(load(root / "identity.json") == prior_identity(config,root,None,identity),')
    mod=replace_one(mod,'require(len(entries) == 1, "MISSING_STATE_IDENTITY")','require(False, "MISSING_STATE_IDENTITY")')
    mod=replace_one(mod,"validate_previous(entry, claim, result, identity)\n",
                    "validate_previous(entry, claim, result, prior_identity(config,root,entry,identity))\n")
    files["online_scheduled_dispatch.py"]=mod.encode()
    for name, content in files.items():
        if name.endswith(".py"):compile(content,name,"exec")
    files["custody.json"]=json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in files.items()},sort_keys=True).encode()
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w") as z:
        for name,contents in sorted(files.items()):
            info=zipfile.ZipInfo(name,(2026,12,6,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,contents)
    return stream.getvalue()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("role",choices=["candidate","rollback","fallback"])
    parser.add_argument("evidence",type=Path)
    parser.add_argument("output",type=Path)
    a=parser.parse_args()
    contents=package(a.role,a.evidence.read_bytes().replace(b"\r\n",b"\n"))
    if a.output.exists() and a.output.read_bytes()!=contents:raise ValueError("OUTPUT_COLLISION")
    if not a.output.exists():a.output.write_bytes(contents)
    print(hashlib.sha256(contents).hexdigest())
