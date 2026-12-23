"""One targeted missed-receipt drill on the Windows operations PC."""
import argparse
from contextlib import closing
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import sqlite3
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[3]
BACKUP = ROOT / "scripts/deployment/backup"
sys.path.insert(0, str(BACKUP))
import alert_delivery
from backup_protocol import timestamp
from status_transfer import clean_state


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


trial = module("operations_mail", ROOT/"scripts/validation/feature-trial/operational_mail_trial.py")
op = module("approved_ssh", ROOT/"scripts/validation/vps-selling-web/operator.py")
require = op.require
WINDOW = "wi007-independent-missed-receipt-drill"
PRIVATE = op.PRIVATE / WINDOW
JAR_SHA = "3263317fac9def3e8b184fcef3c300f1eb03b7cd4ec6b06deabbba6e00058a00"
SENDER = "noreply@atmusic.co.kr"
TEMPLATE = "[AT.M] 백업 점검 요청"
BODY = alert_delivery.sens_alert_body(["CAPTURE_MISSED"], True)


def custody():
    require(os.name == "nt", "Windows host required")
    program = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    action = "Verify" if PRIVATE.exists() else "Create"
    r = subprocess.run([str(program), "-NoProfile", "-NonInteractive", "-File", str(BACKUP/"private-custody.ps1"),
                        "-Action", action, "-Path", str(PRIVATE)], capture_output=True, timeout=20)
    require(r.returncode == 0 and b"PRIVATE_CUSTODY_OK" in r.stdout, "Windows ACL verification failed")


def reserve(directory, event):
    require(Path(directory) == PRIVATE and re.fullmatch(r"[a-f0-9]{64}", event), "Unexpected claim")
    custody()
    ledger = PRIVATE / "monitor.sqlite"
    require(not ledger.is_symlink(), "Unexpected ledger")
    with closing(sqlite3.connect(ledger, timeout=5)) as db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("CREATE TABLE IF NOT EXISTS claims (event TEXT PRIMARY KEY)")
        db.execute("BEGIN IMMEDIATE")
        fresh = db.execute("INSERT OR IGNORE INTO claims VALUES (?)", (event,)).rowcount == 1
        db.commit()
        return fresh


def capture():
    custody()
    historical = PRIVATE/"historical.json"
    # This is a documented scheduled-path trial with a retained root-owned receipt.
    # The normal production path is separately checked; this sample never replaces it.
    remote = """
import json,os,pathlib,re,stat
p=pathlib.Path('/root/atstudio-trials/wi022-scheduled-16d37f6673d6/state/state.json')
for path in (*reversed(p.parents),p):
 s=path.lstat()
 if stat.S_ISLNK(s.st_mode) or s.st_uid!=0 or s.st_mode & 0o022:raise ValueError('custody')
if p.stat().st_mode & 0o077 or p.stat().st_nlink!=1 or not p.is_file() or p.stat().st_size>32768:raise ValueError()
raw=p.read_bytes();a=json.loads(raw);g=a['last_good']
if not re.fullmatch('[a-f0-9]{64}',g['snapshot_id']) or a['attempt']['stage']!='COMPLETE' or a['attempt'].get('maintenance',False) is not False or p.read_bytes()!=raw:raise ValueError()
print(json.dumps({'attempt':{'stage':'COMPLETE','maintenance':False},'last_good':{'snapshot_id':g['snapshot_id'],'captured_at':g['captured_at']}}))
"""
    args, env = op.ssh()
    control = op.PRIVATE / "wi007-admin-mail/op.sock"
    if control.exists():
        args = args[:-1] + ["-S", control.as_posix(), args[-1]]
    p = subprocess.run(args + ["sudo -n python3 -I -B -c "+shlex.quote(remote)],
                       env=env,capture_output=True,timeout=25)
    require(p.returncode==0 and len(p.stdout)<=1024,"Previous receipt could not be verified")
    data=clean_state(json.loads(p.stdout))
    require(timestamp(data["last_good"]["captured_at"])>0,"Invalid source time")
    if historical.exists():
        require(json.loads(historical.read_bytes())==data,"Historical receipt changed; inspect before repeating")
    else:
        with historical.open("x",encoding="ascii") as out:
            json.dump(data,out);out.flush();os.fsync(out.fileno())
    print("PINNED_HISTORICAL_VPS_RECEIPT_CAPTURED")


def evaluate():
    state=clean_state(json.loads((PRIVATE/"historical.json").read_bytes()))
    captured=timestamp(state["last_good"]["captured_at"])
    # Replay an explicit, historical one-minute observation window. One monitor
    # receives the committed capture and the isolated training inbox receives none.
    since,by,observed=captured-30,captured+30,captured+60
    control=alert_delivery.check(state,observed,by,expected_since=since)
    fault=alert_delivery.check({},observed,by,expected_since=since)
    require("CAPTURE_MISSED" not in control["alerts"] and "CAPTURE_MISSED" in fault["alerts"], "Unexpected detector state")
    # This exercise exercises only the missed-capture route. It makes no claim
    # about production cadence, retained external copies or an actual host outage.
    return {"alerts":["CAPTURE_MISSED"]}


