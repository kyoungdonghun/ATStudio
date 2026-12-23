"""WI021. One KST date on the existing WI083 listener. No nginx or unit writes.

Place this file and byte-pinned route.py in a private root directory.
Run python3 -I -S -B /absolute/path/continue_route.py check|apply|rollback.
Inspect check after a transport failure. Never replay a consumed exchange.
"""
import hashlib
import http.client
import os
from pathlib import Path
import socket
import stat
import sys
import types


HELPER = '2e67eced2450d31ab0c78069765e8fcf7bc149a487b852e78483e7feac54f660'
SITE = '4ed39c4c3f3892a144a7a9b009edf4d2d1a87c31d4156242c3d8440e7d512c61'
TARGET = 'e3785802e880beb5c4ba42391ad701653228679b9b76a1204ecefee71e5a77e5'
DAY = '2026-12-23'
QUERY = 'status?receipt=' + DAY


def load(raw, name):
    module = types.ModuleType(name)
    exec(compile(raw, name, 'exec'), module.__dict__)
    return module


def render(r, raw):
    r.need(r.sha(raw) == r.PIN, 'SOURCE')
    candidate = raw.replace(b'for i in range(7))', b"for i in range(7)) + ('2026-12-23',)")
    candidate = candidate.replace(
        b"NAMES = ('probe','status','ticket',*REPORTS)",
        b"QUERY = 'status?receipt=2026-12-23'\n"
        b"NAMES = ('probe','status','ticket',*(day+'.json' for day in DAYS[:-1]),QUERY)")
    candidate = candidate.replace(b'    return receipt(name,keys,now)', b"""    if name==QUERY:
        need('x-at-nonce' not in headers)
        if now<datetime.fromisoformat('2026-12-23T23:30:00+09:00').timestamp():
            return 204,b''
        name='2026-12-23.json'
    return receipt(name,keys,now)""")
    candidate = candidate.replace(b"201:'Created'", b"201:'Created',204:'No Content'")
    candidate = candidate.replace(b'    sys.stdout.buffer.write(headers.encode()+data)',
                                  b"    if code==204:\n"
                                  b"        headers='HTTP/1.0 204 No Content\\r\\nConnection: close\\r\\n\\r\\n'\n"
                                  b"    sys.stdout.buffer.write(headers.encode()+data)")
    r.need(r.sha(candidate) == TARGET, 'TARGET')
    api = load(candidate, 'wi021')
    original = load(raw, 'wi083')
    r.need(api.DAYS == original.DAYS + (DAY,) and api.NAMES == original.NAMES + (QUERY,)
           and api.REPORTS == {**original.REPORTS, DAY+'.json': DAY}, 'ROUTES')
    return candidate


def context(r):
    for path, pin in ((r.HTTP, r.NG), (r.PROXY, r.PX), (r.SITE, SITE)):
        r.need(r.sha(r.read(path)) == pin, 'NGINX')
    for path, body in r.units('www-data').items():
        instance = path.name.replace('@.service', '@wi021.service')
        show = r.ctl('show', instance, '--all', '-p', 'LoadState,FragmentPath,DropInPaths,NeedDaemonReload')
        r.need(r.read(path) == body and dict(line.split('=', 1) for line in show.splitlines()) ==
               dict(LoadState='loaded', FragmentPath=str(path), DropInPaths='', NeedDaemonReload='no'), 'UNIT')
    r.need(r.ctl('is-active', r.SOCKET) == 'active', 'LISTENER')
    return r.services()


def probe(r, raw, extended):
    """Socket GETs only. No ticket, no reply bodies or credentials in output."""
    api = load(raw, 'wi021_probe')
    keys = api.auth(api.private(r.STORE/'auth.json'))
    now = r.datetime.now(r.KST)
    if extended and now.date().isoformat() == DAY:
        r.local_probe(api, keys)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(8)
        sock.connect(r.SOCK)
        request = (f'GET {api.PREFIX}{QUERY} HTTP/1.0\r\nHost: atmusic.co.kr\r\nConnection: close\r\n'
                   f'Authorization: {api.credential(keys)}\r\n\r\n')
        sock.sendall(request.encode())
        with http.client.HTTPResponse(sock) as response:
            response.begin()
            expected = (403, b'')
            if extended:
                expected = ((204, b'') if now < r.datetime.fromisoformat(DAY+'T23:30:00+09:00')
                            else api.receipt(DAY+'.json', keys, now.timestamp()))
            r.need((response.status, response.read(4097)) == expected, 'GET')


