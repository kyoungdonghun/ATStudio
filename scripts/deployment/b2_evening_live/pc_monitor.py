"""Fixed B2 evening monitor. No SSH, recovery key, URL arguments, or credential output."""
from contextlib import closing, contextmanager
from datetime import date, datetime, timedelta, timezone
import base64
import hashlib
import hmac
import http.client
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import ssl
import stat
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BACKUP = HERE.parent / "backup"
KST = timezone(timedelta(hours=9))
FIRST = date(2026, 12, 13)
DAYS = tuple(str(FIRST + timedelta(days=i)) for i in range(7))
POLICY = "ats-b2e-20261213"
PREFIX = "/.well-known/atstudio-backup-pilot/" + POLICY + "/"
PROBE = ("ATSMON2 " + POLICY + "\n").encode("ascii")
ZERO = "0" * 64
MAX = 12000000000
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CUSTODY = BACKUP / "private-custody.ps1"
OP = ROOT / "scripts/validation/vps-selling-web/operator.py"
SIGNER = HERE / "pcSigner.java"
PINS = {
    OP: "e476c567da9c335121f86a28f3641942b933394d1e20871c0ed34d88b63a2d1f",
    CUSTODY: "48c13c38d1eda6a05b5be5940c9c9cff714a1b38f8571610559a54c5662f7778",
    SIGNER: "b5584efae055089becca347cd58fb2c16755fc03d76e954dbd72dd2f27671344",
}
JAVA = "83e35e005dae263e9fa65c2da3be0ef673fe5fc416e16b16092ac86c70aecd8b"
ERRORS = {"MISSING": "CAPTURE_MISSED", "FAILED": "CAPTURE_FAILED",
          "UNKNOWN": "DISPATCH_REQUIRES_OPERATOR", "INVALID": "CAPTURE_INCOMPLETE"}


class Hold(Exception):
    pass


def need(ok, code="HOLD"):
    if not ok:
        raise Hold(code)


def canonical(data):
    return json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def decode(raw):
    need(type(raw) is bytes and 0 < len(raw) <= 16384)
    data = json.loads(raw)
    need(type(data) is dict and canonical(data) == raw)
    return data


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def exact(v):
    return type(v) is str and bool(re.fullmatch("[0-9a-f]{64}", v))


def timestamp(day, h, m):
    need(day in DAYS)
    return int(datetime.fromisoformat(day).replace(hour=h, minute=m, tzinfo=KST).timestamp())


def file_bytes(path, cap):
    st = path.lstat()
    need(path.is_file() and st.st_nlink == 1 and not path.is_symlink() and path.resolve() == path
         and not getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
         and 0 < st.st_size <= cap, "FILE")
    return path.read_bytes()


def pinned(path, sha):
    need(digest(file_bytes(path, 16 * 1024 * 1024)) == sha, "PIN")
    return path


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def dpapi(raw, decrypt=False):
    return module("protected", pinned(OP, PINS[OP])).dpapi(raw, decrypt=decrypt)


def fresh(path, data):
    with path.open("xb") as f:
        need(f.write(data) == len(data))
        f.flush()
        os.fsync(f.fileno())


def seal(path, item):
    raw = canonical(item)
    fresh(path, dpapi(raw))
    need(dpapi(file_bytes(path, 32768), True) == raw)


def opened(path):
    return decode(dpapi(file_bytes(path, 32768), True))


def folder():
    need(os.name == "nt" and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
         and not sys.flags.optimize, "MODE")
    return Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private" / POLICY


def custody(create=False):
    root = folder()
    check = pinned(CUSTODY, PINS[CUSTODY])
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    args = [shell, "-NoProfile", "-NonInteractive", "-File", check,
            "-Action", "Create" if create else "Verify", "-Path", root]
    p = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=20, creationflags=NO_WINDOW)
    need(p.returncode == 0 and p.stdout.strip() == b"PRIVATE_CUSTODY_OK", "ACL")
    return root


