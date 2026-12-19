"""WI015: bounded systemd policy exercise on private, disposable units only."""
import datetime
import json
import os
import secrets
import signal
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path

UNITS = Path('/run/systemd/system')
CONF = '95-atstudio-recovery.conf'
BASE = ('[Unit]\nStartLimitIntervalSec=180s\nStartLimitBurst=4\n[Service]\n'
        'Restart=on-failure\nRestartSec=5s\nRestartMode=direct\n')
APP = BASE + 'RestartPreventExitStatus=78\n'
ENV = {'PATH': '/usr/sbin:/usr/bin:/bin', 'LANG': 'C', 'SYSTEMD_COLORS': '0'}
FIELDS = ('Id,LoadState,FragmentPath,DropInPaths,ActiveState,SubState,MainPID,ControlGroup,'
          'Restart,RestartMode,RestartUSec,StartLimitBurst,StartLimitIntervalUSec,'
          'InvocationID,NRestarts,Result,ExecMainStatus,RestartPreventExitStatus')
KINDS = ('db', 'app', 'edge', 'hold', 'flap')


def need(value, message):
    if not value:
        raise RuntimeError(message)


def text(kind, names, edge_conf):
    edge_dir = '/run/' + names['edge'][:-8]
    extra, typ, cmd = '', 'exec', '/usr/bin/sleep 145'
    if kind == 'app':
        extra = 'Requires={db}\nAfter={db}\n'.format(**names)
    elif kind == 'hold':
        cmd = '/usr/bin/python3 -I -S -B -c "raise SystemExit(78)"'
    elif kind == 'flap':
        cmd = '/usr/bin/python3 -I -S -B -c "import time; time.sleep(.25); raise SystemExit(1)"'
    elif kind == 'edge':
        typ = 'forking'
        cmd = ('/usr/sbin/nginx -e stderr -p ' + edge_dir + '/ -c ' + str(edge_conf)
               + '\nPIDFile=' + edge_dir + '/edge.pid\nKillMode=mixed\nRuntimeDirectory=' + names['edge'][:-8])
    else:
        need(kind == 'db', 'KIND')
    return (f'[Unit]\n{extra}[Service]\nType={typ}\nExecStart={cmd}\nRestart=no\n'
            'DynamicUser=yes\nPrivateNetwork=yes\nPrivateTmp=yes\nPrivateDevices=yes\n'
            'ProtectSystem=strict\nProtectHome=yes\nNoNewPrivileges=yes\nCapabilityBoundingSet=\n'
            'RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6 AF_NETLINK\n'
            'InaccessiblePaths=-/opt/atstudio -/etc/atstudio -/var/lib/mysql -/run/mysqld\n'
            'StandardOutput=null\nStandardError=null\nLimitCORE=0\n'
            'MemoryMax=64M\nTasksMax=12\nCPUQuota=20%\n'
            'TimeoutStartSec=8s\nTimeoutStopSec=3s\nRuntimeMaxSec=150s\n')


def nginx_config(runtime):
    return f"""worker_processes 1;
pid edge.pid;
error_log stderr crit;
events {{ worker_connections 64; }}
http {{
    access_log off;
    client_body_temp_path client;
    proxy_temp_path proxy;
    fastcgi_temp_path fastcgi;
    scgi_temp_path scgi;
    uwsgi_temp_path uwsgi;
    server {{
        listen unix:{runtime}/edge.sock;
        location / {{ return 200 "WI015_OK"; }}
    }}
}}
"""


def check_policy(kind, name, info):
    fragment = UNITS / name
    need(info['Id'] == name and info['LoadState'] == 'loaded'
         and info['FragmentPath'] == str(fragment)
         and info['DropInPaths'] == str(UNITS / (name + '.d') / CONF), kind + '_SOURCE')
    need(info['Restart'] == 'on-failure' and info['RestartMode'] == 'direct'
         and info['RestartUSec'] == '5s' and info['StartLimitBurst'] == '4'
         and info['StartLimitIntervalUSec'] == '3min', kind + '_POLICY')


