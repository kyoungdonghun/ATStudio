"""WI010. Reclaim clean file cache only inside the exact transient capture or scratch group."""
from pathlib import Path
import errno
import json
import os
import re
import subprocess
import time

MIB=1024**2
UNITS={"scratch":"atstudio-wi010-pressure-proof.service","recovery":"atstudio-wi010-retained.service"}

def system_info(unit):
    result=subprocess.run(["systemctl","show",unit,"-p","InvocationID,MainPID,ControlGroup,ActiveState"],capture_output=True,check=True,timeout=4,text=True)
    return dict(s.split("=",1) for s in result.stdout.splitlines() if "=" in s)

class CacheSupervisor:
    def __init__(self,kind,invocation,reclaim_fd=None):
        self.reclaim_fd=reclaim_fd
        self.name=UNITS[kind]
        assert re.fullmatch("[a-f0-9]{32}",invocation)
        cg="/system.slice/"+self.name
        if reclaim_fd is None:
            row=system_info(self.name)
            assert row["InvocationID"]==invocation and int(row["MainPID"])>1 and row["ControlGroup"]==cg
        self.fd=os.open(Path("/sys/fs/cgroup")/cg.lstrip("/"),os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW)
        self.high=int(self.read("memory.high"))
        assert self.high==({"scratch":192,"recovery":768}[kind])*MIB
        assert int(self.read("memory.swap.max"))==0 and int(self.read("memory.swap.current"))==0
        self.start_events=self.fields("memory.events")
        self.peak=0;self.max_anon=0;self.max_file=0
        self.loops=0;self.reclaims=0;self.bytes_requested=0
        self.policy="swappiness=0";self.before_last=0;self.after_last=0
        self.arm=self.high//2
    def read(self,name):
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=self.fd)
        with os.fdopen(fd,"r") as f:return f.read().strip()
    def fields(self,name):return {k:int(v) for k,v in (line.split() for line in self.read(name).splitlines())}
    def tick(self):
        current=int(self.read("memory.current"));self.peak=max(self.peak,current);self.loops+=1
        stats=self.fields("memory.stat");self.max_anon=max(self.max_anon,stats.get("anon",0));self.max_file=max(self.max_file,stats["file"])
        events=self.fields("memory.events")
        if any(events[k]>self.start_events[k] for k in ("high","max","oom","oom_kill")):
            raise RuntimeError("NATIVE_MEMORY_LIMIT_EVENT")
        if current<self.arm:return
        if stats["file"]-stats.get("file_dirty",0)-stats.get("file_writeback",0)<self.high//5:return
        amount=self.high//4
        self.before_last=current
        fd=os.dup(self.reclaim_fd) if self.reclaim_fd is not None else os.open("memory.reclaim",os.O_WRONLY|os.O_NOFOLLOW,dir_fd=self.fd)
        try:
            try:os.write(fd,(str(amount)+(" swappiness=0" if self.policy=="swappiness=0" else "")).encode())
            except OSError as exc:
                if exc.errno==errno.EINVAL and self.policy=="swappiness=0":
                    if self.read("memory.swap.max")!="0" or self.read("memory.swap.current")!="0":raise
                    self.policy="cgroup-swap-disabled"
                    try:os.write(fd,str(amount).encode())
                    except OSError as retry:
                        if retry.errno!=errno.EAGAIN:raise
                elif exc.errno!=errno.EAGAIN:raise
        finally:os.close(fd)
        self.reclaims+=1;self.bytes_requested+=amount
        self.after_last=int(self.read("memory.current"))
    def report(self):
        return dict(loops=self.loops,reclaims=self.reclaims,requested=self.bytes_requested,
                    peak_current_sample=self.peak,max_anon=self.max_anon,max_file=self.max_file,
                    last_before=self.before_last,last_after=self.after_last,policy=self.policy)
    def close(self):os.close(self.fd)
