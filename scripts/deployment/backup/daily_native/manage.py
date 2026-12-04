"""Stage, commission or arm the finite daily pilot over the pinned operator SSH connection."""
import base64
import hashlib
import ipaddress
import io
import json
import os
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import zipfile


HERE = Path(__file__).resolve().parent
BACKUP = HERE.parent
REPO = BACKUP.parents[2]


def package():
    modules = ("backup_protocol", "backup_runtime", "online_capture", "outer_recovery", "scheduled_dispatch",
               "live_service_capture", "online_restore", "online_scheduled_dispatch", "pilot_capture_inputs",
               "daily_receipt", "online_monitor_evidence", "status_transfer", "alert_delivery")
    paths = {k+".py": BACKUP/(k+".py") for k in modules}
    paths.update({k+".py": HERE/(k+".py") for k in ("daily_job","daily_watch")})
    paths["daily_observe.py"] = HERE/"observe.py"
    paths["scope_cache.py"] = BACKUP/"pilot_native/scope_cache.py"
    for name, wi in (("native-authority", "20261204-ATS-001-handoff"),
                     ("release-evidence", "20261123-ATS-017-evidence-pack"),
                     ("terms-evidence", "20261203-ATS-008-evidence-pack")):
        paths[name+".md"] = REPO/"deliverables/agent"/("WI-"+wi+".md")
    files = {k:v.read_bytes().replace(b"\r\n",b"\n") for k,v in paths.items()}
    files["custody.json"] = json.dumps({k:hashlib.sha256(v).hexdigest() for k,v in files.items()},sort_keys=True).encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, contents in sorted(files.items()):
            item = zipfile.ZipInfo(name, (2026,12,4,0,0,0))
            item.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(item, contents)
    return output.getvalue()


def main(action):
    if action not in ("package","stage","probe","https","arm","disable","status","diagnose"):
        raise ValueError("unknown operator action")
    bundle = package()
    checksum = hashlib.sha256(bundle).hexdigest()
    print("package",checksum,flush=True)
    if action == "package":
        return 0
    operator = runpy.run_path(str(REPO/"scripts/validation/vps-selling-web/operator.py"))
    ssh, env = operator["ssh"]()
    installer=(HERE/"install.py").read_bytes().replace(b"\r\n",b"\n")
    loader="import hashlib,sys;b=sys.stdin.buffer.read(int(sys.argv.pop(1)));assert hashlib.sha256(b).hexdigest()==sys.argv.pop(1);exec(compile(b,'install.py','exec'))"
    command = shlex.join(["sudo","-n","/usr/bin/python3","-I","-B","-c",loader,str(len(installer)),hashlib.sha256(installer).hexdigest(),action])
    payload = installer
    if action == "stage":
        enrollment_file = Path(os.environ["LOCALAPPDATA"])/"ATStudio/Private/daily-monitor-20261205/enrollment.dpapi"
        enrollment = json.loads(operator["dpapi"](enrollment_file.read_bytes(), True))
        if enrollment["policy"] != "ats-pilot-20261205":
            raise ValueError("wrong monitor enrollment")
        # This out-of-repository operator pin is independent of the observed SSH peer.
        source_file = operator["PINS"] / "backup-monitor-ipv4.txt"
        approved_peer = str(ipaddress.IPv4Address(source_file.read_text(encoding="ascii").strip()))
        command = 'set -- $SSH_CONNECTION; '+command+' '+checksum+' "$1"'
        payload += json.dumps(dict(package=base64.b64encode(bundle).decode(), enrollment=enrollment,
                                   approved_peer=approved_peer)).encode()
    return subprocess.run(ssh+[command],input=payload,env=env,timeout=150).returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
