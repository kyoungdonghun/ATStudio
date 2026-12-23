"""Frozen synthetic trial only. Run python -B -m scripts.sales_migration.check_closure."""
import secrets
import subprocess
import uuid
from unittest.mock import patch
from . import project as p, rehearse as r

PRICING_ID = "ats-local-18-20261220"
HEADER = b"ATSTUDIO-B2-EXCLUSIONS-V1\n"
FINANCIAL = {"billing_agreements", "user_subscriptions", "payment_orders", "subscription_payments"}


def preclose(sql, root, files):
    # This fixture approves only the two generated signup accounts and their known
    # records. Evidence requiring a retention decision (including any settlement,
    # inquiry, attachment or external registration) must stop before erasure.
    src, dst = p.inventory(sql, p.SOURCE), p.inventory(sql, p.TARGET)
    p.check_tables(src, dst)
    p.only_tables(sql)
    allowed = FINANCIAL | {"users", "subscriptions", "b2_trial_control", "b2_trial_members",
                           "tracks", "likes", "albums", "album_tracks", "album_likes",
                           "email_verification_tokens"}
    # The approved charge and refund must be present. A matching pair of
    # deleted or altered records can otherwise pass a relational check.
    query = p.pending_query() + """
        +(SELECT COUNT(*)<>3 FROM users)
        +(SELECT COUNT(*)<>1 FROM users WHERE id=1 AND role='ADMIN' AND is_verified=1
                 AND is_deleted=0 AND password IS NOT NULL)
        +(SELECT COUNT(*)<>2 FROM b2_trial_members)
        +(SELECT COUNT(*)<>2 FROM b2_trial_members m JOIN users u ON u.id=m.user_id
          WHERE m.source='SIGNUP' AND m.closing_at IS NULL AND u.role='USER' AND u.is_deleted=0
          AND ((u.id=7 AND u.is_verified=1) OR (u.id=41 AND u.is_verified=0)))
        +(SELECT COUNT(*) FROM email_verification_tokens WHERE user_id<>41)
        +(SELECT COUNT(*) FROM tracks WHERE user_id<>1)
        +(SELECT COUNT(*) FROM albums WHERE created_by<>1)
        +(SELECT COUNT(*)<>2 FROM billing_agreements)
        +(SELECT COUNT(*)<>2 FROM user_subscriptions)
        +(SELECT COUNT(*)<>3 FROM payment_orders)
        +(SELECT COUNT(*)<>2 FROM subscription_payments)
        +(SELECT COUNT(*)<>2 FROM subscription_payments p JOIN payment_orders o ON p.payment_order_id=o.id
          WHERE p.id=p.user_id AND o.id=p.id AND o.purpose='SUBSCRIBE' AND p.amount=100
            AND BINARY o.order_id=BINARY CONCAT('order-',p.id)
            AND BINARY p.pg_transaction_id=BINARY CONCAT('txn-',p.id)
            AND ((p.id=7 AND p.payment_status='DONE') OR (p.id=1 AND p.payment_status='REFUND')))
        +(SELECT COUNT(*)<>1 FROM payment_orders WHERE BINARY order_id='mandate'
          AND user_id=7 AND purpose='BILLING_AGREEMENT' AND status='DONE')
    """ + "".join(f"+(SELECT COUNT(*) FROM {t})" for t in src if t not in allowed)
    p.need(sql(f"USE {p.SOURCE}; {query}") == "0", "pre-close reconciliation")
    p.need(sql(f"SELECT id,closed_at,erasure_head FROM {p.SOURCE}.b2_trial_control")
           == "1\tNULL\t"+p.ZERO and (root/"independent.log").read_bytes() == HEADER, "open ledger")
    p.need(sql(f"SELECT id,closed_at,erasure_head FROM {p.TARGET}.b2_trial_control")
           == "1\tNULL\t"+p.ZERO and sql("SELECT " + "+".join(
               f"(SELECT COUNT(*) FROM {p.TARGET}.{t})" for t in dst if t != "b2_trial_control")
               + f"+(SELECT COUNT(*) FROM {p.CONTROL}.launch)") == "0", "target not fresh")
    p.need(not any((root/k).exists() for k in ("public","private","reserved","receipt","verified-head"))
           and p.manifest(sql, root/"source") == files, "fixture drift")
    return query


