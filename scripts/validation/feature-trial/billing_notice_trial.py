"""Bounded Windows WI009 acceptance. All live effect modes require an explicit option."""
import argparse
import base64
import datetime as dt
import getpass
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import uuid
import zipfile

HERE = Path(__file__).resolve().parent


def routing_pin(name):
    directory = (Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private/routing-pins"
                 if os.name == "nt" else Path("/etc/atstudio/routing-pins"))
    try:
        return (directory / (name + ".sha256")).read_text(encoding="ascii").strip()
    except FileNotFoundError:
        return ""  # No digest can match an absent approval.


RECIPIENT = routing_pin("recipient")
SERVICE = routing_pin("service")
CONTACT = routing_pin("contact")
STAGES = dict(PAYMENT_SUCCEEDED=10, CHANGE_CONFIRMED=11, RENEWAL_REMINDER=12, RENEWAL_FAILED=13,
              SUBSCRIPTION_STOPPED=14, REFUND_SUCCEEDED=16, CANCELLATION_REQUESTED=15)
SEND_STAGES = tuple(STAGES)[:6]
TOSS_RECEIPTS = ("BILLING_KEY_ISSUED", "FORCED_DECLINE", "CHARGE_SUCCEEDED", "LOOKUP_DONE",
                 "REFUND_SUCCEEDED", "LOOKUP_CANCELED", "BILLING_KEY_DELETED")
REVIEWED_FILES = ("Invoke-BillingNoticeAcceptance.ps1", "billing_notice_trial.py", "BillingNoticeFixture.java", "SensTrialSubmit.java",
                  "SalesMailSubmit.java", "TossNoticeTrial.java")
KST = dt.timezone(dt.timedelta(hours=9))


class Hold(Exception):
    pass


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise Hold(message)


def restricted_environment():
    return {k: os.environ[k] for k in ("SystemRoot", "TEMP", "TMP", "LOCALAPPDATA") if k in os.environ}


def binary(name):
    path = shutil.which(name)
    require(path, f"Required executable missing: {name}")
    return path


def reviewed_sources(work, expected_hash):
    # Compile the exact reviewed bytes even when a concurrent author updates the working tree.
    bundle = hashlib.sha256()
    for name in REVIEWED_FILES:
        data = (HERE / name).read_bytes()
        bundle.update(name.encode("ascii") + b"\0" + hashlib.sha256(data).digest())
        if name.endswith(".java"):
            (work / name).write_bytes(data)
    actual = bundle.hexdigest()
    if expected_hash:
        require(actual == expected_hash.lower(), "Runner/worker source does not match independent review")
    print("Runner/worker SHA-256 " + actual, flush=True)


