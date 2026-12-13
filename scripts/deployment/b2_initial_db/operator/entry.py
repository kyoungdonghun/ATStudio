"""WI063. Import from a pinned, root-owned supervisor. No CLI, credential files or startup."""
import hashlib
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import threading
from types import ModuleType
import uuid

JAVA = Path("/usr/lib/jvm/java-17-openjdk-amd64/bin/java")
APP = Path("/opt/atstudio/releases/20261212-b2-test/app.jar")
HELPER = Path("/opt/atstudio/b2-admission/helper.jar")
RUNTIME = Path("/opt/atstudio/b2-launch/runtime.py")
PINS = {
    APP: "39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876",
    HELPER: "421bc509c386ac136a1072d6915d73548c8569c371a1ec4edff52c8653ed24f2",
    RUNTIME: "dd987f3f4acbe15b6dc8e2dd0d292a86a7789fb395cee6f63852f4a7d7fe50e0",
}
UID, GID = 999, 988
FRESH = b"ATSTUDIO-B2-EXCLUSIONS-V1\n"
ROLES = {"enroll":13316, "replay":13318}
LOGIN = {"SPRING_DATASOURCE_"+k for k in ("USERNAME","PASSWORD","URL")}
CLASS = "com.atstudio.atstudio.config.Operator"


def _need(ok):
    if not ok:
        raise ValueError("ADMISSION_HOLD")


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _target(mode, instances):
    _need(type(instances) is tuple and len(instances)==(3 if mode=="enroll" else 4)
          and len(set(instances))==len(instances)
          and all(type(k) is str and str(uuid.UUID(k))==k and uuid.UUID(k).int>0 for k in instances))
    return instances[-1]


def _paths(mode):
    if mode=="enroll":
        base = Path("/var/lib/atstudio-b2-admission")
        roots = Path("/srv/atstudio-b2")
        authority = Path("/var/lib/atstudio-b2-authority/exclusions.v1")
    else:
        _need(mode=="replay")
        base = Path("/var/lib/atstudio-b2-replay")
        roots = base/"media"
        authority = base/"authority/exclusions.v1"
    return (authority, roots/"public", roots/"private", base/"claims", base/"scratch")


def _frame(runtime, mode, target, port, paths, db, db_pins, consent, manifest, policy_pin, material):
    _need(mode in ROLES and type(db) is dict and type(db_pins) is dict and set(db)==set(db_pins)==LOGIN)
    for key,value in db.items():
        _need(type(value) is str and 0<len(value)<=2048 and value.isprintable()
              and all(marker not in value for marker in ("$"+"{","#{")))
        runtime.match(runtime.sha(value),db_pins[key],"DB_PIN")
    user = db["SPRING_DATASOURCE_USERNAME"]
    _need(re.fullmatch("[A-Za-z0-9_]{1,32}",user) and user.lower()!="root")
    _need(db["SPRING_DATASOURCE_URL"]==f"jdbc:mysql://127.0.0.1:{port}/atstudio_prod"
          "?serverTimezone=Asia/Seoul&characterEncoding=UTF-8&zeroDateTimeBehavior=convertToNull")
    runtime.verify_policy(consent,manifest,policy_pin)
    fields = ["B2-OWNER-V1",mode,target,str(port),"atstudio_prod",user,db["SPRING_DATASOURCE_PASSWORD"],
              *map(str,paths[:4])]
    for suffix in runtime.POLICIES.values():
        for tag in ("_VERSION","_TEXT"):
            fields.append(consent[runtime.PREFIX+suffix+tag])
    fields.extend(manifest["versions"][key] for key in runtime.POLICIES)
    _need(type(material) is tuple)
    if mode=="enroll":
        _need(len(material)==4 and material[1]!=material[3])
        for raw,pin in zip(material[::2],material[1::2]):
            _need(type(raw) is bytes and 0<len(raw)<=8192 and _sha(raw)==pin)
        fields.extend(material)
    else:
        _need(len(material)==2 and type(material[0]) is bytes and type(material[1]) is str
              and re.fullmatch("[0-9a-f]{64}",material[1]) and material[1]!="0"*64
              and len(material[0])<=32*1024**2 and material[0].startswith(FRESH+b"PILOT:")
              and material[0].endswith(b" "+material[1].encode()+b"\n"))
        fields.append(material[1])
    data = [v if type(v) is bytes else v.encode("utf-8") for v in fields]
    return b"".join(struct.pack(">I",len(x))+x for x in data)


def _command(java, app, helper, scratch):
    return [str(java),"-Xmx384m","-XX:-CreateCoredumpOnCrash","-XX:-HeapDumpOnOutOfMemoryError",
            "-XX:-UsePerfData","-XX:+DisableAttachMechanism","-XX:ErrorFile="+os.devnull,
            "-Duser.timezone=Asia/Seoul","-Dfile.encoding=UTF-8","-Djava.io.tmpdir="+str(scratch),
            "-Dloader.main="+CLASS,"-Dloader.home="+str(helper.parent),
            "-Dloader.config.name=wi063","-Dloader.path=helper.jar",
            "-cp",str(app),"org.springframework.boot.loader.launch.PropertiesLauncher"]


