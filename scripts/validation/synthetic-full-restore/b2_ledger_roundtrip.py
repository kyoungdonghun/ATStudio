"""WI022. Local synthetic B2 restore. No external inputs, existing DB or repo."""
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import windows_roundtrip as sandbox
from backup_protocol import digest, encoded
from online_restore import compare_sql, sql_model

ROOT = sandbox.ROOT
BASE = ROOT / "build/WI-20261212-ATS-022"
JAR = ROOT / "build/WI-20261212-ATS-020/candidate/backend/ATStudio-0.0.1-SNAPSHOT-b2-test.jar"
JAR_SHA = "ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75"
FIXTURE = "com.atstudio.atstudio.service.B2TrialErasureMysqlFixture"
LEDGER = "independent.log"
require = sandbox.require


def compile_fixture():
    """Force a clean compilation in a dedicated output tree, without running clean."""
    require(BASE.resolve() == BASE and BASE.parent == ROOT / "build", "build workspace")
    BASE.mkdir(exist_ok=True)
    init = BASE / "fixture.gradle"
    init.write_text("""
allprojects {
    layout.buildDirectory.set(file("build/WI-20261212-ATS-022/out"))
    afterEvaluate {
        tasks.register("ledgerFixture") {
            dependsOn testClasses
            doLast {
                file("build/WI-20261212-ATS-022/classes.txt").setText(sourceSets.test.runtimeClasspath.asPath, "UTF-8")
            }
        }
    }
}
""", encoding="ascii")
    result = subprocess.run([ROOT / "gradlew.bat", "--offline", "--project-cache-dir", BASE / "cache",
                             "-I", init, "-Pb2Test=true", "--max-workers=2", "--no-build-cache",
                             "--rerun-tasks", "ledgerFixture"], cwd=ROOT, capture_output=True, timeout=240)
    require(result.returncode == 0, "B2 fixture compilation failed")
    cp = (BASE / "classes.txt").read_text(encoding="utf-8")
    main = BASE / "out/classes/java/main"
    require(str(main) in cp.split(os.pathsep), "compiled classpath")
    require(sandbox.sha(JAR) == JAR_SHA, "WI020 candidate identity")
    with zipfile.ZipFile(JAR) as jar:
        prefix = "BOOT-INF/classes/"
        compiled = {p.relative_to(main).as_posix(): p for p in main.rglob("*.class")}
        names = {p.removeprefix(prefix) for p in jar.namelist() if p.startswith(prefix) and p.endswith(".class")}
        require(compiled.keys() == names and len(names) == 751, "B2 compiled class list")
        require(all(jar.read(prefix + name) == path.read_bytes() for name, path in compiled.items()),
                "current B2 code differs from WI020")
        schema = jar.read(prefix + "schema.sql")
        require(schema == (ROOT / "src/main/resources/schema.sql").read_bytes(), "WI020 schema drift")
    return cp, schema


def workspace(root):
    # The original WI012 fixture checks this layout and its own @@datadir.
    work = root / "WI-20261212-ATS-012/erasure-b2"
    work.mkdir(parents=True)
    require(work.resolve() == work and work.is_relative_to(BASE), "fixture workspace")
    return work


def session(work, cp, db, client, port, ini):
    env = sandbox.env_for(work)
    password = secrets.token_hex(24)

    def sql(raw, name=None):
        return sandbox.run(client + ([name] if name else []), work, env, raw)

    def query(statement):
        return sql(statement.encode("ascii"), db).decode("utf-8").splitlines()

    def dump():
        return sandbox.run([sandbox.MYSQL / "mysqldump.exe", f"--defaults-file={ini}",
                            "--single-transaction", "--quick", "--hex-blob", "--routines", "--events",
                            "--triggers", "--set-gtid-purged=OFF", "--no-tablespaces", "--skip-extended-insert",
                            "--skip-add-drop-table", "--tz-utc", "--default-character-set=utf8mb4", db],
                           work, env)

    def exercise(mode, folder):
        payload = "\n".join((mode, db, str(port), password, folder)) + "\n"
        raw = sandbox.run([sandbox.JAVA, "-Xmx384m", "-Dfile.encoding=UTF-8", "-cp", cp, FIXTURE],
                          work, env, payload.encode("ascii"), timeout=120)
        require(raw.splitlines()[-1:] == [b"PASS"], "WI012 fixture receipt")
        print("PASS", mode, flush=True)

    sql((f"CREATE DATABASE {db} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
         f"CREATE USER 'trial_fixture'@'127.0.0.1' IDENTIFIED BY '{password}';"
         f"GRANT SELECT,INSERT,UPDATE,DELETE ON {db}.* TO 'trial_fixture'@'127.0.0.1';").encode("ascii"))
    return sql, query, dump, exercise


