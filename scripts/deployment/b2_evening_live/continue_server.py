"""WI019. Extend the installed WI080 worker and timer by one evening only."""
import datetime as dt
import hashlib
import hmac
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace


ROOT = Path('/usr/local/lib/atstudio-b2-evening')
LOCK = Path('/run/atstudio-operations/operations.lock')
SAVED = ROOT/'previous-20261223'
SERVER = 'd6f2494f3c0ae1937dcaaca2bc5a00f7b589443c5eed46e97882a42178557943'
WORKER = 'eb98c24c2a219a2ec557ff2027888087f217c2b9e9e0de2925c0237f14815ef2'
COMMISSION = '452b36d6655df5277384a984aad59334421da41ff11a76a8af3e61d24e7e0881'
SERVICE = 'dd0d11949a9af9f7cc32b879fb3b5f05f8c344abc24f5fd1ea96f549b30dafaf'
TIMER = '16006bc8d6b58700889163e25c87618924139830e2fe5f10d84ce6faaf2f313a'
OLD = tuple(f'2026-12-{i}' for i in range(13, 20))
DAY = '2026-12-23'
DAYS = OLD + (DAY,)
KST = dt.timezone(dt.timedelta(hours=9))
WHEN = dt.datetime(2026, 12, 23, 23, tzinfo=KST)
SIZES = dict(zip((*OLD[:3], OLD[-1]), (1205203, 1661419, 1661262, 1659434)))


class Hold(Exception):
    pass


def need(ok, code):
    if not ok:
        raise Hold(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def window(now):
    need(now.date() == WHEN.date() and now < WHEN - dt.timedelta(minutes=10), 'WINDOW')


def trusted(path):
    for item in (*reversed(path.parents), path):
        s = item.lstat()
        need(stat.S_ISDIR(s.st_mode) and s.st_uid == 0 and not s.st_mode & 0o022, 'PARENT')


def read(path):
    trusted(path.parent)
    s = path.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and s.st_nlink == 1
         and stat.S_IMODE(s.st_mode) == 0o400 and 0 < s.st_size <= 2097152, 'FILE')
    return path.read_bytes()


def worker_bytes(raw):
    need(sha(raw) == WORKER, 'WORKER')
    line = b'DAYS = tuple((FIRST+dt.timedelta(days=i)).isoformat() for i in range(7))'
    need(raw.count(line) == 1, 'CALENDAR')
    updated = raw.replace(line, line + b" + ('2026-12-23',)")
    compile(updated, 'server_worker.py', 'exec')
    return updated


