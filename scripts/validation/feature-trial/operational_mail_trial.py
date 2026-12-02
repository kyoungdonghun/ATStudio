"""December 3 WI003. Ten synthetic notices, one pinned mailbox, SENS free capacity only."""
import argparse
import base64
from contextlib import closing
import datetime as dt
import hashlib
from importlib import util
import json
import os
from pathlib import Path
import re
import secrets
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BACKUP = ROOT / "scripts/deployment/backup"
CAMPAIGN = "wi003-operational-mail-20261203"
STAGES = (15, 17, 18, 19, 20, 21, 22, 23, 24, 25)
JAR = ROOT / "build/WI-20261203-ATS-003/candidate/libs/ATStudio-0.0.1-SNAPSHOT.jar"


def load(path):
    spec = util.spec_from_file_location(path.stem, path)
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


shared = load(HERE / "billing_notice_trial.py")
relay = load(ROOT / "deploy/single-vps/restricted-mail/relay.py")
sys.path.insert(0, str(BACKUP))
import alert_delivery

require = shared.require
JAVA = ("TossNoticeTrial.java", "SalesMailSubmit.java", "SensTrialSubmit.java",
        "OperationalNoticeFixture.java", "OperationalSmtpFixture.java")
SOURCES = [HERE / name for name in ("operational_mail_trial.py", "billing_notice_trial.py", *JAVA)]
SOURCES += [Path(relay.__file__), BACKUP / "alert_delivery.py", BACKUP / "backup_protocol.py"]


def build(jar, expected_jar, work, expected):
    bundle = hashlib.sha256()
    for source in SOURCES:
        data = source.read_bytes()
        bundle.update(source.name.encode() + b"\0" + hashlib.sha256(data).digest())
        if source.suffix == ".java":
            (work / source.name).write_bytes(data)
    actual = bundle.hexdigest()
    require(expected is None or actual == expected, "Runner digest mismatch")
    print("Runner SHA-256 " + actual, flush=True)
    cmd = shared.prepare(jar, expected_jar, work, toss=True)
    subprocess.run([shared.binary("javac"), "-proc:none", "-encoding", "UTF-8", "-cp", cmd[-1],
                    "-d", str(work / "probe"), *(str(work / name) for name in JAVA[1:])],
                   check=True, env=shared.restricted_environment())
    return cmd, actual


def budget(date, count):
    today = dt.datetime.now(shared.KST).date().isoformat()
    require(date == today and today.startswith("2026-12-") and type(count) is int and 17 <= count <= 990,
            "Today's measured December usage must leave ten free deliveries")


