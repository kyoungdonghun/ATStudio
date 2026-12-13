"""Read-only prerequisites for a co-resident synthetic lab. Never arms WI031."""
from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


ARCHIVE_SHA256 = "4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b"
ARCHIVE_SIZE = 377926
INPUT = "/run/atstudio-b2-rehearsal-input/b2-daily.zip"
LAB = ("/run/atstudio-b2-rehearsal", "/var/lib/atstudio-b2-rehearsal")
UNITS = "atsb2rehearsal*"
SYSTEMCTL = "/usr/bin/systemctl"
CGROUP = "/sys/fs/cgroup/system.slice/"
KST = dt.timezone(dt.timedelta(hours=9))
GIB = 1024**3
REQUIRED = ("archive", "python", "dependencies", "tools", "systemd", "controllers",
            "memory", "disk", "inodes", "lab_unused", "pilot_running", "backup_idle",
            "quiet_window")


def check_archive(path: Path) -> bool:
    """Only hash a single, bounded, regular artifact. Do not extract or execute it."""
    try:
        info = path.lstat()
        if not (stat.S_ISREG(info.st_mode) and info.st_size == ARCHIVE_SIZE and info.st_nlink == 1):
            return False
        with path.open("rb") as stream:
            if not os.path.samestat(info, os.fstat(stream.fileno())):
                return False
            return hashlib.sha256(stream.read(ARCHIVE_SIZE + 1)).hexdigest() == ARCHIVE_SHA256
    except OSError:
        return False


def assess(facts: dict[str, bool]) -> list[str]:
    if type(facts) is not dict or facts.keys() != set(REQUIRED):
        return ["INCOMPLETE_EVIDENCE"]
    return [name.upper() for name in REQUIRED if facts[name] is not True]


