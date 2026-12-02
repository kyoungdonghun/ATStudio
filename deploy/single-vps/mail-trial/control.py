"""Root-only installation lifecycle for the staged, pinned WI003 trial files."""
import contextlib
import fcntl
import ipaddress
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time

from runtime import BASE, RUN, SPOOL, UNIT, check, pinned, require_sidecar


SITE = Path("/etc/atstudio/nginx/active-site.conf")
CONF = "/etc/atstudio/nginx/nginx.conf"
LOCATIONS = BASE / "mail-trial-locations.conf"
MARK = b"    include /opt/atstudio/mail-trial/mail-trial-locations.conf; # WI-20261201-ATS-003\n"
ANCHOR = b"    location / { return 404; }"


def cmd(*args):
    subprocess.run(args, check=True)


def root_owned(item):
    st = item.lstat()
    check(st.st_uid == 0 and stat.S_ISREG(st.st_mode) and not st.st_mode & 0o022,
          "Expected root-owned regular file: " + item.name)


def replace_site(old, new):
    root_owned(SITE)
    st = SITE.stat()
    with tempfile.NamedTemporaryFile(dir=SITE.parent, prefix=".wi003-", delete=False) as tmp:
        temp = Path(tmp.name)
        try:
            tmp.write(new)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.fchown(tmp.fileno(), st.st_uid, st.st_gid)
            os.fchmod(tmp.fileno(), stat.S_IMODE(st.st_mode))
            check(SITE.read_bytes() == old, "Active site changed concurrently")
            os.replace(temp, SITE)
        finally:
            temp.unlink(missing_ok=True)


def change_and_reload(old, new):
    replace_site(old, new)
    try:
        cmd("nginx", "-t", "-c", CONF)
        cmd("systemctl", "reload", "nginx")
    except BaseException:
        replace_site(new, old)
        cmd("nginx", "-t", "-c", CONF)
        cmd("systemctl", "reload", "nginx")
        raise


def start():
    check(BASE.is_dir() and not BASE.is_symlink(), "Install under the designated directory")
    for item in (BASE / "runtime.py", BASE / "mail_lifecycle.py", BASE / "app.jar", BASE / "h2.jar"):
        root_owned(item)
    pinned()
    check(not subprocess.check_output(["ss", "-H", "-ltn", "sport", "=", ":19412"]).strip(),
          "Trial port occupied")
    cmd("systemd-run", "--unit=" + UNIT, "--collect",
        "-p", "DynamicUser=yes", "-p", "RuntimeDirectory=" + RUN.name,
        "-p", "RuntimeDirectoryMode=0700", "-p", "WorkingDirectory=" + str(RUN),
        "-p", "RuntimeMaxSec=75min", "-p", "Restart=no", "-p", "UMask=0077",
        "-p", "MemoryMax=768M", "-p", "MemoryHigh=640M", "-p", "TasksMax=160",
        "-p", "NoNewPrivileges=true", "-p", "PrivateTmp=true", "-p", "PrivateDevices=true",
        "-p", "ProtectSystem=strict", "-p", "ProtectHome=true", "-p", "LimitCORE=0",
        "-p", "CapabilityBoundingSet=", "-p", "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6",
        "-p", "IPAddressDeny=any", "-p", "IPAddressAllow=localhost",
        "-p", "InaccessiblePaths=-/srv/atstudio -/etc/atstudio -/opt/atstudio/current",
        "/usr/bin/python3", "-B", str(BASE / "runtime.py"), "serve")
    for _ in range(75):
        try:
            require_sidecar()
            print("Isolated fixture ready on loopback")
            return
        except (RuntimeError, ConnectionError, TimeoutError):
            if subprocess.run(["systemctl", "is-active", "--quiet", UNIT]).returncode:
                break
            time.sleep(1)
    subprocess.run(["systemctl", "stop", UNIT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raise RuntimeError("Isolated service startup not confirmed")


def publish(cidr):
    require_sidecar()
    network = ipaddress.ip_network(cidr, strict=True)
    check(network.prefixlen == network.max_prefixlen and not network.network_address.is_loopback,
          "Expected individual operator address")
    raw = SITE.read_bytes()
    check(MARK not in raw and raw.splitlines().count(ANCHOR) == 1, "Unexpected active-site layout")
    template = BASE / "mail-trial-locations.conf.template"
    for item in (template, BASE / "mail-trial-upstream.conf", BASE / "frontend/index.html"):
        root_owned(item)
    text = template.read_text()
    check(text.count("__OPERATOR_CIDR__") == 4, "Unexpected trial proxy template")
    with LOCATIONS.open("x", encoding="utf-8") as out:
        out.write(text.replace("__OPERATOR_CIDR__", str(network)))
    try:
        change_and_reload(raw, raw.replace(ANCHOR, MARK + ANCHOR, 1))
    except BaseException:
        if MARK not in SITE.read_bytes():
            LOCATIONS.unlink(missing_ok=True)
        raise


def stop():
    raw = SITE.read_bytes()
    if MARK in raw:
        check(raw.count(MARK) == 1, "Unexpected trial include count")
        change_and_reload(raw, raw.replace(MARK, b"", 1))
    with contextlib.suppress(FileNotFoundError):
        LOCATIONS.unlink()
    if subprocess.run(["systemctl", "is-active", "--quiet", UNIT]).returncode == 0:
        cmd("systemctl", "stop", UNIT)
    if SPOOL.exists():
        check(SPOOL.is_dir() and not SPOOL.is_symlink() and SPOOL.stat().st_uid == 0,
              "Unexpected trial spool")
        for name in ("1.json", "2.json", "3.json"):
            (SPOOL / name).unlink(missing_ok=True)
        SPOOL.rmdir()
    check(not subprocess.check_output(["ss", "-H", "-ltn", "sport", "=", ":19412"]).strip(),
          "Trial port still in use")
    print("Trial route and service closed; redacted operator submission claims retained")


if __name__ == "__main__":
    try:
        check(os.geteuid() == 0, "Use the server operator context")
        with open("/run/lock/atstudio-mail-domain.lock", "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if sys.argv[1:] == ["start"]:
                start()
            elif len(sys.argv) == 3 and sys.argv[1] == "publish":
                publish(sys.argv[2])
            elif sys.argv[1:] == ["stop"]:
                stop()
            else:
                raise RuntimeError("Use start / publish <operator-cidr> / stop")
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as err:
        print(str(err) if type(err) is RuntimeError else type(err).__name__, file=sys.stderr)
        sys.exit(1)
