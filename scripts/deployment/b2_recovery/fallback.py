"""WI014. Prepend MODE = 'CHECK' / 'APPLY' / 'STATUS' / 'UNDO' and pipe to
root python3 -I -S -B - on the pinned host. Never switch the live site here.

The old WI130 renderer predates the monitor ACL change. Regenerate from the
reviewed active site instead. Re-pin after any subsequent approved ACL or
release change. Never use wi130-exchange as an alternate download policy.
"""
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

SITE = Path('/etc/atstudio/nginx/active-site.conf')
HELD = SITE.with_name('active-site.conf.wi130-held')
TEST = SITE.with_name('nginx.conf.wi130-held-test')
HTTP = SITE.with_name('nginx.conf')
PROXY = SITE.with_name('proxy.conf')
UNDO_SLOT = SITE.parent.parent / '.wi014-undo'
LOCK = Path('/run/atstudio-operations/operations.lock')
RELEASES = Path('/opt/atstudio/releases')
CUR = RELEASES / '20261213-b2-wi130-ui/frontend'
OLD = RELEASES / '20261213-b2-wi112-ui/frontend'
CURRENT_UI = '204c13f69c077a76297f729a417924df1496bed738d478916847a35526a860d4'
PRIOR_UI = '7547c506ce05b4f0b213e5637f2dd88136f21c404e57c36be056e3ce0d15e499'
ACTIVE = '4ed39c4c3f3892a144a7a9b009edf4d2d1a87c31d4156242c3d8440e7d512c61'
STALE = 'bcefb2e258e29f84e951b8821784843d9bbdff72b2a18e18b366c06e5efbb107'
TARGET = 'df2880d5246f3fc8c3b5cbcde0d387f95b56e9a1897baf5ce151f37cbc7ea5a0'
MAIN = 'ce8c9132b1521ea69514f98d02747611acf4118d00ff80531722cdd216f5f80b'
BACK_TEST = '9fceb9e1d02fd4ba751eee25dc519d98a22f914acfee210b3c63dfab9b86561c'
PX = '5a26ccbb7453119c5acc867f1bb905121e015c586d2dc13d34f2fa3bba07eb1a'
HOLD = (b'    location ~ "^/api/tracks/[1-9][0-9]*/download$" {\n'
        b'        limit_except GET { deny all; }\n'
        b'        if ($request_method = HEAD) { return 405; }\n'
        b'        return 403;\n    }\n')


class Stop(Exception):
    pass


def need(ok, code):
    if not ok:
        raise Stop(code)


def sha(value):
    return hashlib.sha256(value).hexdigest()


def trusted(path):
    for p in (path, *path.parents):
        st = p.lstat()
        need(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o022 and
             not any(x.startswith('system.posix_acl') for x in os.listxattr(p, follow_symlinks=False)), 'DIR')


def read(path, private=False, limit=1024*1024):
    trusted(path.parent)
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == 0 and not st.st_mode & 0o022
         and 0 < st.st_size <= limit and (not private or stat.S_IMODE(st.st_mode) == 0o600)
         and not any(x.startswith('system.posix_acl') for x in os.listxattr(path, follow_symlinks=False)), 'FILE')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as f:
        need(os.path.samestat(st, os.fstat(f.fileno())), 'ALIAS')
        data = f.read(limit+1)
        end = path.lstat()
        need(len(data) == st.st_size and os.path.samestat(st, end) and st.st_ctime_ns == end.st_ctime_ns, 'RACE')
    return data


def verify_tree(root, pin):
    trusted(root / 'assets')
    need({f.name for f in root.iterdir()} == {'assets', 'index.html'}, 'UI_LAYOUT')
    names = ['index.html']
    for f in (root / 'assets').iterdir():
        need(re.fullmatch(r'[a-zA-Z0-9._-]+\.(js|css)', f.name), 'UI_NAME')
        names.append('assets/' + f.name)
    rows = ''.join(f'{sha(read(root / k, limit=4*1024**2))}  {k}\n' for k in sorted(names))
    need(sha(rows.encode()) == pin, 'UI_DIGEST')


