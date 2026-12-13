"""WI053. Synthetic KST replay on disposable loopback MySQL only. No caller inputs."""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
import runpy
import secrets
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BUILD = ROOT / "build"
OUT = BUILD / "WI-20261213-ATS-053"
LAB = ROOT / "scripts/validation/synthetic-full-restore"
SEED = HERE.parent / "b2_enrollment_mysql"
JOB = HERE.parent / "b2_enrollment/PilotMaintenance.java"
JAR = BUILD / "WI-20261213-ATS-044/reg/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar"
MIGRATIONS = ROOT / "scripts/database"
sys.path.insert(0, str(HERE))
import guard
import shadow
from guard import require


def pin(path, digest):
    data = path.read_bytes()
    require(path.resolve(strict=True) == path and guard.sha(data) == digest, "INPUT_" + path.name)
    return data


def refused(label, call, *args):
    try:
        call(*args)
    except guard.Hold as failure:
        require(str(failure) == label, "UNEXPECTED_" + str(failure))
        print("REFUSED", label, flush=True)
        return
    raise AssertionError(label)


def exercise():
    require(os.name == "nt" and len(sys.argv) == 1 and sys.flags.isolated and sys.flags.no_site
            and sys.dont_write_bytecode and not sys.flags.optimize, "WINDOWS_ONLY")
    pin(HERE / "guard.py", "59715c771d311c805d6df9ec8c2ce01d5f3b8de25a05a37bed0148bd6e1153b3")
    pin(HERE / "shadow.py", "e09342ff02080155461736f35bde75401395dac9df9fef5599a13669f2565ed5")
    pin(JAR, "39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876")
    pin(JOB, "40bfaf434b05add0242d02c6efb6aabda4354f0b4a2f0f7df11148d0f8c7221c")
    pin(SEED / "check.py", "3c092b8e406758e1e808304b2eb51fa8693fe1bce8bf120fdc4899d94c7b9400")
    pin(SEED / "PilotMysql.java", "0b22d7dc74f154aa65f5800d12a880dcdbd7c3412aa56fc54e8ac6dac4e55f3c")
    pin(HERE / "PilotBridge.java", "a3fae90b96d8275120a1c01913f2a96137142ed28c4c5f9ba43821c58515958e")
    pin(HERE / "Fixture.java", "33a4ee4d4e2ed4c73cae5ef2042eef7f7404a1b1dbf0c38cd02871a1b39848b7")
    pin(LAB / "windows_roundtrip.py", "dac12f056b3b014c16dc35fe45ddc5d308485b5161f30f3f77bbd9f1aee1c455")
    old = (BUILD / "WI-20261124-ATS-012/gradle/resources/main/schema.sql").read_bytes().replace(b"\r\n", b"\n")
    require(guard.sha(old) == "60f3e427a26a56aa155437f141d92cb440b5255edfb6483a615fccd80261acd4", "ORIGINAL")
    steps = [pin(MIGRATIONS / k, v) for k, v in guard.STEPS]
    day = datetime.now(timezone(timedelta(hours=9))).date()
    require("2026-11-23" <= str(day) <= "2026-12-22", "WINDOW")
    seed = runpy.run_path(str(SEED / "check.py"))["fixture"]().replace(
        b"2026-12-12 15:00:00", (str(day) + " 00:00:00").encode())
    seed += b"""INSERT INTO site_settings(setting_key,setting_value)
        VALUES ('listening.catalog.v1','{"revision":1,"trackIds":[1]}');"""
    sys.path.insert(0, str(LAB))
    import windows_roundtrip as lab
    OUT.mkdir(exist_ok=True)
    require(OUT.resolve(strict=True) == OUT, "OUTPUT")
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp).resolve()
        require(work.parent == OUT, "WORK")
        env = lab.env_for(work)
        with ZipFile(JAR) as archive:
            for name in archive.namelist():
                if name.startswith(("BOOT-INF/lib/", "BOOT-INF/classes/")):
                    archive.extract(name, work)
        cp = os.pathsep.join(map(str, (work, work / "BOOT-INF/classes", work / "BOOT-INF/lib/*")))

        def java(argv, data=b""):
            r = subprocess.run(argv, cwd=work, input=data, capture_output=True, timeout=80, env=env)
            if r.returncode:
                markers = re.findall(rb"(?:[A-Za-z0-9_.]+(?:Error|Exception)|[a-zA-Z.]+\.java:\d+)", r.stdout+r.stderr)
                print("FAIL", markers[:12], markers[-6:], flush=True)
                raise guard.Hold("JVM")
            return r.stdout

        java([lab.JAVA.with_name("javac.exe"), "--release", "17", "-encoding", "UTF-8", "-proc:none",
              "-cp", cp, "-d", work, JOB, SEED / "PilotMysql.java", HERE / "PilotBridge.java",
              HERE / "Fixture.java", HERE / "ReplayFixture.java"])
        print("COMPILED", flush=True)
        schema = "ats_trial_" + secrets.token_hex(6)
        password = secrets.token_hex(24)
        roster = tuple(range(1, 31))
        external = work / "external"
        earlier = work / "earlier"
        (work / "corrupt").write_bytes(guard.HEADER+b"partial")
        (work / "public").mkdir()
        (work / "private").mkdir()

        def invoke(mode, port, trusted=None, prior=None):
            main = "Fixture" if mode == "bridge" else "ReplayFixture"
            data = f"{port}:{schema}:{password}"
            if main != "Fixture":
                data += f":{trusted}:{prior}"
            result = java([lab.JAVA, "-Xmx384m", "-Duser.timezone=Asia/Seoul", f"-Djava.io.tmpdir={work}",
                           "-cp", cp, "com.atstudio.atstudio.service."+main,
                           *([] if main == "Fixture" else [mode])], data.encode())
            require(("VERIFIED_"+mode).encode() in result, "JVM_"+mode)

        def init(client, ini):
            ident = lab.run(client, work, env, b"SELECT @@server_uuid;").decode().strip()
            lab.run(client, work, env, (
                f"CREATE DATABASE {schema} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
                f"CREATE USER 'pilot_fixture'@'127.0.0.1' IDENTIFIED BY '{password}';"
                f"GRANT SELECT,INSERT,UPDATE,DELETE ON {schema}.* TO 'pilot_fixture'@'127.0.0.1';").encode())
            return shadow.Endpoint(ini, ident)

        def job(second):
            return shadow.Copy(a, second, schema, lab.MYSQL / "mysql.exe",
                               lab.MYSQL / "mysqldump.exe", work, lambda: True)

        def dump(ini):
            raw = lab.run([lab.MYSQL / "mysqldump.exe", f"--defaults-file={ini}", "--single-transaction",
                    "--quick", "--hex-blob", "--no-tablespaces", "--set-gtid-purged=OFF", "--skip-lock-tables",
                    "--skip-add-locks", "--skip-add-drop-table", "--skip-disable-keys", "--skip-triggers",
                    "--skip-comments", "--no-create-info", "--order-by-primary", "--complete-insert",
                    "--skip-extended-insert", "--tz-utc", "--default-character-set=utf8mb4", schema], work, env)
            require(0 < len(raw) < 1024**2, "SIZE")
            return raw

        def authenticate(raw, expected):
            require(expected and guard.sha(raw) == expected, "DUMP_AUTHORITY")

        def preserve_next(check, initial):
            # Erasing the only download/license removes its row, never its reserved ID.
            # The closed fixture creates no further identities after the B1 baseline.
            q = check.target_read
            corrections = []
            for actual, prior in zip(shadow.next_ids(q, initial.baseline.tables), initial.next_ids, strict=True):
                table, column, counter = actual.split("\t")
                original_table, original_column, desired = prior.split("\t")
                require((table, column) == (original_table, original_column) and int(counter) <= int(desired),
                        "NEXT_DRIFT")
                if counter != desired:
                    corrections.append(f"ALTER TABLE `{table}` AUTO_INCREMENT={int(desired)};")
            if corrections:
                check._query(check.target, "\n".join(corrections))
            require(shadow.next_ids(q, initial.baseline.tables) == initial.next_ids, "IDENTITY")
            return len(corrections)

        with lab.database(work, "original", env) as (client, _, first):
            a = init(client, first)
            lab.run(client + [schema], work, env, old)
            lab.run(client + [schema], work, env, seed)
            lab.run(client + [schema], work, env, b"ALTER TABLE users AUTO_INCREMENT=800;")
            with lab.database(work, "enrolled", env) as (other, port, second):
                b = init(other, second)
                copy = job(b)
                initial = copy.capture()
                copy.migrate_once(initial, MIGRATIONS, guard.HEADER, old)
                empty = dump(second)
                empty_pin = guard.sha(empty)
                invoke("bridge", port)
                claim = work / schema / "b2-pilot.claim"
                require(claim.is_file(), "CLAIM")
                authority = work / schema / "ledger"
                sealed = authority.read_bytes()
                copy.verify(initial, sealed, roster)
                # External captures are outside both database directories and the dumps.
                earlier.write_bytes(sealed)
                external.write_bytes(sealed)
                before = sealed.split()[-1].decode()
                snapshot = dump(second)
                snapshot_pin = guard.sha(snapshot)
                refused("DUMP_AUTHORITY", authenticate, snapshot + b"!", snapshot_pin)
                refused("DUMP_AUTHORITY", authenticate, snapshot, None)
                refused("RECONCILIATION_REQUIRED", guard.backout_check, copy.source_read, initial.baseline,
                        sealed, claim.exists())
                refused("SCHEMA_SET", guard.snapshot, copy.source_read, True)
                print("PASS 43_TO_52 30_PENDING SEALED_WITHDRAWAL_BASE", flush=True)
                invoke("withdraw", port, before, before)
                latest = external.read_bytes()
                require(latest.startswith(sealed) and len(latest.splitlines()) == 3, "EXTERNAL")
                after = latest.split()[-1].decode()
                require(after != before, "EXTERNAL")
                require(shadow.next_ids(copy.target_read, initial.baseline.tables) == initial.next_ids,
                        "UNEXPECTED_WRITER")
                expected = dump(second)
                expected_pin = guard.sha(expected)
                require(expected_pin != snapshot_pin, "CHANGE")
                print("PASS WITHDRAWAL REDACTED", flush=True)
            # The previous writer has been stopped. Each restore uses its own fresh process and schema.
            for label, raw, pin_value, witness, mode in (
                    ("preseal", empty, empty_pin, sealed, "uncommitted"),
                    ("immediate", snapshot, snapshot_pin, sealed, "current"),
                    ("behind", snapshot, snapshot_pin, latest, "replay"),
                    ("after", expected, expected_pin, latest, "current")):
                with lab.database(work, label, env) as (other, port, ini):
                    c = init(other, ini)
                    require(c.server_uuid != b.server_uuid, "INSTANCE")
                    check = job(c)
                    q = check.target_read
                    authenticate(raw, pin_value)
                    require(q("SHOW TABLES;") == "", "SCHEMA")
                    # Use the pinned DDL, restoring the singleton from the backup, never a new seed.
                    singleton = b"INSERT INTO b2_trial_control (id, closed_at) VALUES (1, NULL);"
                    require(steps[-1].count(singleton) == 1, "SINGLETON")
                    for part in [old, *steps[:-1], steps[-1].replace(singleton, b""), raw]:
                        lab.run(other+[schema], work, env, part)
                    require(dump(ini) == raw, "RESTORE_ROWS")
                    guard.tables(q, True)
                    raised = preserve_next(check, initial)
                    require(raised == (3 if label == "after" else 1), "EXPECTED_GAPS")
                    if label in ("immediate", "behind"):
                        check.verify(initial, sealed, roster)
                    require((earlier if witness == sealed else external).read_bytes() == witness, "INDEPENDENT")
                    invoke(mode, port, before if witness == sealed else after, before)
                    if mode == "replay":
                        print("STALE_PAIR_LOCAL_MATCH REFUSED_BY_EXTERNAL_HEAD REPLAY_1 REPEAT_0", flush=True)
                    require(external.read_bytes() == latest and earlier.read_bytes() == sealed and claim.exists(), "AUTHORITY_OR_CLAIM")
                    if label in ("preseal", "immediate"):
                        require(dump(ini) == raw, "PRESTATE")
                    else:
                        require(dump(ini) == expected, "REPLAY_DATA")
                        for table in ("users","licenses","track_downloads","user_subscriptions","b2_trial_members"):
                            col = "id" if table == "users" else "user_id"
                            require(q(f"SELECT COUNT(*) FROM {table} WHERE {col}=1;") == "0", "REVIVED")
                        require(q("SELECT COUNT(*) FROM b2_trial_members;") == "29", "LEFT")
                    require(check.capture() == initial, "ORIGINAL")
                    require(shadow.next_ids(q, initial.baseline.tables) == initial.next_ids, "COUNTER_AFTER")
                    print("PASS", label, "RETAINED_AUTHORITY NO_RESEED NEXT_38 RAISED", raised, flush=True)
    require(not work.exists(), "CLEANUP")
    print("PASS CLEANUP", flush=True)


if __name__ == "__main__":
    exercise()
