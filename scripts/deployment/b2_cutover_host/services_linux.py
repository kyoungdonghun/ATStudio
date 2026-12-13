"""WI067. Bounded local systemd actions and exclusive file operations."""
import ctypes
import os
from pathlib import Path
import stat
import subprocess
import sys

if __package__:
    from .services_render import Hold,need,sha,OLD_UNIT
else:
    from services_render import Hold,need,sha,OLD_UNIT

APP='atstudio.service'
DB='atstudio-db.service'
B2DB='atstudio-b2-db.service'
MAIL='atstudio-restricted-mail.service'
TRIAL='atstudio-restricted-mail-app.service'
OPERATOR='atstudio-operator-mail.service'
NGINX='nginx.service'
ORDER=(NGINX,APP,MAIL)
USER=(999,988)
SYSTEM='/etc/systemd/system/'
HTTP='/etc/atstudio/nginx/nginx.conf'
SITE='/etc/atstudio/nginx/active-site.conf'
PROXY='/etc/atstudio/nginx/proxy.conf'
FENCE=('[Unit]\nConditionPathExists=!/etc/atstudio-b2-launch/cutover.lock\n'
       'RefuseManualStart=yes\n[Service]\nRestart=no\n').encode()
GUARD='zz-b2-writer-fence.conf'
NG_DROPS=['90-atstudio-quarantine.conf','99-atstudio-listening.conf']


def drop(unit,name):
    need(unit in ORDER and name.endswith('.conf') and '/' not in name,'DROP')
    return SYSTEM+unit+'.d/'+name


def trusted(path):
    for p in (path,*path.parents):
        info=p.lstat()
        need(stat.S_ISDIR(info.st_mode) and info.st_uid==0 and not info.st_mode&0o022,'PARENT')


