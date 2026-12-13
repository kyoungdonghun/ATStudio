"""Run the 30-grant admission test against a disposable loopback MySQL. No input."""
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as xml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import windows_roundtrip as sandbox

ROOT = sandbox.ROOT
BASE = ROOT / "build/WI-20261212-ATS-011"
TEST = "com.atstudio.atstudio.service.B2TrialConsentIntegrationTest"


def exercise(work):
    env = sandbox.env_for(work)
    with sandbox.database(work, "fixture", env) as (client, port, _):
        name = "ats_consent_" + secrets.token_hex(8)
        password = secrets.token_hex(24)
        sql = (f"CREATE DATABASE {name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
               f"CREATE USER 'consent_fixture'@'127.0.0.1' IDENTIFIED BY '{password}';"
               f"GRANT SELECT,INSERT,UPDATE,DELETE ON {name}.* TO 'consent_fixture'@'127.0.0.1';")
        sandbox.run(client, work, env, sql.encode("ascii"))
        sandbox.run(client + [name], work, env, (ROOT / "src/main/resources/schema.sql").read_bytes())
        init = work / "consent.gradle"
        init.write_text("""
allprojects {
    layout.buildDirectory.set(file("build/WI-20261212-ATS-011/mysql-out"))
    tasks.withType(Test).configureEach {
        outputs.upToDateWhen { false }
        environment "ATS_DISPOSABLE_CONSENT_TEST", System.getenv("ATS_DISPOSABLE_CONSENT_TEST")
    }
}
""", encoding="ascii")
        runner = {key: value for key, value in os.environ.items()
                  if key.upper() in {"SYSTEMROOT", "COMSPEC", "WINDIR", "TEMP", "TMP", "JAVA_HOME", "PATH",
                                     "USERPROFILE", "GRADLE_USER_HOME", "APPDATA", "LOCALAPPDATA", "PATHEXT"}}
        runner["ATS_DISPOSABLE_CONSENT_TEST"] = f"{port}:{name}:{password}"
        result = subprocess.run([ROOT / "gradlew.bat", "--offline", "--project-cache-dir", BASE / "mysql-cache",
                                 "--max-workers=2", "-I", init, "-Pb2Test=true", "test", "--tests", TEST],
                                env=runner, cwd=ROOT, capture_output=True, timeout=300)
        if result.returncode:
            matches = re.findall(rb"(\w+(?:Error|Exception)|\w+\.java:\d+)", result.stdout + result.stderr)
            print("Failed test markers", matches[:8])
            raise RuntimeError("Consent fixture failed")
        report = BASE / "mysql-out/test-results/test" / ("TEST-" + TEST + ".xml")
        suite = xml.parse(report).getroot()
        sandbox.require(int(suite.get("tests")) >= 2 and all(suite.get(n) == "0"
                        for n in ("errors", "skipped", "failures")), "Consent test reports")
        counts = sandbox.run(client + [name], work, env,
                             b"SELECT (SELECT COUNT(*) FROM b2_trial_members WHERE source='PILOT'),"
                             b"(SELECT COUNT(*) FROM b2_trial_members WHERE accepted_at IS NOT NULL),"
                             b"(SELECT COUNT(*) FROM licenses),(SELECT COUNT(*) FROM payment_orders);")
        sandbox.require(counts.strip() == b"30\t1\t2\t0", "MySQL trial fixture counts")
        print("PASS loopback MySQL tests", suite.get("tests"), "pilot=30 accepted=1 licenses=2 orders=0")


if __name__ == "__main__":
    sandbox.require(os.name == "nt" and len(sys.argv) == 1, "Windows fixture takes no arguments")
    BASE.mkdir(parents=True, exist_ok=True)
    sandbox.require(BASE.resolve() == BASE and BASE.is_relative_to(ROOT), "workspace")
    with tempfile.TemporaryDirectory(prefix="consent-", dir=BASE) as folder:
        location = Path(folder).resolve()
        sandbox.require(location.parent == BASE and location.name.startswith("consent-"), "private fixture")
        exercise(location)
    sandbox.require(not location.exists(), "fixture disposal")
    print("PASS disposable workspace removed")
