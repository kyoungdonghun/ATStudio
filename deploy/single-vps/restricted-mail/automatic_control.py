"""Manage only the opt-in official-domain UI for the persistent mail adapter."""
import fcntl
import ipaddress
import os
from pathlib import Path
import subprocess
import sys

from control import ANCHOR, SITE, change_and_reload, root_owned
from runtime import check, api_request


BASE = Path("/opt/atstudio/restricted-mail")
LOCATIONS = BASE / "restricted-locations.conf"
MARK = b"    include /opt/atstudio/restricted-mail/restricted-locations.conf; # WI-20261201-ATS-004\n"


def ready():
    for unit, port in (("atstudio-restricted-mail", 19125), ("atstudio-restricted-mail-app", 19412)):
        pid = subprocess.check_output(["systemctl", "show", unit, "-p", "MainPID", "--value"], text=True).strip()
        check(pid.isdecimal() and int(pid) > 1, "Service not active: " + unit)
        row = subprocess.check_output(["ss", "-H", "-ltnp", "sport", "=", ":" + str(port)], text=True)
        parts = row.split()
        check(len(row.splitlines()) == 1 and len(parts) >= 5 and
              parts[3] in ("127.0.0.1:" + str(port), "[::ffff:127.0.0.1]:" + str(port))
              and ("pid=" + pid + ",") in row, "Wrong socket owner: " + unit)
    check(api_request("GET", "/api/utils/public-capabilities")[0] == 200, "App is not ready")


def publish(cidr):
    ready()
    ip = ipaddress.ip_network(cidr, strict=True)
    check(ip.prefixlen == ip.max_prefixlen and not ip.network_address.is_loopback, "Single client required")
    raw = SITE.read_bytes()
    check(b"# WI-20261201-ATS-003" not in raw and MARK not in raw and raw.splitlines().count(ANCHOR) == 1,
          "Unexpected or overlapping active site")
    for name in ("mail-trial-locations.conf.template", "mail-trial-upstream.conf", "frontend/index.html"):
        root_owned(BASE / name)
    text = (BASE / "mail-trial-locations.conf.template").read_text()
    check(text.count("__OPERATOR_CIDR__") == 4 and "/opt/atstudio/mail-trial/" in text, "Unexpected template")
    text = text.replace("__OPERATOR_CIDR__", str(ip)).replace("/opt/atstudio/mail-trial/", str(BASE) + "/")
    with LOCATIONS.open("x", encoding="utf-8") as out:
        out.write(text)
    try:
        change_and_reload(raw, raw.replace(ANCHOR, MARK + ANCHOR, 1))
    except BaseException:
        if MARK not in SITE.read_bytes():
            LOCATIONS.unlink(missing_ok=True)
        raise


def unpublish():
    raw = SITE.read_bytes()
    if MARK in raw:
        check(raw.count(MARK) == 1, "Unexpected duplicate include")
        change_and_reload(raw, raw.replace(MARK, b"", 1))
    LOCATIONS.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        check(os.geteuid() == 0, "Expected administrator")
        with open("/run/lock/atstudio-mail-domain.lock", "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if sys.argv[1:] == ["check"]:
                ready()
            elif len(sys.argv) == 3 and sys.argv[1] == "publish":
                publish(sys.argv[2])
            elif sys.argv[1:] == ["unpublish"]:
                unpublish()
            else:
                raise RuntimeError("Use check / publish <single address CIDR> / unpublish")
    except Exception as error:
        print(str(error) if type(error) is RuntimeError else type(error).__name__, file=sys.stderr)
        sys.exit(1)