def rootline(root):
    return b'root ' + bytes(root) + b';'


def candidate(active):
    need(sha(active) == ACTIVE and active.count(HOLD) == 1, 'ACTIVE_PIN')
    live, prior = rootline(CUR), rootline(OLD)
    need(active.count(live) == 1 and prior not in active, 'ROOT')
    result = active.replace(live, prior)
    need(sha(result) == TARGET and result.replace(prior, live) == active, 'TARGET_PIN')
    return result


def stale_check(previous, target):
    need(sha(previous) == STALE, 'STALE_PIN')
    mask = lambda raw: re.sub(rb'allow [0-9.]+;', b'allow X;', raw)
    need(mask(previous) == mask(target) and
         sum(a != b for a, b in zip(previous.splitlines(), target.splitlines())) == 18, 'ACL_DRIFT')


def env_run(args, code, pass_fds=()):
    p = subprocess.run(args, timeout=12, stdin=subprocess.DEVNULL, capture_output=True, pass_fds=pass_fds,
                       env={'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LANG': 'C', 'SYSTEMD_COLORS': '0'})
    need(p.returncode == 0 and len(p.stdout) < 65536, code)
    return p.stdout


def nginx(path, code, fds=()):
    env_run(['/usr/sbin/nginx', '-t', '-q', '-c', str(path)], code, fds)


def include(path):
    return b'include ' + bytes(path) + b';'


def preflight(template, target):
    # Candidate syntax check before any persistent file change. No address is
    # printed, stored locally or passed on a command line.
    import fcntl
    def sealed(raw, fds):
        fd = os.memfd_create('wi014', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        fds.append(fd)
        os.fchmod(fd, 0o600)
        need(os.write(fd, raw) == len(raw), 'SHORT')
        os.lseek(fd, 0, os.SEEK_SET)
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, fcntl.F_SEAL_SEAL | fcntl.F_SEAL_WRITE |
                    fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_GROW)
        return Path('/proc/self/fd') / str(fd)
    fds = []
    try:
        site = sealed(target, fds)
        test = sealed(template.replace(include(SITE), include(site)), fds)
        nginx(test, 'CANDIDATE_SYNTAX', tuple(fds))
    finally:
        for fd in fds:
            os.close(fd)


def state():
    keys = 'ActiveState,MainPID,InvocationID,NeedDaemonReload,NextElapseUSecRealtime'
    values = []
    for name in ['nginx', 'atstudio', 'atstudio-b2-db', 'atstudio-b2-evening.timer']:
        data = env_run(['/usr/bin/systemctl', 'show', '--all', '-p', keys, name], 'SYSTEMCTL')
        props = dict(line.split('=', 1) for line in data.decode().splitlines())
        need(props['ActiveState'] == 'active' and props['NeedDaemonReload'] == 'no' and
             re.fullmatch('[a-f0-9]{32}', props['InvocationID']), 'UNIT')
        if name.endswith('.timer'):
            need('2026-12-19 23:00:00 KST' in props['NextElapseUSecRealtime'], 'TIMER')
        else:
            need(int(props['MainPID']) > 1, 'PROCESS')
        values.append(props)
    return values


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def exchange():
    import ctypes
    need(ctypes.CDLL(None, use_errno=True).renameat2(-100, os.fsencode(HELD), -100,
                                                    os.fsencode(UNDO_SLOT), 2) == 0, 'EXCHANGE')


def pair():
    saved = read(UNDO_SLOT, private=True) if os.path.lexists(UNDO_SLOT) else None
    return read(HELD, private=True), saved


