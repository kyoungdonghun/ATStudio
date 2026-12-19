"""WI013, B2 supervised recovery. Feed with a MODE assignment via isolated stdin."""
import datetime as dt
import hashlib
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import tempfile
import traceback


SYSTEM = Path('/etc/systemd/system')
LOCK = Path('/run/atstudio-operations/operations.lock')
SITE = Path('/etc/atstudio/nginx/active-site.conf')
SITE_SHA = '4ed39c4c3f3892a144a7a9b009edf4d2d1a87c31d4156242c3d8440e7d512c61'
APP, DB, EDGE = 'atstudio.service', 'atstudio-b2-db.service', 'nginx.service'
TIMER = 'atstudio-b2-evening.timer'
WORKER = 'atstudio-b2-evening.service'
NAME = '95-atstudio-recovery.conf'
BASE = {
    DB: {SYSTEM/DB: 'b27f362830fd18e1bc689742c98d9c52c0e578f965343e0032994d58f4f7a3b6'},
    APP: {
        SYSTEM/APP: '399164197d8884bc93fcb8db17f3f233e704c8422c553d7656e99a8f6763e792',
        SYSTEM/(APP+'.d')/'85-wi111.conf': '09f2185d652fa637c52de2c6da5d4a61b4fc3e9ff50cf1cdbd397cf3a8ef4ab2',
    },
    EDGE: {
        Path('/usr/lib/systemd/system')/EDGE: '6c759c229d4dacf65c1f98c1733646f8b979d3e75e13a98bfbcfe26f8a2f793c',
        SYSTEM/(EDGE+'.d')/'90-atstudio-quarantine.conf': 'cecaa38ef49f92518e6c5a776cedc7c03cecb54764afd1455b8a404f13161b93',
        SYSTEM/(EDGE+'.d')/'99-atstudio-listening.conf': '84dd13645e56f4bbcafe05fc63f1b42ace6e081799f638e0296d1dff1a32fd92',
    },
}
RULES = b"""[Unit]
StartLimitIntervalSec=180s
StartLimitBurst=4
[Service]
Restart=on-failure
RestartSec=5s
RestartMode=direct
"""
TARGET = {n: SYSTEM/(n+'.d')/NAME for n in BASE}
FILES = {path: RULES + (b'RestartPreventExitStatus=78\n' if n == APP else b'')
         for n, path in TARGET.items()}


def need(ok, code):
    if not ok:
        raise RuntimeError(code)


def directory(path):
    for part in (path, *path.parents):
        s = part.lstat()
        need(stat.S_ISDIR(s.st_mode) and s.st_uid == 0 and not s.st_mode & 0o022
             and not any(x.startswith('system.posix_acl') for x in os.listxattr(part)), 'DIR')


def read(path):
    directory(path.parent)
    s = path.lstat()
    need(stat.S_ISREG(s.st_mode) and not s.st_mode & 0o022 and s.st_uid == 0
         and s.st_nlink == 1 and 0 < s.st_size < 1024**2, 'FILE')
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
        need(os.path.samestat(s, os.fstat(stream.fileno())), 'INODE')
        raw = stream.read(s.st_size)
    need(s.st_ctime_ns == path.lstat().st_ctime_ns and len(raw) == s.st_size, 'DRIFT')
    return raw


