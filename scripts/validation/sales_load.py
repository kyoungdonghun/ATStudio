"""WI026. Fixed loopback pricing rehearsal, one disposable Windows JVM."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import http.client
import json
import os
from pathlib import Path
import threading
import time

import sales_read_restart as base
from sales_read_restart import j, require, remaining

STAGES = (2, 5, 8)
ROUNDS = 16
PIN = '74b12337b6163f620f2c291d2466ad38bfb017772eeb907258a9e1313a2e2c62'
# route, role, status, inclusive range
AUDIO = [(base.STREAM, None, 206, bounds) for bounds in
         [(0, 15999), (24000, 31999), (8000, 15999)]]


def journey(i):
    role = 'ADMIN' if i % 2 else 'USER'
    return [('tracks', None, 200, None), ('subscriptions', None, 200, None),
            *AUDIO, ('users/me', role, 200, None),
            (base.ADMIN_PLANS, role, 200 if role == 'ADMIN' else 403, None)]


def plan():
    stages = [(n, 1) for n in STAGES] + [(8, ROUNDS)]
    require(all(1 <= n <= 8 and rounds > 0 for n, rounds in stages), 'worker limit')
    count = len(base.ACTORS) + sum(n * rounds * len(journey(0)) for n, rounds in stages)
    require(count == 1003 and count*(base.MAX_BODY+1) <= 64*1024**2, 'budget')
    return stages, count


def unique_fields(pairs):
    fields = dict(pairs)
    require(len(fields) == len(pairs), 'ambiguous JSON')
    return fields


def verify(case, response, data, media):
    route, role, expected, bounds = case
    require(len(data) <= base.MAX_BODY and response.status == expected
            and response.getheader('X-ATStudio-App-Mode') == base.MODE, 'body, status or release')
    size = response.getheader('Content-Length')
    encoding = response.getheader('Transfer-Encoding')
    # EOF alone cannot distinguish a complete JSON document from a parseable prefix.
    require((size == str(len(data)) and encoding is None)
            or (size is None and encoding == 'chunked' and response.chunked is True),
            'invalid framing or length mismatch')
    if bounds:
        lo, hi = bounds
        require(response.getheader('Content-Range') == f'bytes {lo}-{hi}/{len(media)}'
                and len(data) == hi-lo+1 and data == media[lo:hi+1], 'audio mismatch')
    else:
        parsed = json.loads(data, object_pairs_hook=unique_fields)
        if route == 'auth/login':
            auth = parsed['data']
            require(auth['tokenType'] == 'Bearer', 'unexpected token type')
            return auth['accessToken']
        base.check_read((route, role, expected), data, response.headers, media)


def request(case, deadline, media, tokens, login=None):
    route, role, _, bounds = case
    headers = {'X-ATStudio-Client-IP': j.HOST, 'X-ATStudio-App-Mode': base.MODE}
    payload = None
    if login:
        payload = json.dumps(dict(email=base.ACTORS[role][1], password=login))
        headers['Content-Type'] = 'application/json'
    elif role:
        headers['Authorization'] = 'Bearer ' + tokens[role]
    if bounds:
        headers['Range'] = 'bytes=%d-%d' % bounds
    conn = http.client.HTTPConnection('127.0.0.1', 18083, timeout=remaining(deadline))
    try:
        start = time.perf_counter()
        conn.request('POST' if payload else 'GET', '/api/'+route, payload, headers)
        response = conn.getresponse()
        data = response.read(base.MAX_BODY + 1)
        ms = (time.perf_counter()-start)*1000
        require(ms <= 3000, 'slow response')
        token = verify(case, response, data, media)
        if login:
            require(isinstance(token, str) and token and token not in tokens.values(), 'login mismatch')
            tokens[role] = token
        remaining(deadline)
        return ms, len(data)
    finally:
        conn.close()


def stage(n, proc, deadline, fetch, rounds=1):
    samples = {}
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=n) as pool:
        waves = list(zip(*(journey(i) for i in range(n)), strict=True))
        for index, wave in enumerate(waves * rounds):
            if index % len(waves) == 0:
                pause = started + 4 * (index // len(waves)) - time.perf_counter()
                if pause > 0:
                    time.sleep(min(pause, remaining(deadline)))
            require(base.owned(proc), 'listener changed')
            gate = threading.Barrier(n)

            def worker(case):
                gate.wait(remaining(deadline))
                return fetch(case)

            for case, result in zip(wave, pool.map(worker, wave), strict=True):
                samples.setdefault(case, []).append(result)
            remaining(deadline)
    print('clients', n, 'stage_seconds_including_guards', round(time.perf_counter()-started, 3))
    for case, group in samples.items():
        base.report(str(case), group)
    all_reads = [s for group in samples.values() for s in group]
    base.report('all', all_reads)
    return sum(size for _, size in all_reads)


def run():
    require(__debug__ and os.name == 'nt' and not j.listeners(), 'Windows idle loopback required')
    stages, count = plan()
    jar, = (j.ROOT/'build/sales-journey18-java/libs').glob('*-sales-release.jar')
    require(base.digest(jar) == PIN, 'wrong jar')
    with ExitStack() as stack:
        stack.callback(setattr, j.r.p, 'RELEASE', j.r.p.RELEASE)
        j.r.p.RELEASE = j.RELEASE18
        fx = stack.enter_context(j.r.fixture())
        root = Path(fx['RECEIPT']).parent
        audio = root/'public/tracks/audio'
        media = (audio/'stream.mp3').read_bytes()
        print('mp3_bytes', len(media))

        def snapshot():
            return (fx['sql']('''SELECT @@server_uuid,id,nickname,email,role,is_verified FROM users ORDER BY id;
                    SELECT * FROM ats11b_control.launch;
                    SELECT * FROM subscriptions ORDER BY id;
                    SELECT (SELECT COUNT(*) FROM payment_orders), (SELECT COUNT(*) FROM sales_entitlement),
                           (SELECT COUNT(*) FROM billing_mail_notices), (SELECT COUNT(*) FROM licenses),
                           (SELECT COUNT(*) FROM track_downloads), (SELECT COUNT(*) FROM user_subscriptions)'''),
                    base.digest(root/'receipt'), base.digest(audio/'source.wav'), base.digest(audio/'stream.mp3'))

        before = snapshot()
        require(before[2] == j.SHA and len(media) >= 32000, 'fixture mismatch')
        deadline = time.monotonic()+135
        with base.launch(fx, root, jar, 1, deadline, PIN) as proc:
            tokens = {}
            for role in base.ACTORS:
                require(base.owned(proc), 'listener changed')
                sample = request(('auth/login', role, 200, None), deadline, media, tokens, fx['LOGIN'])
                base.report('login '+role, [sample])
            total = 0
            for n, repeats in stages:
                total += stage(n, proc, deadline, lambda case: request(case, deadline, media, tokens), repeats)
                base.resource_sample(proc, deadline)
            print('get_body_bytes', total, 'requests_including_login', count)
        require(snapshot() == before and base.digest(jar) == PIN, 'fixture changed')
        remaining(deadline)
    require(not root.exists() and not j.listeners(), 'cleanup incomplete')
    print('PASS CLEAN', PIN)


if __name__ == '__main__':
    run()
