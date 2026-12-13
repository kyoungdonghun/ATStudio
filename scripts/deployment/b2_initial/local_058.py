"""Restic only touches disposable local repositories. The backend never initializes a bucket."""
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import threading
import time
import uuid
if __package__:
    from . import payload_058 as p
else:
    import payload_058 as p

PREFIX = 'b2-initial-v1/'
STREAM = 'initial.archive'
LIMIT = 64*1024*1024
VERSION = 'ATSTUDIO-B2-INITIAL-1'
WIN_SHA = 'b0dd1fd21eea5d8fe1325f55f7118213c21f36de8a261e04c0624a5ab9fd7830'


def secure(path,private):
    p.directory(path.parent)
    if os.name!='nt':
        for part in (path,*path.parents):
            s = part.lstat()
            p.need(s.st_uid==0 and not stat.S_ISLNK(s.st_mode) and not s.st_mode&0o022,'TRUSTED')
        p.need(not private or not path.stat().st_mode&0o077,'PRIVATE')


def item(name):
    p.need(re.fullmatch(r'(config|data/([a-f0-9]{2})/\2[a-f0-9]{62}|(keys|index|snapshots)/[a-f0-9]{64})',
                        name),'RESTIC_NAME')
    return name


def inventory(rows,point):
    p.need(type(rows) is dict and 5<=len(rows)<=4096,'OBJECT_COUNT')
    total = 0
    for key,row in rows.items():
        item(key)
        p.need(type(row) is list and len(row)==2 and type(row[0]) is int
               and 0<row[0]<=LIMIT and p.exact(row[1]),'RESTIC_ROW')
        total += row[0]
    p.need(total<=p.MAX and 'config' in rows and
           [k for k in rows if k.startswith('snapshots/')]==['snapshots/'+p.exact(point)]
           and sum(k.startswith('keys/') for k in rows)==1 and
           all(any(k.startswith(prefix+'/') for k in rows) for prefix in ('index','data')),'RESTIC_LAYOUT')
    return total


def prefix(receipt):
    token = receipt['token']
    p.need(re.fullmatch('[a-f0-9]{32}',token) and uuid.UUID(hex=token).version==4,'TOKEN')
    return PREFIX+token+'/'+p.exact(receipt['objects'])+'/'