def _exchange(command, cwd, env, options, frame, check):
    _need(check() is True)
    with subprocess.Popen(command,cwd=cwd,env=env,close_fds=True,stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,**options) as child:
        stop = threading.Timer(90,child.kill)
        try:
            stop.start()
            child.stdin.write(frame)
            child.stdin.flush()
            rounds = 0
            while True:
                signal = child.stdout.read(1)
                if signal==b"Y":
                    break
                _need(signal==b"?" and rounds<500 and check() is True)
                rounds += 1
                child.stdin.write(b"!")
                child.stdin.flush()
            _need(rounds>=4 and child.stdout.read(1)==b"" and child.wait()==0 and check() is True)
        finally:
            stop.cancel()
            if child.poll() is None:
                child.kill()
            child.wait()


def _root(path):
    for p in (path,*path.parents):
        info = p.lstat()
        _need(stat.S_ISDIR(info.st_mode) and info.st_uid==0 and not info.st_mode&0o022)


def _owned(info, directory):
    _need((info.st_uid,info.st_gid)==(UID,GID))
    if directory:
        _need(stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode)==0o700)
    else:
        _need(stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode)==0o600 and info.st_nlink==1)
    return (info.st_dev,info.st_ino)


def _identities(paths):
    result = []
    for i,path in enumerate(paths):
        _root(path.parent)
        _need(not any(k.startswith("system.posix_acl") for k in os.listxattr(path,follow_symlinks=False)))
        result.append(_owned(path.lstat(), i!=0))
    _need(len(set(result))==len(paths))
    return tuple(result)


def _code():
    _need(sys.platform=="linux" and sys.flags.isolated and sys.flags.no_site and not sys.flags.optimize
          and sys.flags.dont_write_bytecode and os.geteuid()==os.getuid()==0)
    import resource
    _need(resource.getrlimit(resource.RLIMIT_CORE)==(0,0)
          and b"NoNewPrivs:\t1\n" in Path("/proc/self/status").read_bytes())
    _need(set(HELPER.parent.iterdir())=={HELPER})
    for path in (JAVA,APP,HELPER,RUNTIME):
        _root(path.parent)
        s = path.lstat()
        _need(stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1 and not s.st_mode&0o022)
        if path==JAVA:
            _need(os.access(path,os.X_OK))
            continue
        _need(0<s.st_size<=(100*1024**2 if path==APP else 65536))
        with path.open("rb") as fh:
            if path==RUNTIME:
                raw = fh.read(65537)
                _need(_sha(raw)==PINS[path])
            else:
                _need(hashlib.file_digest(fh,"sha256").hexdigest()==PINS[path])
    runtime = ModuleType("runtime")
    exec(compile(raw,str(RUNTIME),"exec"),runtime.__dict__)
    return runtime


def _ledger(path):
    before = path.lstat()
    _owned(before,False)
    _need(0<before.st_size<=32*1024**2)
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as stream:
        _need(os.path.samestat(os.fstat(stream.fileno()),before))
        raw = stream.read(before.st_size+1)
        _need(len(raw)==before.st_size)
        return raw


def run_once(mode, *, instances, db, db_pins, consent, manifest, policy_pin, material,
             authority, fence, latest=None):
    """Only from an exclusive trusted owner. Any exception is terminal pending reconciliation."""
    runtime = _code()
    paths = _paths(mode)
    target = _target(mode,instances)
    frame = _frame(runtime,mode,target,ROLES[mode],paths,db,db_pins,consent,manifest,policy_pin,material)
    initial = _identities(paths)
    ledger,public,private,claims,scratch = paths
    _need(not any(claims.iterdir()) and not any(scratch.iterdir()))

    def check():
        _need(authority() is True and fence() is True and _identities(paths)==initial)
        return True

    check()
    if mode=="enroll":
        _need(latest is None and _ledger(ledger)==FRESH)
    else:
        _need(latest()==material and _ledger(ledger)==material[0])
    command = _command(JAVA,APP,HELPER,scratch)
    env = dict(PATH="/usr/bin:/bin", LANG="C.UTF-8", TZ="Asia/Seoul", HOME=str(scratch))
    _exchange(command,HELPER.parent,env,dict(user=UID,group=GID,extra_groups=[],umask=0o077),frame,check)
    if mode=="enroll":
        _need(re.fullmatch(re.escape(FRESH)+rb"PILOT:[a-f0-9]{64} [a-f0-9]{64}\n",_ledger(ledger)))
        claim = claims/"b2-pilot.claim"
        _owned(claim.lstat(),False)
        _need(claim.stat().st_size==0)
    else:
        _need(latest()==material and _ledger(ledger)==material[0])
    return check()
