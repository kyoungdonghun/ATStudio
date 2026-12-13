"""Single-use stdin payload template. No worker import, execution or activation."""
import base64
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

MODE = "UNBUILT"
PROBE = "evening_host_check.py"
WORKER = "b2-daily.zip"
PINS = {
    PROBE: (10280, "cf9a5ddd9fd49136ba574e9fd984797e3101e2135974d19977fe5da2cb123459"),
    WORKER: (387216, "a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a"),
}
INPUT = Path("/run/atstudio-b2-rehearsal-input")
FACTS = ("ARCHIVE PYTHON DEPENDENCIES TOOLS SYSTEMD CONTROLLERS MEMORY DISK INODES "
         "LAB_UNUSED PILOT_RUNNING BACKUP_IDLE QUIET_WINDOW").split()
PAYLOAD = {}


def require(value):
    if not value:
        raise ValueError


def check(name, data):
    require((len(data), hashlib.sha256(data).hexdigest()) == PINS[name])


def sample(probe):
    check(PROBE, probe)
    child = subprocess.run(
        ["/usr/bin/python3", "-I", "-B", "-", "--archive", str(INPUT / WORKER)],
        cwd="/", env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, input=probe,
        capture_output=True, timeout=45)
    require(not child.stderr and len(child.stdout) < 1024)
    result = json.loads(child.stdout)
    errors = result["blockers"]
    require(type(errors) is list and errors == [key for key in FACTS if key in errors])
    require(child.returncode == (2 if errors else 0))
    exact = dict(kind="B2_HOST_PREREQUISITES", ready=not errors, blockers=errors)
    require(child.stdout == (json.dumps(exact) + "\n").encode())
    return errors


def verify(directory, original, owned):
    current = directory.lstat()
    require(os.path.samestat(current, original) and stat.S_ISDIR(current.st_mode)
            and current.st_uid == original.st_uid and stat.S_IMODE(current.st_mode) == 0o700)
    require(set(p.name for p in directory.iterdir()) == set(PINS) == set(owned))
    for name, first in owned.items():
        path = directory / name
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size == PINS[name][0]
                and info.st_uid == current.st_uid and stat.S_IMODE(info.st_mode) == 0o600
                and os.path.samestat(first, info) and first.st_ctime_ns == info.st_ctime_ns)
        check(name, path.read_bytes())


def inspect(directory, mode, files, status):
    require(mode in ("observe", "stage"))
    require(files.keys() == ({PROBE} if mode == "observe" else set(PINS)))
    for name, data in files.items():
        check(name, data)
    require(not os.path.lexists(directory))
    status["before"] = sample(files[PROBE])
    require(status["before"] and status["before"][0] == "ARCHIVE")
    if mode == "observe" or status["before"] != ["ARCHIVE"]:
        return
    status["cleanup"] = "UNCONFIRMED"
    directory.mkdir(mode=0o700)
    original = directory.lstat()
    owned = {}
    for name, data in files.items():
        path = directory / name
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
            require(out.write(data) == len(data))
        owned[name] = path.lstat()
    verify(directory, original, owned)
    try:
        status["staged"] = sample(files[PROBE])
    finally:
        verify(directory, original, owned)
        for name in owned:
            (directory / name).unlink()
        directory.rmdir()
        require(not os.path.lexists(directory))
        status["cleanup"] = "VERIFIED"


def main():
    status = dict(kind="B2_FIELD_PREFLIGHT", cleanup="NO_STAGE", result="HOLD")
    try:
        require(sys.platform == "linux" and os.geteuid() == 0 and sys.argv == ["-"]
                and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
                and not sys.flags.optimize and Path(sys.executable).samefile("/usr/bin/python3"))
        for parent in INPUT.parents:
            info = parent.lstat()
            require(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022)
        os.umask(0o077)
        files = {k: base64.b64decode(v, validate=True) for k, v in PAYLOAD.items()}
        inspect(INPUT, MODE, files, status)
        if MODE == "observe" and status["before"] == ["ARCHIVE"]:
            status["result"] = "ARCHIVE_MISSING_ONLY"
        elif status.get("staged") == [] and status["cleanup"] == "VERIFIED":
            status["result"] = "PREREQUISITES_SAMPLED"
    except Exception:
        pass
    print(json.dumps(status))
    return 0 if status["result"] == "PREREQUISITES_SAMPLED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