def persisted(path,data):
    raw = p.encoded(data)
    with path.open('xb') as file:
        p.need(file.write(raw)==len(raw))
        file.flush()
        os.fsync(file.fileno())
    if os.name!='nt':
        fd = os.open(path.parent,os.O_DIRECTORY|os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    p.need(p.bounded(path,len(raw))==raw)
    return p.digest(raw)


class Local:
    def __init__(self,binary,approved_binary,password,work,fenced,seconds=3600):
        p.need(type(seconds) is int and 1<=seconds<=7200 and callable(fenced),'RUNTIME')
        if os.name=='nt':
            p.need(approved_binary==WIN_SHA)
        else:
            p.need(os.geteuid()==0)
        self.end=time.monotonic()+seconds
        self.fenced=fenced
        self.work=work
        self.binary=binary
        self.password=password
        self.pin=p.exact(approved_binary)
        self.identity()
        self.claim()

    def identity(self):
        self.tick()
        secure(self.binary,False)
        secure(self.password,True)
        secure(self.work,True)
        p.directory(self.work)
        p.need(p.inspect(self.binary,self.tick)[1]==self.pin,'BINARY')
        s = self.password.lstat()
        p.ordinary(s)
        p.need(0<s.st_size<=65536 and not self.password.is_relative_to(self.work),'PASSWORD')

    def claim(self):
        # Only claim this private workspace. The owner also provides a durable single-publisher fence.
        p.need(not any(self.work.iterdir()),'WORKSPACE_USED')
        persisted(self.work/'claim',dict(version=VERSION))
        self.version()

    def tick(self):
        p.need(time.monotonic()<self.end and self.fenced() is True,'FENCE_OR_TIME')

    def execute(self,repo,cmd,writer=None,reader=None):
        self.identity()
        p.need(repo in (self.work/'sender',self.work/'receiver') and not (writer and reader))
        if repo.exists():
            p.directory(repo)
        if cmd[0]=='init':
            p.need(repo==self.work/'sender' and not os.path.lexists(repo),'INIT')
        else:
            p.need(cmd[0] in ('backup','snapshots','dump','cat','version'),'RESTIC_COMMAND')
        env=dict(PATH='/usr/bin:/bin',LANG='C.UTF-8',GOMAXPROCS='1',HOME=str(self.work),
                 TMPDIR=str(self.work),RESTIC_REPOSITORY=str(repo),RESTIC_PASSWORD_FILE=str(self.password),
                 AWS_EC2_METADATA_DISABLED='true')
        if os.name=='nt':
            env.update(SystemRoot=os.environ['SystemRoot'],TEMP=str(self.work),TMP=str(self.work),
                       USERPROFILE=str(self.work),LOCALAPPDATA=str(self.work),APPDATA=str(self.work))
        args=[str(self.binary),'--no-cache','--compression','off','--pack-size','16',*cmd]
        with subprocess.Popen(args,env=env,cwd=self.work,stdin=subprocess.PIPE if writer else subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL if writer else subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as child:
            timer = threading.Timer(max(0.1,self.end-time.monotonic()),child.kill)
            timer.start()
            try:
                output=None
                if writer:
                    writer(child.stdin)
                    child.stdin.close()
                elif reader:
                    reader(child.stdout)
                else:
                    output=child.stdout.read(131073)
                    p.need(len(output)<=131072,'OUTPUT')
                p.need(child.wait(timeout=120)==0,'RESTIC_'+cmd[0].upper())
                self.tick()
                return output
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=10)
                timer.cancel()
                timer.join()

    def version(self):
        line=self.execute(self.work/'sender',['version'])
        p.need(line.startswith(b'restic 0.19.1 '),'VERSION')

    def identify(self,repo):
        config = json.loads(self.execute(repo,['cat','config']))
        snapshots = json.loads(self.execute(repo,['snapshots','--json']))
        stream = self.work.drive+'\\'+STREAM if os.name=='nt' else '/'+STREAM
        p.need(config['version']==2 and len(snapshots)==1 and snapshots[0]['hostname']=='b2-initial'
               and snapshots[0]['paths']==[stream],'REPOSITORY')
        return p.exact(config['id']),p.exact(snapshots[0]['id'])

    def index(self,repo,point):
        p.directory(repo)
        rows={}
        for root,dirs,files in os.walk(repo,onerror=lambda _:p.need(False,'LISTING')):
            for folder in dirs:
                p.directory(Path(root)/folder)
            for name in files:
                file=Path(root)/name
                key=item(file.relative_to(repo).as_posix())
                p.need(key not in rows and len(rows)<4096)
                rows[key]=p.inspect(file,self.tick)
        inventory(rows,point)
        return rows

    def pack(self,roots,expected):
        for root in roots.values():
            p.need(not (root.is_relative_to(self.work) or self.work.is_relative_to(root)
                        or self.password.is_relative_to(root)),'INPUT_OVERLAP')
        rows,paths,proof=p.catalog(roots,self.tick)
        p.need(proof==expected,'SOURCE_APPROVAL')
        repo=self.work/'sender'
        self.execute(repo,['init','--repository-version','2'])
        self.execute(repo,['backup','--host','b2-initial','--stdin','--stdin-filename',STREAM],
                     writer=lambda sink:p.send(rows,paths,sink,self.tick))
        rid,sid=self.identify(repo)
        p.need(p.catalog(roots,self.tick)[2]==expected,'SOURCE_AFTER')
        index=self.index(repo,sid)
        return rid,sid,index

    def unpack(self,receipt,index):
        repo=self.work/'receiver'
        rid,sid=self.identify(repo)
        p.need((rid,sid)==(receipt['repository'],receipt['snapshot'])
               and self.index(repo,sid)==index,'RESTORE_IDENTITY')
        target=self.work/'isolated'
        self.execute(repo,['dump',sid,'/'+STREAM],
                     reader=lambda pipe:p.receive(pipe,target,receipt['proof'],self.tick))
        p.need(self.index(repo,sid)==index,'READ_DRIFT')
        return target
