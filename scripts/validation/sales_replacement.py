"""WI025. Two disposable Windows MySQL servers, no caller-supplied target or backup."""
from contextlib import contextmanager
from hashlib import sha256
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sys
import tempfile
import time
from unittest.mock import patch
import uuid

import sales_control_restore as capture
from sales_candidate_loopback import seed_paid_period
import sales_read_restart as app

p, r = capture.p, capture.r
need = p.need
RELEASE = "ats-local-18-20261220"
PIN = "74b12337b6163f620f2c291d2466ad38bfb017772eeb907258a9e1313a2e2c62"
JAR = app.j.ROOT / "build/wi20261223-014-final/ATStudio-0.0.1-SNAPSHOT-sales-release.jar"


def seed(sql, password):
    # The earlier recovery marker is pending, independent of the historical paid fixture.
    capture.marker(sql)
    code = str(uuid.uuid4())
    sql(f"""USE {p.TARGET};
        ALTER TABLE payment_orders AUTO_INCREMENT=2;
        UPDATE users SET email='user@example.invalid',password='{password}' WHERE id=2;
        INSERT INTO users(id,nickname,email,password,is_verified,role)
          VALUES(3,'other','buyer@example.invalid','{password}',1,'USER');""")
    seed_paid_period(lambda statement: sql(f"USE {p.TARGET}; " + statement))
    sql(f"""USE {p.TARGET};
        INSERT INTO licenses(id,user_id,track_id,license_code) VALUES(1,2,1,'{code}');
        INSERT INTO track_downloads(user_id,track_id) VALUES(2,1);
        UPDATE tracks SET download_count=1 WHERE id=1;
        INSERT INTO sales_license_period
          SELECT x.id,x.license_code,x.user_id,x.track_id,q.quote_id,q.order_id,q.plan_name,
                 q.user_type,q.rights_scope,q.rights_version,q.terms_version,e.valid_from,e.valid_until,
                 t.title,r.isrc,r.audio_generation,r.audio_sha256,NOW(6),NOW(6)
          FROM licenses x JOIN tracks t ON t.id=x.track_id
          JOIN sales_recording r ON r.track_id=t.id AND r.audio_generation=t.audio_generation
          JOIN sales_order_quote q ON q.user_id=x.user_id
          JOIN sales_entitlement e ON e.order_id=q.order_id;
        ALTER TABLE payment_orders AUTO_INCREMENT=7111;""")
    return code


def license_dates(sql, code):
    result = sql(f"""USE {p.TARGET};
        SELECT l.starts_on,l.ends_on FROM sales_license_period l
        JOIN licenses x ON x.id=l.license_id AND x.user_id=l.user_id AND x.track_id=l.track_id
          AND BINARY x.license_code=BINARY l.license_code
        JOIN sales_recording r ON r.track_id=x.track_id AND r.audio_generation=l.audio_generation
          AND BINARY l.isrc=BINARY r.isrc AND BINARY l.audio_sha256=BINARY r.audio_sha256
        JOIN sales_entitlement e ON l.order_id=e.order_id AND l.starts_on=e.valid_from
          AND l.ends_on=e.valid_until AND e.revoked=0 AND e.replaced_by IS NULL
        JOIN sales_order_quote q ON BINARY q.quote_id=BINARY l.quote_id
          AND BINARY q.order_id=BINARY l.order_id AND q.user_id=l.user_id
          AND BINARY q.rights_scope=BINARY l.rights_scope AND BINARY q.rights_version=BINARY l.rights_version
          AND BINARY q.terms_version=BINARY l.terms_version
        JOIN sales_payment_period paid ON BINARY paid.order_id=BINARY l.order_id
          AND paid.user_id=l.user_id AND paid.user_subscription_id=e.user_subscription_id
          AND paid.starts_on=l.starts_on AND paid.ends_on=l.ends_on
          AND BINARY paid.rights_scope=BINARY l.rights_scope AND BINARY paid.rights_version=BINARY l.rights_version
          AND BINARY paid.terms_version=BINARY l.terms_version
        JOIN payment_orders o ON BINARY o.order_id=BINARY l.order_id AND o.status='DONE'
          AND o.user_id=l.user_id AND o.user_subscription_id=e.user_subscription_id
          AND o.subscription_id=q.subscription_id AND o.subscription_id=paid.subscription_id
        WHERE l.license_id=1 AND l.user_id=2 AND l.track_id=1 AND BINARY l.license_code='{code}'
          AND BINARY l.order_id='fixture-initial-order' AND BINARY l.plan_name='STANDARD'
          AND BINARY l.user_type='INDIVIDUAL' AND BINARY l.title='Demo'
          AND BINARY q.plan_name=BINARY l.plan_name AND BINARY q.user_type=BINARY l.user_type
          AND BINARY paid.plan_name=BINARY l.plan_name AND BINARY paid.user_type=BINARY l.user_type
          AND BINARY l.rights_scope='Personal' AND BINARY l.rights_version='fixture-rights'
          AND BINARY l.terms_version='fixture-terms' AND BINARY l.audio_sha256='{app.j.SHA}'
          AND BINARY l.isrc='ZZAAA2600001' AND l.audio_generation=2
          AND DATE(UTC_TIMESTAMP()+INTERVAL 9 HOUR) BETWEEN l.starts_on AND l.ends_on""")
    need(result and "\n" not in result, "license history")
    return result.split("\t")


