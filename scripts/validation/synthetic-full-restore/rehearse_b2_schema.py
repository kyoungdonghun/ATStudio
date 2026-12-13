"""Offline B2 schema rehearsal. No target, credential or migration input is accepted."""
import hashlib
import json
from pathlib import Path
import queue
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import windows_roundtrip as sandbox

ROOT = sandbox.ROOT
BASE = "1649de5da033eb3142301490559097e3307c23be"
SQL = "src/main/resources/schema.sql"
STEPS = ("manual-wi007-billing-mail.sql",
         "manual-wi20261203-001-subscription-pricing.sql",
         "manual-wi20261203-002-mail-campaigns.sql",
         "manual-wi20261203-003-operational-mail.sql",
         "manual-wi20261212-011-b2-trial.sql")
MAIL = {"billing_mail_notices"}
PRICES = {"subscription_price_changes", "subscription_price_decisions"}
CAMPAIGNS = {"mail_campaigns", "campaign_recipients", "marketing_choices"}
TRIAL = {"b2_trial_control", "b2_trial_members", "b2_trial_file_cleanup"}
ADDITIONS = MAIL | PRICES | CAMPAIGNS | TRIAL
EXPECTED = (43, 520, 234, 91, "5d6a7efed1239242fff1c4bedaf0d4ab17741330314ce477d2ec836f01479e5c")
META = """
SET SESSION group_concat_max_len=1048576;
SELECT (SELECT count(*) FROM information_schema.tables WHERE table_schema=DATABASE() AND table_type='BASE TABLE'),
       count(*),
       (SELECT count(*) FROM information_schema.statistics WHERE table_schema=DATABASE()),
       (SELECT count(*) FROM information_schema.referential_constraints WHERE constraint_schema=DATABASE()),
       SHA2(GROUP_CONCAT(CONCAT_WS('#',table_name,column_name,column_type,is_nullable,IFNULL(column_default,'NULL'),extra)
           ORDER BY table_name,column_name SEPARATOR '|'),256)
FROM information_schema.columns WHERE table_schema=DATABASE();
"""
SEED = """
INSERT INTO users(id,nickname,email,role) VALUES
(1,'fixture-admin','admin@example.invalid','ADMIN'),(2,'fixture-user','user@example.invalid','USER');
INSERT INTO user_consents (user_id,consent_type,policy_version) VALUES (2,'TERMS_OF_SERVICE','fixture');
INSERT INTO subscriptions (id,name,user_type,price_monthly,price_yearly,download_per_day,max_whitelist_channels)
VALUES (1,'STANDARD','INDIVIDUAL',1000,10000,3,1);
INSERT INTO user_subscriptions(user_id,subscription_id,billing_cycle,status,started_at,expires_at)
VALUES (2,1,'MONTHLY','CANCELLED','2026-12-01','2027-01-01');
INSERT INTO tracks(id,title,bpm,tonality,user_id,audio_file,stream_audio_file,stream_required,is_active)
VALUES (1,'First',100,'D',1,'fixture/1.wav','fixture/1.mp3',1,1),
       (2,'Inactive',80,'G',1,'fixture/2.wav','fixture/2.mp3',1,0);
INSERT INTO tags(id,name,type) VALUES (1,'Fixture','INSTRUMENT');
INSERT INTO track_tags(track_id,tag_id) VALUES(1,1);
INSERT INTO albums(id,title,created_by) VALUES (1,'Fixture',1);
INSERT INTO album_tracks(album_id,track_id) VALUES(1,1);
INSERT INTO track_downloads(user_id,track_id) VALUES (2,1);
INSERT INTO licenses(user_id,track_id,license_code) VALUES (2,1,'00000000-0000-4000-8000-000000000001');
INSERT INTO questions(user_id,title,content,category) VALUES (2,'Previous','Fixture','COPYRIGHT');
INSERT INTO site_settings(setting_key,setting_value) VALUES ('fixture-ids','[1]');
"""


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def emit(**data):
    print(json.dumps(data, sort_keys=True), flush=True)


