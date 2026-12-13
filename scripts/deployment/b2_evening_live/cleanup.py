"""WI079 one-shot retirement of verified WI070 scratch. No CLI or path inputs."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


BASE = Path('/var/lib/atstudio-b2-cutover')
WORK = BASE/'point-work'
REPLAY = Path('/var/lib/atstudio-b2-replay/media/public')
TARGETS = (WORK/'sender', WORK/'receiver', WORK/'isolated', REPLAY)
CLAIM = Path('/var/lib/atstudio-b2-cleanup-WI079')
LOCK = Path('/run/atstudio-operations/operations.lock')
B2 = 'b2-initial-v1/'
HISTORY = 'b2-history-v1/'
COUNTS = (587, 10407950725, 587, 10406751392, 423)
JOURNAL = frozenset("""
    stage-claim staged stop-claim fenced media-claim media-verified bind-claim bound-unchecked
    bound open-claim open active owner-prepared owner-ready-mid owner-ready-b2 owner-ready-replay
    owner-stopped owner-media owner-migrated owner-admitted owner-captured owner-bound
    owner-replay-claim owner-replayed owner-witnessed
""".split())


class Hold(Exception):
    pass


def need(ok, code):
    if not ok:
        raise Hold(code)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _acl(path):
    need(not any(k.startswith('system.posix_acl') for k in os.listxattr(path,follow_symlinks=False)), 'ACL')


def _mount(fd):
    fields = Path('/proc/self/fdinfo', str(fd)).read_text().splitlines()
    ids = [int(k.split()[1]) for k in fields if k.startswith('mnt_id:')]
    need(len(ids)==1, 'MOUNT_ID')
    return ids[0]


def _dir(path):
    return os.open(path, os.O_DIRECTORY|os.O_NOFOLLOW|os.O_RDONLY)


def _trusted(path):
    for p in (*reversed(path.parents),path):
        st = p.lstat()
        need(stat.S_ISDIR(st.st_mode) and st.st_uid==0 and not st.st_mode & 0o022, 'PARENT')
        _acl(p)
    need(path.resolve(strict=True)==path, 'PARENT_ALIAS')


def _key(st):
    return st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns


def _small(path, limit=4096):
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_nlink==1 and not st.st_mode&0o022
         and 0 < st.st_size <= limit, 'EVIDENCE')
    with os.fdopen(os.open(path, os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as stream:
        need(_key(st)==_key(os.fstat(stream.fileno())), 'FILE_DRIFT')
        data = stream.read(limit+1)
    need(_key(st)==_key(path.lstat()) and len(data)==st.st_size, 'FILE_DRIFT')
    return data


def _proof(anchor):
    need(type(anchor) is str and re.fullmatch('[a-f0-9]{64}',anchor), 'ANCHOR')
    for parent in (BASE/'journal', BASE/'history-claims', WORK):
        _trusted(parent)
    need({p.name for p in (BASE/'journal').iterdir()}==JOURNAL and
         all(_small(BASE/'journal'/n)==b'WI067\n' for n in JOURNAL), 'CUTOVER')
    data = _small(WORK/'pending.json',1024*1024)
    need(sha(data)==anchor, 'RECEIPT')
    receipt = json.loads(data)
    need(canonical(receipt)==data and receipt['version']=='ATSTUDIO-B2-INITIAL-1'
         and receipt['created']=='2026-12-13' and receipt['review']=='2027-01-12'
         and receipt['objects']==sha(canonical(receipt['index']))
         and receipt['bytes']==COUNTS[1] and len(receipt['index'])==COUNTS[0], 'POINT')
    need(_small(WORK/'claim')==canonical(dict(version=receipt['version']))
         and _small(WORK/'verified.json')==canonical(dict(receipt=anchor,cipher_bytes=receipt['bytes'],
             objects=len(receipt['index']),prior_unchanged=True,restored=True,review=receipt['review'])), 'VERIFY')
    claims = list((BASE/'history-claims').iterdir())
    need(len(claims)==1 and re.fullmatch('[a-f0-9]{64}-0001.pending',claims[0].name), 'HISTORY')
    record = _small(claims[0],172)
    need(len(record)==172, 'HISTORY_LENGTH')
    return receipt,record


def _remote(proof, inventory):
    receipt,record = proof
    bucket,lst = inventory()
    need(sha(bucket.encode())==receipt['bucket'], 'BUCKET')
    source = {k:v for k,v in lst.items() if not k.startswith((B2,HISTORY))}
    need(len(source)==639 and sum(v[0] for v in source.values())==10334516835
         and sorted(k[10:] for k in source if k.startswith('snapshots/'))==receipt['prior']['snapshots']
         and len(receipt['prior']['snapshots'])==15
         and sha(canonical(sorted((k,*v) for k,v in source.items())))==receipt['prior']['listing'], 'OLD')
    prefix = B2+receipt['token']+'/'+receipt['objects']+'/'
    expected = {prefix+k:v[0] for k,v in receipt['index'].items()}
    key = HISTORY+sha(record)
    expected[key] = len(record)
    need(expected=={k:v[0] for k,v in lst.items() if k not in source}, 'PUBLISHED')
    need(_etag(hashlib.md5(record,usedforsecurity=False).hexdigest(),lst[key][1]), 'HISTORY_ETAG')
    return {k:lst[prefix+k][1] for k in receipt['index']}


def _etag(md5,etag):
    return etag in (md5,'"'+md5+'"')


def _info(st, folder, replay):
    owner = (999,988) if replay else (0,0)
    need((st.st_uid,st.st_gid)==owner and stat.S_IMODE(st.st_mode) in
         ((0o700,) if folder else (0o600,0o400)), 'MODE')
    need(stat.S_ISDIR(st.st_mode) if folder else
         stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<=st.st_size<=12000000000, 'TYPE')


def _scan(root, replay, mount, hashes):
    """Return WI058 format rows, MD5s for the encrypted single-part PUTs and inode pins."""
    rows,md5s,ids = {},{},{}
    total = 0

    def visit(path,key):
        nonlocal total
        need(len(ids)<50000 and len(key)<2048 and key.count('/')<=24, 'TREE_SIZE')
        st = path.lstat()
        folder = stat.S_ISDIR(st.st_mode)
        _info(st,folder,replay)
        _acl(path)
        need(folder or key, 'ROOT_FILE')
        fd = _dir(path) if folder else os.open(path,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)
        try:
            need(_mount(fd)==mount and _key(os.fstat(fd))==_key(st), 'MOUNT_OR_RACE')
            ids[key] = _key(st)
            if folder:
                if key:
                    rows[key] = None
                for name in os.listdir(fd):
                    need(name.isprintable() and name not in ('.','..') and '/' not in name, 'NAME')
                    visit(path/name,(key+'/' if key else '')+name)
            elif hashes:
                total += st.st_size
                need(total<=12000000000, 'SIZE')
                h = hashlib.sha256()
                m = hashlib.md5(usedforsecurity=False)
                left = st.st_size
                while left:
                    block = os.read(fd,min(1024**2,left))
                    need(block, 'SHORT')
                    h.update(block)
                    m.update(block)
                    left -= len(block)
                need(not os.read(fd,1), 'GROWTH')
                rows[key] = [st.st_size,h.hexdigest()]
                md5s[key] = m.hexdigest()
            need(_key(st)==_key(os.fstat(fd))==_key(path.lstat()), 'DRIFT')
        finally:
            os.close(fd)
    visit(root,'')
    return rows,md5s,ids


def _validate(proof, etags, trees):
    receipt = proof[0]
    for rows,md5s,_ in trees[:2]:
        need({k:v for k,v in rows.items() if v is not None}==receipt['index']
             and all(_etag(value,etags[k]) for k,value in md5s.items()), 'CIPHER')
        need('locks' in rows and all(re.fullmatch(r'(keys|locks|index|snapshots|data(/[a-f0-9]{2})?)',k)
                                     for k,v in rows.items() if v is None), 'CIPHER_DIRS')
    plain = trees[2][0].copy()
    need('media' in plain and plain.pop('media') is None
         and sha(canonical(plain))==receipt['proof']['inventory'], 'ISOLATED')
    media = {k[13:]:v for k,v in plain.items() if k.startswith('media/public/')}
    need(trees[3][0]==media, 'REPLAY')
    def totals(entries):
        sizes = [v[0] for v in entries.values() if v is not None]
        return len(sizes),sum(sizes)
    counts = [totals(v[0]) for v in trees]
    need(counts[0]==counts[1]==COUNTS[:2] and counts[2]==COUNTS[2:4] and counts[3][0]==COUNTS[4], 'COUNT')
    return dict(files=sum(c for c,_ in counts),bytes=sum(n for _,n in counts))


def _states():
    units = ['atstudio.service','nginx.service','atstudio-restricted-mail.service',
             'atstudio-b2-db.service','atstudio-db.service','atstudio-operator-mail.service',
             'atstudio-b2-mid-db.service','atstudio-b2-replay-db.service']
    states = []
    for i,unit in enumerate(units):
        cmd = ['/usr/bin/systemctl','show','--all','--property=ActiveState,MainPID,InvocationID,SubState,NeedDaemonReload',unit]
        raw = subprocess.run(cmd,env=dict(PATH='/usr/bin:/bin',LANG='C.UTF-8'),timeout=8,
                             stdin=subprocess.DEVNULL,capture_output=True,check=True).stdout.decode()
        s = dict(k.split('=',1) for k in raw.splitlines())
        need(s['NeedDaemonReload']=='no', 'UNIT_RELOAD')
        need((s['ActiveState']=='active' and s['SubState']=='running' and int(s['MainPID'])>1
              and re.fullmatch('[0-9a-f]{32}',s['InvocationID'])) if i<6 else
             (s['ActiveState']=='inactive' and s['SubState']=='dead' and s['MainPID']=='0'), 'UNIT_STATE')
        states.append(s)
    return states


def _unused(trees):
    # Inspect references only. Never read process memory, cmdline, environment or open files.
    inodes = [v[:2] for _,_,ids in trees for v in ids.values()]
    wanted = set(inodes)
    need(len(inodes)==len(wanted), 'ALIASED')
    for task in Path('/proc').glob('[0-9]*'):
        try:
            refs = [task/'cwd',task/'root',task/'exe',*(task/'fd').iterdir()]
            for ref in refs:
                try:
                    st = ref.stat()
                except (FileNotFoundError,ProcessLookupError):
                    continue
                need((st.st_dev,st.st_ino) not in wanted, 'OPEN_REFERENCE')
            with (task/'maps').open('rb') as maps:
                for line in maps:
                    fields = line.split(None,5)
                    if fields[4]!=b'0':
                        major,minor = fields[3].split(b':')
                        need((os.makedev(int(major,16),int(minor,16)),int(fields[4])) not in wanted, 'MAPPED')
        except (FileNotFoundError,ProcessLookupError):
            continue


def _remove(parent,name,ids,mount,children,key=''):
    # Every unlink is relative to a held parent and tied to a fully inventoried inode.
    st = os.stat(name,dir_fd=parent,follow_symlinks=False)
    need(_key(st)==ids[key], 'BEFORE_REMOVE')
    if not stat.S_ISDIR(st.st_mode):
        os.unlink(name,dir_fd=parent)
        return
    fd = os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent)
    try:
        need(_mount(fd)==mount and _key(os.fstat(fd))==ids[key], 'REMOVE_ALIAS')
        names = children.get(key,set())
        need(set(os.listdir(fd))==names, 'UNLISTED')
        for child in sorted(names):
            _remove(fd,child,ids,mount,children,(key+'/' if key else '')+child)
        os.fsync(fd)
        need(not os.listdir(fd) and os.path.samestat(st,os.stat(name,dir_fd=parent,follow_symlinks=False)),
             'BEFORE_RMDIR')
    finally:
        os.close(fd)
    os.rmdir(name,dir_fd=parent)


def _save(path,result):
    raw = canonical(result)
    with path.open('xb') as f:
        need(f.write(raw)==len(raw), 'MARKER')
        f.flush()
        os.fsync(f.fileno())
    _sync(path.parent)


def _sync(path):
    fd = _dir(path)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _same(path,ids,idx,mount,moved=False):
    after = _scan(path,idx==3,mount,False)[2]
    if moved:
        # Exclusive rename changes just the ctime of the top-level directory.
        need(ids[''][:-1]==after[''][:-1], 'MOVED')
        ids = dict(ids)
        ids[''] = after['']
    need(ids==after, 'DRIFT')
    return after


def _retire(trees,mount,guard,plan):
    CLAIM.mkdir(mode=0o700)
    _sync(CLAIM.parent)
    _trusted(CLAIM)
    _save(CLAIM/'claim.json',plan)
    pins = []
    for i,root in enumerate(TARGETS):
        dest = CLAIM/str(i)
        need(not os.path.lexists(dest) and trees[i][2]['']==_key(root.lstat()), 'SWAP')
        os.rename(root,dest)
        _sync(root.parent)
        _sync(CLAIM)
        pins.append(_same(dest,trees[i][2],i,mount,True))
    guard()
    _unused(trees)
    parent = _dir(CLAIM)
    try:
        need(_mount(parent)==mount, 'STAGING')
        for i,ids in enumerate(pins):
            _same(CLAIM/str(i),ids,i,mount)
            children = {}
            for key in ids:
                if key:
                    folder,_,leaf = key.rpartition('/')
                    children.setdefault(folder,set()).add(leaf)
            _remove(parent,str(i),ids,mount,children)
            os.fsync(parent)
            _save(CLAIM/('done-'+str(i)),dict(files=sum(stat.S_ISREG(v[2]) for v in ids.values())))
    finally:
        os.close(parent)
    need(not any(os.path.lexists(p) for p in TARGETS), 'REAPPEARED')
    guard()
    _save(CLAIM/'complete.json',plan)


def _transaction(anchor,inventory,execute,held):
    need(not os.path.lexists(CLAIM), 'CLAIMED')
    for parent in (WORK,REPLAY.parent,CLAIM.parent):
        _trusted(parent)
    fd = _dir(CLAIM.parent)
    try:
        mount = _mount(fd)
    finally:
        os.close(fd)
    units = _states()
    proof = _proof(anchor)
    etags = _remote(proof,inventory)
    trees = [_scan(root,i==3,mount,True) for i,root in enumerate(TARGETS)]
    totals = _validate(proof,etags,trees)

    def guard():
        need(os.path.samestat(held,LOCK.lstat()) and _states()==units and _proof(anchor)==proof
             and _remote(proof,inventory)==etags, 'BOUNDARY')
    guard()
    _unused(trees)
    for i,root in enumerate(TARGETS):
        _same(root,trees[i][2],i,mount)
    if execute:
        _retire(trees,mount,guard,dict(receipt=anchor,**totals))
    return dict(stage='retired' if execute else 'verified',**totals)


def main(anchor,inventory,execute=False):
    """Caller supplies an independent WI071 digest and fresh, read-only (bucket, listing) callback."""
    import fcntl
    import resource
    need(sys.platform=='linux' and sys.flags.isolated and sys.flags.dont_write_bytecode
         and not sys.flags.optimize and os.getuid()==os.geteuid()==0
         and callable(inventory) and type(execute) is bool, 'RUNTIME')
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    os.umask(0o077)
    _trusted(LOCK.parent)
    with os.fdopen(os.open(LOCK,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as lock:
        held = os.fstat(lock.fileno())
        need(stat.S_ISREG(held.st_mode) and held.st_uid==0 and held.st_nlink==1
             and not held.st_mode&0o077 and os.path.samestat(held,LOCK.lstat()), 'LOCK')
        fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        return _transaction(anchor,inventory,execute,held)