def routing():
    config = json.loads((Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private/billing-mail-wi009-routing.json")
                        .read_text(encoding="utf-8-sig"))
    to, service, contact = config["TrialRecipient"].strip().lower(), config["ServiceId"].strip(), config["OperatorMailbox"].strip().lower()
    require(shared.digest(to) == shared.RECIPIENT and shared.digest(service) == shared.SERVICE
            and shared.digest(contact) == shared.CONTACT and config["MaximumIncrementalCostKrw"] == 0,
            "Designated routing mismatch")
    return to, service, contact


def operator_keys(to, usage):
    require(sys.stdin.isatty() and sys.stdout.isatty(), "Private operator console required")
    print(f"One designated TEST mailbox {to}. Ten synthetic notices including one opted-in test ad. "
          f"Usage {usage} + 10 <= 1000. Additional KRW 0.")
    require(input("Type SEND 10 for this fixed campaign: ") == "SEND 10", "Stopped before sender access")
    code = """
$ErrorActionPreference='Stop'
$secure=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'ATStudio/Private/sens-mail-sender.credential.xml')
[Console]::Write([Net.NetworkCredential]::new('', $secure).Password)
"""
    child = subprocess.run([shared.binary("pwsh"), "-NoProfile", "-NonInteractive", "-Command", code],
                           env=shared.restricted_environment(), capture_output=True, timeout=20)
    require(child.returncode == 0, "Protected sender reference unavailable")
    keys = json.loads(child.stdout)
    require(isinstance(keys, list) and len(keys) == 2 and all(type(k) is str and re.fullmatch(r"[!-~]{1,512}", k)
            for k in keys), "Unexpected sender credential")
    return keys


def fixtures(cmd, contact):
    child = subprocess.run([*cmd, "com.atstudio.atstudio.service.OperationalNoticeFixture"],
                           input=(contact + "\nSYNTHETIC_OPT_IN\n").encode(),
                           capture_output=True, env=shared.restricted_environment(), timeout=20)
    require(child.returncode == 0, "Candidate fixture failed")
    rows = {}
    for line in child.stdout.splitlines():
        stage, subject, body = line.split()
        index = int(stage)
        require(index not in rows, "Duplicate fixture stage")
        rows[index] = [base64.b64decode(subject, validate=True).decode(), base64.b64decode(body, validate=True).decode()]
    rows[22] = ["[AT.M] 백업 점검 요청", alert_delivery.sens_alert_body(["CAPTURE_MISSED"], True)]
    require(set(rows) == set(STAGES) and all(relay.BILLING_TYPES.get(rows[n][0]) == n for n in STAGES)
            and "시험" in rows[25][1], "Unexpected fixture type or marketing content")
    return rows


def native(cmd, values, timeout):
    fields = [v.encode() for v in values]
    payload = b"".join(struct.pack(">I", len(v)) + v for v in fields)
    p = subprocess.run(cmd, input=payload, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       env=shared.restricted_environment(), timeout=timeout)
    require(p.returncode == 0, "Candidate submission unconfirmed")


def fingerprint(stage):
    return shared.digest(CAMPAIGN + "|" + str(stage))


def bind_campaign(state, jar_digest, runner_digest, to):
    manifest = state / "campaign.json"
    identity = json.dumps({"campaign": CAMPAIGN, "jar_sha256": jar_digest, "runner_sha256": runner_digest,
                           "recipient_sha256": shared.digest(to), "stages": STAGES},
                          sort_keys=True, separators=(",", ":"))
    if not manifest.exists():
        require(not any(state.iterdir()), "Existing unbound campaign. Preserve its original evidence")
        try:
            shared.record(manifest, identity)
        except FileExistsError:
            # Another operator process may already have bound the same fresh campaign.
            pass
    require(manifest.is_file() and not manifest.is_symlink() and manifest.stat().st_size == len(identity)
            and manifest.read_text(encoding="ascii") == identity, "Campaign identity mismatch. Preserve its evidence")


class BoundedWorker:
    def __init__(self, cmd, state, rows, to, keys, live, args):
        self.cmd, self.state, self.rows, self.to, self.keys, self.live, self.args = cmd, state, rows, to, keys, live, args

    def check(self, stage, fields):
        relay.require(stage in STAGES and fields == [self.to, *self.rows[stage], fingerprint(stage)], "UNRELATED_EVENT")

    def validate(self, stage, fields):
        self.check(stage, fields)
        native([*self.cmd, "SalesMailSubmit", "dry", str(stage)], [*fields, "synthetic", "synthetic", "ncp:mail:kr:fixture:atstudio-mail"], 20)

    def submit(self, stage, fields):
        self.check(stage, fields)
        if self.live:
            budget(self.args.usage_date, self.args.month_used)
        shared.record(self.state / f"{stage}.claim", fingerprint(stage))
        native([*self.cmd, "SalesMailSubmit", "operator" if self.live else "dry", str(stage)], [*fields, *self.keys], 35)
        shared.record(self.state / f"{stage}.accepted", fingerprint(stage))


def sent(state, ledger, stage, to):
    with closing(sqlite3.connect(ledger)) as db:
        row = db.execute("select recipient, kind, status from requests where fingerprint=?",
                         (relay.sha("billing|" + fingerprint(stage)),)).fetchone()
    claim, confirmation = state / f"{stage}.claim", state / f"{stage}.accepted"
    if row is None and not claim.exists() and not confirmation.exists():
        return False
    require(row == (shared.digest(to), stage, "accepted") and claim.is_file() and confirmation.is_file()
            and claim.read_text(encoding="ascii") == confirmation.read_text(encoding="ascii") == fingerprint(stage),
            "Prior outcome unknown. Preserve the ledger and verify the mailbox")
    return True


class TrialServer(relay.SMTPServer):
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def run(args, work, cmd, jar_digest, runner_digest):
    live = args.mode == "send"
    state = work / "dry-state"
    to, service, contact = "fixture@example.invalid", "ncp:mail:kr:fixture:atstudio-mail", "sample@gmail.com"
    if live:
        budget(args.usage_date, args.month_used)
        to, service, contact = routing()
        state = Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private" / CAMPAIGN
    rows = fixtures(cmd, contact)
    state.mkdir(exist_ok=True)
    bind_campaign(state, jar_digest, runner_digest, to)
    ledger = state / "mail.sqlite"
    policy = dict(activation="SALES_MAIL_APPROVED", recipientPolicy="allowlist", recipientHashes=[shared.digest(to)],
                  monthlyLimit=10, recipientDailyLimit=10, minimumIntervalSeconds=1, billingNotices=True,
                  operationalNotices=True, operatorRecipientHash=shared.digest(to))
    password = secrets.token_urlsafe(32)
    with TrialServer(("127.0.0.1", 19125), relay.SMTP) as server:
        server.password = password.encode("ascii")
        worker = BoundedWorker(cmd, state, rows, to, [], live, args)
        server.relay = relay.SalesRelay(ledger, policy, worker)
        pending = [n for n in STAGES if not sent(state, ledger, n, to)]
        if pending:
            worker.keys = [*(operator_keys(to, args.month_used) if live else ["synthetic", "synthetic"]), service]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                for n in pending:
                    native([*cmd, "OperationalSmtpFixture"], [password, to, *rows[n], fingerprint(n)], 60)
                    require(sent(state, ledger, n, to), "Missing per-event acceptance")
                    print(f"Stage {n} " + ("SENS accepted" if live else "dry accepted"), flush=True)
            finally:
                server.shutdown()
                thread.join()
    print("TEN_SENS_ACCEPTANCES" if live else "TEN_LOCAL_DRY_ACCEPTANCES", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("dry", "send"))
    parser.add_argument("--jar", type=Path, default=JAR)
    parser.add_argument("--jar-sha256")
    parser.add_argument("--review-sha256")
    parser.add_argument("--usage-date")
    parser.add_argument("--month-used", type=int)
    args = parser.parse_args()
    if args.mode == "send":
        require(all(re.fullmatch("[a-f0-9]{64}", v or "") for v in (args.jar_sha256, args.review_sha256)),
                "Reviewed candidate and runner digests required")
    digest = args.jar_sha256 or hashlib.sha256(args.jar.read_bytes()).hexdigest()
    print("Candidate JAR SHA-256 " + digest, flush=True)
    with tempfile.TemporaryDirectory(prefix="ats-operational-mail-") as temp:
        work = Path(temp)
        cmd, runner_digest = build(args.jar, digest, work, args.review_sha256)
        run(args, work, cmd, digest, runner_digest)


if __name__ == "__main__":
    try:
        main()
    except shared.Hold as error:
        sys.exit(str(error))
    except (Exception, KeyboardInterrupt) as error:
        sys.exit("Stopped (" + type(error).__name__ + "). Preserve reservations and check receipts.")
