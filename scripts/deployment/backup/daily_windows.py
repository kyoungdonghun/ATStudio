"""Independent finite monitor. The VPS never sends this PC SSH or repository credentials."""
import argparse
import base64
from contextlib import closing
from datetime import datetime
import http.client
import importlib.util
import json
import os
from pathlib import Path
import secrets
import sqlite3
import ssl
import subprocess
import tempfile
import time

from alert_delivery import sens_alert_body
from backup_protocol import GateError, digest, encoded, require, timestamp
from daily_receipt import DAYS, KST, POLICY, TARGET, window
from online_monitor_evidence import ReceiptJournal
from status_transfer import MAX_BYTES, verify_artifact

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
HOST = "atmusic.co.kr"
PREFIX = "/.well-known/atstudio-backup-pilot/" + POLICY + "/"
GRACE = 300
ERROR_CODES = {"MISSING_RECEIPT": "CAPTURE_MISSED", "BACKUP_FAILED": "CAPTURE_FAILED",
               "TRANSPORT_UNKNOWN": "DISPATCH_REQUIRES_OPERATOR", "INVALID_RECEIPT": "CAPTURE_INCOMPLETE"}


def load_file(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def private_dir():
    require(os.name == "nt", "WINDOWS_REQUIRED")
    return Path(os.environ["LOCALAPPDATA"]) / "ATStudio" / "Private" / "daily-monitor-20261205"


def custody(path):
    program = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    action = "Verify" if path.exists() else "Create"
    reply = subprocess.run([str(program), "-NoProfile", "-NonInteractive", "-File", str(HERE/"private-custody.ps1"),
                            "-Action", action, "-Path", str(path)], capture_output=True, timeout=20,
                           creationflags=subprocess.CREATE_NO_WINDOW)
    require(reply.returncode == 0 and b"PRIVATE_CUSTODY_OK" in reply.stdout, "WINDOWS_PRIVATE_ACL")


def enrollment(create=False):
    private = private_dir()
    custody(private)
    path = private / "enrollment.dpapi"
    op = load_file("pilot_private_operator", PROJECT/"scripts/validation/vps-selling-web/operator.py")
    if create and not path.exists():
        value = dict(policy=POLICY, basic_username="atstudio-monitor", basic_password=secrets.token_urlsafe(32),
                     hmac_key_hex=secrets.token_hex(32))
        op.write_new(path, op.dpapi(encoded(value)))
    require(path.is_file() and not path.is_symlink(), "ENROLLMENT_REQUIRED")
    value = json.loads(op.dpapi(path.read_bytes(), decrypt=True))
    require(value.get("policy") == POLICY and value.get("basic_username") == "atstudio-monitor"
            and len(value["basic_password"]) == 43 and len(bytes.fromhex(value["hmac_key_hex"])) == 32, "ENROLLMENT_INVALID")
    return value


class Reader:
    def __init__(self, credential):
        raw = (credential["basic_username"] + ":" + credential["basic_password"]).encode("ascii")
        self.authorization = "Basic " + base64.b64encode(raw).decode("ascii")

    def get(self, name):
        require(name == "probe" or name in {day.isoformat()+".json" for day in DAYS}, "INVALID_RECEIPT_PATH")
        # Direct TLS connection; no redirect, proxy, URL credential or externally supplied host.
        with closing(http.client.HTTPSConnection(HOST, timeout=10, context=ssl.create_default_context())) as conn:
            conn.request("GET", PREFIX + name, headers={"Authorization": self.authorization, "Cache-Control": "no-cache"})
            with conn.getresponse() as response:
                if response.status != 200:
                    return response.status, b""
                data = response.read(MAX_BYTES + 1)
                return response.status, data


def evaluate(db, raw, day, secret, now):
    payload = verify_artifact(raw, secret, POLICY, TARGET, now)
    since, deadline = window(day)
    require(payload["sequence"] == DAYS.index(day) + 1 and timestamp(payload["exported_at"]) >= since,
            "WRONG_PILOT_DAY")
    state = payload["state"]
    if payload["dispatch_code"] == "DISPATCH_FAILED":
        require(state == {"attempt": {"stage": "FAILED", "maintenance": False}}, "INVALID_FAILURE")
        result = "BACKUP_FAILED"
    else:
        require(payload["dispatch_code"] is None and state["attempt"] == {"stage": "COMPLETE", "maintenance": False}
                and "last_good" in state and since <= timestamp(state["last_good"]["captured_at"]) <= deadline,
                "INVALID_DAILY_SUCCESS")
        result = "VERIFIED"
    # One immutable sequence slot per KST window. Late availability of an older day
    # cannot invalidate a later good day or overwrite its accepted evidence.
    ReceiptJournal(db, secret, namespace=day.isoformat()).accept(raw, POLICY, TARGET, now)
    return result


def schema(db):
    db.execute("PRAGMA synchronous=FULL")
    db.execute("CREATE TABLE IF NOT EXISTS observations(day TEXT PRIMARY KEY,status TEXT NOT NULL,checked_at INTEGER NOT NULL,polls INTEGER NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS alerts(day TEXT PRIMARY KEY,status TEXT NOT NULL,reason TEXT NOT NULL)")
    db.commit()


def poll(db, reader, secret, now, send):
    schema(db)
    due = []
    for day in DAYS:
        if now < window(day)[1] + GRACE:
            continue
        row = db.execute("SELECT status,checked_at,polls FROM observations WHERE day=?", (day.isoformat(),)).fetchone()
        delivered = db.execute("SELECT status FROM alerts WHERE day=?", (day.isoformat(),)).fetchone()
        if row and (row[0] == "VERIFIED" or (delivered and (row[0] == "BACKUP_FAILED" or row[2] >= 8))
                    or now < row[1] + 3600):
            continue
        due.append(day)
    if not due:
        return []
    try:
        healthy = reader.get("probe") == (200, b"ATSMON1\n")
    except (OSError, http.client.HTTPException):
        healthy = False
    results = []
    for day in due:
        label = day.isoformat()
        try:
            code, raw = reader.get(label+".json") if healthy else (0, b"")
            if code == 200:
                status = evaluate(db, raw, day, secret, now)
            elif code == 404 and healthy:
                status = "MISSING_RECEIPT"
            else:
                status = "TRANSPORT_UNKNOWN"
        except (GateError, ValueError, KeyError, TypeError):
            status = "INVALID_RECEIPT"
        except (OSError, http.client.HTTPException):
            status = "TRANSPORT_UNKNOWN"
        with db:
            db.execute("INSERT INTO observations VALUES(?,?,?,1) ON CONFLICT(day) DO UPDATE SET "
                       "status=excluded.status, checked_at=excluded.checked_at, polls=polls+1", (label, status, int(now)))
        if status in ERROR_CODES and not db.execute("SELECT 1 FROM alerts WHERE day=?", (label,)).fetchone():
            send(db, label, status, False)
        results.append((label, status))
    return results


def prepare_message(day, reason, test):
    """Reuse the pinned WI007 SENS sender, approved routing and protected PC credentials."""
    legacy = load_file("pilot_approved_sender", PROJECT/"scripts/validation/backup-admin-monitor/monitor.py")
    trial = legacy.trial
    _, service, contact = trial.routing()
    private = private_dir()
    fp = digest(encoded([POLICY, day, reason, test]))
    fields = [contact, legacy.TEMPLATE, sens_alert_body([ERROR_CODES[reason]], test), fp]
    keys = legacy.keys()
    require(datetime.now(KST).strftime("%Y-%m") == "2026-12", "NEW_BILLING_MONTH_NEEDS_REVIEW")
    # Build only for an actual due alert, before claiming a provider attempt.
    temp = tempfile.TemporaryDirectory(dir=private)
    try:
        work = Path(temp.name)
        for name in ("SalesMailSubmit.java", "SensTrialSubmit.java", "BillingNoticeFixture.java"):
            (work/name).write_bytes((trial.HERE/name).read_bytes())
        cmd = trial.shared.prepare(trial.JAR, legacy.JAR_SHA, work, toss=False)
        trial.native([*cmd, "SalesMailSubmit", "dry", "22"],
                     [*fields, "synthetic", "synthetic", "ncp:mail:kr:fixture:atstudio-mail"], 25)
    except BaseException:
        temp.cleanup()
        raise
    def submit():
        trial.native([*cmd, "SalesMailSubmit", "operator", "22"], [*fields, *keys, service], 35)
    return temp, submit


def deliver(db, day, reason, test=False, prepare=prepare_message):
    require(day in {d.isoformat() for d in DAYS} if not test else day == "enrollment-drill",
            "OUTSIDE_APPROVED_PILOT")
    require(reason in ERROR_CODES, "INVALID_REASON")
    already = db.execute("SELECT status FROM alerts WHERE day=?", (day,)).fetchone()
    if already:
        return already[0]
    tmp, submit = prepare(day, reason, test)
    try:
        with db:
            fresh = db.execute("INSERT OR IGNORE INTO alerts VALUES(?,?,?)",
                               (day, "SUBMISSION_UNCERTAIN", reason)).rowcount
        if fresh:
            submit()
            with db:
                db.execute("UPDATE alerts SET status='SENS_ACCEPTED' WHERE day=?", (day,))
    finally:
        tmp.cleanup()
    return db.execute("SELECT status FROM alerts WHERE day=?", (day,)).fetchone()[0]


def finished(db):
    rows = db.execute("SELECT o.day,o.status,o.polls,a.status FROM observations o "
                      "LEFT JOIN alerts a ON a.day=o.day").fetchall()
    return ({row[0] for row in rows} == {day.isoformat() for day in DAYS} and
            all(status == "VERIFIED" or (attempt is not None and (status == "BACKUP_FAILED" or polls >= 8))
                for _, status, polls, attempt in rows))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("enroll", "probe", "poll", "drill", "status"))
    action = parser.parse_args().action
    credential = enrollment(create=action == "enroll")
    if action == "enroll":
        print("PILOT_MONITOR_ENROLLED")
        return
    reader = Reader(credential)
    if action == "probe":
        require(reader.get("probe") == (200, b"ATSMON1\n"), "PRIVATE_PROBE_UNAVAILABLE")
        print("PILOT_MONITOR_TLS_PROBE_OK")
        return
    path = private_dir() / "monitor.sqlite"
    require(not path.is_symlink(), "MONITOR_DB_LINK")
    with closing(sqlite3.connect(path, timeout=10)) as db:
        schema(db)
        if action == "drill":
            # Exercise the normal poller in a separate, ephemeral journal. Only
            # the one real delivery claim is shared with the protected PC store.
            class MissingFixture:
                def get(self, name):
                    return (200, b"ATSMON1\n") if name == "probe" else (404, b"")
            with closing(sqlite3.connect(":memory:")) as isolated:
                now = window(DAYS[0])[1] + GRACE
                def drill_send(store, label, reason, test):
                    require(label == DAYS[0].isoformat() and reason == "MISSING_RECEIPT", "DRILL_DETECTION")
                    deliver(db, "enrollment-drill", reason, test=True)
                for _ in range(2):
                    poll(isolated, MissingFixture(), b"fixture"*6, now, drill_send)
            print(db.execute("SELECT status FROM alerts WHERE day='enrollment-drill'").fetchone()[0])
        elif action == "poll":
            print(poll(db, reader, bytes.fromhex(credential["hmac_key_hex"]), time.time(), deliver))
            if finished(db):
                shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
                subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-File",
                                str(HERE/"Register-DailyPilotMonitor.ps1"), "-Action", "Disable"], check=True, timeout=30,
                               creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            print(db.execute("SELECT day,status FROM observations ORDER BY day").fetchall())
            print(db.execute("SELECT day,status,reason FROM alerts ORDER BY day").fetchall())


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit("PILOT_MONITOR_HOLD " + type(error).__name__) from None
