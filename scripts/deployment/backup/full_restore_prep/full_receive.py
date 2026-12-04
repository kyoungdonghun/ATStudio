"""Root-only receiver for one restore capsule. Transmit aggregate observations only."""
import base64
import ctypes
import hashlib
import io
import json
import os
from pathlib import Path
import re
import select
import shutil
import stat
import subprocess
import sys
import time
import zipfile

FILES=set(n+".py" for n in ("plan","runtime_probe","native_fixture","native_driver","native_stage","native_worker",
    "native_ops","full_ops","full_reader","full_stage","full_driver","full_worker","historical_intake","online_restore",
    "backup_protocol","backup_runtime"))


def unpack(body,pkg,digest):
    assert len(body)<400000 and hashlib.sha256(body).hexdigest()==digest
    pkg.mkdir(0o700)
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        assert len(archive.infolist())==len(FILES) and set(archive.namelist())==FILES
        for row in archive.infolist():
            assert row.file_size<200000
            buf=archive.read(row)
            compile(buf,row.filename,"exec")
            target=pkg/row.filename
            with target.open("xb") as f:f.write(buf)
            target.chmod(0o444)


def operation():
    action,trial,digest,size=sys.argv[1:]
    assert re.fullmatch("[a-f0-9]{32}",trial) and re.fullmatch("[a-f0-9]{64}",digest)
    path=Path("/run/atstudio-restore-trial")
    lab=path/trial
    disk=Path("/var/lib/atstudio-restore-lab")/trial
    runner="atsfullops"+trial+".service"
    os.umask(0o077)
    if action=="submit":path.mkdir(0o700,exist_ok=True)
    for p in [path,*path.parents]:
        assert stat.S_ISDIR(p.lstat().st_mode) and p.stat().st_uid==0 and not p.stat().st_mode&0o022
    if action=="submit":
        lab.mkdir(0o700)
        body=sys.stdin.buffer.read(int(size));pkg=lab/"pkg"
        unpack(body,pkg,digest)
        (lab/"archive.sha256").write_text(digest)
        (lab/"generations").mkdir(0o700)
        subprocess.run(["systemd-run","--quiet","--collect","--unit="+runner,"-p","Type=exec","-p","RuntimeMaxSec=7900",
              "-p","TimeoutStopSec=30","-p","KillMode=control-group","-p","MemoryMax=320M","-p","MemorySwapMax=0",
              "-p","TasksMax=64","-p","NoNewPrivileges=yes","-p","UMask=0077","-p","Nice=10",
              "/usr/bin/python3","-I","-B",str(pkg/"full_ops.py"),trial],check=True)
    assert stat.S_ISDIR(lab.lstat().st_mode) and lab.stat().st_uid==0 and lab.stat().st_mode&0o777==0o700
    result=lab/"result.json"
    if action=="promote":
        assert (lab/"phase-reader").is_file() and (disk/"intake-transfer-started").is_file()
        assert not any((disk/n).exists() for n in ("intake-archive-complete","restored-input.json")) and not (lab/"phase-clone").exists()
        old=lab/"pkg";new=lab/"generations"/digest
        unpack(sys.stdin.buffer.read(int(size)),new,digest)
        differences={n for n in FILES if (old/n).read_bytes()!=(new/n).read_bytes()}
        assert differences and differences<={"full_stage.py","full_worker.py","full_driver.py","native_driver.py"}
        current=lab/"clone-archive.sha256"
        previous=(current if current.exists() else lab/"archive.sha256").read_text()
        assert re.fullmatch("[0-9a-f]{64}",previous) and not new.with_name(previous).exists()
        assert not (disk/"intake-archive-complete").exists()
        # An atomic exchange keeps both frozen capsules, including the reader's original code.
        assert ctypes.CDLL(None,use_errno=True).renameat2(-100,os.fsencode(old),-100,os.fsencode(new),2)==0
        os.rename(new,new.with_name(previous))
        current.write_text(digest)
        print("CLONE_CAPSULE_READY",digest,flush=True)
        return
    if action in ("retry","end"):
        assert not result.exists() and any(lab.glob("clone-hold-*"))
        if action=="end":(lab/"end-request").touch(exist_ok=False)
        else:
            attempt=max(int(p.name.split("-")[-1]) for p in lab.glob("clone-hold-*"))
            dest=lab/"generations"/digest
            unpack(sys.stdin.buffer.read(int(size)),dest,digest)
            (lab/("retry-"+str(attempt))).write_text(digest)
        print("REQUEST_APPLIED",flush=True)
        return
    assert action in ("submit","status","collect","purge")
    while True:
        unit=subprocess.run(["systemctl","show",runner,"-p","ActiveState","--value"],capture_output=True,text=True,check=True).stdout.strip()
        print(json.dumps(dict(operator=unit,finished=result.is_file(),
              phase="clone" if (lab/"phase-clone").exists() else "reader" if (lab/"phase-reader").exists() else "prepare",
              transfer=(disk/"intake-transfer-started").is_file(),archive=(disk/"intake-archive-complete").is_file(),
              volume_bytes=(lambda s:(s.f_blocks-s.f_bfree)*s.f_frsize)(os.statvfs(disk)) if disk.is_mount() else 0,
              hold={p.name:json.loads(p.read_text()) for p in lab.glob("clone-hold-*")})),flush=True)
        if result.exists():
            print("RESULT "+result.read_text(),flush=True)
            break
        if action!="submit" or unit not in ("activating","active","deactivating"):break
        time.sleep(15)
    if action=="purge":
        info=json.loads(result.read_text())
        assert info["clean"] and info["same_pilot"] and unit in ("inactive","failed") and not disk.exists()
        assert lab.resolve()==path/trial and not any(Path("/run/systemd/system").glob("atsrestore"+trial+"*"))
        shutil.rmtree(lab)
        if not any(path.iterdir()):path.rmdir()
        print("PRIVATE_OPERATOR_SPACE_REMOVED",flush=True)

operation()
