"""Offline WI012: discarded loopback DB, one pre-withdrawal dump, one restored copy. No inputs."""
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

ROOT = sandbox.ROOT
BASE = ROOT / "build/WI-20261212-ATS-012"
CLASS = "com.atstudio.atstudio.service.B2TrialErasureMysqlFixture"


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


def exercise(cp, work):
    env = sandbox.env_for(work)
    db1, db2 = ("ats_erasure_" + secrets.token_hex(8) for _ in range(2))
    password = secrets.token_hex(24)
    with sandbox.database(work, "fixture", env) as (client, port, ini):
        def sql(payload, name=None):
            return sandbox.run(client + ([name] if name else []), work, env, payload)

        sql(("CREATE USER 'trial_fixture'@'127.0.0.1' IDENTIFIED BY '" + password + "';").encode("ascii"))
        for db in (db1, db2):
            sql((f"CREATE DATABASE {db} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
                 f"GRANT SELECT,INSERT,UPDATE,DELETE ON {db}.* TO 'trial_fixture'@'127.0.0.1';").encode("ascii"))
        sql((ROOT / "src/main/resources/schema.sql").read_bytes(), db1)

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
            print("PASS", mode, flush=True)

        run("prepare", db1, "before")
        snapshot = sandbox.run([sandbox.MYSQL / "mysqldump.exe", f"--defaults-file={ini}",
                                "--single-transaction", "--skip-add-drop-table", "--hex-blob",
                                "--set-gtid-purged=OFF", "--no-tablespaces", db1], work, env)
        sandbox.require(snapshot and b"b2_trial_members" in snapshot, "fixture-only dump")
        shutil.copytree(work / "before", work / "restored")
        run("withdraw", db1, "before")
        sql(snapshot, db2)
        run("restore", db2, "restored")
        run("close", db2, "restored")


if __name__ == "__main__":
    sandbox.require(os.name == "nt" and len(sys.argv) == 1, "Windows fixture takes no arguments")
    BASE.mkdir(parents=True, exist_ok=True)
    sandbox.require(BASE.resolve() == BASE and BASE.is_relative_to(ROOT), "workspace")
    classpath = compile_java()
    with tempfile.TemporaryDirectory(prefix="erasure-", dir=BASE) as temp:
        work = Path(temp).resolve()
        sandbox.require(work.parent == BASE and work.name.startswith("erasure-"), "private fixture")
        exercise(classpath, work)
    sandbox.require(not work.exists(), "fixture disposal")
    print("PASS local fixture disposed")
