"""Unprivileged (capabilityless) finite supervisor for the sole WI010 recovery cgroup."""
from pathlib import Path
import json,os,sys,time
code=Path(__file__).resolve().parent;sys.path.insert(0,str(code))
from scope_cache import CacheSupervisor,UNITS,system_info
kind,inv=sys.argv[1:];assert kind in ('scratch','recovery')
root=Path(os.environ['RUNTIME_DIRECTORY']);assert root==Path('/run/atstudio-wi010-watch-'+kind)
assert os.getuid()>0 and int(os.environ['LISTEN_PID'])==os.getpid() and os.environ['LISTEN_FDS']=='1' and os.environ['LISTEN_FDNAMES']=='cache-reclaim'
fd=3
cg=Path('/sys/fs/cgroup/system.slice')/UNITS[kind]
assert (os.fstat(fd).st_dev,os.fstat(fd).st_ino)==((cg/'memory.reclaim').stat().st_dev,(cg/'memory.reclaim').stat().st_ino)
assert len(inv)==32
s=CacheSupervisor(kind,inv,fd)
def heartbeat():
    p=root/('heartbeat-'+inv);tmp=p.with_suffix('.pending');tmp.write_text(str(time.monotonic()));tmp.replace(p)
status='holding'
try:
    end=time.monotonic()+1800
    s.tick();heartbeat()
    (root/('armed-'+inv)).write_text(json.dumps(dict(scoped_cache=True)))
    for i in range(40000):
        if time.monotonic()>=end:raise RuntimeError('SUPERVISOR_TIMEOUT')
        try:
            if s.fields("cgroup.events").get("populated")==0:status="ended";break
            s.tick()
        except (FileNotFoundError,OSError):
            if not cg.is_dir() or not (cg/"cgroup.events").exists():
                status="ended";break
            raise
        if i%5==0:heartbeat()
        time.sleep(.065)
finally:
    report=dict(status=status,**s.report());s.close()
    with (root/('supervisor-'+inv+'.json')).open('x') as f:json.dump(report,f,sort_keys=True)
