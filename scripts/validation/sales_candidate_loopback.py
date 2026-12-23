"""WI-20261220-ATS-004/007/015. Synthetic Windows loopback checks. Run from repository root."""
import base64
import json
import re
import runpy
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
import uuid
import zipfile
from contextlib import contextmanager, ExitStack
from http.client import HTTPConnection
from pathlib import Path


def seed_paid_period(sql):
    # Only the order input is synthetic. The packaged application issues the license.
    sql("""
        SET @start = DATE(UTC_TIMESTAMP() + INTERVAL 9 HOUR) - INTERVAL 1 DAY;
        SET @end = DATE_ADD(@start, INTERVAL 1 MONTH);
        SET @quote = UUID();
        SET @order = 'fixture-initial-order';
        INSERT INTO user_subscriptions(id,user_id,subscription_id,billing_cycle,started_at,expires_at)
            VALUES(1,2,1,'MONTHLY',@start,@end);
        INSERT INTO payment_orders(order_id,user_id,purpose,provider,status,subscription_id,
            user_subscription_id,billing_cycle,amount,expires_at,confirmed_at)
            VALUES(@order,2,'SUBSCRIBE','TOSS','DONE',1,1,'MONTHLY',9900,
                @start + INTERVAL 10 MINUTE,@start + INTERVAL 2 MINUTE);
        INSERT INTO sales_order_quote
            SELECT @quote,@order,2,id,name,user_type,'Personal','fixture-rights','fixture-terms',
                'fixture-prices',price_monthly,download_per_day,max_whitelist_channels,max_playlists,
                'MONTHLY',price_monthly,'KRW',@end,price_monthly,'Account','[1,2,3,4,5]',
                'Fixture renewal',@start + INTERVAL 10 MINUTE,@start
            FROM subscriptions WHERE id=1 AND name='STANDARD' AND is_active=1;
        INSERT INTO sales_order_consent VALUES(@quote,@start + INTERVAL 1 MINUTE,31,TRUE);
        INSERT INTO sales_order_period VALUES(@quote,1,@start,@end);
        INSERT INTO sales_payment_period
            SELECT order_id,'SUBSCRIBE',1,@start,@end,CONCAT(@start,'T00:02:00+09:00'),
                @start + INTERVAL 2 MINUTE,user_id,subscription_id,plan_name,user_type,rights_scope,
                rights_version,terms_version,price_version,monthly_list_price,download_per_day,
                billing_cycle,amount,currency
            FROM sales_order_quote WHERE quote_id=@quote;
        INSERT INTO sales_entitlement VALUES(@order,1,@start,@start,@end,NULL,FALSE);
    """)


def financial_state(sql):
    # Check existing rows too. A leaked redelivery would only change last_delivery_at.
    tables = sql("SHOW TABLES").splitlines()
    watched = [name for name in tables if name.startswith(('sales_', 'billing_', 'payment_', 'b2_trial_'))
               or name in ('licenses', 'track_downloads', 'user_subscriptions', 'subscription_payments')]
    statements = [f"SELECT '{name}'; SELECT * FROM `{name}` ORDER BY 1;" for name in watched]
    statements += ["SELECT id,download_count FROM tracks ORDER BY id;",
                   "SELECT id,role,is_deleted,refresh_token IS NULL FROM users ORDER BY id;"]
    return sql(' '.join(statements))