def java_run(mode, raw):
    java = Path(shutil.which("java")).resolve(strict=True)
    need(digest(java.read_bytes()) == JAVA and mode in ("generate", "ticket"), "JAVA")
    guard = pinned(SIGNER, PINS[SIGNER])
    p = subprocess.run([java, "-XX:-UsePerfData", "-XX:-CreateCoredumpOnCrash", guard, mode], input=raw,
                       env={"SystemRoot": os.environ["SystemRoot"]}, capture_output=True, timeout=20,
                       creationflags=NO_WINDOW)
    need(p.returncode == 0 and len(p.stdout) == (92 if mode == "generate" else 64), "JAVA_OUTPUT")
    return p.stdout


def validate(public):
    need(set(public) == {"policy", "ticket", "status", "receipt", "password"} and public["policy"] == POLICY)
    need(re.fullmatch(r"302a300506032b6570032100[0-9a-f]{64}", public["ticket"]))
    need(exact(public["status"]) and exact(public["receipt"]) and public["status"] != public["receipt"])
    need(re.fullmatch(r"[a-zA-Z0-9_-]{43}", public["password"]))
    return public


def provision():
    """One-time, protected enrollment. Call from the approved owner only. Never print the result."""
    root = custody(create=True)
    need(not list(root.iterdir()), "EXISTS")
    pair = java_run("generate", b"")
    java_run("ticket", pair + secrets.token_bytes(32))
    public = validate(dict(policy=POLICY, ticket=pair[:44].hex(), status=secrets.token_hex(32),
                           receipt=secrets.token_hex(32), password=secrets.token_urlsafe(32)))
    seal(root / "enroll.dpapi", public)
    seal(root / "sign.dpapi", dict(policy=POLICY, public=public["ticket"], key=pair[44:].hex()))
    fresh(root / "exclusive.lock", b"0")
    return credentials()


def credentials():
    return validate(opened(custody() / "enroll.dpapi"))


def sign(root, public, message):
    k = opened(root / "sign.dpapi")
    need(k["public"] == public["ticket"] and k["policy"] == POLICY and len(k["key"]) == 96)
    return java_run("ticket", bytes.fromhex(k["public"] + k["key"]) + message)


@contextmanager
def locked(root):
    import msvcrt
    path = root / "exclusive.lock"
    need(file_bytes(path, 1) == b"0")
    with path.open("r+b") as stream:
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def mac(data, public):
    return hmac.new(bytes.fromhex(public[data["kind"]]), canonical(data), "sha256").hexdigest()


def authenticated(raw, kind, day, public):
    value = decode(raw)
    data = value["data"]
    need(set(value) == {"data", "mac"} and type(data) is dict and exact(value["mac"]))
    need(data["kind"] == kind and data["policy"] == POLICY and data["day"] == day)
    need(hmac.compare_digest(mac(data, public), value["mac"]))
    need(exact(data["head"]) and (data["head"] != ZERO or kind == "receipt" and data.get("outcome") == "FAIL")
         and type(data["at"]) is int)
    return data


class Channel:
    def __init__(self, public):
        cred = (POLICY + ":" + public["password"]).encode("ascii")
        self.authorization = "Basic " + base64.b64encode(cred).decode("ascii")

    def __call__(self, name, *, nonce=None, body=None):
        need(name in ("probe", "status", "ticket") or name in {d + ".json" for d in DAYS})
        need((name == "status") == (nonce is not None) and (name == "ticket") == (body is not None))
        headers = {"Authorization": self.authorization, "Cache-Control": "no-cache"}
        if nonce is not None:
            need(exact(nonce))
            headers["X-AT-Nonce"] = nonce
        if body is not None:
            need(0 < len(body) <= 4096)
            headers["Content-Type"] = "application/json"
        with closing(http.client.HTTPSConnection("atmusic.co.kr", timeout=10,
                                                  context=ssl.create_default_context())) as conn:
            conn.request("PUT" if body is not None else "GET", PREFIX + name, body=body, headers=headers)
            with conn.getresponse() as response:
                if response.status not in (200, 201):
                    return response.status, b""
                raw = response.read(4097)
                need(len(raw) <= 4096)
                return response.status, raw