def close(sql, root, port, files):
    query = preclose(sql, root, files)
    with (root/"preclose.sql").open("x", encoding="ascii") as out:
        out.write(query)
    token = secrets.token_hex(24)
    sql(f"""CREATE USER 'close_fixture'@'127.0.0.1' IDENTIFIED BY '{token}';
        GRANT SELECT,INSERT,UPDATE,DELETE ON {p.SOURCE}.* TO 'close_fixture'@'127.0.0.1';""")
    (root/"fixture-input").write_text(port+"\n"+token, encoding="ascii")
    init = root/"fixture.gradle"
    init.write_text("""
allprojects {
    def work = new File(gradle.startParameter.initScripts.first().parent, '.').canonicalFile
    layout.buildDirectory.set(new File(work, 'compiled'))
    afterEvaluate {
        sourceSets.test.java.setSrcDirs([file('scripts/sales_migration')])
        sourceSets.test.java.include('ClosureProjectionTest.java')
        test { workingDir work }
    }
}
""")
    run = subprocess.run([str(r.ROOT/"gradlew.bat"), "--offline", "--no-daemon", "--max-workers=2",
                          "--project-cache-dir", str(root/"project-cache"), "-I", str(init),
                          "test", "--tests", "com.atstudio.atstudio.service.ClosureProjectionTest"],
                         cwd=r.ROOT, capture_output=True, timeout=240)
    if run.returncode:
        import re
        errors = re.findall(rb"(?:[\w.]+(?:Exception|Error)|[\w.]+\.java:\d+)", run.stderr+run.stdout)
        raise RuntimeError("offline close test failed", errors[:10])
    return (root/"verified-head").read_text()


def seed_open_source(sql, root):
    with (root/"independent.log").open("xb") as ledger:
        ledger.write(HEADER)
    ddl = [f.read_text(encoding="utf-8-sig") for f in r.DDL]
    for db, schema in [(p.SOURCE, ddl[:1]), (p.TARGET, ddl)]:
        sql(f"CREATE DATABASE {db}; USE {db};\n"+"\n".join(schema))
    sql(f"""CREATE DATABASE {p.CONTROL};
        CREATE TABLE {p.CONTROL}.launch(id INT PRIMARY KEY CHECK(id=1),release_id VARCHAR(64) NOT NULL,
          digest CHAR(64) NOT NULL,server_uuid VARCHAR(36) NOT NULL) ENGINE=InnoDB;""")
    password = r.hashed(secrets.token_hex(16), root)
    plans = (r.ROOT/"src/main/resources/seed.sql").read_text(encoding="utf-8-sig")
    sql(f"""USE {p.SOURCE};
        {plans}
        INSERT INTO users(id,nickname,email,password,is_verified,role,refresh_token) VALUES
           (1,'admin','admin@example.invalid','{password}',1,'ADMIN','retired'),
           (7,'seven','seven@example.invalid','trial',1,'USER',NULL),
           (41,'pending','pending@example.invalid','trial',0,'USER',NULL);
        INSERT INTO b2_trial_members(user_id,trial_key,source)
          VALUES(7,'{uuid.uuid4()}','SIGNUP'),(41,'{uuid.uuid4()}','SIGNUP');
        INSERT INTO email_verification_tokens(user_id,token,expires_at) VALUES(41,'temporary',NOW());
        INSERT INTO tracks(title,bpm,tonality,audio_file,stream_audio_file,stream_required,
            audio_generation,user_id,is_active,play_count,download_count,like_count,duration)
          VALUES('Generated',100,'C','tracks/audio/source.wav','tracks/audio/stream.mp3',1,2,1,1,77,88,2,2);
        INSERT INTO likes(user_id,track_id) VALUES(7,1),(1,1);
        INSERT INTO albums(title,created_by,like_count) VALUES('Album',1,1);
        INSERT INTO album_tracks VALUES(1,1,1);
        INSERT INTO album_likes(user_id,album_id) VALUES(7,1);""")
    # Owner 7 exercises Java erasure. Owner 1 survives it so that the projector
    # must explicitly exclude a finalized refund and expired entitlement.
    for owner, status in ((7, "DONE"), (1, "REFUND")):
        sql(f"""USE {p.SOURCE};
            INSERT INTO billing_agreements(id,user_id,provider,status,provider_customer_key)
                VALUES({owner},{owner},'TOSS','CANCELLED','customer-{owner}');
            INSERT INTO user_subscriptions(id,user_id,subscription_id,billing_cycle,status,started_at,expires_at)
                VALUES({owner},{owner},1,'MONTHLY','EXPIRED','2025-01-01','2025-02-01');
            INSERT INTO payment_orders(id,order_id,user_id,purpose,provider,status,subscription_id,
                    user_subscription_id,billing_agreement_id,billing_cycle,amount,expires_at,confirmed_at,pg_transaction_id)
                VALUES({owner},'order-{owner}',{owner},'SUBSCRIBE','TOSS','DONE',1,
                    {owner},{owner},'MONTHLY',100,'2025-01-02','2025-01-01','txn-{owner}');
            INSERT INTO subscription_payments(id,user_id,user_subscription_id,subscription_id,payment_order_id,
                    billing_agreement_id,billing_cycle,provider,amount,payment_status,pg_transaction_id)
                VALUES({owner},{owner},{owner},1,{owner},{owner},'MONTHLY','TOSS',100,'{status}','txn-{owner}');""")
    sql(f"""INSERT INTO {p.SOURCE}.payment_orders(order_id,user_id,purpose,provider,status,subscription_id,
            billing_agreement_id,user_subscription_id,billing_cycle,amount,expires_at,confirmed_at,pg_transaction_id)
        VALUES('mandate',7,'BILLING_AGREEMENT','TOSS','DONE',1,7,7,'MONTHLY',0,'2025-01-02',
               '2025-01-01','billing-agreement-mandate')""")
    audio = root/"source/public/tracks/audio"
    audio.mkdir(parents=True)
    (root/"source/private").mkdir()
    for args in [["-f","lavfi","-i","sine=frequency=440:duration=2","-c:a","pcm_s16le",audio/"source.wav"],
                 ["-i",audio/"source.wav","-c:a","libmp3lame","-b:a","128k",audio/"stream.mp3"]]:
        subprocess.run([str(p.FFMPEG),"-nostdin","-v","error","-xerror",*args],
                       check=True, cwd=root, timeout=20)
    return p.manifest(sql, root/"source")