def check_mixed_startup(sql, args, work, environment, stop):
    # Reproduce the residual SIGNUP owner in the disposable schema. Never send credentials to this child.
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 18082))
    clean = financial_state(sql)
    key = uuid.uuid4()
    sql(f"INSERT INTO b2_trial_members(user_id,trial_key,source) VALUES(3,'{key}','SIGNUP')")
    mixed = financial_state(sql)
    assert mixed != clean
    output = work / 'mixed-startup.log'
    with output.open('wb') as log:
        proc = subprocess.Popen(args, env=environment, cwd=work, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 60
            while proc.poll() is None:
                if time.monotonic() > deadline:
                    raise RuntimeError('Expected mixed candidate to exit')
                with socket.socket() as probe:
                    probe.settimeout(0.1)
                    if probe.connect_ex(('127.0.0.1', 18082)) == 0:
                        raise RuntimeError('Mixed candidate accepted a connection')
                time.sleep(0.05)
            assert proc.returncode != 0
        finally:
            stop(proc)
    startup = output.read_bytes()
    assert b'IllegalStateException: Sales candidate requires fresh trial state' in startup
    assert b'Tomcat started on port' not in startup and b'Started SalesCandidate in ' not in startup
    assert financial_state(sql) == mixed
    sql(f"DELETE FROM b2_trial_members WHERE user_id=3 AND trial_key='{key}'")
    assert financial_state(sql) == clean
    print('Residual trial member refused before HTTP startup, watched rows preserved')


def request(path, method='GET', body=None, token=None, headers=None):
    connection = HTTPConnection('127.0.0.1', 18082, timeout=10)
    try:
        fields = {'Content-Type': 'application/json', **(headers or {})}
        if token:
            fields['Authorization'] = 'Bearer ' + token
        connection.request(method, '/api/' + path, None if body is None else json.dumps(body), fields)
        response = connection.getresponse()
        return response.status, response.read(), response.headers
    finally:
        connection.close()


def read(path, token=None):
    code, raw, _ = request(path, token=token)
    assert code == 200, (path, code)
    return json.loads(raw)


@contextmanager
def login(name, password):
    email = name + '@example.invalid'
    code, raw, _ = request('auth/login', 'POST', {'email': email, 'password': password})
    assert code == 200, (name, code)
    token = json.loads(raw)['data']['accessToken']
    try:
        profile = read('users/me', token)['data']
        assert profile['email'] == email
        assert profile['role'] == ('ADMIN' if name == 'admin' else 'USER')
        yield token
    finally:
        assert request('auth/logout', 'POST', {}, token)[0] == 204


def check_stream(media, token=None):
    for track_id, (_, stream) in media.items():
        endpoint = f'tracks/{track_id}/stream'
        code, content, fields = request(endpoint, token=token)
        assert code == 200 and content == stream and fields['Accept-Ranges'] == 'bytes'
        code, data, fields = request(endpoint, token=token, headers={'Range': 'bytes=2300-2650'})
        assert code == 206 and data == stream[2300:2651]
        assert fields['Content-Range'] == f'bytes 2300-2650/{len(stream)}'


def check_checkout_blocked(sql, token, *, admin=False):
    # Use the stored pair to check replay at the HTTP gate only. No gateway or live approval.
    before = financial_state(sql)
    order, quote = sql('SELECT order_id,quote_id FROM sales_order_quote').split()
    pair = {'orderId': order, 'quoteId': quote}
    bodies = {
        'prepare': {'subscriptionId': 1, 'billingCycle': 'MONTHLY', 'purpose': 'SUBSCRIBE'},
        'consent': {**pair, 'confirmations': [True] * 5, 'renewalAccepted': True},
        'confirm': {**pair, 'amount': 9900, 'customerKey': 'fixture-customer', 'authKey': 'fixture-only'},
    }
    for action, body in bodies.items():
        headers = {'Idempotency-Key': str(uuid.uuid4())} if action == 'prepare' else None
        code, raw, _ = request('payments/billing-agreements/' + action, 'POST', body, token, headers)
        assert code == 403, (action, code)
        if admin:
            # SecurityConfig rejects admin before the candidate MVC interceptor.
            error = json.loads(raw)
            assert error['status'] == 403 and error['error'] == 'Forbidden'
        else:
            assert not raw
    assert financial_state(sql) == before


def check_owner(token, digest):
    licenses = read('licenses/me', token)['dataList']
    assert len(licenses) == 1
    item = licenses[0]
    assert read('downloads/history/track-ids', token)['dataList'] == [1]
    proof = read(f"licenses/{item['id']}", token)['data']
    assert proof['licenseCode'] == item['licenseCode'] and proof['user']['id'] == 2
    assert uuid.UUID(proof['licenseCode']).version == 4
    period, = proof['periods']
    assert proof['track']['id'] == 1 and period['orderId'] == 'fixture-initial-order'
    assert period['audioSha256'] == digest and period['isrc'] == 'KRATS2600001'
    assert period['revoked'] is False and period['validUntil'] == period['endsOn']
    count = read('utils/download-count', token)['data']
    assert count['dailyLimit'] == 5 and count['todayDownloads'] == 1 and count['remaining'] == 4
    return proof


def check_mismatched_recording(sql, owner):
    # DownloadService creates a license and charges quota before record() checks the digest.
    # A real transaction must roll back all three changes, including the track counter.
    good = sql('SELECT audio_sha256 FROM sales_recording WHERE track_id=2')
    assert re.fullmatch('[0-9a-f]{64}', good) and good != '0' * 64
    sql("UPDATE sales_recording SET audio_sha256=REPEAT('0',64) WHERE track_id=2")
    try:
        before = financial_state(sql)
        code, _, headers = request('tracks/2/download', token=owner)
        assert code == 404 and not headers.get('Content-Disposition'), ('bad digest', code)
        assert financial_state(sql) == before
    finally:
        sql(f"UPDATE sales_recording SET audio_sha256='{good}' WHERE track_id=2")
    print('Mismatched recording rejected with no persistent delivery changes')


def positive_control(sql, password, media, digest):
    with login('member', password) as owner:
        assert read('utils/download-count', owner)['data']['remaining'] == 5
        check_checkout_blocked(sql, owner)
        proof = None
        for _ in range(2):
            code, data, fields = request('tracks/1/download', token=owner)
            assert code == 200 and data == media[1][0], ('synthetic WAV', code)
            assert fields['Content-Disposition'].startswith('attachment;')
            current = check_owner(owner, digest)
            if proof is not None:
                assert current == proof
            proof = current
        assert request('tracks/1/download', 'HEAD', token=owner)[0] == 403
        check_mismatched_recording(sql, owner)
        assert check_owner(owner, digest) == proof
    assert sql('SELECT download_count FROM tracks ORDER BY id').splitlines() == ['1', '0']
    assert sql('SELECT COUNT(*) FROM track_downloads') == '1'
    assert sql('SELECT COUNT(*) FROM licenses') == '1'
    assert sql('SELECT COUNT(*) FROM sales_license_period') == '1'
    assert sql('SELECT COUNT(*) FROM payment_orders') == '1'
    assert sql('SELECT COUNT(*) FROM billing_mail_notices') == '0'
    before = financial_state(sql)
    for name in ['second', 'admin']:
        with login(name, password) as token:
            assert read('utils/download-count', token)['data']['remaining'] == 0
            assert request('tracks/1/download', token=token)[0] == 403
            check_checkout_blocked(sql, token, admin=name == 'admin')
        assert financial_state(sql) == before, name
    print('Synthetic first and repeat WAV matched, one UUID, one period, 4/5 remaining')
    return proof


def check_held(sql, password, media, digest, proof):
    before = financial_state(sql)
    assert read('utils/public-capabilities')['data']['passwordLoginEnabled']
    assert len(read('tracks')['dataList']) == 2
    check_stream(media)
    for name in ['member', 'second', 'admin']:
        with login(name, password) as token:
            if name == 'member':
                assert check_owner(token, digest) == proof
            else:
                assert read('licenses/me', token)['dataList'] == []
                assert read('downloads/history/track-ids', token)['dataList'] == []
                code, raw, _ = request(f"licenses/{proof['id']}", token=token)
                assert code == 404 and proof['licenseCode'].encode() not in raw
            check_stream(media, token)
            for track_id in media:
                for method in ('GET', 'HEAD'):
                    code, data, fields = request(f'tracks/{track_id}/download', method, token=token)
                    assert code == 403 and not data and not fields.get('Content-Disposition')
            check_checkout_blocked(sql, token, admin=name == 'admin')
        assert financial_state(sql) == before, name
        print(name, 'history, ownership, MP3 ranges, blocked GET + HEAD, prepare/consent/confirm, stable rows')


def main(*, roundtrip=False):
    m = runpy.run_path('scripts/validation/synthetic-full-restore/windows_roundtrip.py')
    if not __debug__:
        raise RuntimeError('Assertions required')
    jar, = Path('build/libs').glob('*-sales-candidate.jar')
    with tempfile.TemporaryDirectory(prefix='ATS7-') as t:
        w = Path(t).resolve()
        jar = Path(shutil.copyfile(jar, w / 'candidate.jar'))
        pin = m['sha'](jar)
        if pin != '4114bd9a696655400a0f7ef003da864a8c6abe058c686f9372199f04828fcbe3':
            raise RuntimeError('Review changed candidate before updating fixture pin')
        print('jar', pin)
        e = m['env_for'](w)
        java = m['JAVA']
        with ExitStack() as databases:
            cli, port, ini = databases.enter_context(m['database'](w, 'fixture', e))
            print('mysql ready')
            db = 'atstudio_sales_candidate'

            def run(args, data=None):
                return m['run'](args, w, e, data)
            password = secrets.token_hex(20)
            run(cli, f"create database {db} character set utf8mb4 collate utf8mb4_unicode_ci; create user 'ats'@'127.0.0.1' identified by '{password}'; grant select,insert,update,delete on {db}.* to 'ats'@'127.0.0.1';".encode())

            def sql(q):
                return run([*cli, db], q if isinstance(q, bytes) else q.encode()).decode().strip()
            with zipfile.ZipFile(jar) as z:
                for n in ['schema', 'seed', 'sales-order-evidence', 'sales-license-evidence', 'sales-refund']:
                    print(n)
                    sql(z.read('BOOT-INF/classes/' + n + '.sql'))
                for n in z.namelist():
                    if re.search('/(spring-security-crypto|spring-jcl|commons-logging)-.*jar$', n):
                        (w / Path(n).name).write_bytes(z.read(n))
            assert len(sql('SHOW TABLES').splitlines()) == 62
            (w / 'Gen.java').write_text('import org.springframework.security.crypto.bcrypt.BCrypt; class Gen{public static void main(String[] a)throws Exception{System.out.print(BCrypt.hashpw(new String(System.in.readAllBytes()), BCrypt.gensalt()));}}')
            p = secrets.token_hex(15) + 'Z9!'
            h = run([java, '-cp', str(w / '*'), 'Gen.java'], p.encode()).decode()
            sql(f"""INSERT INTO users(id,email,nickname,role,password,is_verified) VALUES
                (1,'admin@example.invalid','AdminTest','ADMIN','{h}',1),
                (2,'member@example.invalid','MemberTest','USER','{h}',1),
                (3,'second@example.invalid','SecondTest','USER','{h}',1);""")
            seed_paid_period(sql)
            pub = w / 'fixture/public'
            pri = w / 'fixture/private'
            pri.mkdir(parents=True)
            d = pub / 'tracks/audio'
            d.mkdir(parents=True)
            media = {}
            for i in (1, 2):
                a = d / f'original{i}.wav'
                b = d / f'fixture{i}.mp3'
                run([m['FFMPEG'], '-v', 'error', '-f', 'lavfi', '-i', f'sine=frequency={440*i}:duration=2', '-c:a', 'pcm_s16le', a])
                run([m['FFMPEG'], '-v', 'error', '-i', a, '-c:a', 'libmp3lame', '-b:a', '128k', b])
                media[i] = (a.read_bytes(), b.read_bytes())
                sql(f"""INSERT INTO tracks(id,title,bpm,tonality,user_id,audio_file,stream_audio_file,stream_required,is_active,duration)
                    VALUES({i},'Synthetic tone {i}',100,'D',1,'tracks/audio/{a.name}','tracks/audio/{b.name}',1,1,2);
                    INSERT INTO sales_recording VALUES({i},0,'{m["sha"](a)}','KRATS260000{i}');""")
            digest = m['sha'](d / 'original1.wav')
            files = {path: m['sha'](path) for path in d.iterdir()}
            ae = dict(e, SPRING_DATASOURCE_URL=f'jdbc:mysql://127.0.0.1:{port}/{db}',
                      SPRING_DATASOURCE_USERNAME='ats', SPRING_DATASOURCE_PASSWORD=password,
                      SERVER_ADDRESS='127.0.0.1', SERVER_PORT='18082', MAIL_HOST='127.0.0.1',
                      APP_STORAGE_REQUIRE_EXPLICIT_ROOTS='true', APP_STORAGE_PUBLIC_PATH=str(pub),
                      APP_STORAGE_PRIVATE_PATH=str(pri), APP_BACKGROUND_TASKS_ENABLED='false',
                      APP_AUDIO_WORKER_ENABLED='false', APP_CONSENT_POLICY_BIND_AT_SIGNUP='true',
                      TOSS_CANCEL_URL='http://127.0.0.1:1/{paymentKey}/cancel',
                      TOSS_BILLING_ISSUE_URL='http://127.0.0.1:1/issue',
                      TOSS_BILLING_CHARGE_URL='http://127.0.0.1:1/{billingKey}',
                      TOSS_BILLING_DELETE_URL='http://127.0.0.1:1/{billingKey}',
                      TOSS_PAYMENT_LOOKUP_BY_ORDER_ID_URL='http://127.0.0.1:1/{orderId}',
                      SPRING_SQL_INIT_MODE='never', JWT_SECRET=secrets.token_hex(40),
                      PAYMENT_BILLING_KEY_ACTIVE_KEY_ID='fixture', PAYMENT_BILLING_KEY_0_ID='fixture',
                      PAYMENT_BILLING_KEY_0_SECRET=base64.b64encode(secrets.token_bytes(32)).decode())
            policy = ['--app.consent.policy.' + k + '-text=fixture'
                      for k in ['terms-of-service', 'privacy-collection-and-use', 'marketing']]
            args = [java, '-Xmx384m', '-Djava.io.tmpdir=' + str(w), '-jar', jar, *policy]
            check_mixed_startup(sql, args, w, ae, m['stop'])
            assert {path: m['sha'](path) for path in d.iterdir()} == files
            for enabled in [True, False]:
                if roundtrip and not enabled:
                    from sales_roundtrip import backup, restore
                    source = backup(m, w, e, ini, pub, pri, sql, media)
                    snapshot = financial_state(sql)
                    databases.close()
                    pub.rename(pub.with_name('offline-public'))
                    pri.rename(pri.with_name('offline-private'))
                    cli, port, ini = databases.enter_context(m['database'](w, 'recovery', e))
                    pub, pri = restore(m, w, e, cli, ini, source, sql, media)
                    run(cli, f"CREATE USER 'ats'@'127.0.0.1' IDENTIFIED BY '{password}'; GRANT SELECT,INSERT,UPDATE,DELETE ON {db}.* TO 'ats'@'127.0.0.1';".encode())
                    ae.update(SPRING_DATASOURCE_URL=f'jdbc:mysql://127.0.0.1:{port}/{db}',
                              APP_STORAGE_PUBLIC_PATH=str(pub), APP_STORAGE_PRIVATE_PATH=str(pri))
                    d = pub / 'tracks/audio'
                    files = {d / path.name: value for path, value in files.items()}
                    assert financial_state(sql) == snapshot
                with socket.socket() as sock:
                    sock.bind(('127.0.0.1', 18082))
                f = w / f'app-{enabled}.log'
                environment = dict(ae, APP_SALES_DOWNLOADS_ENABLED='true') if enabled else ae
                with f.open('wb') as log:
                    proc = subprocess.Popen(args, env=environment, cwd=w, stdout=log, stderr=subprocess.STDOUT)
                    try:
                        for _ in range(150):
                            if proc.poll() is not None:
                                raise RuntimeError('Application exited before test')
                            if re.search(r'Started SalesCandidate in ', f.read_text(errors='ignore')):
                                break
                            time.sleep(0.4)
                        else:
                            raise RuntimeError('Application did not start')
                        assert proc.poll() is None
                        print('loopback boot, original downloads', 'enabled' if enabled else 'default hold')
                        if enabled:
                            proof = positive_control(sql, p, media, digest)
                            snapshot = financial_state(sql)
                        else:
                            assert financial_state(sql) == snapshot
                            check_held(sql, p, media, digest, proof)
                        assert proc.poll() is None
                    finally:
                        m['stop'](proc)
                assert {path: m['sha'](path) for path in d.iterdir()} == files
            print('PASS')
    assert not w.exists()
    print('CLEAN')


if __name__ == '__main__':
    main()