def identity(sql, root, port):
    server, directory, actual, interface, scheduler = sql(
        "SELECT @@server_uuid,@@datadir,@@port,@@bind_address,@@event_scheduler").split("\t")
    need(str(uuid.UUID(server)) == server and port == actual and interface == "127.0.0.1"
         and scheduler == "OFF" and root.name.startswith("ats11b-") and root.resolve() == root
         and root.parent == Path(tempfile.gettempdir()).resolve()
         and Path(directory.replace("\\\\", "\\")).resolve() == root / "data", "fixture identity")
    return server


def state(sql, root, server, digest):
    p.verify_launch(sql, root, digest)
    return capture.snapshot(sql, root, digest, server)


def after_sessions(sql):
    # Hibernate updates users.updated_at on login and logout. Include every other
    # column, including the hash which must be NULL again after explicit logout.
    def columns(statement):
        rows = sql(statement)
        if statement.startswith("SELECT table_name,column_name FROM information_schema.columns "):
            fields = rows.splitlines()
            fields.remove("users\tupdated_at")
            return "\n".join(fields)
        return rows
    return p.contents(columns, p.TARGET, p.inventory(sql, p.TARGET))


def compare_target(sql, active, expected, *, baseline=None):
    sales, control = expected[0]
    names, definition, rows, generators = sales
    p.only_tables(sql)
    need(p.inventory(sql, p.TARGET) == names and capture.definitions(sql, p.TARGET, names) == definition
         and p.inventory(sql, p.CONTROL) == ["launch"]
         and capture.definitions(sql, p.CONTROL, ["launch"]) == control[1], "schema drift")
    same = (p.contents(sql, p.TARGET, names) == rows if baseline is None
            else after_sessions(sql) == baseline)
    need(same and p.generators(sql, p.TARGET) == generators
         and p.manifest(sql, active, p.TARGET) == expected[1],
         "post-commit data mismatch" if baseline is None else "post-cutover changes")


def issue(sql, active, port, old, new, prior, pins, validate):
    # A single-use claim belongs exclusively to this run's empty activation directory.
    # Keep both original proof files and the unmodified dump under a separate path.
    need(new != old and p.RELEASE == RELEASE and str(uuid.UUID(old)) == old
         and re.fullmatch("[0-9a-f]{64}", prior), "foreign identity required")
    need(active.name == "activation" and active.resolve() == active
         and identity(sql, active.parent, port) == new, "wrong activation target")
    validate()
    material = [RELEASE, PIN, old, new, prior, sorted((str(k), v) for k, v in pins.items()),
                secrets.token_hex(32)]
    fresh = sha256(json.dumps(material).encode()).hexdigest()
    need(fresh != prior and not (active/"receipt").exists(), "stale receipt")
    p.write_once(active/"reserved", fresh)
    sql(f"""USE {p.CONTROL};
        CREATE TEMPORARY TABLE checks(ok INT NOT NULL CHECK(ok=1));
        START TRANSACTION;
        UPDATE launch SET server_uuid=@@server_uuid,digest='{fresh}'
          WHERE id=1 AND BINARY release_id='{RELEASE}' AND BINARY digest='{prior}'
            AND BINARY server_uuid='{old}' AND BINARY @@server_uuid='{new}';
        INSERT INTO checks VALUES(ROW_COUNT()=1);
        COMMIT;""")
    validate(rebound=True)
    control(sql, fresh, new)
    need(p.matches(active/"reserved", fresh), "reservation changed")
    p.write_once(active/"receipt", fresh)
    p.verify_launch(sql, active, fresh)
    return fresh


