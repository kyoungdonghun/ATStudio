"""Disposable loopback DB and two restores. Optional --restic uses a fresh local repo."""
import hashlib
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import windows_roundtrip as sandbox
import b2_ledger_roundtrip as backup

ROOT = sandbox.ROOT
BASE = ROOT / "build/WI-20261212-ATS-012"
CLASS = "com.atstudio.atstudio.service.B2TrialErasureMysqlFixture"
# Independent names from the reviewed 52-table inventory and three candidate DDL files.
TRIAL_TABLES = frozenset(b"""
    users subscriptions tags social_accounts user_consents user_subscriptions
    company_certifications company_certification_documents company_certification_audit_logs
    tracks playlists whitelist_channels whitelist_export_batches whitelist_export_items
    questions notices track_tags playlist_tracks track_downloads likes licenses billing_agreements
    payment_orders subscription_payments payment_settlement_import_attempts payment_settlements
    payment_refunds payment_entitlement_corrections payment_reconciliation_incidents payment_receipts
    payment_operation_audit_logs answers question_attachments notice_attachments albums album_tracks
    album_likes email_verification_tokens password_reset_tokens site_settings admin_operation_audit_logs
    admin_subscription_corrections storage_mutations billing_mail_notices subscription_price_changes
    subscription_price_decisions mail_campaigns campaign_recipients marketing_choices b2_trial_control
    b2_trial_members b2_trial_file_cleanup
""".split())
SALES_TABLES = frozenset(b"""
    sales_recording sales_license_period sales_entitlement sales_entitlement_decision sales_order_quote
    sales_order_consent sales_order_period sales_order_terms sales_payment_period sales_refund_case
""".split())


def compile_java():
    # Do not touch shared outputs, the ordinary Gradle cache or another WI's review files.
    init = BASE / "erasure.gradle"
    init.write_text("""
allprojects {
    layout.buildDirectory.set(file("build/WI-20261212-ATS-012/gradle"))
    afterEvaluate {
        tasks.register("erasureClasses") {
            dependsOn testClasses
            doLast { file("build/WI-20261212-ATS-012/java-path.txt").text = sourceSets.test.runtimeClasspath.asPath }
        }
    }
}
""", encoding="ascii")
    result = subprocess.run([ROOT / "gradlew.bat", "--offline", "--project-cache-dir", BASE / "cache",
                             "-I", init, "-Pb2Test=true", "--max-workers=2", "erasureClasses"],
                            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=240)
    if result.returncode:
        (BASE / "fixture-compilation.log").write_bytes(result.stdout)
        raise RuntimeError("Erasure fixture did not compile")
    return (BASE / "java-path.txt").read_text(encoding="utf-8")


def inventory_matches(sql, db, names):
    return set(sql(b"SHOW FULL TABLES", db).splitlines()) == {name + b"\tBASE TABLE" for name in names}


def verify_closed_files(expected, actual):
    # The fixture retains the shared thumbnail and both track files.
    sandbox.require(len(expected) == 3 and actual == expected, "closed file manifest drift")


def verify_closed_record(expected, actual, expected_head, actual_head):
    sandbox.require(re.fullmatch(rb"[0-9a-f]{64}", expected_head)
                    and expected.endswith(b"\nCLOSE " + expected_head + b"\n"), "invalid closing record")
    sandbox.require(actual == expected, "closing record drift")
    sandbox.require(actual_head == expected_head, "closed head drift")