def table_hashes(snapshot, db, tables):
    model = sql_model(snapshot, db, tables)
    return {table: digest(encoded(sorted((digest(row), count) for row, count in rows.items())))
            for table, rows in model["rows"].items()}


def manifest(root):
    result = {}
    for path in root.rglob("*"):
        require(path.resolve() == path, "noncanonical snapshot entry")
        if path.is_dir():
            continue
        require(path.is_file() and path.stat().st_nlink == 1, "nonregular snapshot member")
        result[path.relative_to(root).as_posix()] = sandbox.sha(path)
    return result


def verify_authority(raw, initial, fingerprint, latest):
    # Bind a separately transferred ledger to the trusted post-withdrawal head
    # witnessed before shutting down source, never to a value from restored SQL.
    require(raw == initial + f"{fingerprint} {latest}\n".encode("ascii"), "untrusted ledger")
    prior = initial.splitlines()[-1].split()[-1]
    require(digest(prior + b":" + fingerprint.encode("ascii")) == latest, "untrusted ledger")


def check_capture(base, source, expected):
    key = base / "repo-secret"
    key.write_text(secrets.token_hex(32), encoding="ascii")
    cmd = [sandbox.RESTIC, "--repo", base / "repository", "--password-file", key, "--no-cache"]
    env = sandbox.env_for(base)
    sandbox.run([*cmd, "init"], base, env)
    result = sandbox.run([*cmd, "backup", "--json", "."], source, env)
    snapshot, = (row["snapshot_id"] for row in map(json.loads, result.splitlines())
                 if row["message_type"] == "summary")
    require(re.fullmatch("[a-f0-9]{64}", snapshot), "snapshot identity")
    require(manifest(source) == expected, "source drift during capture")
    sandbox.run([*cmd, "check", "--read-data"], base, env)
    return cmd, snapshot


