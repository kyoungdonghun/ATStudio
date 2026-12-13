"""Read-only release escrow verification against the independently frozen journal plan."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

from witness import Hold, check, digest, plain_dir


def root_custody(path, private=False):
    for item in [*reversed(path.parents), path]:
        st=item.lstat()
        check(not stat.S_ISLNK(st.st_mode) and st.st_uid==0 and not st.st_mode & 0o022,
              "ESCROW_PATH_CUSTODY")
    if private:
        check(not path.stat().st_mode & 0o077,"ESCROW_PRIVATE")


def verify(state, escrow, index, durable):
    for path in (state,escrow,index):
        check(path.is_absolute() and path.resolve(strict=True)==path,"ESCROW_PATH")
    plain_dir(escrow)
    if durable:
        root_custody(escrow,private=True)
        root_custody(state,private=True)
        root_custody(index)
        for path in (escrow,index,state):
            check(path.is_relative_to("/var/lib") and not path.is_relative_to("/var/lib/atstudio-restore-lab"),
                  "ESCROW_REHEARSAL_STORAGE")
            mount=json.loads(subprocess.check_output(["findmnt","-J","-T",str(path),"-o","SOURCE,FSTYPE,MAJ:MIN"]))["filesystems"][0]
            check(mount["fstype"] in {"ext4","xfs","btrfs"} and mount["source"].startswith("/dev/")
                  and int(mount["maj:min"].split(":")[0])!=7,"ESCROW_NONPERSISTENT_FILESYSTEM")
    w=json.loads(state.read_bytes());keys=w["planned"]["delete"];files=w["snapshot"]["files"]
    check(set(keys).isdisjoint(w["snapshot"]["refs"]),"ESCROW_REFERENCED_MEMBER")
    expected=set();size=0;records=[]
    for key in sorted(keys):
        root,filename=key.split("/",1)
        count,h=files[key]
        alias=hashlib.sha256(key.encode()).hexdigest()
        path=escrow/alias
        st=path.lstat()
        check(alias not in expected and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==count,"ESCROW_MEMBER")
        if durable:
            root_custody(path,private=True)
            check(not st.st_mode&0o222,"ESCROW_WRITABLE_COPY")
        with path.open("rb") as f:
            check(hashlib.file_digest(f,"sha256").hexdigest()==h,"ESCROW_DIGEST")
        records.append(root+"\t"+filename.encode().hex()+"\t"+str(count)+"\t"+h+"\n")
        expected.add(alias);size+=count
    check({p.name for p in escrow.iterdir()}==expected and index.read_bytes()=="".join(records).encode(),"ESCROW_INDEX")
    return dict(files=len(expected),bytes=size,indexSha256=hashlib.sha256(index.read_bytes()).hexdigest(),
                cohortDigest=digest(sorted(w["planned"]["reasons"])),durableMedia=bool(durable))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("state","escrow","index"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--durable-production",action="store_true")
    args=p.parse_args()
    try:
        print(json.dumps(verify(args.state,args.escrow,args.index,args.durable_production)))
    except (OSError,ValueError,KeyError,Hold,subprocess.SubprocessError) as e:
        print(json.dumps({"result":"HOLD","code":str(e) if isinstance(e,Hold) else type(e).__name__}))
        raise SystemExit(2)
