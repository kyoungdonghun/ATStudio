"""WI070. One approved B2 TEST transition in the trusted Linux supervisor. Import only."""
from contextlib import contextmanager
from datetime import datetime
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
import sys

if __package__:
    from . import database as d, services as s
else:
    import database as d
    import services as s

entry, need, sha = d.entry, d.guard.require, d.guard.sha
BASE = Path("/var/lib/atstudio-b2-cutover")
LOCK = Path("/run/atstudio-operations/operations.lock")
APPROVE = "B2_TEST_CUTOVER_20261213"
CAP = 12_000_000_000
GIB = 1024**3


def _guard_files(helper,ddl,migrations):
    need(type(helper) is bytes and sha(helper)==entry.PINS[entry.HELPER],"HELPER")
    need(type(ddl) is bytes and sha(ddl)==d.relay.SCHEMA_PIN,"DDL")
    need(type(migrations) is dict and set(migrations)==set(dict(d.guard.STEPS))
         and all(type(migrations[k]) is bytes and sha(migrations[k])==v for k,v in d.guard.STEPS),"STEPS")


def _media(members):
    need(type(members) is dict and 0<len(members)<49000,"MEDIA_SET")
    result = {}
    for file,row in members.items():
        need(type(file) is str and file.startswith("/srv/atstudio/"),"MEDIA_NAME")
        relative = file[len("/srv/atstudio/"):]
        parts = relative.split("/")
        need(2<=len(parts)<=22 and parts[0] in ("public","private")
             and all(k not in ("",".","..") and k.isprintable() and "\\" not in k for k in parts)
             and relative!="private/.continuity-owner","MEDIA_PATH")
        need(type(row) is dict and row.get("type")=="file" and
             (row.get("uid"),row.get("gid"),row.get("mode"))==(999,988,0o600)
             and type(row.get("size")) is int and 0<=row["size"]<=CAP
             and type(row.get("sha256")) is str and re.fullmatch("[a-f0-9]{64}",row["sha256"]),"MEDIA_PIN")
        result[relative] = (row["size"],row["sha256"])
    need(0<sum(n for n,_ in result.values())<CAP,"MEDIA_LIMIT")
    return result


def _space(media):
    # WI058 requires 3 point lengths plus 4 GiB before pack. Keep an independent replay copy too.
    total = sum(n for n,_ in media.values())
    budget = {}
    def reserve(path,n):
        dev = path.stat().st_dev
        budget[dev] = (path,n+budget.get(dev,(path,0))[1])
    reserve(Path("/var/lib"),3*CAP+total+8*GIB)
    reserve(Path("/srv"),total)
    reserve(Path("/opt"),512*1024**2)
    for path,n in budget.values():
        need(shutil.disk_usage(path).free>=n,"DISK")


@contextmanager
def _exclusive(cfg,authority):
    import fcntl
    need(sys.platform=="linux" and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
         and not sys.flags.optimize and os.getuid()==os.geteuid()==0 and authority() is True,"OWNER")
    need(Path(cfg["lock_file"])==LOCK,"LOCK_PATH")
    entry._root(LOCK.parent)
    fd = os.open(LOCK,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK|os.O_CREAT,0o600)
    try:
        info = os.fstat(fd)
        need(stat.S_ISREG(info.st_mode) and info.st_uid==0 and not info.st_mode&0o077
             and info.st_nlink==1,"UNSAFE_LOCK")
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        def held():
            current = LOCK.lstat()
            need(os.path.samestat(info,current) and os.path.samestat(info,os.fstat(fd))
                 and current.st_nlink==1 and current.st_mode==info.st_mode and current.st_uid==0
                 and authority() is True,"LOCK_CHANGED")
            return True
        held()
        yield held
    finally:
        os.close(fd)


def _prepare(helper,ddl,migrations):
    for new in (BASE,entry.HELPER.parent,*[entry._paths(mode)[3].parent for mode in ("enroll","replay")]):
        entry._root(new.parent)
        need(not os.path.lexists(new),"CONSUMED")
    d._directory(BASE)
    for child in ("journal","db","ddl"):
        d._directory(BASE/child)
    for name,data in {"original.sql":ddl,**migrations}.items():
        d._exclusive(BASE/"ddl"/name,data)
    d._directory(entry.HELPER.parent,0,0,0o755)
    d._exclusive(entry.HELPER,helper,0o444)
    for mode in ("enroll","replay"):
        ledger,pub,priv,claims,scratch = entry._paths(mode)
        d._directory(claims.parent,0,entry.GID,0o750)
        if mode=="replay":
            for path in (ledger.parent,pub.parent):
                d._directory(path,0,entry.GID,0o750)
            for path in (pub,priv):
                d._directory(path,entry.UID,entry.GID)
        for path in (claims,scratch):
            d._directory(path,entry.UID,entry.GID)
    return dict(db=BASE/"db",ddl=BASE/"ddl",release=Path(s.RELEASE),authority=Path(s.LEDGER).parent,
                **{"media/public":Path(s.MEDIA)/"public","media/private":Path(s.MEDIA)/"private"})