def retained(sql, db):
    # Compare the synthetic identity in memory without outputting individual fields.
    admin = sql(f"""SELECT SHA2(JSON_ARRAY(id,nickname,email,password,phone_company,phone_personal,
        is_verified,role,job,company_name,user_type,is_deleted,created_at,updated_at),256)
        FROM {db}.users WHERE id=1 AND role='ADMIN' AND is_verified=1 AND is_deleted=0""")
    p.need(len(admin) == 64, "admin identity")
    p.need(sql(f"SELECT COUNT(*) FROM {db}.subscriptions WHERE is_active=1") == "6", "plans")
    return admin, p.contents(sql, db, ["subscriptions", "album_tracks"])


def preserved_source(sql):
    p.need(sql(f"SELECT refresh_token='retired' FROM {p.SOURCE}.users WHERE id=1") == "1",
           "source admin session")
    # MySQL can omit AUTO_INCREMENT=1 for unopened empty tables. Read every
    # table before comparing the exact generator set, including unused keys.
    sql("".join(f"SELECT COUNT(*) FROM {p.SOURCE}.{t};" for t in p.inventory(sql, p.SOURCE)))
    # A refund changing to DONE still has a coherent order and owner. Pin all
    # retained fields before erasure while omitting the trial member's rows.
    columns = sql(f"""SELECT table_name,column_name FROM information_schema.columns
                      WHERE table_schema='{p.SOURCE}' ORDER BY ordinal_position""").splitlines()
    queries = []
    for table in sorted(FINANCIAL):
        names = [row.split("\t")[1] for row in columns if row.startswith(table+"\t")]
        p.need(names and all(name.isidentifier() for name in names), "financial columns")
        fields = ",".join(f"HEX(CAST(`{name}` AS BINARY))" for name in names)
        queries.append(f"SELECT '{table}',SHA2(JSON_ARRAY({fields}),256) FROM {p.SOURCE}.{table} "
                       "WHERE user_id=1 ORDER BY id;")
    evidence = sql("\n".join(queries))
    p.need([row.split("\t")[0] for row in evidence.splitlines()] == sorted(FINANCIAL),
           "retained financial records")
    return (retained(sql, p.SOURCE), p.contents(sql, p.SOURCE, ["tracks", "albums"]),
            p.generators(sql, p.SOURCE), evidence)