def keys():
    command = """$ErrorActionPreference='Stop'
$secret=Import-Clixml -LiteralPath (Join-Path $env:LOCALAPPDATA 'ATStudio/Private/sens-mail-sender.credential.xml')
[Console]::Write([Net.NetworkCredential]::new('', $secret).Password)"""
    # Task Scheduler uses the normal Windows PATH; a Codex-provided pwsh may not be present.
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    child = subprocess.run([str(shell),"-NoProfile","-NonInteractive","-Command",command],
                            env=trial.shared.restricted_environment(),capture_output=True,timeout=15)
    require(child.returncode==0,"Local protected SENS sender unavailable")
    value=json.loads(child.stdout)
    require(isinstance(value,list) and len(value)==2 and all(isinstance(k,str) and re.fullmatch(r"[!-~]{1,512}",k) for k in value),
            "Invalid sender reference")
    return value


def send(live, used):
    custody()
    report=evaluate()
    _,service,contact=trial.routing()
    require(not live or type(used) is int and 0 <= used <= 998
            and dt.datetime.now(trial.shared.KST).date().isoformat()=="2026-12-03","Verified free allocation needed")
    config={"transport":"sens-relay","host":"127.0.0.1","port":19125,"sender":SENDER,
            "recipient":contact,"credential_ref":"local-hop","test_id":"WI007"}
    label=WINDOW if live else WINDOW+"-local-dry"
    with tempfile.TemporaryDirectory() as td:
        wd=Path(td)
        for name in ["SalesMailSubmit.java","SensTrialSubmit.java","BillingNoticeFixture.java"]:
            (wd/name).write_bytes((trial.HERE/name).read_bytes())
        cmd=trial.shared.prepare(trial.JAR,JAR_SHA,wd,toss=False)
        password=secrets.token_urlsafe(32)
        ledger=PRIVATE/"sender.sqlite" if live else wd/"sender.sqlite"
        claimdir=PRIVATE if live else wd
        policy=dict(activation="SALES_MAIL_APPROVED",recipientPolicy="allowlist",
                    recipientHashes=[op.sha(contact.encode())],monthlyLimit=1,recipientDailyLimit=1,
                    minimumIntervalSeconds=1,billingNotices=True,operationalNotices=True,
                    operatorRecipientHash=op.sha(contact.encode()))
        identity={"window":label,"codes":report["alerts"],"smtp":{k:config[k] for k in ("host","port","sender","recipient")},
                  "test_id":"WI007"}
        event=op.sha(alert_delivery.encoded(identity))
        fp=op.sha(("backup|"+event).encode())
        class Worker:
            def validate(self,kind,fields):
                require(kind==22 and fields==[contact,TEMPLATE,BODY,fp],"Unexpected monitor envelope")
                trial.native([*cmd,"SalesMailSubmit","dry","22"],[*fields,"synthetic","synthetic","ncp:mail:kr:fixture:atstudio-mail"],25)
            def submit(self,kind,fields):
                self.validate(kind,fields)
                material=[*keys(),service] if live else ["synthetic","synthetic","ncp:mail:kr:fixture:atstudio-mail"]
                trial.native([*cmd,"SalesMailSubmit","operator" if live else "dry","22"],[*fields,*material],35)
        if live:
            reserve_fn=reserve
        else:
            def reserve_fn(path, value):
                try: (Path(path)/value).touch(exist_ok=False)
                except FileExistsError: return False
                return True
        with trial.TrialServer(("127.0.0.1",19125),trial.relay.SMTP) as server:
            server.password=password.encode()
            server.relay=trial.relay.SalesRelay(ledger,policy,Worker())
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                for _ in range(2):
                    result=alert_delivery.notify(report,label,str(claimdir),config,
                             lambda _:("atstudio-app",password),reserve_fn=reserve_fn)
                    require(result["delivery"] in {"SMTP_ACCEPTED","RESERVED_HOLD"},"Outcome unresolved; preserve ledger")
            finally:
                server.shutdown();thread.join()
        with closing(sqlite3.connect(ledger.resolve().as_uri()+"?mode=ro",uri=True)) as db:
            row=db.execute("SELECT fingerprint,recipient,kind,status FROM requests").fetchall()
        require(row==[(op.sha(("billing|"+fp).encode()),op.sha(contact.encode()),22,"accepted")],
                "Expected exactly one confirmed matching submission")
        print("MONITOR_MISSED_RECEIPT_CONFIRMED_ONCE","SENS_ACCEPTED" if live else "LOCAL_DRY_ACCEPTED","SECOND_POLL_HELD")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("capture","dry","send"))
    p.add_argument("--month-used",type=int)
    args=p.parse_args()
    try:
        if args.action=="capture": capture()
        else: send(args.action=="send",args.month_used)
    except Exception as error:
        sys.exit("Backup monitor held ("+type(error).__name__+"). Preserve all claims.")
