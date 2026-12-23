"""WI120 / WI009. Two Windows boots on a single synthetic, migrated MySQL fixture."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import socket
import subprocess
import threading
import time

import sales_journey as j

# WI120 historical pin only: b1e57e90f8c67f1a6c85914225bb9fdc568f00883ea4576d460af416b6b5f369
# WI124 historical pin only: 5c1cc4a705970e4fa0a3c789568170f281d9c871958cfeddb4768023eb026d01
# WI135 remains available only through the explicit archive path.
ARCHIVE_PIN = '6b8968b1b30ceab3e9501d18f397dbced2ff259a6967a0377d5b761310a36c0a'
PIN = '74b12337b6163f620f2c291d2466ad38bfb017772eeb907258a9e1313a2e2c62'
MODE = 'JOURNEY ' + j.RELEASE18
PORT = 18083
ACTORS = {'USER': (2, 'user@example.invalid'), 'ADMIN': (1, 'admin@example.invalid')}
MAX_BODY = 65536
STREAM = 'tracks/1/stream'
ADMIN_PLANS = 'subscriptions/admin'
READS = (
    ('tracks', None, 200),
    (STREAM, None, 206),
    ('subscriptions', None, 200),
    ('users/me', 'USER', 200),
    ('users/me', 'ADMIN', 200),
    (ADMIN_PLANS, 'ADMIN', 200),
    (ADMIN_PLANS, 'USER', 403),
)
# Independent baseline from seed.sql, checked against both catalogs.
PLANS = [
    (1, 'STANDARD', 'INDIVIDUAL', 9900, 99000),
    (2, 'DELUXE', 'INDIVIDUAL', 19900, 199000),
    (3, 'PREMIUM', 'INDIVIDUAL', 29900, 299000),
    (4, 'STANDARD', 'BUSINESS', 19900, 199000),
    (5, 'DELUXE', 'BUSINESS', 49900, 499000),
    (6, 'PREMIUM', 'BUSINESS', 99900, 999000),
]
REPEATS = 8
TOTAL = 2 * (len(ACTORS) + len(READS) * REPEATS)


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def owned(proc):
    rows = j.listeners()
    return (proc.poll() is None and len(rows) == 1 and
            rows[0][1] == '127.0.0.1:18083' and rows[0][-1] == str(proc.pid))


def remaining(deadline):
    seconds = deadline - time.monotonic()
    require(seconds > 0, 'time limit')
    return min(8, seconds)


@contextmanager
def launch(fx, root, jar, attempt, deadline, pin):
    require(not j.listeners() and digest(jar) == pin, 'busy or wrong package')
    env = {'ATS_11B_' + k: str(fx[k]) for k in ('PORT','USER','PASSWORD','PUBLIC','PRIVATE','RECEIPT')}
    env.update({k: os.environ[k] for k in ('SystemRoot', 'TEMP', 'TMP')})
    with ExitStack() as stack:
        # Reserve unused loopback destinations. No SMTP or payment server.
        for key in ('MAIL', 'TOSS'):
            dest = stack.enter_context(socket.socket())
            dest.bind((j.HOST, 0))
            env['ATS_14_' + key + '_PORT'] = str(dest.getsockname()[1])
        log = stack.enter_context((root / f'boot{attempt}.log').open('wb'))
        start = time.monotonic()
        proc = subprocess.Popen(['C:/Program Files/Java/jdk-17/bin/java.exe', '-Xmx432m',
                                 '-Djava.net.preferIPv4Stack=true', '-Djava.io.tmpdir='+str(root.parent),
                                 '-jar', str(jar), '--journey-local'], cwd=root, env=env,
                                stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        try:
            while not owned(proc):
                require(proc.poll() is None and time.monotonic()-start < 50, 'startup failed')
                time.sleep(min(.3, remaining(deadline)))
            print('boot', attempt, 'listener_seconds', round(time.monotonic()-start, 3))
            yield proc
            require(owned(proc), 'listener lost')
        finally:
            # On Windows Popen.terminate uses the retained child handle, never a PID lookup.
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=10)
            require(not j.listeners(), 'listener still occupied')


def check_read(case, data, headers, media):
    route, actor, status = case
    if route == STREAM:
        require(headers.get('Content-Range') == f'bytes 2300-2650/{len(media)}'
                and len(data) == 351 and data == media[2300:2651], 'range mismatch')
    elif route == 'tracks':
        row, = json.loads(data)['dataList']
        require(type(row['id']) is int and (row['id'], row['title']) == (1, 'Demo'), 'track mismatch')
    elif route == 'users/me':
        profile = json.loads(data)['data']
        require(type(profile['id']) is int and (profile['id'], profile['email']) == ACTORS[actor]
                and profile['role'] == actor
                and profile['isVerified'] is True, 'profile mismatch')
    elif status == 403:
        denial = json.loads(data)
        # SecurityConfig's denial must not carry a catalog in the message field.
        require(denial == dict(error='Forbidden', status=403, message='해당 정보를 열람할 수 없습니다.')
                and type(denial['status']) is int, 'wrong role denial')
    else:
        plans = json.loads(data)['dataList']
        require(sorted((p['id'], p['name'], p['userType'], p['priceMonthly'], p['priceYearly'])
                       for p in plans) == PLANS and all(type(p['id']) is int and p['isActive'] is True
                                                       for p in plans),
                'catalog mismatch')


def resource_sample(proc, deadline):
    # Child only. Never print command lines, environment, or details of other processes.
    require(owned(proc), 'listener changed')
    script = (f'$p=Get-Process -Id {proc.pid} -ErrorAction Stop; '
              '$p.TotalProcessorTime.Ticks; $p.WorkingSet64; $p.PeakWorkingSet64')
    exe = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    output = subprocess.check_output([str(exe), '-NoProfile', '-NonInteractive', '-Command', script],
                                     timeout=remaining(deadline))
    ticks, current, peak = map(int, output.split())
    require(owned(proc) and ticks > 0 and peak >= current > 0, 'resource sample failed')
    remaining(deadline)
    print('jvm_cpu_seconds', round(ticks/10**7, 3), 'working_set_peak_mib',
          round(current/2**20, 2), round(peak/2**20, 2))


def report(label, samples):
    times = sorted(ms for ms, _ in samples)
    print(label, 'read_count', len(times), 'read_bytes', sum(n for _, n in samples),
          'p50_p95_max_ms', *[round(times[math.ceil(p*len(times))-1], 2) for p in (.5, .95, 1)])


def workload(proc, fx, media, deadline):
    tokens = {}

    def request(route, actor, status):
        require(owned(proc), 'listener changed')
        headers = {'X-ATStudio-Client-IP': j.HOST, 'X-ATStudio-App-Mode': MODE}
        payload = None
        if route == 'auth/login':
            payload = json.dumps(dict(email=ACTORS[actor][1], password=fx['LOGIN']))
            headers['Content-Type'] = 'application/json'
        elif actor:
            headers['Authorization'] = 'Bearer ' + tokens[actor]
        if route == STREAM:
            headers['Range'] = 'bytes=2300-2650'
        conn = http.client.HTTPConnection(j.HOST, PORT, timeout=remaining(deadline))
        try:
            start = time.perf_counter()
            conn.request('POST' if payload else 'GET', '/api/'+route, payload, headers)
            response = conn.getresponse()
            data = response.read(MAX_BODY + 1)
            ms = (time.perf_counter()-start)*1000
            require(len(data) <= MAX_BODY and response.getheader('X-ATStudio-App-Mode') == MODE,
                    'body cap or release mismatch')
            # A bounded HTTPResponse.read can return a short but parseable body on EOF.
            declared = response.getheader('Content-Length')
            require(declared is None or (declared == str(len(data))
                    and response.getheader('Transfer-Encoding') is None), 'body length mismatch')
            require(response.status == status, f'{route} {actor} unexpected status {response.status}')
            remaining(deadline)
            return data, response.headers, ms
        finally:
            conn.close()

    for actor in ACTORS:
        auth, _, login_ms = request('auth/login', actor, 200)
        token = json.loads(auth)['data']['accessToken']
        require(isinstance(token, str) and token and token not in tokens.values(), 'login mismatch')
        tokens[actor] = token
        print(actor, 'login_bytes', len(auth), 'login_ms', round(login_ms, 2))

    barrier = threading.Barrier(len(READS))

    def reader(case):
        barrier.wait(remaining(deadline))
        data, headers, elapsed = request(*case)
        check_read(case, data, headers, media)
        return elapsed, len(data)

    samples = {case: [] for case in READS}
    with ThreadPoolExecutor(max_workers=len(READS)) as pool:
        # Drain one wave before admitting the next. Never retry a failed request.
        for _ in range(REPEATS):
            for case, result in zip(READS, pool.map(reader, READS), strict=True):
                samples[case].append(result)
            remaining(deadline)
    for (route, actor, status), group in samples.items():
        report(f'{route} {actor or "public"} {status}', group)
    report('all', [s for group in samples.values() for s in group])


def run(*, archive=False):
    require(__debug__ and os.name == 'nt' and not j.listeners(), 'Windows idle loopback required')
    require(TOTAL <= 120 and TOTAL*(MAX_BODY+1) <= 8*1024**2, 'over budget')
    folder, pin = (('build/wi135-final', ARCHIVE_PIN) if archive else
                   ('build/sales-journey18-java/libs', PIN))
    jar, = (j.ROOT/folder).glob('*-sales-release.jar')
    require(digest(jar) == pin, 'revalidate package')
    with ExitStack() as stack:
        stack.callback(setattr, j.r.p, 'RELEASE', j.r.p.RELEASE)
        j.r.p.RELEASE = j.RELEASE18
        fx = stack.enter_context(j.r.fixture())
        root = Path(fx['RECEIPT']).parent
        audio = root/'public/tracks/audio'
        media = (audio/'stream.mp3').read_bytes()

        def snapshot():
            return (fx['sql']('''SELECT @@server_uuid,id,nickname,email,role,is_verified FROM users ORDER BY id;
                    SELECT * FROM ats11b_control.launch;
                    SELECT * FROM subscriptions ORDER BY id;
                    SELECT (SELECT COUNT(*) FROM payment_orders), (SELECT COUNT(*) FROM sales_entitlement),
                           (SELECT COUNT(*) FROM billing_mail_notices), (SELECT COUNT(*) FROM licenses),
                           (SELECT COUNT(*) FROM track_downloads), (SELECT COUNT(*) FROM user_subscriptions)'''),
                    digest(root/'receipt'), digest(audio/'source.wav'), digest(audio/'stream.mp3'))

        before = snapshot()
        require(before[2] == j.SHA, 'unexpected fixture')
        start = time.monotonic()
        for attempt in (1,2):
            with launch(fx, root, jar, attempt, start+120, pin) as proc:
                resource_sample(proc, start+120)
                workload(proc, fx, media, start+120)
                resource_sample(proc, start+120)
            require(snapshot() == before and digest(jar) == pin, 'fixture changed')
            remaining(start+120)
        print('elapsed_seconds',round(time.monotonic()-start,3))
    require(not root.exists() and not j.listeners(), 'cleanup incomplete')
    print('PASS CLEAN', pin)


if __name__ == '__main__':
    run()