def check_candidate(sql, db):
    def fingerprints(names):
        # Hex encodes field bytes without confusing SQL NULL with the literal string "NULL".
        columns = sql(b"SELECT table_name,column_name FROM information_schema.columns "
                      b"WHERE table_schema=DATABASE() ORDER BY table_name,ordinal_position", db)
        fields = {name: [] for name in names}
        for row in columns.splitlines():
            table, column = row.split(b"\t")
            if table in fields:
                fields[table].append(b"HEX(CAST(`" + column + b"` AS BINARY))")
        result = {}
        for name, expressions in fields.items():
            rows = sql(b"SELECT " + b",".join(expressions) + b" FROM `" + name + b"`", db)
            result[name] = hashlib.sha256(b"\n".join(sorted(rows.splitlines(keepends=True)))).digest()
        return result

    sandbox.require(inventory_matches(sql, db, TRIAL_TABLES), "baseline table inventory")
    before = fingerprints(TRIAL_TABLES)
    scripts = [(ROOT / "src/salesCandidate/resources" / name).read_bytes()
               for name in ("sales-order-evidence.sql", "sales-license-evidence.sql", "sales-refund.sql")]
    declared = re.findall(rb"(?m)^CREATE TABLE (\w+)", b"\n".join(scripts))
    sandbox.require(len(declared) == len(SALES_TABLES) == 10 and set(declared) == SALES_TABLES
                    and not TRIAL_TABLES.intersection(SALES_TABLES), "candidate declarations")
    for ddl in scripts:
        sql(ddl, db)
    sandbox.require(inventory_matches(sql, db, TRIAL_TABLES | SALES_TABLES), "candidate table inventory")
    sandbox.require(before == fingerprints(TRIAL_TABLES), "baseline rows changed")
    sandbox.require(all(sql(b"SELECT COUNT(*) FROM `" + name + b"`", db).strip() == b"0"
                        for name in SALES_TABLES), "candidate rows")
    print("PASS 52 unchanged row fingerprints and 10 empty candidate tables", flush=True)


def capture(work, dump, query):
    repo = work / "capture"
    repo.mkdir()
    source = work / "before"
    ledger = work / backup.LEDGER
    initial = ledger.read_bytes()
    fingerprint = query(b"SELECT SHA2(CONCAT('trial-key:',trial_key),256) FROM b2_trial_members WHERE user_id=3")
    head = b"SELECT erasure_head FROM b2_trial_control WHERE id=1"
    prior = query(head)
    sandbox.require(initial.endswith(f" {prior}\n".encode("ascii")), "initial witness")
    sql_file = source / "database.sql"
    sql_file.write_bytes(dump)
    expected = backup.manifest(source)
    sandbox.require(len(expected) == 7 and sum(n.startswith("public/") for n in expected) == 4
                    and sum(n.startswith("private/") for n in expected) == 2, "capture inventory")
    cmd, snapshot_id = backup.check_capture(repo, source, expected)
    sql_file.unlink()

    def restore(folder):
        target = work / folder
        sandbox.require(not target.exists(), "restore target occupied")
        sandbox.run([*cmd, "restore", snapshot_id, "--target", target, "--verify"], repo, sandbox.env_for(repo))
        sandbox.require(backup.manifest(target) == expected, "restored inventory")
        recovered = (target / "database.sql").read_bytes()
        sandbox.require(recovered == dump, "restored SQL bytes")
        (target / "database.sql").unlink()
        print("PASS restic verified SQL and six files", folder, flush=True)
        return recovered

    def supply_authority():
        latest = query(head)
        sandbox.require(latest != prior and query(b"SELECT COUNT(*) FROM users WHERE id=3") == "0",
                        "withdrawal witness")
        try:
            backup.verify_authority(initial, initial, fingerprint, latest)
        except RuntimeError as error:
            sandbox.require(str(error) == "untrusted ledger", "unexpected refusal")
        else:
            raise RuntimeError("stale ledger accepted")
        witness = work / "withdrawal.log"
        ledger.rename(witness)
        backup.verify_authority(witness.read_bytes(), initial, fingerprint, latest)
        shutil.copyfile(witness, ledger)
        backup.verify_authority(ledger.read_bytes(), initial, fingerprint, latest)
        print("PASS stale ledger refused and latest witness supplied", flush=True)

    return restore, supply_authority


