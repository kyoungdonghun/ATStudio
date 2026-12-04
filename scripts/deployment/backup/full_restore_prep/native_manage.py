"""Pin, submit and inspect the isolated synthetic trial through the existing operator connection."""
import ast
import base64
import hashlib
import io
import json
from pathlib import Path
import re
import runpy
import shlex
import subprocess
import sys
import uuid
import zipfile


HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
BUILD=REPO/"build/WI-20261204-ATS-003"
MODULES=("plan","runtime_probe","native_fixture","native_stage","native_driver","native_worker","native_ops")


def archive():
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w") as z:
        for name in sorted(MODULES):
            data=(HERE/(name+".py")).read_bytes().replace(b"\r\n",b"\n")
            ast.parse(data)
            member=zipfile.ZipInfo(name+".py",(2026,12,4,0,0,0))
            member.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(member,data)
    return stream.getvalue()


BOOT=r"""
import base64,hashlib,io,json,os,pathlib,re,shutil,stat,subprocess,sys,zipfile
P=pathlib.Path
action,trial=sys.argv[1:3]
assert re.fullmatch('[0-9a-f]{32}',trial)
root=P('/run/atstudio-restore-trial')
lab=root/trial
runner='atstrialops'+trial+'.service'
if action=='submit':
    checksum=sys.argv[3]; data=sys.stdin.buffer.read(200001)
    assert len(data)<200000 and hashlib.sha256(data).hexdigest()==checksum
    os.umask(0o077)
    root.mkdir(mode=0o700,exist_ok=True)
    assert all(stat.S_ISDIR(p.lstat().st_mode) and p.stat().st_uid==0 and not p.stat().st_mode&0o022 for p in (root,*root.parents))
    lab.mkdir(0o700)
    pkg=lab/'pkg';pkg.mkdir(0o700)
    allowed={'plan.py','runtime_probe.py','native_fixture.py','native_driver.py','native_stage.py','native_worker.py','native_ops.py'}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert len(z.infolist())==len(allowed) and set(z.namelist())==allowed
        for n in sorted(allowed):
            source=z.read(n)
            assert len(source)<250_000
            compile(source,n,'exec')
            target=pkg/n
            with target.open('xb') as f: f.write(source)
            target.chmod(0o444)
    (lab/'archive.sha256').write_text(checksum)
    p=subprocess.run(['systemd-run','--quiet','--collect','--unit='+runner,
        '-p','Type=exec','-p','RuntimeMaxSec=1100','-p','TimeoutStopSec=15',
        '-p','KillMode=control-group','-p','MemoryMax=256M','-p','MemorySwapMax=0','-p','TasksMax=40',
        '-p','NoNewPrivileges=yes','-p','UMask=0077','-p','Nice=10',
        '/usr/bin/python3','-I','-B',str(pkg/'native_ops.py'),'workflow',trial],capture_output=True)
    assert p.returncode==0
    print('TRIAL_SUBMITTED',checksum)
elif action in ('status','collect','purge'):
    assert lab.is_dir() and not lab.is_symlink() and lab.stat().st_uid==0 and lab.stat().st_mode&0o777==0o700
    result=lab/'result.json'
    unit=subprocess.check_output(['systemctl','show',runner,'-p','ActiveState','--value'],text=True).strip()
    print('operator',unit,'finished',result.is_file(),flush=True)
    if result.is_file():print(result.read_text())
    if action=='collect':
        assert result.is_file() or unit in ('inactive','failed')
        for l in ('stage.log','run.log'):
            f=lab/l
            if not f.is_file():continue
            for line in f.read_text(errors='replace').splitlines()[-25:]:
                if not line.strip() or len(line)>1500:continue
                if line.startswith(('{','NATIVE_','PASS','ok','db {','app {','probe {','RuntimeError:', 'ValueError:', 'PermissionError:', 'FileNotFoundError:', 'AssertionError:', 'TypeError:')) and not re.search(r'password[=:]|secret[=:]|Bearer ',line,re.I):
                    print(l,line[:1500])
    if action=='purge':
        v=json.loads(result.read_text());assert v['clean'] is True and v['same_pilot'] is True and unit in ('inactive','failed')
        allowed={'pkg','result.json','archive.sha256','stage.log','run.log','loop','created-parent','mount-owned','image-owned','stage-owned'}
        assert {p.name for p in lab.iterdir()}<=allowed and lab.resolve()==root/trial and not (P('/var/lib/atstudio-restore-lab')/trial).exists()
        shutil.rmtree(lab)
        if not any(root.iterdir()):root.rmdir()
        print('OPERATOR_WORKSPACE_REMOVED')
else:raise ValueError('unknown operation')
"""


def main():
    action=sys.argv[1]
    if action=="package":
        print(hashlib.sha256(archive()).hexdigest())
        return
    if action not in ("preflight","submit","status","collect","purge"):
        raise ValueError("unknown operation")
    op=runpy.run_path(str(REPO/"scripts/validation/vps-selling-web/operator.py"))
    ssh,env=op["ssh"]()
    if action=="preflight":
        result=subprocess.run(ssh+["sudo -n /usr/bin/python3 -I -B - preflight"],
                              input=(HERE/"native_ops.py").read_bytes(),env=env)
        raise SystemExit(result.returncode)
    trial=sys.argv[2]
    if not re.fullmatch("[0-9a-f]{32}",trial):
        raise ValueError("trial must be a 32-character lowercase hex ID")
    archive_data=archive() if action=="submit" else b""
    digest=hashlib.sha256(archive_data).hexdigest()
    loader="import sys;b=sys.stdin.buffer.read(int(sys.argv.pop(1)));exec(compile(b,'native-bootstrap.py','exec'))"
    command=shlex.join(["sudo","-n","/usr/bin/python3","-I","-B","-c",loader,str(len(BOOT.encode())),action,trial,digest])
    result=subprocess.run(ssh+[command],input=BOOT.encode()+archive_data,env=env,
                          stdout=subprocess.PIPE,timeout=60)
    if action=="collect" and result.returncode==0:
        BUILD.mkdir(parents=True,exist_ok=True)
        dest=BUILD/(trial+"-result.txt")
        dest.write_bytes(result.stdout)
    print(result.stdout.decode(),end="")
    raise SystemExit(result.returncode)


if __name__=="__main__":main()