def run():
    mode = globals().get('MODE', 'RUN')
    need(mode in ('RUN', 'DEPENDENCY', 'RATE'), 'MODE')
    dependency_only = mode == 'DEPENDENCY'
    selected = {'RUN': KINDS, 'DEPENDENCY': ('db', 'app'), 'RATE': ('flap',)}[mode]
    need(os.geteuid() == 0 and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode, 'FLAGS')
    need(datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).hour < 22, 'CUTOFF')
    for p in (Path('/run'), UNITS.parent, UNITS):
        st = p.lstat()
        need(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o022, 'UNIT_ROOT')
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    os.umask(0o022)
    prefix = 'atswi015' + secrets.token_hex(8)
    names = {kind: prefix + kind + '.service' for kind in KINDS}
    edge_conf = Path('/run') / (prefix + '.conf')
    runtime = Path('/run') / names['edge'][:-8]
    need(not os.path.lexists(runtime), 'RUNTIME')
    files, dirs, attempted = {}, [], set()
    deadline = time.monotonic() + 110

    def write(path, data):
        with path.open('xb') as out:
            files[path] = os.fstat(out.fileno())
            out.write(data.encode('ascii'))

    def ctl(kind, op):
        name = names[kind]
        args = {'query': ['show', '--all', '-p', FIELDS],
                'start': ['start'], 'stop': ['stop'], 'reset': ['reset-failed']}[op]
        result = subprocess.run(['/usr/bin/systemctl', *args, name], env=ENV,
                                timeout=12, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        need(result.returncode == 0 or op == 'query' and result.returncode == 4,
             kind + '_' + op + '_' + str(result.returncode))
        if op == 'query':
            return dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)

    def up(kind, old=None):
        while time.monotonic() < deadline:
            info = ctl(kind, 'query')
            check_policy(kind, names[kind], info)
            need(info['ActiveState'] != 'failed', kind + '_FAILED_' + info['Result'])
            if (info['ActiveState'] == 'active' and info['SubState'] == 'running'
                    and info['InvocationID'] and (not old or info['InvocationID'] != old['InvocationID'])):
                need(int(info['NRestarts']) == int(bool(old)), kind + '_COUNT')
                return info
            time.sleep(.4)
        raise RuntimeError(kind + '_DEADLINE')

    def serve():
        with socket.socket(socket.AF_UNIX) as conn:
            conn.settimeout(3)
            conn.connect(str(runtime / 'edge.sock'))
            conn.sendall(b'GET / HTTP/1.0\r\nHost: localhost\r\n\r\n')
            data = conn.makefile('rb').read(2048)
            need(b' 200 ' in data and data.endswith(b'WI015_OK'), 'NGINX_RESPONSE')

    def crash(kind):
        old = up(kind)
        pid = int(old['MainPID'])
        cg = '/system.slice/' + names[kind]
        need(pid > 1 and old['ControlGroup'] == cg, kind + '_OWNER')
        handle = os.pidfd_open(pid)
        try:
            need(Path(f'/proc/{pid}/cgroup').read_text().splitlines() == ['0::' + cg], kind + '_CGROUP')
            current = ctl(kind, 'query')
            need(current['MainPID'] == str(pid) and current['InvocationID'] == old['InvocationID'], kind + '_DRIFT')
            start = time.monotonic()
            signal.pidfd_send_signal(handle, signal.SIGKILL)
        finally:
            os.close(handle)
        info = up(kind, old)
        if kind == 'edge':
            serve()
        elapsed = time.monotonic() - start
        need(info['MainPID'] != old['MainPID'] and 4.8 <= elapsed <= 25, kind + '_TIME')
        print('RECOVERED', kind, round(elapsed, 3), flush=True)
        return info

    def inactive(kind):
        info = ctl(kind, 'query')
        need(info['ActiveState'] == 'inactive' and info['MainPID'] == '0', kind + '_ACTIVE')

    def sample(label, before):
        info = ctl('app', 'query')
        print(label, 'app', info['ActiveState'], info['SubState'],
              'restarts', info['NRestarts'], 'new_invocation', info['InvocationID'] != before['InvocationID'],
              'exit', info['ExecMainStatus'], 'prevent', repr(info.get('RestartPreventExitStatus')),
              'result', info['Result'], flush=True)
        return info

    def dependent(before):
        until = min(deadline, time.monotonic() + 8)
        while time.monotonic() < until:
            info = ctl('app', 'query')
            if info['ActiveState'] == 'active' and info['SubState'] == 'running':
                check_policy('app', names['app'], info)
                need(info['RestartPreventExitStatus'] == '78' and int(info['MainPID']) > 1
                     and info['InvocationID'], 'DEPENDENT_POLICY')
                print('DEPENDENT_ACTIVE', 'coordinated_restart' if info['InvocationID'] != before['InvocationID']
                      else 'unchanged', flush=True)
                return
            time.sleep(.25)
        raise RuntimeError('DEPENDENT_INACTIVE')

    def rate():
        while time.monotonic() < deadline:
            flap = ctl('flap', 'query')
            if flap['ActiveState'] == 'failed':
                break
            time.sleep(.5)
        else:
            raise RuntimeError('RATE_TIMEOUT')
        for i in range(2):
            if i:
                time.sleep(6)
            info = ctl('flap', 'query')
            check_policy('flap', names['flap'], info)
            result = subprocess.run(['/usr/bin/journalctl', '-b', '--no-pager', '-q', '-u', names['flap'],
                                     '-o', 'json', '--output-fields=MESSAGE,MESSAGE_ID,_PID,UNIT'],
                                    capture_output=True, timeout=6, env=ENV, stdin=subprocess.DEVNULL)
            need(result.returncode == 0, 'RATE_JOURNAL')
            rows = [json.loads(line) for line in result.stdout.splitlines()]
            rows = [r for r in rows if r.get('_PID') == '1' and r.get('UNIT') == names['flap']]
            starting = sum(r.get('MESSAGE', '').startswith('Starting ' + names['flap']) for r in rows)
            exits = sum(r.get('MESSAGE', '').endswith('Main process exited, code=exited, status=1/FAILURE')
                        for r in rows)
            limited = sum(r.get('MESSAGE', '').endswith('Start request repeated too quickly.') for r in rows)
            print('RATE_OBSERVED', i, 'state', info['ActiveState'], 'result', info['Result'],
                  'restarts', info['NRestarts'], 'starting', starting, 'exits', exits, 'limit_markers', limited,
                  'rows', len(rows), flush=True)
            need(info['Result'] in ('exit-code', 'start-limit-hit') and info['ActiveState'] == 'failed'
                 and info['NRestarts'] == '4' and info['MainPID'] == '0'
                 and starting == 4 and exits == 4 and limited == 1, 'RATE_UNCONFIRMED')
        print('START_LIMIT_HIT', flush=True)

    try:
        if 'edge' in selected:
            write(edge_conf, nginx_config(runtime))
        for kind in selected:
            name = names[kind]
            path = UNITS / name
            drop = UNITS / (name + '.d')
            drop.mkdir()
            dirs.append(drop)
            write(drop / CONF, APP if kind in ('app', 'hold') else BASE)
            write(path, text(kind, names, edge_conf))
        for kind in selected:
            check_policy(kind, names[kind], ctl(kind, 'query'))
        print('POLICIES_VERIFIED', flush=True)
        for kind in selected:
            attempted.add(kind)
            ctl(kind, 'start')
        if mode == 'RATE':
            rate()
            return
        if dependency_only:
            app = up('app')
            sample('BEFORE', app)
            crash('db')
            sample('AFTER', app)
            time.sleep(6)
            sample('AFTER_6S', app)
            dependent(app)
            ctl('app','stop')
            inactive('app')
            ctl('db','stop')
            ctl('db','start')
            crash('db')
            time.sleep(6)
            sample('AFTER_EXPLICIT_STOP_AND_DB_CRASH', app)
            inactive('app')
            return
        serve()
        app = crash('app')
        crash('db')
        dependent(app)
        crash('edge')
        ctl('app', 'stop')
        time.sleep(6)
        inactive('app')
        print('STOP_HELD', flush=True)
        hold = ctl('hold', 'query')
        need(hold['ActiveState'] == 'failed' and hold['ExecMainStatus'] == '78' and hold['NRestarts'] == '0',
             'HOLD_78')
        print('HOLD_78', flush=True)
        rate()
    finally:
        errors = []
        for kind in ('app', 'db', 'edge', 'flap', 'hold'):
            if kind not in attempted:
                continue
            try:
                if ctl(kind, 'query')['ActiveState'] == 'failed':
                    ctl(kind, 'reset')
                else:
                    ctl(kind, 'stop')
                inactive(kind)
            except Exception:
                errors.append(kind)
        need(not errors, 'CLEAN_UNITS_' + '_'.join(errors))
        for path, stamp in reversed(list(files.items())):
            need(os.path.samestat(path.lstat(), stamp), 'CLEAN_FILE')
            path.unlink()
        for drop in reversed(dirs):
            drop.rmdir()
        need(not os.path.lexists(runtime), 'CLEAN_RUNTIME')
        print('WI015_CLEAN', flush=True)


if __name__ == '__main__':
    run()