def current(public, channel, day, clock):
    need(channel("probe") == (200, PROBE), "PROBE")
    nonce = secrets.token_hex(32)
    code, raw = channel("status", nonce=nonce)
    need(code == 200, "STATUS")
    data = authenticated(raw, "status", day, public)
    need(set(data) == {"kind", "policy", "at", "day", "nonce", "head"} and data["nonce"] == nonce)
    need(day in DAYS and abs(clock() - data["at"]) <= 30, "STALE")
    return data


def bind_initial(confirmed_initial):
    """Compare the live, authenticated ledger hash with the externally verified WI070 hash."""
    root = custody()
    with locked(root):
        public = validate(opened(root / "enroll.dpapi"))
        need(exact(confirmed_initial) and confirmed_initial != ZERO)
        day = str(datetime.now(KST).date())
        entry = current(public, Channel(public), day, time.time)
        need(confirmed_initial == entry["head"], "LEDGER_DRIFT")
        seal(root / "baseline.dpapi", dict(head=confirmed_initial, policy=POLICY, owner=digest(canonical(public))))
        return True


def continuity(root, public, day, head):
    base = opened(root / "baseline.dpapi")
    need(base["policy"] == POLICY and base["owner"] == digest(canonical(public)) and exact(base["head"]))
    chain = [base["head"]]
    for prior in DAYS:
        path = root / (prior + ".ticket.dpapi")
        if os.path.lexists(path):
            link = opened(path)["data"]
            need(prior < day and link["day"] == prior and link["policy"] == POLICY and exact(link["head"]))
            chain.append(link["head"])
    need(head == chain[-1] or head not in chain, "ROLLBACK")


def offer(root, public, channel, day, clock, signer=sign):
    path = root / (day + ".ticket.dpapi")
    if os.path.lexists(path):
        return "CLAIMED"
    start, end = timestamp(day, 22, 51), timestamp(day, 23, 0)
    need(start <= clock() < end, "EARLY")
    source = current(public, channel, day, clock)
    continuity(root, public, day, source["head"])
    ticket = dict(source, kind="ticket", at=int(clock()))
    need(start <= ticket["at"] < end and start - 30 <= source["at"] < end)
    packet = dict(data=ticket, signature=signer(root, public, canonical(ticket)).hex())
    need(re.fullmatch(r"[0-9a-f]{128}", packet["signature"]))
    # A durable claim precedes the sole network write, including a lost acknowledgement.
    seal(path, packet)
    need(ticket["at"] <= clock() < min(end, ticket["at"] + 30))
    raw = canonical(packet)
    need(channel("ticket", body=raw) == (201, raw), "UNCERTAIN")
    seal(root / (day + ".ack.dpapi"), dict(day=day, policy=POLICY, ticket=digest(raw)))
    return "DELIVERED"


def classify(root, public, day, raw, now):
    item = authenticated(raw, "receipt", day, public)
    need(set(item) == {"kind", "day", "policy", "head", "at", "outcome", "ticket", "bytes", "point"})
    need(timestamp(day, 23, 0) <= item["at"] <= timestamp(day, 23, 30) <= now)
    need(exact(item["point"]) and exact(item["ticket"]) and type(item["bytes"]) is int)
    if item["outcome"] == "FAIL":
        need(item["point"] == ZERO and item["bytes"] == 0)
        return "FAILED"
    need(item["outcome"] == "OK" and item["point"] != ZERO and 0 < item["bytes"] <= MAX)
    ticket = opened(root / (day + ".ticket.dpapi"))
    need(item["ticket"] == digest(canonical(ticket)) and item["head"] == ticket["data"]["head"]
         and ticket["data"]["day"] == day and ticket["data"]["policy"] == POLICY)
    return "VERIFIED"


