"""WI040, disposable synthetic Windows/MySQL rehearsal. No target or secret arguments."""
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
sys.path.insert(0, str(HERE))
import guard
from guard import require

OUT = ROOT / "build/WI-20261213-ATS-040"
JAR = ROOT / "build/WI-20261213-ATS-029/candidate/backend/ATStudio-0.0.1-SNAPSHOT-b2-test.jar"
JOB = HERE.parent / "b2_enrollment/PilotMaintenance.java"
FIXTURE = HERE.parent / "b2_enrollment_mysql"
LAB = ROOT / "scripts/validation/synthetic-full-restore"
DDL = ROOT / "src/main/resources/schema.sql"


def pin(path, digest):
    require(path.resolve(strict=True) == path and guard.sha(path.read_bytes()) == digest, "INPUT_" + path.name)
    return path.read_bytes()


def rejects(label, function, *args):
    try:
        function(*args)
        raise AssertionError("expected hold " + label)
    except guard.Hold as failure:
        require(str(failure) == label, "EXPECTED_" + label + "_GOT_" + str(failure))


def run():
    require(os.name == "nt" and len(sys.argv) == 1 and sys.flags.isolated and sys.flags.no_site, "WINDOWS_ONLY")
    pin(JAR, "bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2")
    pin(JOB, "40bfaf434b05add0242d02c6efb6aabda4354f0b4a2f0f7df11148d0f8c7221c")
    pin(FIXTURE / "check.py", "3c092b8e406758e1e808304b2eb51fa8693fe1bce8bf120fdc4899d94c7b9400")
    pin(FIXTURE / "PilotMysql.java", "0b22d7dc74f154aa65f5800d12a880dcdbd7c3412aa56fc54e8ac6dac4e55f3c")
    pin(LAB / "windows_roundtrip.py", "dac12f056b3b014c16dc35fe45ddc5d308485b5161f30f3f77bbd9f1aee1c455")
    current = pin(DDL, "582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca")
    base = subprocess.check_output(["git", "show",
        "1649de5da033eb3142301490559097e3307c23be:src/main/resources/schema.sql"], cwd=ROOT)
    require(guard.sha(base) == "60f3e427a26a56aa155437f141d92cb440b5255edfb6483a615fccd80261acd4", "BASE")
    migrations = [pin(ROOT / "scripts/database" / file, digest) for file, digest in guard.STEPS]
    seed = runpy.run_path(str(FIXTURE / "check.py"))["fixture"]()
    sys.path.insert(0, str(LAB))
    import windows_roundtrip as lab
    OUT.mkdir(exist_ok=True)
    require(OUT.resolve(strict=True) == OUT, "OUTPUT")
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp).resolve()
        require(work.parent == OUT, "WORK")
        env = lab.env_for(work)
        with ZipFile(JAR) as archive:
            for member in archive.namelist():
                if member.startswith(("BOOT-INF/lib/", "BOOT-INF/classes/")):
                    archive.extract(member, work)
        cp = os.pathsep.join(map(str, (work, work / "BOOT-INF/classes", work / "BOOT-INF/lib/*")))

        def java(args, data=b""):
            result = subprocess.run(args, input=data, cwd=work, env=env, capture_output=True, timeout=90)
            if result.returncode:
                markers = re.findall(rb"(?:[A-Za-z0-9_.]+(?:Error|Exception)|[a-zA-Z.]+\.java:\d+)",
                                     result.stdout + result.stderr)
                print("FAIL", markers[:8], markers[-6:], flush=True)
                raise guard.Hold("JVM")
            return result.stdout

        java([lab.JAVA.with_name("javac.exe"), "--release", "17", "-encoding", "UTF-8", "-proc:none", "-cp", cp, "-d", work,
              JOB, FIXTURE / "PilotMysql.java", HERE / "PilotBridge.java", HERE / "Fixture.java"])
        print("PASS COMPILE", flush=True)
        with lab.database(work, "mysql", env) as (client, port, _):
            password = secrets.token_hex(24)
            lab.run(client, work, env, f"CREATE USER 'pilot_fixture'@'127.0.0.1' IDENTIFIED BY '{password}';".encode())

            def database(schema, values):
                name = "ats_trial_" + secrets.token_hex(6)
                lab.run(client, work, env, (
                    f"CREATE DATABASE {name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
                    f"GRANT SELECT,INSERT,UPDATE ON {name}.* TO 'pilot_fixture'@'127.0.0.1';").encode())

                def query(sql):
                    data = sql if isinstance(sql, bytes) else sql.encode()
                    result = lab.run(client + [name], work, env, data)
                    return result.decode().rstrip("\r\n")

                query(schema)
                query(b"SET TIMESTAMP=1797120000;" + values)
                return name, query

            def exercise(name, zone, label):
                entry = ["Fixture"] if label == "bridge" else ["PilotMysql", label]
                result = java([lab.JAVA, "-Xmx384m", "-Duser.timezone=" + zone, f"-Djava.io.tmpdir={work}",
                               "-cp", cp, "com.atstudio.atstudio.service." + entry[0], *entry[1:]],
                              f"{port}:{name}:{password}".encode())
                require(("VERIFIED_" + label).encode() in result, "JAVA_" + label)

            day = datetime.now(timezone(timedelta(hours=9))).date()
            require("2026-11-23" <= str(day) <= "2026-12-22", "OUTSIDE_PILOT_WINDOW")
            for zone in ("UTC", "Asia/Seoul"):
                boundary = (str(day - timedelta(days=1)) + " 15:00:00"
                            if zone == "UTC" else str(day) + " 00:00:00")
                fixture = seed.replace(b"2026-12-12 15:00:00", boundary.encode()) + b"""
                INSERT INTO tracks(id,title,bpm,tonality,user_id,audio_file,stream_required,is_active)
                VALUES (2,'Direct',92,'D',31,'fixture/2.mp3',0,1),(221,'Hidden',70,'C',31,'fixture/221.mp3',0,0);
                INSERT INTO tags(id,name,type) VALUES (1,'Piano','INSTRUMENT');
                INSERT INTO track_tags VALUES (1,1);
                INSERT INTO albums(id,title,created_by,is_active) VALUES (1,'Album',31,1);
                INSERT INTO album_tracks VALUES (1,1,1);
                INSERT INTO site_settings(setting_key,setting_value)
                    VALUES ('listening.catalog.v1','{"revision":4,"trackIds":[1,2]}');
                """
                _, retained = database(base, fixture)
                name, shadow = database(base, fixture)
                before = guard.snapshot(retained, False)
                require(before.published == 2 and guard.snapshot(shadow, False) == before, "SHADOW_MISMATCH")
                print("PASS", zone, "BASELINE_43", before.rows, "ROWS DIRECT_MP3 STREAM_WAV", flush=True)
                if zone == "UTC":
                    _, broken = database(base, fixture)
                    broken("UPDATE tracks SET is_active=1 WHERE id=221;")
                    rejects("VISIBILITY_CHANGE", guard.visible, broken)
                    broken("UPDATE tracks SET is_active=0 WHERE id=221; UPDATE tracks SET stream_required=0, "
                           "stream_audio_file=NULL WHERE id=1;")
                    rejects("TRACK_STATE", guard.visible, broken)
                    broken("UPDATE tracks SET stream_required=1,stream_audio_file='fixture/1.mp3' WHERE id=1;"
                           "INSERT INTO album_tracks VALUES(1,221,2);")
                    rejects("ALBUM_CONTENT", guard.visible, broken)
                    broken("DELETE FROM album_tracks WHERE track_id=221; UPDATE users SET nickname='changed' WHERE id=2;")
                    rejects("B1_CHANGED", guard.backout_check, broken, before, guard.HEADER, False)
                for step, (sql, size) in enumerate(zip(migrations, (44, 46, 49, 49, 52), strict=True), 1):
                    shadow(sql)
                    require(len(shadow("SHOW TABLES;").splitlines()) == size, "STEP")
                    rejects("SCHEMA_SET", guard.snapshot, shadow, False)
                    if step != 5:
                        rejects("SCHEMA_SET", guard.snapshot, shadow, True)
                    guard.backout_check(retained, before, guard.HEADER, False)
                guard.compare(shadow, before, guard.HEADER)
                print("PASS", zone, "MIGRATIONS_44_46_49_49_52 B1_INTACT", flush=True)
                exercise(name, zone, "bridge")
                ledger = (work / name / "ledger").read_bytes()
                roster = tuple(range(1, 31))
                guard.compare(shadow, before, ledger, roster)
                rejects("RECONCILIATION_REQUIRED", guard.backout_check, retained, before, guard.HEADER, True)
                rejects("RECONCILIATION_REQUIRED", guard.backout_check, retained, before, ledger, False)
                require(guard.snapshot(retained, False) == before, "B1_TOUCHED")
                rejects("SEAL", guard.compare, shadow, before, ledger[:-2] + b"g\n", roster)
                shadow("UPDATE b2_trial_members SET accepted_at=NOW(),terms_version='test',"
                       "privacy_version='test' WHERE user_id=1;")
                rejects("ENROLLMENT", guard.compare, shadow, before, ledger, roster)
                shadow("UPDATE tracks SET bpm=120 WHERE id=1;")
                rejects("RETAINED_DATA_CHANGED", guard.compare, shadow, before, ledger, roster)
                print("PASS", zone, "PILOT_30_PENDING ADMIN_CURRENT OTHER_EXCLUDED REPLAY_AND_DRIFT_REFUSED", flush=True)
            for label in ("abort", "usage"):
                name, query = database(current, seed + b"""
                    INSERT INTO site_settings(setting_key,setting_value)
                        VALUES ('listening.catalog.v1','{"revision":1,"trackIds":[1]}');
                """)
                before = guard.snapshot(query, True)
                exercise(name, "UTC", label)
                require(guard.snapshot(query, True) == before, "ABORT_DRIFT")
                print("PASS", label, "NO_ENROLLMENT CLAIM_RETAINED", flush=True)
    require(not work.exists(), "CLEANUP")
    print("PASS CLEANUP", flush=True)


if __name__ == "__main__":
    run()
