"""WI-20261220-ATS-008. Reuse the sales order tests on a private, temporary Windows MySQL 8 instance."""
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as xml

sys.path.insert(0, str(Path(__file__).resolve().parent / "synthetic-full-restore"))
import windows_roundtrip as sandbox

ROOT = sandbox.ROOT
TEST = "com.atstudio.atstudio.service.SalesOrderMySqlIntegrationTest"


def exercise(work):
    env = sandbox.env_for(work)
    with sandbox.database(work, "fixture", env) as (client, port, _):
        schema = "ats_sales_" + secrets.token_hex(12)
        password = secrets.token_hex(24)
        setup = (f"CREATE DATABASE {schema} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
                 f"CREATE USER 'sales_fixture'@'127.0.0.1' IDENTIFIED BY '{password}';"
                 f"GRANT SELECT,INSERT,UPDATE,DELETE ON {schema}.* TO 'sales_fixture'@'127.0.0.1';")
        sandbox.run(client, work, env, setup.encode("ascii"))
        version = sandbox.run(client, work, env, b"SELECT VERSION()").decode("ascii").strip()
        sandbox.require(version.startswith("8."), "MySQL 8 required")
        for ddl in ("main/resources/schema", "salesCandidate/resources/sales-order-evidence",
                    "salesCandidate/resources/sales-license-evidence", "salesCandidate/resources/sales-refund"):
            sandbox.run(client + [schema], work, env, (ROOT / "src" / (ddl + ".sql")).read_bytes())

        init = work / "test.gradle"
        init.write_text("""
allprojects {
    layout.buildDirectory.set(new File(System.getenv('ATS_SALES_FIXTURE'), 'out'))
    afterEvaluate { sourceSets.test.java.srcDir 'scripts/validation/sales-order-mysql' }
}
""", encoding="ascii")
        runner = {key: value for key, value in os.environ.items()
                  if key.upper() in {"SYSTEMROOT", "COMSPEC", "WINDIR", "TEMP", "TMP", "JAVA_HOME", "PATH",
                                     "USERPROFILE", "GRADLE_USER_HOME", "APPDATA", "LOCALAPPDATA", "PATHEXT"}}
        runner.update(ATS_SALES_DATABASE=schema, ATS_SALES_PASSWORD=password,
                      ATS_SALES_PORT=str(port), ATS_SALES_FIXTURE=str(work))
        result = subprocess.run([ROOT / "gradlew.bat", "--offline", "--no-configuration-cache", "--no-build-cache",
                                 "--project-cache-dir", work / "cache", "-I", init, "--max-workers=2",
                                 "-PsalesCandidate=true", "test", "--tests", TEST, "--console=plain"],
                                cwd=ROOT, env=runner, capture_output=True, timeout=300)
        if result.returncode:
            markers = re.findall(rb"(?:\w+(?:Error|Exception)|\w+\.java:\d+)", result.stdout + result.stderr)
            print("Failed test markers", markers[:10])
            raise RuntimeError("MySQL sales order suite failed")
        suite = xml.parse(work / "out/test-results/test" / ("TEST-" + TEST + ".xml")).getroot()
        cases = {case.get("name", "").split("(")[0] for case in suite.findall("testcase")}
        sandbox.require(int(suite.get("tests")) >= 44 and all(suite.get(key) == "0"
                        for key in ("failures", "errors", "skipped")) and {
                            "checkoutJsonRoundTripBindsOneOrderToMemberAndNotice",
                            "postNoticeFailureRollsBackGrantAndReceiptAndRecoveryDoesNotRecharge",
                            "activeFirstDeclineCanActuallyDeliverItsOneRetryNotice",
                            "newScheduledPriceInvalidatesAcceptedQuoteBeforeCharge"
                        } <= cases, "MySQL candidate report missing required test results")
        print("PASS synthetic MySQL", version, "sales order tests", suite.get("tests"))


if __name__ == "__main__":
    sandbox.require(os.name == "nt" and len(sys.argv) == 1, "Windows fixture takes no arguments")
    with tempfile.TemporaryDirectory(prefix="ATS-sales-order-") as directory:
        location = Path(directory).resolve()
        exercise(location)
    sandbox.require(not location.exists(), "MySQL sales fixture disposal")
    print("PASS disposable workspace removed")
