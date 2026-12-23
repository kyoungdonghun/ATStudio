"""WI046. Two paced read intervals across one Windows child restart."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import math
import os
from pathlib import Path
from subprocess import Popen
import threading
import time

import sales_load as load
from sales_read_restart import j, remaining, require

base = load.base
PIN = '74b12337b6163f620f2c291d2466ad38bfb017772eeb907258a9e1313a2e2c62'
CASES = tuple(dict.fromkeys(load.journey(0) + load.journey(1)))
SIZES = (4, 6, 8, 6)
BOOTS = (1, 2)
Case = tuple[str, str | None, int, tuple[int, int] | None]
Sample = tuple[float, int]
Wave = tuple[float, tuple[Case, ...]]


def plan() -> list[Wave]:
    """Validate all admission limits before creating a fixture."""
    waves = []
    require(len(CASES) == 9 and all(1 <= n <= 8 for n in SIZES), 'worker or mix limit')
    for i in range(144):
        offset = i // 2 * 2.16 + i % 2 * .86
        n = SIZES[i % len(SIZES)]
        waves.append((offset, tuple(CASES[(i + k) % 9] for k in range(n))))
    counts = Counter(case for _, wave in waves for case in wave)
    require(counts == Counter(dict.fromkeys(CASES, 96)), 'case distribution')
    calls = len(BOOTS) * (len(base.ACTORS) + len(CASES) + counts.total())
    require(calls == 1750 and calls * (base.MAX_BODY + 1) <= 110 * 2**20, 'body budget')
    return waves


def snapshot(fx: dict, root: Path) -> tuple:
    """Check isolation and retain only in-memory state for equality checks."""
    sql = fx['sql']
    db = sql('SELECT DATABASE(),@@port,@@bind_address,@@event_scheduler')
    require(db == f"ats11b_sales\t{fx['PORT']}\t127.0.0.1\tOFF", 'DB isolation')
    require(sql('''SELECT COUNT(*) FROM ats11b_control.launch
                   WHERE BINARY server_uuid=BINARY @@server_uuid
                   AND BINARY release_id='ats-local-18-20261220' ''')
            == '1', 'DB launch binding')
    require(sql('''SELECT (SELECT COUNT(*) FROM payment_orders)
                  + (SELECT COUNT(*) FROM subscription_payments)
                  + (SELECT COUNT(*) FROM sales_entitlement)
                  + (SELECT COUNT(*) FROM billing_mail_notices)
                  + (SELECT COUNT(*) FROM licenses)
                  + (SELECT COUNT(*) FROM track_downloads)
                  + (SELECT COUNT(*) FROM user_subscriptions)''') == '0', 'unexpected records')
    state = sql('''SELECT @@server_uuid,id,nickname,email,role,is_verified FROM users ORDER BY id;
                   SELECT * FROM ats11b_control.launch;
                   SELECT * FROM subscriptions ORDER BY id;
                   SELECT id,title,is_active,stream_audio_file,download_count FROM tracks ORDER BY id''')
    audio = root / 'public/tracks/audio'
    require(base.digest(audio / 'source.wav') == j.SHA, 'fixture audio')
    return state, base.digest(root / 'receipt'), base.digest(audio / 'stream.mp3')


def report(label: str, samples: list[Sample]) -> None:
    """Report nearest ranks over verified reads."""
    times = sorted(ms for ms, _ in samples)
    print(label, len(times), 'body_bytes', sum(size for _, size in samples),
          'p50_p95_p99_max_ms', *[round(times[math.ceil(p * len(times))-1], 2)
                                  for p in (.5, .95, .99, 1)])


def exercise(proc: Popen, fx: dict, media: bytes, waves: list[Wave],
             deadline: float, since: float) -> tuple[list[Sample], list[Sample], float]:
    """Authenticate afresh and check every route before the measured interval."""
    tokens = {}
    probes = []
    for role in base.ACTORS:
        require(base.owned(proc), 'login listener')
        probes.append(load.request(('auth/login', role, 200, None), deadline,
                                   media, tokens, fx['LOGIN']))
    for case in CASES:
        require(base.owned(proc), 'probe listener')
        probes.append(load.request(case, deadline, media, tokens))
    require(base.owned(proc), 'probe completion')
    print('verified_seconds', round(time.monotonic() - since, 3))
    report('login_and_probes', probes)
    base.resource_sample(proc, deadline)
    groups = defaultdict(list)
    with ThreadPoolExecutor(max_workers=8) as pool:
        start = time.monotonic()
        for i, (offset, wave) in enumerate(waves):
            delay = start + offset - time.monotonic()
            if delay > 0:
                require(time.monotonic() + delay < deadline, 'admission deadline')
                time.sleep(delay)
            remaining(deadline)
            require(base.owned(proc), 'wave listener')
            require(time.monotonic() - start - offset < .8, 'schedule overrun')
            gate = threading.Barrier(len(wave))

            def worker(case: Case) -> Sample:
                gate.wait(remaining(deadline))
                return load.request(case, deadline, media, tokens)

            for case, future in zip(wave, [pool.submit(worker, c) for c in wave], strict=True):
                try:
                    groups[case].append(future.result())
                except Exception:
                    print('failed_wave', i + 1, 'case', case)
                    raise
            if (i + 1) % 36 == 0:
                print('waves', i + 1, 'wall_s', round(time.monotonic() - start, 3))
        elapsed = time.monotonic() - start
    require(150 <= elapsed <= 160 and base.owned(proc), 'interval or listener')
    for key, group in groups.items():
        report(str(key), group)
    reads = [s for group in groups.values() for s in group]
    report('reads', reads)
    print('wall_seconds', round(elapsed, 3), 'get_per_second', round(len(reads) / elapsed, 3))
    base.resource_sample(proc, deadline)
    return reads, probes, elapsed


def run() -> None:
    """Stop on any failed check. No retries, external targets or service restarts."""
    require(__debug__ and os.name == 'nt' and not j.listeners(), 'idle Windows required')
    waves = plan()
    jar, = (j.ROOT / 'build/sales-journey18-java/libs').glob('*-sales-release.jar')
    require(base.digest(jar) == PIN == load.PIN == base.PIN, 'wrong jar')
    with ExitStack() as stack:
        stack.callback(setattr, j.r.p, 'RELEASE', j.r.p.RELEASE)
        j.r.p.RELEASE = j.RELEASE18
        fx = stack.enter_context(j.r.fixture())
        root = Path(fx['RECEIPT']).parent
        before = snapshot(fx, root)
        media = (root / 'public/tracks/audio/stream.mp3').read_bytes()
        require(len(media) >= 32000, 'short fixture')
        print('isolated_db_ok mp3_bytes', len(media))
        reads, probes, seconds = [], [], 0
        started = since = time.monotonic()
        deadline = started + 450
        for boot in BOOTS:
            with base.launch(fx, root, jar, boot, deadline, PIN) as proc:
                batch, checks, elapsed = exercise(proc, fx, media, waves, deadline, since)
                reads.extend(batch)
                probes.extend(checks)
                seconds += elapsed
                since = time.monotonic()
            require(proc.poll() is not None and not j.listeners(), 'child exit')
            require(snapshot(fx, root) == before and base.digest(jar) == PIN, 'fixture changed')
            remaining(deadline)
            print('boot', boot, 'exit_listener_db_files_ok')
        require(len(reads) == 1728 and len(probes) == 22, 'count mismatch')
        report('all_paced', reads)
        report('all_calls', reads + probes)
        print('paced_s', round(seconds, 3), 'get_per_second', round(len(reads) / seconds, 3),
              'trial_s', round(time.monotonic() - started, 3))
    require(not root.exists() and not j.listeners(), 'cleanup incomplete')
    print('PASS CLEAN', PIN)


if __name__ == '__main__':
    run()