def slots(root, public, day, now):
    records = []
    for i in range(8):
        path = root / f"{day}.poll-{i}.dpapi"
        if not os.path.lexists(path):
            continue
        doc = opened(path)
        need(doc["policy"] == POLICY and doc["day"] == day and doc["slot"] == i == len(records)
             and doc["owner"] == digest(canonical(public)) and doc["state"] in {*ERRORS, "VERIFIED"}
             and timestamp(day, 23, 35) <= doc["checked"] <= now, "JOURNAL")
        if records:
            need(records[-1]["checked"] + 3600 <= doc["checked"]
                 and records[-1]["state"] not in ("VERIFIED", "FAILED"))
        if doc["state"] in ("VERIFIED", "FAILED"):
            need(classify(root, public, day, canonical(doc["packet"]), doc["checked"]) == doc["state"])
        records.append(doc)
    return records


def inspect_receipt(root, public, day, channel, now):
    try:
        if channel("probe") != (200, PROBE):
            return "UNKNOWN", None
        code, raw = channel(day + ".json")
    except Exception:
        return "UNKNOWN", None
    if code != 200:
        return "MISSING" if code == 404 else "UNKNOWN", None
    try:
        return classify(root, public, day, raw, now), decode(raw)
    except Exception:
        return "INVALID", None


def observe(root, public, channel, day, now, notify):
    if now < timestamp(day, 23, 35):
        return "WAITING"
    records = slots(root, public, day, now)
    if not records or (len(records) < 8 and records[-1]["state"] not in ("FAILED", "VERIFIED")
                       and now >= records[-1]["checked"] + 3600):
        state, packet = inspect_receipt(root, public, day, channel, now)
        item = dict(policy=POLICY, day=day, slot=len(records), state=state, owner=digest(canonical(public)),
                    checked=int(now), packet=packet)
        seal(root / f"{day}.poll-{len(records)}.dpapi", item)
        records.append(item)
    state = records[-1]["state"]
    if state in ERRORS and not os.path.lexists(root / (day + ".alert.dpapi")):
        notify(day)
    return state


# The production mail sender is invoked only on a recorded monitoring fault.
# Confirm the original private routing policy and reviewed Java bytes before use.
TRIAL = ROOT / "scripts/validation/feature-trial"
SENDER = ROOT / "scripts/validation/backup-admin-monitor/monitor.py"
ALERT_PINS = {
    SENDER: "fbdbfde18d86238805e82b2efdcda119f6eb5f557a0f48cb6bbaF45a0d01e26e".lower(),
    ROOT / "deploy/single-vps/restricted-mail/relay.py": "312a757eb4f4a115bbf5504c2383c0a671ac06da83ff4fdc4f134a6ac3706918",
    BACKUP / "backup_protocol.py": "4e7990ba8232f7871d9c3890149c63cd8611b0593e1ec60bf6a9255fd1eaa807",
    BACKUP / "alert_delivery.py": "95de91de9771294375166803d94e478559eaba404840c8657500b4d345615fe6",
    BACKUP / "status_transfer.py": "6bf1dada788e08c8692315b6122aba998cac3bf6e3cd3c57f8684311b6f17a0e",
    TRIAL / "operational_mail_trial.py": "9eabcc2de35097813a4c4fb7d5cd3c8a1dca50b0bc7ecc07bd06014306f29b7a",
    TRIAL / "billing_notice_trial.py": "62e69cc9cddcca2543f6d2f705b33670aa5be5889fae4a1a986b967adce26529",
    TRIAL / "BillingNoticeFixture.java": "5b7cb4cc82d03a59967dc8cccd449cccc1b2f055f0f92fe63b361f7e94743fb0",
    TRIAL / "SalesMailSubmit.java": "2b25545fc7157ba1a1db0b16581d1d2c9b3d8bc45b929a636f3851dbd058273f",
    TRIAL / "SensTrialSubmit.java": "b74015034f6cea7ec197049392e4c96f7c0c198e9c98efcb64b7618089c07fcb",
}