def capacity(total: int, free: int, inodes: int, available: int) -> tuple[bool, bool]:
    # native_ops.admission small image + write margin, plus LinuxMonitor inode reserve.
    disk = 4 * GIB + max(10 * GIB, total // 5) <= free <= total
    return disk, max(8000, inodes // 10) <= available <= inodes


def outside_window(now: dt.datetime) -> bool:
    # full_restore_prep.plan.allowed_time protects 02:00-04:00 KST plus 95 minutes.
    if now.utcoffset() is None:
        return False
    here = now.astimezone(KST)
    start = here.replace(hour=2, minute=0, second=0, microsecond=0)
    return here + dt.timedelta(minutes=95) < start or here >= start + dt.timedelta(hours=2)


def trusted(path: Path, *, executable: bool = False) -> bool:
    if not path.is_absolute() or ".." in path.parts:
        return False
    for entry in (*reversed(path.parents), path):
        info = entry.lstat()
        kind = stat.S_ISREG if entry == path else stat.S_ISDIR
        if info.st_uid or info.st_mode & 0o022 or not kind(info.st_mode):
            return False
    return not executable or os.access(path, os.X_OK)


def absent(path: Path) -> bool:
    try:
        path.lstat()  # A dangling link also occupies the namespace.
    except FileNotFoundError:
        return True
    return False


def read(name: str) -> str:
    with Path(name).open("rb") as stream:
        raw = stream.read(32769)
    if len(raw) > 32768:
        raise ValueError
    return raw.decode("ascii")


def manager(*args: str) -> str:
    if (not args or args[0] not in {"show", "list-units", "list-unit-files"}
            or not trusted(Path(SYSTEMCTL), executable=True)):
        raise ValueError
    result = subprocess.run(
        [SYSTEMCTL, "--system", "--no-pager", "--no-legend", "--plain", *args],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "SYSTEMD_COLORS": "0"},
        check=True, timeout=3,
    )
    if len(result.stdout) > 8192:
        raise ValueError
    return result.stdout.decode("ascii").strip()


def dependencies() -> bool:
    # Inspect isolated resolution without loading SDK code or creating a client.
    for name in ("boto3", "botocore"):
        spec = importlib.util.find_spec(name)
        if not spec or not spec.origin:
            return False
        origin = Path(spec.origin)
        if origin.parts[-2:] != (name, "__init__.py") or not trusted(origin):
            return False
        if name == "botocore" and not all(trusted(origin.with_name(part))
                                         for part in ("config.py", "exceptions.py")):
            return False
    return True


def tools() -> bool:
    required = (SYSTEMCTL, "/usr/bin/openssl", "/usr/bin/mysql", "/usr/bin/mysqldump",
                "/usr/sbin/mysqld", "/usr/bin/java")
    restic = (Path("/usr/bin/restic"), Path("/usr/local/bin/restic"))
    return (all(trusted(Path(p).resolve(strict=True), executable=True) for p in required)
            and any(not absent(p) and trusted(p, executable=True) for p in restic))


def systemd() -> bool:
    # Use the prior native lab's manager baseline. Actual OpenFile still needs exercise.
    version = manager("show", "--property=Version", "--value")
    match = re.fullmatch(r"([0-9]+)(?:[.~-].*)?", version)
    return bool(match and int(match[1]) >= 255 and read("/proc/1/comm").strip() == "systemd")


def controllers() -> bool:
    names = set(read(CGROUP + "cgroup.controllers").split())
    return {"cpu", "io", "memory", "pids"} <= names and all(
        stat.S_ISREG(Path(CGROUP + item).lstat().st_mode)
        for item in ("memory.reclaim", "memory.events", "memory.swap.current", "memory.max")
    )


def memory() -> bool:
    values = re.findall(r"^MemAvailable:\s+([0-9]+) kB$", read("/proc/meminfo"), re.MULTILINE)
    return len(values) == 1 and int(values[0]) * 1024 >= 5 * GIB


def lab_unused() -> bool:
    if not all(absent(Path(p)) for p in LAB):
        return False
    # Require one known unit so an empty match cannot masquerade as a query error.
    files = manager("list-unit-files", "--", UNITS, "basic.target")
    return (re.fullmatch(r"basic\.target[ \t]+static(?:[ \t]+-)?", files) is not None
            and not manager("list-units", "--all", "--", UNITS))


def pilot_running() -> bool:
    """Sample only coarse service states. Keep live process identifiers local."""
    pids = set()
    fields = "ActiveState,SubState,MainPID,ControlPID"
    for unit in ("atstudio.service", "atstudio-db.service"):
        rows = manager("show", "--all", "--property=" + fields, "--", unit).splitlines()
        values = dict(line.split("=", 1) for line in rows)
        pid = values.pop("MainPID", "")
        if (len(rows) != 4 or not pid.isdecimal() or int(pid) <= 1
                or values != dict(ActiveState="active", SubState="running", ControlPID="0")):
            return False
        pids.add(int(pid))
    return len(pids) == 2


def backup_idle() -> bool:
    # WI001's B1 timer may be active but elapsed. A new schedule needs reconciliation.
    timer = "atstudio-daily-backup.timer"
    status = manager("show", "--all", "--property=Id,LoadState,NextElapseUSecRealtime",
                     "--", timer).splitlines()
    if len(status) != 3 or set(status) != {
        "Id=" + timer, "LoadState=loaded", "NextElapseUSecRealtime=",
    }:
        return False
    fields = "Id,LoadState,ActiveState,MainPID,ControlPID,Job"
    for role in ("cache", "backup"):
        unit = f"atstudio-daily-{role}.service"
        lines = manager("show", "--all", "--property=" + fields, "--", unit).splitlines()
        if len(lines) != 6 or set(lines) != {
            "Id=" + unit, "LoadState=loaded", "ActiveState=inactive", "MainPID=0",
            "ControlPID=0", "Job=",
        }:
            return False
    return not manager("list-units", "--all", "--", "atstudio-b2-daily-*")


def system_python() -> bool:
    interpreter = Path("/usr/bin/python3")
    return (sys.prefix == sys.base_prefix and Path(sys.executable).samefile(interpreter)
            and trusted(interpreter.resolve(strict=True), executable=True))


def collect() -> dict[str, bool]:
    facts = {}
    try:
        fs = os.statvfs("/var/lib")
        facts["disk"], facts["inodes"] = capacity(
            fs.f_blocks * fs.f_frsize, fs.f_bavail * fs.f_frsize, fs.f_files, fs.f_favail,
        )
    except OSError:
        facts["disk"] = facts["inodes"] = False
    checks = {
        "archive": lambda: trusted(Path(INPUT)) and check_archive(Path(INPUT)),
        "python": system_python,
        "dependencies": dependencies, "tools": tools, "systemd": systemd,
        "controllers": controllers, "memory": memory, "lab_unused": lab_unused,
        "pilot_running": pilot_running, "backup_idle": backup_idle,
        "quiet_window": lambda: outside_window(dt.datetime.now(KST)),
    }
    for name, check in checks.items():
        try:
            facts[name] = check()
        except (OSError, ValueError, ImportError, RuntimeError, subprocess.SubprocessError):
            facts[name] = False
    return facts


def main() -> int:
    blockers = ["INVOCATION"]
    if (sys.argv[1:] == ["--archive", INPUT] and sys.platform == "linux"
            and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
            and not sys.flags.no_site and sys.pycache_prefix is None):
        try:
            blockers = assess(collect())
        except Exception:
            blockers = ["OBSERVATION_FAILED"]
    print(json.dumps(dict(kind="B2_HOST_PREREQUISITES", ready=not blockers, blockers=blockers)))
    return 2 if blockers else 0


if __name__ == "__main__":
    raise SystemExit(main())