def exercise(cp, work, restic=False):
    env = sandbox.env_for(work)
    db1, db2, db3 = ("ats_erasure_" + secrets.token_hex(8) for _ in range(3))
    password = secrets.token_hex(24)
    with sandbox.database(work, "fixture", env) as (client, port, ini):
        def sql(payload, name=None):
            return sandbox.run(client + ([name] if name else []), work, env, payload)

        sql(("CREATE USER 'trial_fixture'@'127.0.0.1' IDENTIFIED BY '" + password + "';").encode("ascii"))
        sql(b"CREATE DATABASE fixture_control;"
            b"CREATE TABLE fixture_control.sale_start(id INT PRIMARY KEY,closed_head CHAR(64) NOT NULL) ENGINE=InnoDB;"
            b"GRANT SELECT,INSERT ON fixture_control.sale_start TO 'trial_fixture'@'127.0.0.1';")
        for db in (db1, db2, db3):
            sql((f"CREATE DATABASE {db} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
                 f"GRANT SELECT,INSERT,UPDATE,DELETE ON {db}.* TO 'trial_fixture'@'127.0.0.1';").encode("ascii"))
        sql((ROOT / "src/main/resources/schema.sql").read_bytes(), db1)
        sandbox.require(len(TRIAL_TABLES) == 52 and inventory_matches(sql, db1, TRIAL_TABLES), "source inventory")

        def counters(name):
            return sql(b"SELECT t.like_count,t.download_count,a.like_count,t.play_count FROM tracks t "
                       b"JOIN albums a ON a.id=t.id ORDER BY t.id", name).split()

        def profiles(name):
            return sql(b"SELECT * FROM users WHERE id IN (1,2,5) ORDER BY id", name)

        def closed_head(name):
            return sql(b"SELECT erasure_head FROM b2_trial_control WHERE id=1 AND closed_at IS NOT NULL",
                       name).rstrip(b"\r\n")

        prior = b"2 1 2 9  1 1 1 3".split()
        reset = b"1 0 1 0  0 0 0 0".split()

        def run(mode, db, folder):
            # Files are fixture-generated, the trusted exclusion ledger is deliberately outside each snapshot.
            payload = "\n".join((mode, db, str(port), password, folder)) + "\n"
            result = subprocess.run([sandbox.JAVA, "-Xmx384m", "-Dfile.encoding=UTF-8", "-cp", cp, CLASS],
                                    cwd=work, env=env, input=payload.encode("ascii"),
                                    timeout=120, capture_output=True)
            if result.returncode:
                # Never print connection information, paths, test records or raw exception strings.
                print("failed", mode, re.findall(rb"B2Trial\w+\.java:\d+", result.stderr)[:7],
                      re.findall(rb"(\w+Exception|\w+Error)", result.stderr)[:7],
                      re.findall(rb"(?:error code \[|SQL state \[)([0-9A-Z]+)", result.stderr)[:3], flush=True)
                raise RuntimeError("Isolated fixture failed")
            sandbox.require(result.stdout.endswith(b"PASS\n") or result.stdout.endswith(b"PASS\r\n"), "receipt")
            if mode != "prepare":
                sandbox.require(profiles(db) == protected, "protected accounts changed")
            if mode not in ("cutover", "repeat"):
                sandbox.require(counters(db) == prior, "premature reset or incomplete rollback")
                sandbox.require(sql(b"SELECT COUNT(*) FROM fixture_control.sale_start").strip() == b"0",
                                "premature launch claim")
            print("PASS", mode, flush=True)

        run("prepare", db1, "before")
        protected = profiles(db1)
        sandbox.require(len(protected.splitlines()) == 3 and counters(db1) == prior, "seed values")
        snapshot = sandbox.run([sandbox.MYSQL / "mysqldump.exe", f"--defaults-file={ini}",
                                "--single-transaction", "--skip-add-drop-table", "--hex-blob",
                                "--set-gtid-purged=OFF", "--no-tablespaces", db1], work, env)
        sandbox.require(snapshot and b"b2_trial_members" in snapshot, "fixture-only dump")
        if restic:
            restore, supply_authority = capture(work, snapshot, lambda stmt: sql(stmt, db1).strip().decode("ascii"))
        else:
            shutil.copytree(work / "before", work / "restored")
            shutil.copytree(work / "before", work / "rollback")
        sql(b"RENAME TABLE site_settings TO replacement", db1)
        sandbox.require(not inventory_matches(sql, db1, TRIAL_TABLES), "same-count substitution accepted")
        run("substitution", db1, "before")
        sql(b"RENAME TABLE replacement TO site_settings;"
            b"CREATE TABLE sales_license_period(user_id BIGINT); INSERT INTO sales_license_period VALUES(3)", db1)
        run("mixed", db1, "before")
        sql(b"DROP TABLE sales_license_period", db1)
        sandbox.require(inventory_matches(sql, db1, TRIAL_TABLES), "source inventory after negative tests")
        run("withdraw", db1, "before")
        retained = backup.manifest(work / "before")
        ledger = work / backup.LEDGER
        if restic:
            supply_authority()
        sql(restore("restored") if restic else snapshot, db2)
        run("restore", db2, "restored")
        sandbox.require(backup.manifest(work / "restored") == retained, "withdrawal replay drift")
        if restic:
            sandbox.require(ledger.read_bytes() == (work / "withdrawal.log").read_bytes(),
                            "withdrawal replay drift")
        run("close", db2, "restored")
        # Freeze the first copy's evidence before the second restore can change any shared state.
        closed_files = backup.manifest(work / "restored")
        verify_closed_files(retained, closed_files)
        closed_record = ledger.read_bytes()
        expected_head = closed_head(db2)
        sql(restore("rollback") if restic else snapshot, db3)
        verify_closed_record(closed_record, ledger.read_bytes(), expected_head, closed_head(db2))
        run("rollback", db3, "rollback")
        verify_closed_record(closed_record, ledger.read_bytes(), expected_head, closed_head(db3))
        verify_closed_files(closed_files, backup.manifest(work / "rollback"))
        print("PASS closed file manifest, independent record and final head", flush=True)
        sandbox.require(inventory_matches(sql, db2, TRIAL_TABLES) and inventory_matches(sql, db3, TRIAL_TABLES),
                        "restored inventory")
        run("fault", db2, "restored")
        run("cutover", db2, "restored")
        sandbox.require(counters(db2) == reset and counters(db3) == prior, "cutover isolation")
        sandbox.require(sql(b"SELECT COUNT(*) FROM fixture_control.sale_start s JOIN b2_trial_control c "
                            b"ON CAST(s.closed_head AS BINARY)=CAST(c.erasure_head AS BINARY) "
                            b"WHERE s.id=1 AND c.closed_at IS NOT NULL",
                            db2).strip() == b"1", "missing launch claim")
        print("PASS one synthetic cutover and untouched rollback", *map(int, reset), flush=True)
        check_candidate(sql, db2)

        # Real rows in the disposable fixture bring the first track back to its exact trial counts.
        sql(b"INSERT INTO track_downloads(user_id,track_id) VALUES(2,1);"
            b"INSERT INTO likes(user_id,track_id) VALUES(5,1); INSERT INTO album_likes(user_id,album_id) VALUES(5,1);"
            b"UPDATE tracks SET download_count=download_count+1, play_count=play_count+9, like_count=like_count+1 WHERE id=1;"
            b"UPDATE albums SET like_count=like_count+1 WHERE id=1", db2)
        run("repeat", db2, "restored")
        run("repeat", db3, "rollback")
        sandbox.require(counters(db2) == prior[:4] + reset[4:] and counters(db3) == prior, "repeat reset")
        sandbox.require(sql(b"SELECT COUNT(*) FROM track_downloads WHERE user_id=2 AND track_id=1", db2).strip()
                        == b"1", "post-launch download lost")
        print("PASS matching new activity and rollback copy both protected from repeat", flush=True)


if __name__ == "__main__":
    sandbox.require(os.name == "nt" and sys.argv[1:] in ([], ["--restic"]), "expected Windows and optional --restic")
    restic = len(sys.argv) == 2
    if restic:
        sandbox.require(sandbox.sha(sandbox.RESTIC) == sandbox.RESTIC_SHA, "restic pin")
        sandbox.require(shutil.disk_usage(ROOT).free >= 2 * 1024**3, "insufficient fixture headroom")
    BASE.mkdir(parents=True, exist_ok=True)
    sandbox.require(BASE.resolve() == BASE and BASE.is_relative_to(ROOT), "workspace")
    classpath = compile_java()
    with tempfile.TemporaryDirectory(prefix="erasure-", dir=BASE) as temp:
        work = Path(temp).resolve()
        sandbox.require(work.parent == BASE and work.name.startswith("erasure-"), "private fixture")
        exercise(classpath, work, restic)
    sandbox.require(not work.exists(), "fixture disposal")
    print("PASS local fixture disposed")