def guard(lock, units, template):
    need(os.path.samestat(lock, LOCK.lstat()) and state() == units and read(HTTP) == template and
         sha(read(PROXY)) == PX and sha(read(TEST)) == BACK_TEST and
         sha(read(SITE, private=True)) == ACTIVE, 'DRIFT')


def run(mode, lock):
    need(mode in ('CHECK', 'APPLY', 'STATUS', 'UNDO'), 'MODE')
    units = state()
    template = read(HTTP)
    need(sha(template) == MAIN and template.count(include(SITE)) == 1 and
         read(TEST) == template.replace(include(SITE), include(HELD)), 'DRIVER')
    target = candidate(read(SITE, private=True))
    guard(lock, units, template)
    verify_tree(CUR, CURRENT_UI)
    verify_tree(OLD, PRIOR_UI)
    held, saved = pair()
    if held == target:
        need(saved is not None, 'UNDO_MISSING')
        stale_check(saved, target)
    else:
        stale_check(held, target)
        need(saved in (None, target), 'SLOT_COLLISION')
    nginx(HTTP, 'LIVE_SYNTAX')
    nginx(TEST, 'HELD_SYNTAX')
    preflight(template, target)
    guard(lock, units, template)
    need(pair() == (held, saved), 'HELD_DRIFT')
    print('CHECKED UI_BOTH ACL18 DOWNLOAD_HOLD LIVE_HELD_CANDIDATE_SYNTAX', flush=True)
    if mode in ('CHECK', 'STATUS') or (mode == 'APPLY') == (held == target):
        print('READY' if held == target else 'STALE', 'UNCHANGED', flush=True)
        return
    if saved is None:
        need(mode == 'APPLY', 'NO_UNDO')
        with UNDO_SLOT.open('xb') as f:
            os.fchmod(f.fileno(), 0o600)
            need(f.write(target) == len(target), 'WRITE')
            f.flush()
            os.fsync(f.fileno())
        sync_dir(UNDO_SLOT.parent)
        saved = target
    guard(lock, units, template)
    need(pair() == (held, saved), 'STAGE_DRIFT')
    exchange()
    try:
        sync_dir(HELD.parent)
        sync_dir(UNDO_SLOT.parent)
        need(pair() == (saved, held), 'AFTER_SWAP')
        nginx(HTTP, 'LIVE_AFTER')
        nginx(TEST, 'HELD_AFTER')
        guard(lock, units, template)
        need(pair() == (saved, held), 'FINAL_DRIFT')
    except BaseException:
        need(pair() == (saved, held), 'CHECK_STATE')
        exchange()
        sync_dir(HELD.parent)
        sync_dir(UNDO_SLOT.parent)
        need(pair() == (held, saved), 'CHECK_RESTORE')
        print('RESTORED_INACTIVE_PAIR', flush=True)
        raise
    print('READY' if saved == target else 'STALE', 'HELD_ONLY', flush=True)


def entry(mode):
    import datetime
    import fcntl
    import resource
    import signal
    need(sys.platform == 'linux' and sys.flags.isolated and sys.flags.no_site and
         sys.flags.dont_write_bytecode and os.geteuid() == 0, 'HOST')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    os.umask(0o077)
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    if mode in ('APPLY', 'UNDO'):
        need(now.date().isoformat() == '2026-12-19' and now.hour < 22, 'WINDOW')
    trusted(LOCK.parent)
    with os.fdopen(os.open(LOCK, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as f:
        lock = os.fstat(f.fileno())
        need(stat.S_ISREG(lock.st_mode) and lock.st_uid == 0 and lock.st_nlink == 1
             and not lock.st_mode & 0o077, 'LOCK')
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(mode, lock)
    print('PASS', mode, flush=True)


if __name__ == '__main__':
    try:
        entry(globals().get('MODE', 'CHECK'))
    except BaseException as exc:
        print('HOLD', str(exc) if isinstance(exc, Stop) else type(exc).__name__, getattr(exc, 'errno', None))
        raise SystemExit(2)
