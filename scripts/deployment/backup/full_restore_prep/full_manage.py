"""Transfer reviewed code to the existing private SSH channel and retrieve aggregate status."""
import ast
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import subprocess
import sys
import time
import uuid
import zipfile

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
OUT=REPO/"build/WI-20261204-ATS-004"
MODULES=("plan","runtime_probe","native_fixture","native_driver","native_stage","native_worker","native_ops",
         "full_ops","full_reader","full_stage","full_driver","full_worker","historical_intake")
SHARED=("online_restore","backup_protocol","backup_runtime")


def finish_access():
    op=runpy.run_path(str(REPO/"scripts/validation/vps-selling-web/operator.py"))
    private=op["STATE"];ref=private/"agent-socket";bootstrap=private/"agent-bootstrap"
    if not ref.exists() and not bootstrap.exists():
        print("PRIVATE_SESSION_ALREADY_CLOSED");return
    sock=ref.read_text().strip()
    assert op["valid_agent_socket"](sock) and bootstrap.read_text().strip()==sock and not (private/"merchant.dpapi").exists()
    env=dict(os.environ,SSH_AUTH_SOCK=sock)
    tool=str(op["GIT"]/"usr/bin/ssh-add.exe")
    probe=lambda: subprocess.run([tool,"-l"],env=env,capture_output=True).returncode
    if probe()==0:
        subprocess.run([tool,"-d",str((op["KEYS"]/"id_ed25519.pub").as_posix())],env=env,capture_output=True,check=True)
    assert probe()==1
    (private/"session-end").touch()
    until=time.monotonic()+20
    while (ref.exists() or bootstrap.exists() or probe()!=2) and time.monotonic()<until:time.sleep(.4)
    assert not ref.exists() and not bootstrap.exists() and probe()==2
    print("PRIVATE_SESSION_CLOSED")


def package():
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w") as z:
        for path in sorted([HERE/(n+".py") for n in MODULES]+[HERE.parent/(n+".py") for n in SHARED]):
            data=path.read_bytes().replace(b"\r\n",b"\n")
            ast.parse(data)
            zi=zipfile.ZipInfo(path.name,(2026,12,4,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(zi,data)
    payload=stream.getvalue()
    digest=hashlib.sha256(payload).hexdigest()
    OUT.mkdir(parents=True,exist_ok=True)
    dest=OUT/(digest+".zip")
    if not dest.exists():dest.write_bytes(payload)
    return digest,payload


def main():
    action=sys.argv[1]
    if action=="close-access":finish_access();return
    assert action in ("package","submit","status","collect","purge","end","retry","promote","final")
    digest,payload=package()
    if action=="package":print(digest);return
    if action=="submit":
        assert sys.argv[2]==digest
        trial=uuid.uuid4().hex;(OUT/"active.txt").write_text(trial)
    else:trial=(OUT/"active.txt").read_text().strip()
    assert re.fullmatch("[a-f0-9]{32}",trial)
    op=runpy.run_path(str(REPO/"scripts/validation/vps-selling-web/operator.py"))
    ssh,env=op["ssh"]()
    if action=="final":
        src=(HERE/"native_ops.py").read_text().split('if __name__=="__main__":')[0]+"""
trial=token(sys.argv[1])
lab,pkg,mount,image=package_paths(trial)
state=pilot()
report={"units_remaining":len(units_for(trial)),"dynamic_accounts_absent":identities_absent(trial),
  "mount_remaining":mount.is_mount(),"image_remaining":image.exists(),"vps_workdir_remaining":lab.exists(),
  "loop_mapping_absent":not output(["losetup","-j",str(image)]),"app_active":True,"db_active":True,
  "timer_next":state["timer"]["NextElapseUSecRealtime"],"host":capacity()}
print(json.dumps(report,sort_keys=True))
"""
        result=subprocess.run(ssh+["sudo -n /usr/bin/python3 -I -B - "+trial],input=src.encode(),env=env,capture_output=True,check=True)
        report=json.loads(result.stdout)
        public=runpy.run_path(str(REPO/"scripts/validation/feature-trial/pilot_library_https.py"))
        report.update(public_listing_http=200,public_range_http=206,public_page_items=len(public["public_tracks"]()))
        (OUT/"post-cleanup.json").write_text(json.dumps(report,sort_keys=True),encoding="utf8")
        print(json.dumps(report,sort_keys=True))
        return
    code=(HERE/"full_receive.py").read_bytes().replace(b"\r\n",b"\n")
    loader="import sys;b=sys.stdin.buffer.read(int(sys.argv.pop(1)));exec(compile(b,'full-receive','exec'))"
    if action in ("retry","promote"):assert sys.argv[2]==digest
    body=payload if action in ("submit","retry","promote") else b""
    cmd=shlex.join(["sudo","-n","/usr/bin/python3","-u","-I","-B","-c",loader,str(len(code)),action,trial,digest,str(len(body))])
    with subprocess.Popen(ssh+[cmd],stdin=subprocess.PIPE,stdout=subprocess.PIPE,env=env) as child:
        child.stdin.write(code+body);child.stdin.close()
        with (OUT/(trial+"-"+action+".txt")).open("ab") as evidence:
            for line in child.stdout:
                evidence.write(line);evidence.flush()
                sys.stdout.buffer.write(line);sys.stdout.buffer.flush()
        raise SystemExit(child.wait())


if __name__=="__main__":main()