def window(r):
    now = r.datetime.now(r.KST)
    r.need(now.date().isoformat() == DAY and (now.hour, now.minute) < (22, 51), 'WINDOW')
    for folder, name in (('tickets', DAY+'.json'), ('receipts', DAY+'.json'), ('days', DAY)):
        r.trusted(r.STORE/folder)
        r.need(not os.path.lexists(r.STORE/folder/name), 'USED')


def pair(r, live, slot):
    def read(path):
        data = r.read(path)
        info = path.lstat()
        r.need(info.st_gid == 0 and stat.S_IMODE(info.st_mode) == 0o400, 'MODE')
        return data
    return read(live), read(slot) if os.path.lexists(slot) else None


def exchange(r, live, slot, before):
    import ctypes
    r.need(pair(r, live, slot) == before, 'DRIFT')
    rename = ctypes.CDLL(None, use_errno=True).renameat2
    r.need(rename(-100, os.fsencode(live), -100, os.fsencode(slot), 2) == 0, 'EXCHANGE')
    r.sync(live.parent)
    r.need(pair(r, live, slot) == before[::-1], 'READBACK')


def run(r, mode, held):
    r.need(mode in ('check', 'apply', 'rollback'), 'MODE')
    live = r.CODE/'route_handler.py'
    slot = r.CODE/'route_handler.py.wi021-exchange'
    current, saved = pair(r, live, slot)
    original = current if r.sha(current) == r.PIN else saved
    r.need(original is not None, 'MISSING')
    candidate = render(r, original)
    states = {(original, None): 'original', (original, candidate): 'staged-or-reverted',
              (candidate, original): 'extended'}
    state = states.get((current, saved))
    r.need(state is not None, 'PAIR')
    baseline = context(r)
    if mode == 'check':
        probe(r, current, state == 'extended')
        return state
    if mode == 'apply':
        r.need(state == 'original', 'OCCUPIED')
        window(r)
        probe(r, original, False)
        r.write(slot, candidate, 0o400)
        saved = candidate
    else:
        r.need(state == 'extended', 'NO_CHANGE')
    r.need(context(r) == baseline and os.path.samestat(held, r.LOCK.lstat()), 'DRIFT')
    window(r)
    try:
        exchange(r, live, slot, (current, saved))
        probe(r, saved, mode == 'apply')
        r.need(context(r) == baseline and os.path.samestat(held, r.LOCK.lstat()), 'DRIFT')
    except BaseException:
        if mode == 'apply' and pair(r, live, slot) == (candidate, original):
            window(r)
            exchange(r, live, slot, (candidate, original))
            probe(r, original, False)
        raise
    return 'extended' if mode == 'apply' else 'reverted'


def main():
    import fcntl
    import resource
    if not (sys.platform == 'linux' and sys.flags.isolated and sys.flags.no_site
            and sys.flags.dont_write_bytecode and not sys.flags.optimize
            and os.getuid() == os.geteuid() == 0 and len(sys.argv) == 2):
        raise ValueError()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.umask(0o077)
    root = Path(__file__).absolute().parent
    helper = root/'route.py'
    raw = helper.read_bytes()
    if hashlib.sha256(raw).hexdigest() != HELPER:
        raise ValueError()
    r = load(raw, 'wi083_helper')
    r.need(r.read(helper) == raw and stat.S_IMODE(root.stat().st_mode) == 0o700, 'ROOT')
    r.trusted(r.LOCK.parent)
    with os.fdopen(os.open(r.LOCK, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as lock:
        held = os.fstat(lock.fileno())
        r.need(stat.S_ISREG(held.st_mode) and held.st_uid == 0 and held.st_nlink == 1
               and not held.st_mode & 0o077, 'LOCK')
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return run(r, sys.argv[1], held)


if __name__ == '__main__':
    try:
        print('WI021', main())
    except Exception as error:
        print('WI021 HOLD', str(error) if type(error).__name__ == 'Hold' else type(error).__name__)
        sys.exit(1)
