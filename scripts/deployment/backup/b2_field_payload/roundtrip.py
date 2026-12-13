"""Synthetic files only. No authority to prepare, mount or operate a host."""
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seal
from seal import require

WORK = Path("/work")
INPUT = Path("/input/synthetic.zip")
RESTIC = Path("/usr/bin/restic")
RESTIC_SHA = "20d4142678d0d95ec11a4759def1b73fd9190abc9ca19e4b62d067c0b387e639"


def check_status(status):
    fields = {}
    for line in status.splitlines():
        name, value = line.split(":", 1)
        require(name not in fields)
        fields[name] = value.strip()
    require(fields["NoNewPrivs"] == "1" and fields["Seccomp"] == "2")
    for name in ("CapEff", "CapBnd", "CapAmb", "CapPrm", "CapInh"):
        require(int(fields[name], 16) == 0)


def check_mounts(text):
    required = {"/work": "/work", "/tmp": "/tmp-probe", "/var/tmp": "/vartmp-probe"}
    devices = set()
    seen = set()
    for line in text.splitlines():
        left, right = line.split(" - ", 1)
        parts = left.split()
        mount = parts[4]
        if mount in required:
            require(mount not in seen and parts[3] == required[mount] and right.split()[0] == "ext4"
                    and {"rw", "nosuid", "nodev", "noexec"} <= set(parts[5].split(",")))
            devices.add(parts[2])
            seen.add(mount)
        else:
            require(not any(mount.startswith(name + "/") for name in required))
    require(seen == set(required) and len(devices) == 1)


def check_lab():
    require(sys.platform == "linux" and sys.version_info[:2] == (3, 12) and sys.flags.isolated
            and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize
            and sys.argv == ["/opt/lab/roundtrip.py"] and os.getuid() == os.geteuid()
            and 61184 <= os.getuid() <= 65519)
    check_status(Path("/proc/self/status").read_text())
    check_mounts(Path("/proc/self/mountinfo").read_text())
    for path in (INPUT, RESTIC, Path("/opt/lab/roundtrip.py"), Path("/opt/lab/seal.py")):
        info = path.lstat()
        require(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
                and info.st_uid == 0 and not (info.st_mode & 0o022)
                and os.statvfs(path).f_flag & os.ST_RDONLY)
    require(Path(seal.__file__) == Path("/opt/lab/seal.py") and seal.sha(RESTIC) == RESTIC_SHA)
    info = WORK.lstat()
    require(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700)
    for path in (WORK, Path("/tmp"), Path("/var/tmp")):
        fs = os.statvfs(path)
        require(path.resolve(strict=True) == path and path.is_dir() and not any(path.iterdir())
                and 512 * 1024**2 <= fs.f_bavail * fs.f_frsize <= fs.f_blocks * fs.f_frsize <= 2 * 1024**3)


def snapshot_id(raw):
    events = [json.loads(line) for line in raw.splitlines()]
    require(events and events[-1]["message_type"] == "summary")
    require(all(event["message_type"] in ("status", "verbose_status") for event in events[:-1]))
    require(all(event.get("error_count", 0) == 0 and not event.get("dry_run") for event in events))
    result = events[-1]["snapshot_id"]
    require(re.fullmatch("[a-f0-9]{64}", result))
    return result


def exercise():
    require(not any(WORK.iterdir()))
    source, restored = WORK / "source", WORK / "restored"
    seal.inspect_zip(INPUT, source)
    key = WORK / "key"
    with key.open("xb") as stream:
        stream.write(secrets.token_hex(32).encode("ascii"))
    deadline = time.monotonic() + 150

    def call(*args, cwd=WORK):
        remaining = deadline - time.monotonic()
        require(remaining > 0)
        done = subprocess.run([RESTIC, "--repo", WORK / "repo", "--password-file", key,
                               "--no-cache", *args], cwd=cwd, stdin=subprocess.DEVNULL,
                              capture_output=True, check=True, timeout=min(60, remaining),
                              env={"HOME": str(WORK), "TMPDIR": "/tmp", "GOMAXPROCS": "1"})
        require(not done.stderr and len(done.stdout) <= 256 * 1024)
        return done.stdout

    call("init")
    snapshot = snapshot_id(call("backup", "--json", "--host", "synthetic-b2", ".", cwd=source))
    call("restore", snapshot, "--target", restored, "--verify")
    seal.inventory(restored)
    seal.inventory(source)
    seal.verify(INPUT)


if __name__ == "__main__":
    try:
        check_lab()
        os.umask(0o077)
        exercise()
    except Exception:
        print("HOLD")
        raise SystemExit(2)
    print("SYNTHETIC_FILES_VERIFIED_9")