def _copy(source,target,size,pin,tick):
    before = source.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size==size and
         before.st_uid==0 and not before.st_mode&0o022,"READBACK_FILE")
    digest = hashlib.sha256()
    with os.fdopen(os.open(source,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as src, target.open("xb") as dst:
        need(os.path.samestat(os.fstat(src.fileno()),before),"READBACK_RACE")
        os.fchmod(dst.fileno(),0o600)
        remaining = size
        while remaining:
            need(tick() is True,"FENCE")
            chunk = src.read(min(remaining,1024**2))
            need(chunk and dst.write(chunk)==len(chunk),"REPLAY_COPY")
            digest.update(chunk)
            remaining -= len(chunk)
        after = source.lstat()
        need(not src.read(1) and digest.hexdigest()==pin and os.path.samestat(before,after)
             and before.st_mtime_ns==after.st_mtime_ns,"REPLAY_DRIFT")
        dst.flush()
        os.fchown(dst.fileno(),entry.UID,entry.GID)
        os.fsync(dst.fileno())
    d._sync(target.parent)


def _binding_guard(source,dest,marker,tick):
    """Only the readback retains the live owner's marker. WI063 is a disconnected storage root."""
    sidecar = source/".continuity-owner"
    entry._root(source)
    root_id = d._id(source)
    dest_id = entry._owned(dest.lstat(),True)
    def observe():
        entry._root(source)
        need(tick() is True and d._id(source)==root_id and entry._owned(dest.lstat(),True)==dest_id
             and list(source.iterdir())==[sidecar] and not any(dest.iterdir()),"REPLAY_PRIVATE")
        stamp = d.relay._identity(sidecar)
        info = sidecar.lstat()
        need((info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode),info.st_nlink)==(0,0,0o600,1)
             and not any(k.startswith("system.posix_acl") for k in os.listxattr(sidecar,follow_symlinks=False))
             and d._read(sidecar,2048)==marker and d.relay._identity(sidecar)==stamp,"REPLAY_MARKER")
        return stamp
    before = observe()
    def verify():
        need(observe()==before,"REPLAY_OWNER_DRIFT")
        return True
    return verify


def _isolate(received,media,marker,sealed,tick):
    ledger,pub,priv,claims,scratch = entry._paths("replay")
    entry._root(received)
    entry._root(received/"authority")
    need(d._read(received/"authority/exclusions.v1",256)==sealed,"WRONG_LEDGER")
    source = received/"media"
    entry._root(source)
    need(set(source.iterdir())=={source/"public",source/"private"},"MEDIA_GROUP")
    wanted = dict(media)
    binding = _binding_guard(source/"private",priv,marker,tick)
    todo = [(source/"public",pub)]
    count = 0
    while todo:
        parent,dest = todo.pop()
        entry._root(parent)
        entry._owned(dest.lstat(),True)
        need(not any(dest.iterdir()),"REPLAY_EXISTS")
        for file in parent.iterdir():
            count += 1
            key = file.relative_to(source)
            need(count<50000 and len(key.parts)<=24 and tick() is True,"BOUND")
            output = dest/file.name
            if stat.S_ISDIR(file.lstat().st_mode):
                d._directory(output,entry.UID,entry.GID)
                todo.append((file,output))
            else:
                name = key.as_posix()
                need(name in wanted,"UNEXPECTED_MEDIA")
                _copy(file,output,*wanted.pop(name),tick)
    need(not wanted and tick() is True,"MISSING_MEDIA")
    _copy(received/"authority/exclusions.v1",ledger,len(sealed),sha(sealed),tick)
    entry._identities((ledger,pub,priv,claims,scratch))
    binding()
    return binding


def _pristine(service,resume_ok):
    """Only a complete, settled B1 fence and an untouched admission scope are eligible."""
    if service.phase!="fenced" or service.sales or service.touched:
        return False
    ledger,_,_,claims,_ = entry._paths("enroll")
    entry._root(claims.parent)
    entry._owned(claims.lstat(),True)
    return (service.fenced() is True and not any(claims.iterdir())
            and entry._ledger(ledger)==entry.FRESH and resume_ok() is True)


def _receipt(value,digest):
    return (type(value) is dict and type(value.get("receipt")) is str
            and re.fullmatch("[0-9a-f]{64}",value["receipt"]) is not None
            and value.get("db")==digest and type(value.get("epoch")) is int and value["epoch"]==1)


def _perform(*,cfg,source_uuid,auth,private,helper,ddl,migrations,roster,publish,authority,
             resume_ok,members,media,health,progress,field):
    _space(media)
    need(authority() is True,"OWNER")
    roots = _prepare(helper,ddl,migrations)
    receipt = digest = sealed = None
    replayed = attempted = False

    def opened():
        return (authority() is True and replayed and _receipt(receipt,digest) and host._check() is True
                and entry._ledger(Path(s.LEDGER))==sealed)

    def event(name):
        service.h.stamp("owner-"+name)
        if progress is not None:
            progress(name)

    service = s.Services(BASE/"journal",auth,authority=authority,approved_open=opened,health=health)
    maximum = (sum(n for n,_ in media.values()) + sum(len(raw) for raw in service.r.web.values())
               + len(ddl) + sum(len(raw) for raw in migrations.values()) + 49*1024**2)
    need(maximum<=CAP,"POINT_BOUND")
    need(service.stage() is True,"STAGE")
    entry._code()
    service.r.verify_policy()
    need(datetime.now(s.KST).date().isoformat()==service.a["manifest"]["effective"],"DAY")
    host = d.Host(cfg,source_uuid,authority,service.fast_fence)
    for role in ("mid","b2","replay"):
        host.prepare(role)
        host.provision(role)
        event("ready-"+role)
    login,pins = host.login("b2")
    service.r.launch_fields(login,pins,private,service.storage)
    need(service.h.read(s.MAIL_CONF+"/smtp-auth",64)==private["MAIL_PASSWORD"].encode(),"SMTP")
    need(field.inventory(service.a["previous"])==members,"B1_MEDIA")
    event("prepared")

    try:
        need(service.stop_b1() is True,"STOP")
        event("stopped")
        # WI069 copy includes the complete destination readback and a source identity check.
        need(field.copy_media(service,members) is True,"COPY")
        event("media")
        job,baseline = host.transition(ddl,BASE/"ddl")
        event("migrated")
        need(service.fenced() is True,"FENCE")
        proof = roster()
        need(service.fenced() is True,"ROSTER_FENCE")
        sealed = host.enroll(job,baseline,proof,service.a["consent"],service.a["manifest"],service.a["pins"]["policy"])
    except BaseException:
        # Unknown partial stops/exchanges and any consumed admission claim stay offline.
        if _pristine(service,resume_ok):
            need(service.resume_b1(lambda:_pristine(service,resume_ok)) is True,"RETURN")
            event("b1-recovered")
        raise

    event("admitted")
    head = sealed.split()[-1].decode()
    need(d.point._ledger((sealed,head),head)==sealed,"SEAL")

    def live_read():
        need(service.fast_fence() is True and entry._ledger(Path(s.LEDGER))==sealed,"AUTHORITY")
        return sealed

    # The initial point is still fenced and has no later events. The offsite witness is
    # established and challenged inside publish before independent replay can start.
    digest = host.capture(roots["db"],lambda:(live_read(),head))
    event("captured")
    need(service.stage_activation(login,pins,private) is True,"BIND")
    event("bound")

    def replay(db_path,trusted_db_digest,latest):
        nonlocal attempted,replayed
        need(not attempted and trusted_db_digest==digest and isinstance(db_path,Path)
             and db_path.name=="db" and db_path.resolve(strict=True)==db_path
             and not db_path.samefile(roots["db"]) and latest()==(live_read(),head),"RESTORE")
        attempted = True
        event("replay-claim")
        binding = _isolate(db_path.parent,media,service.launcher.binding_bytes(),sealed,service.fast_fence)
        need(host.replay(db_path,digest,latest) is True and latest()==(live_read(),head),"REPLAY")
        need(binding() is True,"REPLAY_BINDING")
        need(field.verify_media(service,members) is True and service.fenced() is True,"MEDIA_DRIFT")
        need(host.stop("replay") is True and host.stop("mid") is True,"AUXILIARIES")
        event("replayed")
        replayed = True
        return True

    receipt = publish(roots=roots,db_digest=digest,seal=head,live_read=live_read,
                      fence=service.fast_fence,replay=replay)
    need(opened() and service.fenced() is True,"WITNESS")
    event("witnessed")
    need(service.activate() is True and service.phase=="active","ACTIVATION")
    # Activation already has its own durable success marker. Avoid a late transport
    # acknowledgement being confused with an uncommitted operation.
    return receipt


def run(*,approval,cfg,source_uuid,auth,private,helper,ddl,migrations,roster,publish,authority,
        resume_ok,members,health=None,progress=None):
    """Private one-shot invocation. Never expose or serialize locals, inputs, file bodies or exceptions."""
    need(type(approval) is str and approval==APPROVE,"APPROVAL")
    need(all(callable(fn) for fn in (roster,publish,authority,resume_ok))
         and (progress is None or callable(progress)) and (health is None or callable(health)),"CALLBACKS")
    _guard_files(helper,ddl,migrations)
    media = _media(members)
    if __package__:
        from . import field_service as field
    else:
        import field_service as field
    with _exclusive(cfg,authority) as held:
        return _perform(cfg=cfg,source_uuid=source_uuid,auth=auth,private=private,helper=helper,ddl=ddl,
                        migrations=migrations,roster=roster,publish=publish,authority=held,resume_ok=resume_ok,
                        members=members,media=media,health=health or field.health,progress=progress,field=field)