def project_closed(sql, root, files, head, before):
    p.need(preserved_source(sql) == before, "closure changed retained records")
    for table in FINANCIAL:
        p.need(sql(f"SELECT id,user_id FROM {p.SOURCE}.{table}") == "1\t1", "payment ownership")
    names = p.inventory(sql, p.SOURCE)
    proof = dict(source=p.contents(sql, p.SOURCE, names), schema=p.fingerprint(sql, p.SOURCE, names),
                 target_schema=p.fingerprint(sql, p.TARGET, p.inventory(sql, p.TARGET)), files=files,
                 recordings={"1": ("2", files["public/tracks/audio/source.wav"][1], "ZZAAA2600001")},
                 control_schema=p.fingerprint(sql, p.CONTROL, ["launch"]), generators=p.generators(sql, p.SOURCE),
                 instance=sql("SELECT @@server_uuid"), linked=["1"], listen_only=[], admins=["1"],
                 active=["1"], retired=True, reconciled=True, head=head)
    ledger = p.file_hash(root/"independent.log")
    launch = p.transfer(sql, root, proof)
    for db in (p.SOURCE, p.TARGET):
        p.need(sql(f"SELECT id,role FROM {db}.users") == "1\tADMIN", "admin roster")
        p.need(retained(sql, db) == before[0], "retained admin, prices or album links")
        p.need(sql(f"SELECT user_id,track_id FROM {db}.likes") == "1\t1", "retained like")
        for table in ("album_likes", "email_verification_tokens", "b2_trial_members", "b2_trial_file_cleanup"):
            p.need(sql(f"SELECT COUNT(*) FROM {db}.{table}") == "0", table)
        p.need("users\t42" in p.generators(sql, db).splitlines(), "next user id")
    p.need(sql(f"SELECT refresh_token IS NULL FROM {p.TARGET}.users") == "1", "session retirement")
    p.need(sql(f"SELECT play_count,download_count,like_count FROM {p.SOURCE}.tracks") == "77\t88\t2", "source counters")
    p.need(sql(f"SELECT like_count FROM {p.SOURCE}.albums") == "1", "source album")
    p.need(sql(f"SELECT play_count,download_count,like_count FROM {p.TARGET}.tracks") == "0\t0\t1", "reset")
    p.need(sql(f"SELECT like_count FROM {p.TARGET}.albums") == "0", "album reset")
    p.need(sql(f"SELECT track_id,audio_generation,audio_sha256,isrc FROM {p.TARGET}.sales_recording")
           == "1\t2\t"+files["public/tracks/audio/source.wav"][1]+"\tZZAAA2600001", "recording")
    p.need(sql(f"SELECT id,closed_at,erasure_head FROM {p.TARGET}.b2_trial_control")
           == "1\tNULL\t"+p.ZERO, "new target control")
    p.need(p.manifest(sql, root, p.TARGET) == files and len(files) == 2, "audio")
    # Simulate new activity only in the destination. Duplicate refusal must preserve it.
    sql(f"UPDATE {p.TARGET}.tracks SET play_count=3 WHERE id=1")
    target = p.inventory(sql, p.TARGET)
    expected = p.contents(sql, p.TARGET, target)
    try:
        p.transfer(sql, root, proof)
    except ValueError as exc:
        if str(exc) != "already claimed":
            raise
    else:
        raise AssertionError("duplicate transfer")
    p.verify_launch(sql, root, launch)
    p.need(p.contents(sql, p.TARGET, target) == expected and
           sql(f"SELECT play_count FROM {p.TARGET}.tracks") == "3", "post-launch activity")
    p.need(p.contents(sql, p.SOURCE, names) == proof["source"] and preserved_source(sql) == before
           and p.manifest(sql, root/"source") == files and p.file_hash(root/"independent.log") == ledger,
           "closed source changed")
    print("PASS", PRICING_ID, "2 erased, 1 admin, 6 plans, 2 audio hashes, likes 1/0, next ID 42, repeat rejected")


def main():
    with r.isolated() as (sql, root, port), patch.object(p, "RELEASE", PRICING_ID):
        files = seed_open_source(sql, root)
        before = preserved_source(sql)
        head = close(sql, root, port, files)
        print("Java closure passed", flush=True)
        project_closed(sql, root, files, head, before)


if __name__ == "__main__":
    main()