def plan(s, old, files):
    """Rebuild both versions from the exact pre-update image, including on interrupted rollback."""
    worker, timer = ROOT/'server_worker.py', s.UNIT/s.TIMER
    changed = worker_bytes(old[worker])
    need(sha(old[s.COMMISSION]) == COMMISSION and sha(old[timer]) == TIMER
         and sha(read(s.UNIT/s.SERVICE)) == SERVICE, 'BASELINE')
    record = json.loads(old[s.COMMISSION])
    original = s.units(SimpleNamespace(DAYS=OLD), record)
    extended = s.units(SimpleNamespace(DAYS=DAYS), record)
    need(record['files'] == s.identity(files | {worker.name: old[worker]})
         and record['units'] == s.identity(original) and old[timer] == original[s.TIMER]
         and read(s.UNIT/s.SERVICE) == original[s.SERVICE] == extended[s.SERVICE], 'PINS')
    record['files'][worker.name] = sha(changed)
    record['units'] = s.identity(extended)
    encoded = json.dumps(record, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    return {worker: changed, timer: extended[s.TIMER], s.COMMISSION: encoded}


def history(w, record):
    auth = w.authority()
    need(record['auth'] == sha(w.encode(auth)), 'AUTH')
    for kind, expected in [('days', SIZES), ('tickets', SIZES), ('receipts', OLD)]:
        suffix = '' if kind == 'days' else '.json'
        need({f.name for f in (w.STATE/kind).iterdir()} == {d+suffix for d in expected}, 'DATES')
    for day in OLD:
        receipt = w.p.canonical(w.rootread(w.frame(day, 'receipt'), 2048))
        data = receipt['data']
        mac = hmac.digest(bytes.fromhex(auth['receipt']), w.encode(data), 'sha256').hex()
        need(hmac.compare_digest(mac, receipt['mac']) and data['day'] == day
             and data['kind'] == 'receipt' and data['policy'] == w.POLICY
             and data['bytes'] == SIZES.get(day, 0), 'RECEIPT')
        if day not in SIZES:
            need(data['outcome'] == 'FAIL' and data['point'] == data['ticket'] == w.ZERO, 'FAILURE')
            continue
        folder = w.STATE/'days'/day
        ticket = sha(w.rootread(w.frame(day, 'ticket'), 2048))
        proof = w.p.canonical(w.rootread(folder/'pending.json', 8388608))
        done = w.p.canonical(w.rootread(folder/'done.json'))
        need(data['outcome'] == 'OK' and data['point'] == done['point']
             and data['ticket'] == proof['ticket'] == ticket and proof['day'] == day
             and proof['head'] == data['head'] and proof['history'] == done['history']
             and w.p.canonical(w.rootread(folder/'claim.json')) == dict(day=day, ticket=ticket), 'POINT')
    need(w.checkpoint(record, DAY) == done, 'CHECKPOINT')


def schedule(s, armed):
    for unit in (s.SERVICE, s.TIMER):
        props = s.ctl('show', '-p', 'LoadState,ActiveState,FragmentPath,DropInPaths,NeedDaemonReload', unit)
        fields = dict(row.split('=', 1) for row in props.splitlines())
        need(fields['LoadState'] == 'loaded' and fields['FragmentPath'] == str(s.UNIT/unit)
             and not fields.get('DropInPaths') and fields['NeedDaemonReload'] == 'no'
             and fields['ActiveState'] == ('inactive' if unit == s.SERVICE else 'active'), 'UNIT')
    need(s.ctl('is-enabled', s.TIMER) == 'enabled', 'ENABLED')
    # D-Bus reports microseconds since the epoch independent of host locale or timezone.
    value = subprocess.check_output(['/usr/bin/busctl', 'get-property', 'org.freedesktop.systemd1',
        '/org/freedesktop/systemd1/unit/atstudio_2db2_2devening_2etimer',
        'org.freedesktop.systemd1.Timer', 'NextElapseUSecRealtime'], timeout=8, stderr=subprocess.DEVNULL)
    expected = int(WHEN.timestamp()) * 1000000 if armed else (1 << 64) - 1
    need(value.split() == [b't', str(expected).encode()], 'NEXT')


def sync(folder):
    fd = os.open(folder, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace(s, path, before, after):
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        stage = Path(temp)/path.name
        s.exclusive(stage, after)
        need(read(path) == before, 'DRIFT')
        os.replace(stage, path)
        sync(path.parent)
        need(read(path) == after, 'READBACK')


def switch(s, before, after, armed):
    window(dt.datetime.now(KST))
    need(s.ctl('show', '--value', '-p', 'ActiveState', s.SERVICE) == 'inactive', 'RUNNING')
    s.ctl('stop', s.TIMER)
    need(s.ctl('show', '--value', '-p', 'ActiveState', s.TIMER) == 'inactive', 'STOP')
    for path, raw in after.items():
        if before[path] != raw:
            replace(s, path, before[path], raw)
    need(all(read(path) == raw for path, raw in after.items()), 'SWAP')
    s.ctl('daemon-reload')
    window(dt.datetime.now(KST))
    s.ctl('start', s.TIMER)
    schedule(s, armed)


def run(s, mode):
    paths = (ROOT/'server_worker.py', s.UNIT/s.TIMER, s.COMMISSION)
    current = {path: read(path) for path in paths}
    old = current if mode in ('check', 'apply') else {p: read(SAVED/p.name) for p in paths}
    new = plan(s, old, s.material(ROOT))
    need(all(current[p] in (old[p], new[p]) for p in paths), 'DRIFT')
    if mode == 'rollback':
        switch(s, current, old, False)
        return
    armed = mode == 'verify'
    need(current == (new if armed else old), 'VERSION')
    schedule(s, armed)
    w = s.worker(ROOT)
    record = w.p.canonical(current[s.COMMISSION])
    need(w.DAYS == (DAYS if armed else OLD) and w.CAP == 12000000000 and w.LOCK == LOCK, 'POLICY')
    history(w, record)
    w.source()
    need(w.p.inspect(w.backup.JAR, lambda: None)[1] == w.p.APP, 'APP')
    need(w.routes(w.loadcfg()) == record['ips'], 'IP_DRIFT')
    if mode != 'apply':
        return
    SAVED.mkdir(mode=0o700)
    sync(ROOT)
    for path, raw in old.items():
        s.exclusive(SAVED/path.name, raw)
        need(read(SAVED/path.name) == raw, 'BACKUP')
    try:
        switch(s, old, new, True)
    except BaseException:
        # The operator must reconcile any unexpected bytes or active worker before recovery.
        actual = {p: read(p) for p in paths}
        need(all(actual[p] in (old[p], new[p]) for p in paths), 'UNKNOWN_STATE')
        switch(s, actual, old, False)
        raise Hold('REVERTED') from None


def main():
    need(sys.platform == 'linux' and sys.flags.isolated and sys.flags.no_site and not sys.flags.optimize
         and sys.flags.dont_write_bytecode and os.getuid() == os.geteuid() == 0, 'MODE')
    import fcntl
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.umask(0o077)
    need(len(sys.argv) == 2 and sys.argv[1] in ('check', 'apply', 'verify', 'rollback'), 'CLI')
    window(dt.datetime.now(KST))
    need(sha(read(ROOT/'server.py')) == SERVER, 'SERVER')
    trusted(LOCK.parent)
    with os.fdopen(os.open(LOCK, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        need(os.path.samestat(os.fstat(lock.fileno()), LOCK.lstat()), 'LOCK')
        sys.path.insert(0, str(ROOT))
        import server
        need(Path(server.__file__) == ROOT/'server.py', 'MODULE')
        run(server, sys.argv[1])
    print('WI019 OK', sys.argv[1], '2026-12-23 23:00 KST' if sys.argv[1] in ('apply', 'verify') else 'no next')


if __name__ == '__main__':
    try:
        main()
    except BaseException as error:
        import traceback
        frames = traceback.extract_tb(error.__traceback__)
        print('WI019 HOLD', str(error) if isinstance(error, Hold) else type(error).__name__,
              ' '.join(f'{Path(t.filename).name}:{t.lineno}' for t in frames[-5:]), file=sys.stderr)
        sys.exit(78)
