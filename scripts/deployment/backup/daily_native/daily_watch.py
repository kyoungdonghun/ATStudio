"""Unprivileged cache supervisor for the finite daily worker."""
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope_cache import CacheSupervisor, UNITS

def main():
    unit="atstudio-daily-backup.service"
    cgroup=Path("/sys/fs/cgroup/system.slice")/unit
    directory=Path(os.environ["RUNTIME_DIRECTORY"])
    assert directory==Path("/run/atstudio-daily-cache") and os.getuid()>0
    assert os.environ["LISTEN_FDNAMES"]=="cache-reclaim" and os.environ["LISTEN_FDS"]=="1" and int(os.environ["LISTEN_PID"])==os.getpid()
    st=os.fstat(3)
    assert (st.st_ino,st.st_dev)==((cgroup/"memory.reclaim").stat().st_ino,(cgroup/"memory.reclaim").stat().st_dev)
    source=Path("/run/atstudio-daily-worker/invocation")
    for _ in range(70):
        if source.is_file() and source.stat().st_uid==0 and source.stat().st_mode & 0o777==0o444:break
        time.sleep(.1)
    inv=source.read_text().strip()
    # CacheSupervisor uses WI010's reviewed 768MiB bounds for this unit.
    UNITS["recovery"]=unit
    guard=CacheSupervisor("recovery",inv,3)
    heartbeat=directory/("heartbeat-"+inv)
    def beat():
        tmp=heartbeat.with_suffix(".next");tmp.write_text(str(time.monotonic()));tmp.replace(heartbeat)
    try:
        guard.tick();beat()
        (directory/("armed-"+inv)).write_text(json.dumps({"scoped_cache":True}))
        end=time.monotonic()+1800
        for i in range(30000):
            if time.monotonic()>=end:raise RuntimeError("DAILY_CACHE_TIMEOUT")
            try:
                if not guard.fields("cgroup.events").get("populated"):break
                guard.tick()
            except FileNotFoundError:
                if not cgroup.is_dir():break
                raise
            if i%5==0:beat()
            time.sleep(.065)
    finally:
        (directory/("closed-"+inv+".json")).write_text(json.dumps(guard.report(),sort_keys=True))
        guard.close()

if __name__=="__main__":main()