def flush(directory):
    fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class Linux:
    def __init__(self,root):
        import resource
        need(sys.platform=='linux' and sys.flags.isolated and sys.flags.dont_write_bytecode
             and not sys.flags.optimize and os.geteuid()==os.getuid()==0
             and resource.getrlimit(resource.RLIMIT_CORE)==(0,0),'PLATFORM')
        need(isinstance(root,Path) and root.is_absolute() and root.resolve(strict=True)==root,'ROOT')
        trusted(root)
        need(stat.S_IMODE(root.stat().st_mode)==0o700 and not any(root.iterdir()),'EMPTY')
        self.root=root

    def newdir(self,name,mode=0o755,owner=(0,0),exist=False):
        path=Path(name)
        trusted(path.parent)
        if exist and os.path.lexists(path):
            trusted(path)
            return
        path.mkdir(mode=0o700)
        os.chown(path,*owner,follow_symlinks=False)
        os.chmod(path,mode)
        flush(path.parent)

    def new(self,name,data,mode=0o444,owner=(0,0),app_parent=False):
        path=Path(name)
        if app_parent:
            self.identity(path.parent)
        else:
            trusted(path.parent)
        with path.open('xb') as f:
            os.fchmod(f.fileno(),0o600)
            need(f.write(data)==len(data),'WRITE')
            f.flush()
            os.fchown(f.fileno(),*owner)
            os.fchmod(f.fileno(),mode)
            os.fsync(f.fileno())
        flush(path.parent)

    def appdir(self,name):
        path=Path(name)
        self.identity(path.parent)
        path.mkdir(mode=0o700)
        os.chown(path,*USER,follow_symlinks=False)
        os.chmod(path,0o700)
        flush(path.parent)

    def identity(self,name,file=False):
        p=Path(name)
        s=p.lstat()
        need(p.resolve(strict=True)==p and (s.st_uid,s.st_gid)==USER and
             not any(x.startswith('system.posix_acl') for x in os.listxattr(p,follow_symlinks=False))
             and stat.S_IMODE(s.st_mode)==(0o600 if file else 0o700)
             and (stat.S_ISREG(s.st_mode) and s.st_nlink==1 if file else stat.S_ISDIR(s.st_mode)),'OWNER')
        return [s.st_dev,s.st_ino]

    def read(self,name,cap=1024**2,app=False):
        path=Path(name)
        if app:
            self.identity(path,True)
        else:
            trusted(path.parent)
        fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as f:
            s=os.fstat(fd)
            need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=cap and
                 s.st_uid==(999 if app else 0) and not s.st_mode&0o022,'FILE')
            body=f.read(s.st_size+1)
            need(len(body)==s.st_size,'LENGTH')
            return body

    def absent(self,name):
        need(not os.path.lexists(name),'EXISTS')

    def stamp(self,event):
        need(event.isascii() and event.replace('-','').isalnum(),'EVENT')
        self.new(self.root/event,b'WI067\n',0o600)

    def exchange(self,path,old,new):
        """Atomically retain the original inode. Exchange is never retried on ambiguity."""
        need(path in (SITE,SYSTEM+APP),'SWAP')
        other=path+'.wi067-offline'
        need(sha(self.read(path))==old and sha(self.read(other))==new,'SWAP_DRIFT')
        libc=ctypes.CDLL(None,use_errno=True)
        need(libc.renameat2(-100,os.fsencode(path),-100,os.fsencode(other),2)==0,'EXCHANGE')
        flush(Path(path).parent)
        need(sha(self.read(path))==new and sha(self.read(other))==old,'SWAP_VERIFY')

    def put_drop(self,unit,name,data):
        path=drop(unit,name)
        self.newdir(str(Path(path).parent),exist=True)
        self.new(path,data)

    def retire_drop(self,unit,name,data):
        path=drop(unit,name)
        need(self.read(path)==data,'DROP_DRIFT')
        dest=path+'.wi067-retired'
        self.absent(dest)
        need(ctypes.CDLL(None).renameat2(-100,os.fsencode(path),-100,os.fsencode(dest),1)==0,'RETIRE')
        flush(Path(path).parent)

    def _run(self,args):
        out=subprocess.run(args,cwd='/',stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                           env={'LANG':'C','PATH':'/usr/sbin:/usr/bin:/sbin:/bin','SYSTEMD_COLORS':'0'},
                           timeout=140,check=False)
        need(out.returncode==0 and len(out.stdout)<=65536,'SYSTEM')
        return out.stdout.decode('utf8')

    def action(self,action,unit=None):
        if (action,unit)==('check',None):
            self._run(['/usr/sbin/nginx','-t','-q','-c',HTTP])
            return
        if (action,unit)==('reload',None):
            self._run(['/usr/bin/systemctl','daemon-reload'])
            return
        need(action in ('stop','start') and unit in ORDER,'ACTION')
        self._run(['/usr/bin/systemctl',action,unit])

    def states(self):
        names=('Id','ActiveState','SubState','LoadState','MainPID','ControlPID','ControlGroup','DropInPaths',
               'RefuseManualStart','Restart','FragmentPath','UnitFileState','NeedDaemonReload','InvocationID')
        units=ORDER+(DB,OPERATOR,TRIAL)
        data=self._run(['/usr/bin/systemctl','show','--all','-p',','.join(names),*units])
        result={}
        for block in data.strip().split('\n\n'):
            state=dict(line.split('=',1) for line in block.splitlines())
            uid=state['Id']
            if state.get('ActiveState')=='inactive':
                state.setdefault('InvocationID','')
            need(set(state)==set(names) and uid in units and uid not in result
                 and state['LoadState']=='loaded' and state['NeedDaemonReload']=='no','UNIT_PROPERTIES')
            result[uid]=state
        need(set(result)==set(units),'UNITS')
        return result

    def live(self,unit,s):
        pid=int(s['MainPID'])
        group='/system.slice/'+unit
        need(s['ActiveState']=='active' and s['SubState']=='running' and pid>1 and s['ControlPID']=='0'
             and s['ControlGroup']==group and Path(f'/proc/{pid}/cgroup').read_bytes()==('0::'+group+'\n').encode(),
             'LIVE')
        return pid

    def _empty_group(self,unit):
        g=Path('/sys/fs/cgroup/system.slice',unit)
        try:
            info=g.lstat()
        except FileNotFoundError:
            return
        need(stat.S_ISDIR(info.st_mode) and info.st_uid==0
             and 'populated 0' in (g/'cgroup.events').read_text().splitlines()
             and not (g/'cgroup.procs').read_bytes().strip(),'CGROUP')

    def idle(self,unit,s):
        pair=(s['ActiveState'],s['SubState'])
        need((pair==('inactive','dead') or unit==TRIAL and pair==('failed','failed'))
             and s['MainPID']==s['ControlPID']=='0'
             and s['ControlGroup'] in ('','/system.slice/'+unit),'ACTIVE')
        self._empty_group(unit)

    def reconcile_java(self,pid,invocation,started,ended,admit):
        """Only after stop returned, while every original B1 service is guarded."""
        need(type(pid) is int and pid>1 and len(invocation)==32 and type(started) is type(ended) is int
             and 0<started<=ended,'B1_PROCESS')
        names=('InvocationID','ExecMainPID','ExecMainCode','ExecMainStatus','ExecMainStartTimestampMonotonic',
               'ExecMainExitTimestampMonotonic','Result')
        def receipt():
            text=self._run(['/usr/bin/systemctl','show','--all','-p',','.join(names),APP])
            rows=text.strip().splitlines()
            fields=dict(line.split('=',1) for line in rows)
            need(len(rows)==len(names) and set(fields)==set(names) and fields['InvocationID']==invocation
                 and fields['ExecMainPID']==str(pid) and fields['ExecMainCode']=='1'
                 and fields['ExecMainStatus']=='143' and fields['Result']=='exit-code'
                 and 0<int(fields['ExecMainStartTimestampMonotonic'])<=started
                 <=int(fields['ExecMainExitTimestampMonotonic'])<=ended,'B1_JAVA_EXIT')
            return fields

        proof=receipt()
        states=self.states()
        current=states[APP]
        need(current['ActiveState']==current['SubState']=='failed' and current['InvocationID']==invocation
             and current['MainPID']==current['ControlPID']=='0' and current['ControlGroup'] in ('','/system.slice/'+APP)
             and current['FragmentPath']==SYSTEM+APP and current['DropInPaths']==drop(APP,GUARD)
             and sha(self.read(SYSTEM+APP))==OLD_UNIT,'B1_JAVA_OWNER')
        for unit in ORDER:
            need(self.read(drop(unit,GUARD))==FENCE and states[unit]['RefuseManualStart']=='yes'
                 and states[unit]['Restart']=='no','B1_RESTART')
        self.idle(NGINX,states[NGINX])
        def absent():
            try:
                Path('/proc',str(pid)).lstat()
            except FileNotFoundError:
                pass
            else:
                raise Hold('B1_REMAINS')
            self._empty_group(APP)
            need(not self.ports().intersection({80,443,18081}),'B1_BOUND')
        absent()
        admit()
        need(states==self.states() and proof==receipt(),'B1_RACE')
        self._run(['/usr/bin/systemctl','reset-failed',APP])
        self.idle(APP,self.states()[APP])
        absent()

    def ports(self):
        ports=set()
        for n in ('tcp','tcp6'):
            for line in Path('/proc/net',n).read_text().splitlines()[1:]:
                items=line.split()
                if items[3]=='0A':
                    address,port=items[1].split(':')
                    number=int(port,16)
                    if number in (18081,19125,13306,13316):
                        need(address=='0100007F' or address=='0000000000000000FFFF00000100007F','BIND')
                    ports.add(number)
        return ports