def exercise_roundtrip(base, cp, schema):
    tables = sorted(re.findall(r"^CREATE TABLE ([a-z0-9_]+)", schema.decode("utf-8"), re.M))
    require(len(set(tables)) == len(tables) == 52, "B2 table set")
    db = "ats_erasure_" + secrets.token_hex(8)
    source, clone = workspace(base / "source"), workspace(base / "clone")
    before, restored = source / "before", clone / "restored"
    control = "SELECT erasure_head FROM b2_trial_control WHERE id=1"
    owner = "SELECT COUNT(*) FROM users WHERE id=3"
    with sandbox.database(source, "fixture", sandbox.env_for(source)) as instance:
        sql, query, dump, exercise = session(source, cp, db, *instance)
        sql(schema, db)
        source_id, = query("SELECT @@server_uuid")
        require(sorted(query("SHOW TABLES")) == tables, "unexpected source tables")
        exercise("prepare", "before")
        initial = (source / LEDGER).read_bytes()
        prior, = query(control)
        fingerprint, = query("SELECT SHA2(CONCAT('trial-key:',trial_key),256) FROM b2_trial_members WHERE user_id=3")
        require(initial.endswith(f" {prior}\n".encode("ascii")) and query(owner) == ["1"], "source pilot")
        original = dump()
        rows = table_hashes(original, db, tables)
        (before / "database.sql").write_bytes(original)
        expected = manifest(before)
        require(len(expected) == 7 and sum(n.startswith("public/") for n in expected) == 4
                and sum(n.startswith("private/") for n in expected) == 2, "snapshot inventory")
        cmd, snapshot = check_capture(base, before, expected)
        exercise("withdraw", "before")
        latest, = query(control)
        authority = (source / LEDGER).read_bytes()
        verify_authority(authority, initial, fingerprint, latest)
        require(latest != prior and query(owner) == ["0"], "source withdrawal")
        retained = manifest(before)
        require(len(retained) == 4 and retained.items() <= expected.items(), "source retained bytes")
    print("PASS source stopped and independent withdrawal witnessed", flush=True)

    sandbox.run([*cmd, "restore", snapshot, "--target", restored, "--verify"], base, sandbox.env_for(base))
    sandbox.verify_tree(restored, expected)
    require(manifest(restored) == expected and not (clone / LEDGER).exists(), "snapshot independence")
    recovered = (restored / "database.sql").read_bytes()
    require(recovered == original, "restored SQL bytes")
    # Stale but well-formed ledger paired with its own matching old DB would be
    # unsafe. Reject it against the independently witnessed latest head.
    try:
        verify_authority(initial, initial, fingerprint, latest)
    except RuntimeError as error:
        require(str(error) == "untrusted ledger", "unexpected rejection")
    else:
        raise RuntimeError("stale ledger accepted")
    with sandbox.database(clone, "fixture", sandbox.env_for(clone)) as instance:
        sql, query, dump, exercise = session(clone, cp, db, *instance)
        require(query("SELECT @@server_uuid") != [source_id] and not query("SHOW TABLES"), "clone target")
        sql(recovered, db)
        require(sorted(query("SHOW TABLES")) == tables, "unexpected clone tables")
        redump = dump()
        proof = compare_sql(original, redump, db, tables)
        require(rows == table_hashes(redump, db, tables), "table row hashes")
        require(query(control) == [prior] and query(owner) == ["1"], "clone before replay")
        print("PASS 52 table definitions, row hashes and file inventory", flush=True)
        shutil.copyfile(source / LEDGER, clone / LEDGER)
        verify_authority((clone / LEDGER).read_bytes(), initial, fingerprint, latest)
        exercise("restore", "restored")
        require(query(control) == [latest] and query(owner) == ["0"], "clone after replay")
        require((clone / LEDGER).read_bytes() == authority, "replay changed independent ledger")
        require(manifest(restored) == retained, "retained file drift after replay")
        exercise("close", "restored")
        require((source / LEDGER).read_bytes() == authority, "clone changed source authority")
        require(query("SELECT COUNT(*) FROM b2_trial_members") == ["0"] and
                query("SELECT COUNT(*) FROM b2_trial_file_cleanup") == ["0"], "closure incomplete")
    return {"tables": proof["tables"], "nonempty_tables": sum(v > 0 for v in proof["rows"].values()),
            "row_count": sum(proof["rows"].values()), "row_counts": proof["rows"], "row_hashes": rows,
            "dump_sha256": proof["original_sha256"], "redump_sha256": proof["roundtrip_sha256"],
            "comparison": proof["comparison"], "jar_sha256": JAR_SHA, "schema_sha256": digest(schema),
            "snapshot_id": snapshot, "files": expected, "retained_media": len(retained) - 1}


def main():
    require(os.name == "nt" and len(sys.argv) == 1, "Windows rehearsal takes no arguments")
    require(sandbox.sha(sandbox.RESTIC) == sandbox.RESTIC_SHA, "restic pin")
    require(shutil.disk_usage(ROOT).free >= 2 * 1024**3, "insufficient fixture headroom")
    cp, schema = compile_fixture()
    print("PASS fresh 751 B2 classes and schema match WI020", flush=True)
    with tempfile.TemporaryDirectory(prefix="run-", dir=BASE) as folder:
        base = Path(folder).resolve()
        require(base.parent == BASE and base.name.startswith("run-"), "private fixture")
        result = exercise_roundtrip(base, cp, schema)
        result["sandbox_bytes"] = sum(p.stat().st_size for p in base.rglob("*") if p.is_file())
    require(not base.exists(), "fixture disposal")
    print("PASS B2_ROUNDTRIP_DISPOSED", json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