def prepare(jar, expected_hash, work, toss):
    image = jar.read_bytes()
    require(hashlib.sha256(image).hexdigest() == expected_hash.lower(), "JAR hash mismatch")
    classes = work / "classes"
    libs = work / "lib"
    probe = work / "probe"
    for directory in (classes, libs, probe):
        directory.mkdir()
    with zipfile.ZipFile(io.BytesIO(image)) as bundle:
        for info in bundle.infolist():
            name = info.filename
            if name.startswith("BOOT-INF/classes/") and name.endswith(".class"):
                target = classes / name.removeprefix("BOOT-INF/classes/")
                require(target.resolve().is_relative_to(classes.resolve()), "Unexpected class path")
            elif re.fullmatch(r"BOOT-INF/lib/[\w.+-]+\.jar", name):
                target = libs / Path(name).name
            else:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(bundle.read(info))
    sources = ("TossNoticeTrial.java",) if toss else (
        "BillingNoticeFixture.java", "SensTrialSubmit.java", "SalesMailSubmit.java")
    classpath = os.pathsep.join(map(str, (probe, classes, libs / "*")))
    result = subprocess.run([binary("javac"), "-proc:none", "-encoding", "UTF-8", "-cp", classpath,
                             "-d", str(probe), *(str(work / s) for s in sources)],
                            env=restricted_environment(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        # javac only processes reviewed source and public class names. No credentials have been loaded.
        sys.stderr.buffer.write(result.stdout)
        raise Hold("Candidate is incompatible with fixture")
    return [binary("java"), "-Dfile.encoding=UTF-8", "-cp", classpath]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def toss_read(secret, order):
    auth = base64.b64encode((secret + ":").encode()).decode()
    request = urllib.request.Request("https://api.tosspayments.com/v1/payments/orders/" + order,
                                     headers={"Authorization": "Basic " + auth})
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with client.open(request, timeout=15) as response:
            data = json.loads(response.read(65536))
            require(data.get("orderId") == order, "Lookup order mismatch")
            state = data.get("status", "")
            return 200, state if state in ("DONE", "CANCELED", "PARTIAL_CANCELED", "ABORTED", "EXPIRED") else "OTHER"
    except urllib.error.HTTPError as error:
        try:
            code = json.loads(error.read(65536)).get("code", "")
        except ValueError:
            code = ""
        return error.code, code if re.fullmatch("[A-Z_]{1,70}", code) else "UNCLASSIFIED"


def record(path, value):
    # Exclusive create is the cross-process reservation. An interrupted call consumes its slot.
    with path.open("x", encoding="ascii") as stream:
        stream.write(value)
        stream.flush()
        os.fsync(stream.fileno())


def toss_trial(mode, cmd, state):
    require(sys.stdin.isatty(), "Open a private terminal to enter the TEST secret")
    secret = getpass.getpass("Toss merchant BILLING TEST secret (hidden): ")
    require(re.fullmatch(r"test_sk_[A-Za-z0-9_-]+", secret), "Only an individual-integration TEST secret is accepted")
    claim = state / "order.claim"
    if claim.exists():
        order = claim.read_text(encoding="ascii")
        require(re.fullmatch(r"ATS-WI009-[a-f0-9]{32}", order), "Invalid prior claim")
        states = []
        for label, target in (("success/refund", order), ("forced decline", order + "-fail")):
            status, code = toss_read(secret, target)
            states.append((status, code))
            print(f"Existing {label} TEST claim lookup: HTTP {status} {code}")
        print("Read-only reconciliation complete. Check the private merchant TEST dashboard for unresolved orders."
              " Issuance interrupted before returning a key cannot be revoked by this runner.")
        observed = state / "observed.txt"
        require(states[0] == (200, "CANCELED") and states[1] in ((404, "NOT_FOUND_PAYMENT"), (200, "ABORTED"))
                and observed.is_file() and tuple(observed.read_text(encoding="ascii").splitlines()) == TOSS_RECEIPTS,
                "Incomplete prior TEST evidence; no write repeated")
        return
    order = "ATS-WI009-" + uuid.uuid4().hex
    status, code = toss_read(secret, order)
    require((status, code) == (404, "NOT_FOUND_PAYMENT"), f"Read-only TEST preflight: HTTP {status} {code}")
    print("Merchant TEST read-only preflight passed.", flush=True)
    if mode == "toss-check":
        return
    record(claim, order)
    proc = subprocess.run([*cmd, "TossNoticeTrial"], input=f"{secret}\n{order}\n".encode(),
                          env=restricted_environment(), capture_output=True, timeout=160)
    done = [v.removeprefix("WI009 ") for v in proc.stdout.decode(errors="replace").splitlines() if v.startswith("WI009 ")]
    require(all(v in TOSS_RECEIPTS for v in done), "Unexpected worker output; reconcile claim")
    record(state / "observed.txt", "\n".join(done))
    for stage in done:
        print(stage)
    require(proc.returncode == 0 and tuple(done) == TOSS_RECEIPTS, "Incomplete TEST operation; existing claim retained")


def render(cmd, contact):
    proc = subprocess.run([*cmd, "com.atstudio.atstudio.service.BillingNoticeFixture"],
                          input=(contact + "\n").encode(), env=restricted_environment(), capture_output=True, timeout=45)
    require(proc.returncode == 0, "Candidate renderer failed")
    rows = {}
    for line in proc.stdout.splitlines():
        kind, subject, html, fingerprint = [base64.b64decode(v, validate=True).decode() for v in line.split()]
        require(kind in STAGES and kind not in rows and re.fullmatch(r"[0-9a-f]{64}", fingerprint)
                and ("시험" in html or "AT-MAIL-TEST-SYNTHETIC" in html)
                and contact in html, "Unexpected candidate template")
        rows[kind] = (subject, html, fingerprint)
    require(tuple(rows) == tuple(STAGES), "Candidate did not render the seven expected stages")
    return rows


def worker(cmd, mode, kind, row, to, credentials):
    fields = [field.encode() for field in (to, *row, *credentials)]
    payload = b"".join(struct.pack(">I", len(b)) + b for b in fields)
    proc = subprocess.run([*cmd, "SalesMailSubmit", mode, str(STAGES[kind])], input=payload,
                          env=restricted_environment(), capture_output=True, timeout=35)
    require(proc.returncode == 0, f"{kind}: {mode} acceptance unconfirmed")


def private_inputs():
    path = Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private/billing-mail-wi009-routing.json"
    config = json.loads(path.read_text(encoding="utf-8-sig"))
    require(config.get("MaximumTrialDeliveries") == 6 and config.get("MaximumIncrementalCostKrw") == 0,
            "Trial limits differ from approved scope")
    recipient = config["TrialRecipient"].strip().lower()
    service = config["ServiceId"].strip()
    contact = config["OperatorMailbox"].strip().lower()
    require(digest(recipient) == RECIPIENT and digest(service) == SERVICE, "Unexpected test inbox or SENS project")
    require(digest(contact) == CONTACT, "Unexpected client contact")
    return recipient, service, contact


def sender_keys(recipient, month_used):
    # Use the existing per-user DPAPI reference. Never print the subprocess output.
    require(sys.stdin.isatty() and sys.stdout.isatty(), "Private operator console required")
    print(f"Sales mail trial: maximum six messages to {recipient}. December usage {month_used}/1000."
          " Approved incremental cost: KRW 0. No LIVE payment or real member mail.")
    require(input("Type SEND to use the protected mail-only sender: ") == "SEND", "Operator stopped before sender access")
    code = """
$ErrorActionPreference='Stop'
$path=Join-Path $env:LOCALAPPDATA 'ATStudio/Private/sens-mail-sender.credential.xml'
$secure=Import-Clixml -LiteralPath $path
[Console]::Write([Net.NetworkCredential]::new('', $secure).Password)
"""
    proc = subprocess.run([binary("pwsh"), "-NoProfile", "-NonInteractive", "-Command", code],
                          env=restricted_environment(), capture_output=True, timeout=20)
    require(proc.returncode == 0, "Protected SENS sender reference unavailable")
    keys = json.loads(proc.stdout)
    require(isinstance(keys, list) and len(keys) == 2 and all(isinstance(k, str)
            and re.fullmatch("[!-~]{1,512}", k) for k in keys), "Malformed sender reference")
    return keys


def mail_trial(args, cmd, state):
    live = args.mode == "sens-send"
    if live:
        today = dt.datetime.now(KST).date()
        require(sys.stdin.isatty() and sys.stdout.isatty(), "Private operator console required")
        require(args.usage_date == today.isoformat() and today.strftime("%Y-%m") == "2026-12"
                and args.month_used is not None and 0 <= args.month_used <= 994,
                "Today's confirmed December billing-month usage and free allowance required")
        recipient, service, contact = private_inputs()
    else:
        contact = "sample@gmail.com"
    rows = render(cmd, contact)
    for kind, row in rows.items():
        worker(cmd, "dry", kind, row, "fixture@example.invalid", ("synthetic", "synthetic", "ncp:mail:kr:fixture:atstudio-mail"))
        print(f"{kind} candidate render and local relay check passed", flush=True)
    if not live:
        return
    require(all(not (state / (k + ".claim")).exists() or (state / (k + ".accepted")).exists()
                for k in SEND_STAGES), "Prior mail outcome unknown; reconcile before sending")
    access, secret = sender_keys(recipient, args.month_used)
    for kind in SEND_STAGES:
        claim = state / (kind + ".claim")
        accepted = state / (kind + ".accepted")
        if accepted.exists():
            require(claim.exists(), "Receipt without reservation")
            print(kind + " previously accepted; skipped", flush=True)
            continue
        record(claim, "RESERVED")
        worker(cmd, "operator", kind, rows[kind], recipient, (access, secret, service))
        record(accepted, "API_ACCEPTED")
        print(kind + " provider accepted", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("sens-dry", "sens-send", "toss-dry", "toss-check", "toss-test"))
    parser.add_argument("--jar", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--review-sha256")
    parser.add_argument("--month-used", type=int)
    parser.add_argument("--usage-date")
    args = parser.parse_args()
    toss = args.mode.startswith("toss")
    require(re.fullmatch(r"[a-fA-F0-9]{64}", args.sha256), "Expected reviewed SHA-256")
    if args.mode not in ("toss-dry", "sens-dry"):
        require(args.review_sha256 and re.fullmatch(r"[a-fA-F0-9]{64}", args.review_sha256),
                "Expected independently reviewed runner/worker SHA-256")
    with tempfile.TemporaryDirectory(prefix="ats-billing-trial-") as work:
        reviewed_sources(Path(work), args.review_sha256)
        cmd = prepare(args.jar, args.sha256, Path(work), toss)
        if args.mode == "toss-dry":
            print("Native TEST adapter fixture compiled. External requests: 0")
            return
        state = Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private" / (
            "wi009-toss-20261201" if toss else "wi009-sens-20261201")
        if args.mode != "sens-dry":
            state.mkdir(parents=True, exist_ok=True)
        if toss:
            toss_trial(args.mode, cmd, state)
        else:
            mail_trial(args, cmd, state)


if __name__ == "__main__":
    try:
        main()
    except Hold as failure:
        sys.exit(str(failure))
    except (Exception, KeyboardInterrupt) as failure:
        sys.exit("Stopped (" + type(failure).__name__ + "). Existing reservations remain consumed.")