def sync(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def ctl(*args):
    proc = subprocess.run(['/usr/bin/systemctl', *args], timeout=35, capture_output=True,
                          stdin=subprocess.DEVNULL, env={'LANG': 'C', 'PATH': '/usr/sbin:/usr/bin:/bin'})
    need(proc.returncode == 0, 'SYSTEMCTL')
    return proc.stdout.decode().strip()


def clean_manager():
    states = ctl('show', '--value', '--all', '-p', 'NeedDaemonReload', '*').split()
    need(states and set(states) == {'no'}, 'PENDING_RELOAD')


def show(unit, extra):
    keys = ('ActiveState,SubState,NeedDaemonReload,FragmentPath,DropInPaths,InvocationID,'
            'Job,UnitFileState,LoadState,' + extra)
    fields = dict(line.split('=', 1) for line in ctl('show', '--all', '-p', keys, unit).splitlines())
    need(fields['LoadState'] == 'loaded' and fields['NeedDaemonReload'] == 'no'
         and fields['Job'] == '', 'UNIT_PENDING')
    return fields


def backup():
    timer = show(TIMER, 'NextElapseUSecRealtime,LastTriggerUSec,Persistent')
    worker = show(WORKER, 'MainPID,ControlPID,RefuseManualStart,Result,ExecMainStatus,ExecMainExitTimestamp')
    for name, fields in ((TIMER, timer), (WORKER, worker)):
        need(fields['FragmentPath'] == str(SYSTEM/name) and not fields['DropInPaths'], 'BACKUP_UNIT')
    need(timer['ActiveState'] == 'active' and timer['SubState'] == 'waiting'
         and timer['UnitFileState'] == 'enabled' and timer['Persistent'] == 'no'
         and timer['NextElapseUSecRealtime'] == 'Sat 2026-12-19 23:00:00 KST'
         and re.fullmatch('[0-9a-f]{32}', timer['InvocationID']), 'TIMER')
    need(worker['MainPID'] == worker['ControlPID'] == '0' and worker['RefuseManualStart'] == 'yes'
         and ((worker['ActiveState'], worker['SubState']) == ('inactive', 'dead')
              or (worker['ActiveState'] == worker['SubState'] == 'failed'
                  and worker['Result'] == 'exit-code' and worker['ExecMainStatus'] == '78'
                  and worker['ExecMainExitTimestamp'] == 'Fri 2026-12-18 23:00:00 KST')), 'WORKER')
    return timer, worker, read(SYSTEM/TIMER), read(SYSTEM/WORKER)


def files(enabled):
    for n, pins in BASE.items():
        for path, sha in pins.items():
            need(hashlib.sha256(read(path)).hexdigest() == sha, 'FRAGMENT')
        target = TARGET[n]
        if os.path.lexists(target.parent):
            directory(target.parent)
            expect = set(list(pins)[1:])
            if enabled:
                expect.add(target)
            need(set(target.parent.glob('*.conf')) == expect, 'DROPINS')
        need(os.path.lexists(target) == enabled, 'PRESENCE')
        if enabled:
            need(read(target) == FILES[target] and stat.S_IMODE(target.stat().st_mode) == 0o600, 'POLICY')
    need(hashlib.sha256(read(SITE)).hexdigest() == SITE_SHA, 'SITE')


def service(n, enabled):
    info = show(n, 'MainPID,NRestarts,Restart,RestartMode,RestartUSec,StartLimitBurst,'
                'StartLimitIntervalUSec,RestartPreventExitStatus,StartLimitAction,FailureAction,Requires')
    expect = set(list(BASE[n])[1:])
    if enabled:
        expect.add(TARGET[n])
    need(info['FragmentPath'] == str(next(iter(BASE[n])))
         and set(map(Path, info['DropInPaths'].split())) == expect, 'LOADED_PATHS')
    need(info['ActiveState'] == 'active' and info['SubState'] == 'running'
         and int(info['MainPID']) > 1 and re.fullmatch('[0-9a-f]{32}', info['InvocationID'])
         and info['StartLimitAction'] == info['FailureAction'] == 'none'
         and (n != APP or DB in info['Requires'].split()), 'HEALTH')
    need(info['Restart'] == ('on-failure' if enabled else 'no')
         and info['RestartMode'] == ('direct' if enabled else 'normal')
         and info['StartLimitBurst'] == ('4' if enabled else '5')
         and info['StartLimitIntervalUSec'] in (('3min', '180s') if enabled else ('10s',))
         and (not enabled or info['RestartUSec'] == '5s'), 'RESTART')
    need(info['RestartPreventExitStatus'].strip() == ('78' if enabled and n == APP else ''), 'EXIT_STATUS')
    return tuple(info[k] for k in ('MainPID', 'InvocationID', 'NRestarts', 'UnitFileState'))


def snapshot(enabled, held):
    need(os.path.samestat(LOCK.lstat(), held), 'LOCK_DRIFT')
    files(enabled)
    result = backup(), {n: service(n, enabled) for n in BASE}
    clean_manager()
    return result


def publish(path, data, changed):
    handle = tempfile.NamedTemporaryFile(dir=path.parent, prefix='.wi013-', delete=False)
    tmp = Path(handle.name)
    try:
        with handle as f:
            need(f.write(data) == len(data), 'WRITE')
            f.flush()
            os.fchmod(f.fileno(), 0o600)
            os.fsync(f.fileno())
        os.link(tmp, path)
        changed.append(path)
    finally:
        tmp.unlink()
    sync(path.parent)


def change(path, enabled, changed):
    if enabled:
        publish(path, FILES[path], changed)
    else:
        need(read(path) == FILES[path], 'UNDO_TARGET')
        path.unlink()
        changed.append(path)
        sync(path.parent)


def transaction(enabled, initial, held):
    changed = []
    created = []
    try:
        for path in FILES:
            if enabled and not os.path.lexists(path.parent):
                path.parent.mkdir(mode=0o755)
                created.append(path.parent)
                sync(path.parent.parent)
            directory(path.parent)
            change(path, enabled, changed)
        files(enabled)
        need(backup() == initial[0], 'TIMER_DRIFT')
        ctl('daemon-reload')
        need(snapshot(enabled, held) == initial, 'IDENTITY')
    except BaseException:
        print('WI013 RECONCILE', len(changed), flush=True)
        for path in reversed(changed):
            change(path, not enabled, [])
        for folder in created:
            folder.rmdir()
            sync(folder.parent)
        if changed:
            ctl('daemon-reload')
        need(snapshot(not enabled, held) == initial, 'RESTORE')
        print('WI013 RESTORED', flush=True)
        raise


def run(mode):
    import fcntl
    import resource
    need(mode in ('CHECK', 'APPLY', 'UNDO', 'STATUS') and sys.platform == 'linux'
         and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
         and __debug__ and os.getuid() == os.geteuid() == 0, 'HOST')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.umask(0o022)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    need(now.date() == dt.date(2026, 12, 19) and now.hour < 22, 'WINDOW')
    need(ctl('--version').startswith('systemd 255 '), 'SYSTEMD')
    directory(LOCK.parent)
    with os.fdopen(os.open(LOCK, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as lock:
        held = os.fstat(lock.fileno())
        need(stat.S_ISREG(held.st_mode) and held.st_uid == 0 and held.st_nlink == 1
             and not held.st_mode & 0o077, 'LOCK')
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        before = os.path.lexists(TARGET[APP])
        initial = snapshot(before, held)
        if mode in ('APPLY', 'UNDO'):
            need((mode == 'APPLY') != before, 'ALREADY_SET')
            transaction(not before, initial, held)
            before = not before
    print('WI013', mode, 'ON' if before else 'OFF', 'ACTIVE=3 TIMER=23KST PASS', flush=True)


if __name__ == '__main__':
    try:
        run(MODE)
    except BaseException as exc:
        code = str(exc) if re.fullmatch('[A-Z_]{2,48}', str(exc)) else type(exc).__name__
        print('WI013 HOLD', code, getattr(exc, 'errno', None),
              [s.lineno for s in traceback.extract_tb(exc.__traceback__)][-6:], flush=True)
        sys.exit(1)