def alert(day):
    """Hidden child process. A claimed submission remains consumed even if the reply is lost."""
    need(day in DAYS and datetime.now(KST).strftime("%Y-%m") == "2026-12")
    root = custody()
    public = validate(opened(root / "enroll.dpapi"))
    ledger = slots(root, public, day, time.time())
    reason = ledger[-1]["state"]
    need(reason in ERRORS and not os.path.lexists(root / (day + ".alert.dpapi")))
    for path, pin in {**ALERT_PINS, **PINS}.items():
        pinned(path, pin)
    for name in ("java", "javac"):
        need(digest(Path(shutil.which(name)).resolve(strict=True).read_bytes()) == JAVA)
    prior = module("b1_operator_sender", SENDER)
    trial = prior.trial
    _, service, contact = trial.routing()
    fields = [contact, prior.TEMPLATE, prior.alert_delivery.sens_alert_body([ERRORS[reason]], False),
              digest(canonical([POLICY, day, reason, False]))]
    keys = prior.keys()
    with tempfile.TemporaryDirectory(dir=root) as work:
        base = Path(work)
        for name in ("SalesMailSubmit.java", "SensTrialSubmit.java", "BillingNoticeFixture.java"):
            src = TRIAL / name
            data = src.read_bytes()
            need(digest(data) == ALERT_PINS[src])
            fresh(base / name, data)
        cmd = trial.shared.prepare(trial.JAR, prior.JAR_SHA, base, toss=False)
        trial.native([*cmd, "SalesMailSubmit", "dry", "22"],
                     [*fields, "synthetic", "synthetic", "ncp:mail:kr:fixture:atstudio-mail"], 25)
        need(datetime.now(KST).strftime("%Y-%m") == "2026-12")
        item = dict(day=day, policy=POLICY, reason=reason, at=int(time.time()))
        seal(root / (day + ".alert.dpapi"), item)
        trial.native([*cmd, "SalesMailSubmit", "operator", "22"], [*fields, *keys, service], 35)
        seal(root / (day + ".accepted.dpapi"), item)


def submit(day):
    python = Path(sys.executable).resolve().with_name("python.exe")
    reply = subprocess.run([python, "-I", "-S", "-B", Path(__file__).resolve(), "alert", day],
                           creationflags=NO_WINDOW, capture_output=True, stdin=subprocess.DEVNULL, timeout=110)
    need(reply.returncode == 0, "ALERT")


def run(operation):
    need(operation in ("probe", "ready", "check", "tick"))
    root = custody()
    public = validate(opened(root / "enroll.dpapi"))
    channel = Channel(public)
    now = time.time()
    day = str(datetime.fromtimestamp(now, KST).date())
    with locked(root):
        if operation in ("probe", "ready"):
            need(day in DAYS)
            entry = current(public, channel, day, time.time)
            if operation == "ready":
                need(time.time() < timestamp(DAYS[0], 22, 51), "FIRST_WINDOW")
                continuity(root, public, day, entry["head"])
            sign(root, public, secrets.token_bytes(32))
            for path, pin in ALERT_PINS.items():
                pinned(path, pin)
            return {"probe": "VERIFIED"}
        if operation == "check":
            items = {}
            for d in DAYS:
                rows = slots(root, public, d, now)
                items[d] = {"status": rows[-1]["state"] if rows else "WAITING", "polls": len(rows),
                            "issued": (root / (d + ".ticket.dpapi")).is_file(),
                            "ack": (root / (d + ".ack.dpapi")).is_file(),
                            "alert": (root / (d + ".alert.dpapi")).is_file(),
                            "accepted": (root / (d + ".accepted.dpapi")).is_file()}
            return items
        result = {}
        failed = False
        if day in DAYS and timestamp(day, 22, 51) <= now < timestamp(day, 23, 0):
            try:
                result["offer"] = offer(root, public, channel, day, time.time)
            except Exception:
                failed = True
        for d in DAYS:
            try:
                result[d] = observe(root, public, channel, d, time.time(), submit)
            except Exception:
                failed = True
        need(not failed, "OBSERVE")
        return result


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "alert":
            alert(sys.argv[2])
        else:
            need(len(sys.argv) == 2)
            outcome = run(sys.argv[1])
            if sys.stdout is not None:
                print(json.dumps(outcome, sort_keys=True))
    except BaseException as error:
        if sys.stdout is not None:
            print("HOLD", error.args[0] if type(error) is Hold else type(error).__name__)
        sys.exit(1)


