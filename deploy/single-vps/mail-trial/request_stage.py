"""WI006: root-only driver for one bounded request against the dedicated sales JVM."""

import getpass
from functools import partial
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

import runtime


ROOT = Path("/opt/atstudio/restricted-mail")
STATE = Path("/var/lib/atstudio-restricted-mail-requests-WI006")
CAMPAIGN = "WI-20261201-ATS-004"
APP = "atstudio-restricted-mail-app.service"
RELAY = "atstudio-restricted-mail.service"
STAGES = ("signup", "resend", "reset")
PATHS = ("/api/users", "/api/auth/resend-verification", "/api/auth/forgot-password")
EXPECTED = (201, 204, 200)


def check(value, reason):
    if not value:
        raise RuntimeError(reason)


def output(*args):
    return subprocess.check_output(args, text=True, timeout=10, stderr=subprocess.DEVNULL).strip()


def counters():
    raw = json.loads(output("/usr/bin/python3", "-B", str(ROOT / "relay.py"), "status"))
    check(raw["campaign"] == CAMPAIGN, "Unexpected ledger campaign")
    rows = raw["stages"]
    for index, row in enumerate(rows, 1):
        check(row["stage"] == index and row["status"] == "accepted",
              "Relay has an unconfirmed or unexpected stage; reconcile its ledger")
    return len(rows)


def fixture():
    runtime.UNIT = APP
    runtime.BASE = ROOT
    runtime.pinned()
    runtime.require_sidecar()
    invocation = output("systemctl", "show", APP, "-p", "InvocationID", "--value")
    check(re.fullmatch("[a-f0-9]{32}", invocation), "Missing isolated JVM invocation")
    pid = output("systemctl", "show", RELAY, "-p", "MainPID", "--value")
    rows = output("ss", "-H", "-ltnp", "sport", "=", ":19125").splitlines()
    check(pid.isdecimal() and int(pid) > 1 and len(rows) == 1
          and "127.0.0.1:19125" == rows[0].split()[3] and "pid=" + pid + "," in rows[0],
          "Relay loopback socket owner mismatch")
    return invocation


def record(directory, name, value):
    # Atomic no-replace creation and durability before HTTP. A partial file is a stop signal.
    with (directory / name).open("x", encoding="ascii") as file:
        json.dump(value, file)
        file.flush()
        os.fsync(file.fileno())
    if os.name == "posix":
        fd = os.open(directory, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def run(stage, address, directory, invocation, count, post, wait=time.sleep, now=time.time):
    n = STAGES.index(stage)
    prior_files = {f"{i}.{ext}" for i in range(1, n + 1) for ext in ("claimed", "confirmed")}
    check({p.name for p in directory.iterdir()} == prior_files,
          "Unexpected or incomplete request receipts; reconcile before continuing")
    if n:
        prior = json.loads((directory / f"{n}.confirmed").read_text(encoding="ascii"))
        check(prior["invocation"] == invocation, "Isolated JVM changed during campaign")
        if n == 1:
            check(now() >= prior["time"] + 62, "Resend cooldown; wait 62 seconds after signup acceptance")
    check(count() == n, "Prior provider acceptance count mismatch")
    body = {"email": address}
    if n == 0:
        body.update(password="Tr1!" + secrets.token_urlsafe(28), nickname="Mail" + secrets.token_hex(4),
                    phonePersonal="010-0000-0001", userType="INDIVIDUAL", job="ARTIST",
                    termsAgreed=True, privacyAgreed=True, marketingAgreed=False)
    record(directory, f"{n + 1}.claimed", {"invocation": invocation})
    status, _ = post("POST", PATHS[n], body)
    check(status == EXPECTED[n], f"Application returned HTTP {status}; request claim retained")
    for attempt in range(6):
        current = count()
        if current == n + 1:
            record(directory, f"{n + 1}.confirmed", {"invocation": invocation, "time": now()})
            return
        check(current == n, "Unexpected acceptance count after request")
        if attempt < 5:
            wait(1)
    raise RuntimeError("Provider acceptance unconfirmed; request claim retained")


def main():
    check(len(sys.argv) == 2 and sys.argv[1] in STAGES, "Choose signup, resend or reset")
    check(os.geteuid() == 0 and Path(__file__).resolve().parent == ROOT, "Unexpected execution context")
    address = getpass.getpass("Confirmed inbox: ") if sys.stdin.isatty() else sys.stdin.readline(260).rstrip("\r\n")
    runtime.recipient(address)
    invocation = fixture()
    os.umask(0o077)
    STATE.mkdir(mode=0o700, exist_ok=True)
    st = STATE.lstat()
    check(STATE.is_dir() and not STATE.is_symlink() and st.st_uid == 0 and st.st_mode & 0o077 == 0,
          "Expected a root-private request receipt directory")
    run(sys.argv[1], address, STATE, invocation, counters, partial(runtime.api_request, timeout=95))
    print(sys.argv[1] + ": application response and provider acceptance confirmed")


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(str(err) if type(err) is RuntimeError else type(err).__name__, file=sys.stderr)
        sys.exit(1)