def control(sql, digest, instance):
    need(sql(f"""SELECT id,release_id,digest,server_uuid,@@server_uuid FROM {p.CONTROL}.launch""")
         == f"1\t{RELEASE}\t{digest}\t{instance}\t{instance}", "control readback")


def return_proof(active, fresh, *, withdrawn):
    present, absent = ("held", "receipt") if withdrawn else ("receipt", "held")
    need(p.matches(active/"reserved", fresh) and p.matches(active/present, fresh)
         and not os.path.lexists(active/absent), "replacement proof drift")


@contextmanager
def boot(sql, root, port, label, deadline, check, *, sessions=False):
    check()
    key = secrets.token_hex(24)
    who = "'ats11b'@'127.0.0.1'"
    # The original server permits only SELECT. The replacement can also persist login/logout.
    extra = f"GRANT UPDATE ON {p.TARGET}.users TO {who};" if sessions else ""
    sql(f"CREATE USER {who} IDENTIFIED BY '{key}';")
    try:
        sql(f"""GRANT SELECT ON {p.TARGET}.* TO {who};
            GRANT SELECT ON {p.CONTROL}.launch TO {who}; {extra}""")
        fx = dict(PORT=port, USER="ats11b", PASSWORD=key, PUBLIC=root/"public",
                  PRIVATE=root/"private", RECEIPT=root/"receipt")
        check()
        with app.launch(fx, root, JAR, label, deadline, PIN) as proc:
            yield proc
    finally:
        sql(f"ALTER USER {who} ACCOUNT LOCK;")
        need(sql("SELECT account_locked FROM mysql.user WHERE user='ats11b' AND host='127.0.0.1'")
             == "Y", "account lock")


def request(proc, deadline, route, status, token=None, payload=None):
    need(app.owned(proc), "listener changed")
    headers = {"X-ATStudio-App-Mode": app.MODE, "X-ATStudio-Client-IP": app.j.HOST}
    if token:
        headers["Authorization"] = "Bearer " + token
    if route == app.STREAM:
        headers["Range"] = "bytes=2300-2650"
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload)
    conn = http.client.HTTPConnection(app.j.HOST, app.PORT, timeout=app.remaining(deadline))
    try:
        conn.request("GET" if body is None else "POST", "/api/"+route, body, headers)
        res = conn.getresponse()
        data = res.read(app.MAX_BODY+1)
        length = res.getheader("Content-Length")
        need(res.status == status, f"{route} expected {status}, got {res.status}")
        need(len(data) <= app.MAX_BODY and res.getheader("X-ATStudio-App-Mode") == app.MODE
             and (length is None or length == str(len(data)) and res.getheader("Transfer-Encoding") is None),
             "unexpected response")
        return data, res.headers
    finally:
        conn.close()


def public(proc, deadline, media):
    for case in (("tracks", None, 200), ("subscriptions", None, 200), (app.STREAM, None, 206)):
        app.check_read(case, *request(proc, deadline, case[0], case[2]), media)


