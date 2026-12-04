"""Stage reviewed backup modules, perform private preflight, and start the bounded helper."""
import base64
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shlex
import subprocess
import sys
import zipfile

ROOT=Path("scripts/deployment/backup")
def package():
    includes=["backup_protocol","backup_runtime","online_capture","outer_recovery","scheduled_dispatch","live_service_capture","online_restore","online_scheduled_dispatch","pilot_capture_inputs"]
    src={n+".py":ROOT/(n+".py") for n in includes}
    src.update({"prepare.py":ROOT/"pilot_native/prepare.py","release-evidence.md":Path("deliverables/agent/WI-20261123-ATS-017-evidence-pack.md"),"terms-evidence.md":Path("deliverables/agent/WI-20261203-ATS-008-evidence-pack.md"),"authority.md":Path("deliverables/agent/WI-20261203-ATS-009-handoff.md")})
    if (ROOT/"helper_confinement.py").is_file():src["helper_confinement.py"]=ROOT/"helper_confinement.py"
    records={k:p.read_bytes().replace(b"\r\n",b"\n") for k,p in src.items()}
    records["custody.json"]=json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in records.items()},sort_keys=True).encode()
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z:
        for k,v in sorted(records.items()):
            i=zipfile.ZipInfo(k,(2026,12,3,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,v)
    return out.getvalue()

if __name__=="__main__":
    act=sys.argv[1]
    assert act in ("preflight","execute","status")
    data=package();digest=hashlib.sha256(data).hexdigest()
    remote=(ROOT/"pilot_native/receive.py").read_text()
    spec=importlib.util.spec_from_file_location("op","scripts/validation/vps-selling-web/operator.py")
    op=importlib.util.module_from_spec(spec);spec.loader.exec_module(op);a,e=op.ssh()
    cmd=shlex.join(["sudo","-n","python3","-I","-B","-c",remote,act,digest])
    p=subprocess.run(a+[cmd],env=e,input=data if act=="preflight" else None)
    sys.exit(p.returncode)