def verify_candidate(work, env, schema, port, password):
    jar, = (ROOT / "build/WI-20261212-ATS-011/out/libs").glob("*-b2-test.jar")
    with zipfile.ZipFile(jar) as archive:
        classes = "BOOT-INF/classes/"
        sandbox.require(classes + "atstudio-b2-test" in archive.namelist()
                        and classes + "com/atstudio/atstudio/config/B2TestRelease.class" in archive.namelist()
                        and not any("/FixedTrack221" in name for name in archive.namelist()), "B2 package")
    site = "https://atmusic.co.kr"
    ledger = work / "trial-exclusions"
    ledger.write_bytes(b"ATSTUDIO-B2-EXCLUSIONS-V1\n")
    config = dict(env, SERVER_ADDRESS="127.0.0.1", SERVER_PORT="0", SPRING_SQL_INIT_MODE="never",
                  APP_B2_TRIAL_LEDGER=str(ledger),
                  SPRING_JPA_HIBERNATE_DDL_AUTO="validate", SPRING_DATASOURCE_USERNAME="fixture_app",
                  SPRING_DATASOURCE_PASSWORD=password, JWT_SECRET=secrets.token_hex(48),
                  SPRING_DATASOURCE_URL=f"jdbc:mysql://127.0.0.1:{port}/{schema}?serverTimezone=Asia/Seoul",
                  PAYMENT_BILLING_KEY_ACTIVE_KEY_ID="fixture", PAYMENT_BILLING_KEY_0_ID="fixture",
                  PAYMENT_BILLING_KEY_0_SECRET=secrets.token_hex(32), APP_BASE_URL=site,
                  APP_MAIL_TRANSPORT="smtp", MAIL_FROM="noreply@atmusic.co.kr", MAIL_HOST="127.0.0.1",
                  MAIL_PORT="19125", MAIL_USERNAME="atstudio-app", MAIL_PASSWORD=secrets.token_hex(32),
                  MAIL_SMTP_AUTH="true", APP_MAIL_SMTP_EXTERNAL_DELIVERY="true", APP_MAIL_BILLING_ENABLED="true",
                  APP_MAIL_BILLING_DISPATCH_ENABLED="true", APP_MAIL_BILLING_CONTACT_EMAIL="test.operator@gmail.com",
                  TOSS_CLIENT_KEY="test_ck_fixture", TOSS_SECRET_KEY="test_sk_fixture",
                  TOSS_BILLING_AUTH_SUCCESS_URL=site + "/subscriptions/checkout/success",
                  TOSS_BILLING_AUTH_FAIL_URL=site + "/subscriptions/checkout/fail",
                  APP_CONSENT_POLICY_BIND_AT_SIGNUP="true", APP_CONSENT_POLICY_TERMS_OF_SERVICE_TEXT="fixture",
                  APP_CONSENT_POLICY_PRIVACY_COLLECTION_AND_USE_TEXT="fixture", APP_CONSENT_POLICY_MARKETING_TEXT="fixture")
    # The fixture has no orders, pending notices or campaigns. Do not allow a live local SMTP hop.
    with socket.socket() as guard:
        guard.bind(("127.0.0.1", 19125))
        args = [sandbox.JAVA, "-Xmx512m", "-Dhttps.proxyHost=127.0.0.1", "-Dhttps.proxyPort=19125", "-jar", jar]
        process = subprocess.Popen(args, cwd=work, env=config, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        lines = queue.Queue()

        def consume():
            for line in process.stdout:
                lines.put(line)
            lines.put(None)

        reader = threading.Thread(target=consume, daemon=True)
        reader.start()
        failed, started = [], False
        try:
            until = time.monotonic() + 100
            while time.monotonic() < until:
                raw = lines.get(timeout=100)
                if raw is None:
                    break
                if b"Started " in raw and b"Application in " in raw:
                    started = True
                    break
                kind = re.search(rb"Caused by: ([.a-zA-Z0-9$]+)", raw)
                if kind:
                    failed.append(kind.group(1).decode())
        finally:
            sandbox.stop(process)
            reader.join(5)
        emit(classified_jar=sandbox.sha(jar), hibernate_validate=started, account="SELECT", causes=failed[-3:])
        sandbox.require(started, "packaged validate startup")


def exercise(work, env, client, port, old, current, steps):
    retained, fresh = ("ats_disposable_20261212_" + secrets.token_hex(4) for _ in range(2))
    sandbox.require(retained != fresh, "schema collision")

    def query(sql, name=None, *, refused=None):
        args = client + ([name] if name else [])
        result = subprocess.run(args, input=sql.encode("utf-8"), cwd=work, env=env,
                                timeout=45, capture_output=True)
        if result.returncode:
            error = re.search(rb"ERROR (\d+)", result.stderr)
            code = int(error.group(1)) if error else 0
            if code == refused:
                return ""
            raise RuntimeError(f"unexpected MySQL error {code}")
        sandbox.require(refused is None, "invalid write accepted")
        return result.stdout.decode("utf-8").rstrip("\r\n")

    def profile(name):
        fields = query(META, name).split("\t")
        return (*map(int, fields[:4]), fields[4])

    def tables(name):
        names = set(query("SHOW TABLES", name).splitlines())
        sandbox.require(all(re.fullmatch("[a-z_0-9]+", t) for t in names), "table shape")
        return names

    def snapshot(names):
        # Only this generated fixture is visible to this isolated server.
        raw = query("".join("SELECT '" + t + "', " + t + ".* FROM " + t + ";\n" for t in sorted(names)), retained)
        return sorted(raw.splitlines())

    def ddl(name, names):
        text = query("".join("SHOW CREATE TABLE " + t + ";\n" for t in sorted(names)), name)
        return re.sub(r" AUTO_INCREMENT=[0-9]+", "", text)

    for name, schema in ((retained, old), (fresh, current)):
        query("CREATE DATABASE " + name + " CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        query(schema.decode("utf-8"), name)

    before = profile(retained)
    initial = tables(retained)
    target = tables(fresh)
    emit(version=query("SELECT VERSION()"), baseline=before, target=profile(fresh))
    sandbox.require(before == EXPECTED and initial.isdisjoint(ADDITIONS), "baseline does not match reviewed VPS aggregate")
    sandbox.require(initial | ADDITIONS == target and len(target) == 52, "unexpected target")
    query(SEED, retained)
    rows = snapshot(initial)
    emit(seed_rows=len(rows), populated_tables=len({row.split("\t")[0] for row in rows}))
    expected = initial.copy()
    for index, (file, added) in enumerate(zip(STEPS, (MAIL, PRICES, CAMPAIGNS, set(), TRIAL), strict=True)):
        sandbox.require(tables(retained) == expected, "partial schema detected")
        if index == 3:
            sandbox.require("PRIVACY_ACCESS" not in ddl(retained, {"questions"}) and
                            "OPERATOR_INQUIRY" not in ddl(retained, MAIL), "final step already applied or partial")
        query(steps[file].decode("utf-8"), retained)
        expected.update(added)
        sandbox.require(tables(retained) == expected, "unexpected table change")
        sandbox.require(snapshot(initial) == rows, "fixture change")
        sandbox.require(profile(retained) != EXPECTED, "replay preflight would accept partial or complete schema")
        emit(step=index+1, name=file, tables=len(expected), baseline_replay_rejected=True, rows_unchanged=True)

    schema_after, reference = ddl(retained, target), ddl(fresh, target)
    emit(migrated=profile(retained), ddl_sha=digest(schema_after.encode()), same_ddl=schema_after == reference)
    if schema_after != reference:
        emit(drift=[name for name in sorted(target) if ddl(retained, {name}) != ddl(fresh, {name})])
    sandbox.require(profile(retained) == profile(fresh) and schema_after == reference, "target definition mismatch")

    def notice(kind, owner):
        return ("INSERT INTO billing_mail_notices(fingerprint,user_id,event_key,kind,details,status,created_at,updated_at)"
                f" VALUES(SHA2('{kind}',256),{owner},'fixture','{kind}','fixture','PENDING',NOW(),NOW());")

    query("START TRANSACTION; INSERT INTO questions(user_id,title,content,category) "
          "VALUES(2,'After','Fixture','PRIVACY_ACCESS');" + notice("INQUIRY_RECEIVED", 2) +
          notice("OPERATOR_INQUIRY", "NULL") + notice("PRICE_CONSENT_REQUESTED", 2) + "ROLLBACK;", retained)
    query("START TRANSACTION;" + notice("INQUIRY_RECEIVED", "NULL") + "ROLLBACK;", retained, refused=3819)
    query("START TRANSACTION;" + notice("OPERATOR_INQUIRY", 2) + "ROLLBACK;", retained, refused=3819)
    control = ["b2_trial_control\t1\tNULL\t" + "0" * 64]
    sandbox.require(snapshot(initial) == rows and snapshot(ADDITIONS) == control, "unexpected retained rows")
    emit(valid_probes=4, invalid_audience_rejected=2, preserved_rows=len(rows), new_table_rows=1, singleton=True)
    password = secrets.token_hex(24)
    query(f"CREATE USER 'fixture_app'@'127.0.0.1' IDENTIFIED BY '{password}';"
          f"GRANT SELECT ON {retained}.* TO 'fixture_app'@'127.0.0.1';")
    verify_candidate(work, env, retained, port, password)
    sandbox.require(snapshot(initial) == rows and snapshot(ADDITIONS) == control, "unexpected app startup change")


def main():
    sandbox.require(len(sys.argv) == 1, "This rehearsal takes no arguments")
    old = subprocess.check_output(["git", "show", BASE + ":" + SQL], cwd=ROOT)
    current = (ROOT / SQL).read_bytes()
    steps = {name: (ROOT / "scripts/database" / name).read_bytes() for name in STEPS}
    emit(files={file: digest(blob) for file, blob in {BASE: old, SQL: current, **steps}.items()})
    parent = ROOT / "build/WI-20261212-ATS-011"
    parent.mkdir(parents=True, exist_ok=True)
    sandbox.require(parent.resolve() == parent and parent.is_relative_to(ROOT), "workspace")
    with tempfile.TemporaryDirectory(prefix="mysql-", dir=parent) as name:
        work = Path(name).resolve()
        sandbox.require(work.parent == parent and work.name.startswith("mysql-"), "private workspace")
        env = sandbox.env_for(work)
        with sandbox.database(work, "fixture", env) as (client, port, _):
            exercise(work, env, client, port, old, current, steps)
    emit(result="PASS", workspace_removed=not work.exists())


if __name__ == "__main__":
    main()