def check_license(detail, code, dates):
    row = detail["data"]
    period, = row["periods"]
    ids = (row["id"], row["user"]["id"], row["track"]["id"])
    need(ids == (1, 2, 1) and all(type(n) is int for n in ids)
         and row["licenseCode"] == code and period["revoked"] is False, "license owner")
    fields = dict(orderId="fixture-initial-order", planName="STANDARD", userType="INDIVIDUAL",
                  rightsScope="Personal", rightsVersion="fixture-rights", termsVersion="fixture-terms",
                  startsOn=dates[0], endsOn=dates[1], validUntil=dates[1], title="Demo",
                  audioGeneration=2, audioSha256=app.j.SHA, isrc="ZZAAA2600001")
    need(type(period["audioGeneration"]) is int and all(period[k] == v for k, v in fields.items()),
         "license evidence")


def accounts(proc, deadline, login, code, dates, can_reverse):
    for actor, email in [("USER", app.ACTORS["USER"][1]), ("OTHER", app.j.BUYER),
                         ("ADMIN", app.ACTORS["ADMIN"][1])]:
        auth, _ = request(proc, deadline, "auth/login", 200, payload=dict(email=email, password=login))
        token = json.loads(auth)["data"]["accessToken"]
        need(isinstance(token, str) and token, "login")
        if actor == "USER":
            capture.reject(can_reverse, "post-cutover changes")
            print("reversal held during new persisted session")

        def read(route, status=200):
            return json.loads(request(proc, deadline, route, status, token)[0])

        if actor == "OTHER":
            other = read("users/me")["data"]
            need(type(other["id"]) is int and (other["id"], other["email"], other["role"]) == (3, email, "USER")
                 and other["isVerified"] is True and read("licenses/me")["dataList"] == [],
                 "other account")
            need(read("licenses/1", 404) == dict(status=404, error="Not Found",
                 errorCode="RESOURCE_NOT_FOUND", message="요청하신 정보를 찾을 수 없습니다."), "foreign license")
        else:
            for case in (("users/me", actor, 200), (app.ADMIN_PLANS, actor, 200 if actor == "ADMIN" else 403)):
                app.check_read(case, *request(proc, deadline, case[0], case[2], token), None)
            if actor == "USER":
                item, = read("licenses/me")["dataList"]
                track, = read("downloads/history/track-ids")["dataList"]
                need(item["licenseCode"] == code and item["id"] == 1 and type(item["id"]) is int
                     and type(track) is int and track == 1, "owner history")
                check_license(read("licenses/1"), code, dates)
        need(request(proc, deadline, "auth/logout", 204, token, {})[0] == b"", "logout")
        print(actor, "rights checked, logged out")


def run():
    need(__debug__ and os.name == "nt" and not app.j.listeners(), "idle Windows loopback required")
    need(app.MODE == "JOURNEY " + RELEASE and app.digest(JAR) == PIN, "pricing package")
    start = time.monotonic()
    deadline = start + 240
    with patch.object(p, "RELEASE", RELEASE), r.isolated() as (sql, root, port):
        login = "At!" + secrets.token_hex(8)
        password = r.hashed(login, root)
        proof = r.setup(sql, root, password)
        prior = p.transfer(sql, root, proof)
        code = seed(sql, password)
        dates = license_dates(sql, code)
        old = identity(sql, root, port)
        expected = state(sql, root, old, prior)
        media = (root/"public/tracks/audio/stream.mp3").read_bytes()
        bundle = root/"capture"
        bundle.mkdir()
        capture.dump(sql, root, port, bundle)
        pins = capture.disk(bundle)
        names = {"reserved", "receipt", *proof["files"], *(db+".sql" for db in capture.SCHEMAS)}
        need(set(pins) == {Path(n) for n in names} and len(pins) == 8, "capture incomplete")

        def original():
            need(identity(sql, root, port) == old == proof["instance"] and capture.disk(bundle) == pins
                 and state(sql, root, old, prior) == expected and expected[1] == proof["files"]
                 and p.contents(sql, p.SOURCE, p.inventory(sql, p.SOURCE)) == proof["source"]
                 and p.generators(sql, p.SOURCE) == proof["generators"]
                 and p.manifest(sql, root/"source") == proof["files"], "source drift")

        original()
        with r.isolated() as (target, base, dest):
            new = identity(target, base, dest)
            need(root != base and port != dest and old != new, "shared instance")
            copy = Path(shutil.copytree(bundle, base/"restore"))
            capture.restore(target, copy, old, prior, expected, pins)
            print("62+1 tables, four files, pending order, old UUID rejected")
            active = base/"activation"
            for kind in ("public", "private"):
                shutil.copytree(copy/kind, active/kind)

            def validate(*, rebound=False):
                original()
                need(identity(target, base, dest) == new and capture.disk(copy) == pins
                     and not app.j.listeners() and app.digest(JAR) == PIN, "replacement drift")
                need(p.manifest(target, active, p.TARGET) == expected[1], "active file mismatch")
                if not rebound:
                    need(capture.snapshot(target, copy, prior, old) == expected, "restored data mismatch")
                    capture.reject(lambda: p.verify_launch(target, copy, prior), "receipt disagreement")
                else:
                    compare_target(target, active, expected)
                need(license_dates(target, code) == dates, "rights drift")

            def activate():
                return issue(target, active, dest, old, new, prior, pins, validate)

            damaged = active/"private/notices/attachments/a.txt"
            damaged.write_bytes(b"drift")
            capture.reject(activate, "active file mismatch")
            need(not (active/"receipt").exists() and not (active/"reserved").exists(), "premature proof")
            shutil.copyfile(copy/damaged.relative_to(active), damaged)
            fresh = activate()
            capture.reject(lambda: p.verify_launch(target, copy, prior), "receipt disagreement")
            capture.reject(lambda: p.verify_launch(sql, active, fresh), "receipt disagreement")
            baseline = after_sessions(sql)

            def ready():
                validate(rebound=True)
                p.verify_launch(target, active, fresh)

            def can_reverse(*, settled_rows=None):
                need(identity(target, base, dest) == new, "replacement drift")
                control(target, fresh, new)
                return_proof(active, fresh, withdrawn=settled_rows is not None)
                compare_target(target, active, expected, baseline=baseline)
                if settled_rows is not None:
                    # From logout onward even the automatic user timestamps must stay fixed.
                    need(p.contents(target, p.TARGET, expected[0][0][0]) == settled_rows, "late write")

            print("altered attachment held, fresh proof verified, cross-use denied")
            with boot(target, active, dest, "replacement", deadline, ready, sessions=True) as proc:
                public(proc, deadline, media)
                accounts(proc, deadline, login, code, dates, can_reverse)
                can_reverse()
                settled = p.contents(target, p.TARGET, expected[0][0][0])
                (active/"receipt").rename(active/"held")
                capture.reject(lambda: p.verify_launch(target, active, fresh), "receipt disagreement")
                need(request(proc, deadline, "subscriptions", 503)[0] == b"", "failed to hold")
            can_reverse(settled_rows=settled)
            print("receipt withdrawn, HTTP 503, replacement stopped and account locked")

            # Inject one known change only into this stopped replacement's synthetic projection.
            # Never continue after an uncertain write or treat a real change as reversible.
            def set_revoked(value):
                need(target(f"""UPDATE {p.TARGET}.sales_entitlement SET revoked={value}
                    WHERE BINARY @@server_uuid='{new}' AND BINARY order_id='fixture-initial-order'
                      AND revoked={1-value} AND replaced_by IS NULL;
                    SELECT ROW_COUNT();""") == "1", "fixture projection write")

            set_revoked(1)
            capture.reject(lambda: license_dates(target, code), "license history")
            capture.reject(lambda: can_reverse(settled_rows=settled), "post-cutover changes")
            set_revoked(0)
            can_reverse(settled_rows=settled)
            need(license_dates(target, code) == dates and capture.disk(copy) == pins, "replacement changed")
            original()
            print("revoked grant held rollback, known fixture change reverted and rechecked")

        need(not base.exists() and not app.j.listeners(), "replacement cleanup")
        with boot(sql, root, port, "rollback", deadline, original) as proc:
            public(proc, deadline, media)
        original()
        print("rollback public catalog and range verified, original unchanged")
    need(not root.exists() and not app.j.listeners() and app.digest(JAR) == PIN, "cleanup incomplete")
    print("PASS CLEAN", PIN, "seconds", round(time.monotonic()-start, 3))


if __name__ == "__main__":
    need(len(sys.argv) == 1, "no operator arguments")
    run()
