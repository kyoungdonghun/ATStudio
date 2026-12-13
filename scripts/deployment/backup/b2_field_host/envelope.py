"""WI008 offline compiler. Fixed reviewed inputs only. No host invocation or unit installation."""
import datetime as dt
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
import types

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
PROBE = BUILD / "WI-20261212-ATS-047/03/evening_host_check.py"
PLAN = HERE.parent / "full_restore_prep/plan.py"
ZIP = BUILD / "WI-20261213-ATS-007/synthetic.zip"
SRC = HERE.parent / "b2_field_payload"
PINS = {
    HERE / "wait_work.py": (618, "5c0173792df1d2eeb36566db09589afbee3b053f9bad3424eb1459dd2c3b79df"),
    SRC / "seal.py": (3603, "fdb93d57aa02e56a977fdb49cf30d258b7c88d802b7c0d7d944552c5e79f939c"),
    SRC / "roundtrip.py": (4622, "b848728227933f1a24f5838be17eeeba0d1397e7382e85556e171de1ba02a454"),
    PROBE: (10280, "cf9a5ddd9fd49136ba574e9fd984797e3101e2135974d19977fe5da2cb123459"),
    PLAN: (14677, "03a1ef7ce8b1b9f6c96162bb5845da8d3b43f38f1e7f373fa68752f8caa3a033"),
    ZIP: (71527398, "4d0ed79adc25f7bc9397d36ea81021d5a857630265a85865de8335f9eb86a92d"),
}


def need(value):
    if not value:
        raise ValueError("HOLD")


def checked(path, pin):
    first = path.lstat()
    size, digest = pin
    need(path.resolve(strict=True) == path and stat.S_ISREG(first.st_mode)
         and first.st_nlink == 1 and first.st_size == size)
    with path.open("rb") as file:
        need(os.path.samestat(first, os.fstat(file.fileno())))
        data = file.read(size + 1)
    last = path.lstat()
    need(os.path.samestat(first, last) and first.st_ctime_ns == last.st_ctime_ns
         and first.st_mtime_ns == last.st_mtime_ns and last.st_nlink == 1
         and len(data) == size and hashlib.sha256(data).hexdigest() == digest)
    return data


def module(path):
    need(path in (PLAN, PROBE, SRC / "seal.py"))
    obj = types.ModuleType("reviewed_" + path.stem)
    obj.__file__ = str(path)
    exec(compile(checked(path, PINS[path]), str(path), "exec"), vars(obj))
    return obj


def inputs():
    seal = module(SRC / "seal.py")
    need((seal.SIZE, seal.SHA256) == PINS[ZIP])
    seal.verify(ZIP)
    return {path.name: checked(path, PINS[path]) for path in
            (ZIP, SRC / "seal.py", SRC / "roundtrip.py", HERE / "wait_work.py")}


def interval(probe, start):
    # Reject overlap even if a full 1100 s supervisor runs to its deadline.
    need(start.utcoffset() is not None and probe.outside_window(start)
         and probe.outside_window(start.astimezone(dt.timezone.utc) + dt.timedelta(seconds=1100)))


def names(trial):
    need(re.fullmatch("[a-f0-9]{32}", trial))
    stem = "atsb2rehearsal" + trial
    return ("/var/lib/atstudio-b2-rehearsal/" + trial, stem + ".slice", stem + "-probe.service")


def definitions(trial):
    base, group, service = names(trial)
    plan, probe = module(PLAN), module(PROBE)
    # Copy only static sandbox policy. No old identities, grants, startup, or release paths.
    old = plan.units(trial)
    inherited = ("MountAPIVFS", "PrivateDevices", "PrivateNetwork", "PrivateIPC",
                 "ProtectProc", "ProcSubset", "ProtectSystem", "ProtectHome", "NoNewPrivileges",
                 "ProtectKernelTunables", "ProtectKernelModules", "ProtectControlGroups",
                 "ProtectClock", "ProtectHostname", "RestrictNamespaces", "RestrictSUIDSGID",
                 "CapabilityBoundingSet", "AmbientCapabilities", "LockPersonality", "IPAddressDeny",
                 "TemporaryFileSystem", "UMask", "Restart", "KillMode", "LimitCORE", "StandardInput")
    shared = [line for line in old["atsrestore" + trial + "-db.service"].splitlines()
              if line.partition("=")[0] in inherited]
    need(tuple(row.partition("=")[0] for row in shared) == inherited)
    ro = ("/usr/bin/env", "/usr/bin/python3.12", "/usr/lib/python3.12",
          "/usr/lib/x86_64-linux-gnu", probe.RESTIC + ":/usr/bin/restic",
          base + "/synthetic.zip:/input/synthetic.zip", base + "/seal.py:/opt/lab/seal.py",
          base + "/wait_work.py:/opt/lab/wait_work.py",
          base + "/roundtrip.py:/opt/lab/roundtrip.py")
    rw = ("work:/work", "tmp-probe:/tmp", "vartmp-probe:/var/tmp")
    lines = ["[Unit]", "Description=Offline synthetic file verification", "[Service]",
             "Slice=" + group, "RootDirectory=" + base + "/rootfs", *shared,
             "DynamicUser=yes", "User=atsp" + trial[:8], "Type=exec",
             "RestrictAddressFamilies=AF_UNIX", "PrivateTmp=no",
             *["BindReadOnlyPaths=" + row for row in ro],
             *["BindPaths=" + base + "/" + row for row in rw],
             "ReadWritePaths=+/work +/tmp +/var/tmp", "NoExecPaths=+/work +/tmp +/var/tmp",
             "ExecStartPre=/usr/bin/python3 -I -B -S /opt/lab/wait_work.py",
             "MemoryMax=1G", "MemorySwapMax=0", "TasksMax=64", "CPUQuota=100%",
             "TimeoutStartSec=150", "RuntimeMaxSec=420", "TimeoutStopSec=12",
             "LimitFSIZE=256M", "StandardError=null", "StandardOutput=file:" + base + "/result",
             "ExecStart=/usr/bin/env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME=/tmp"
             " /usr/bin/python3 -I -B -S /opt/lab/roundtrip.py"]
    bounds = ("[Slice]\nMemoryHigh=1800M\nMemoryMax=2G\nMemorySwapMax=0\n"
              "CPUQuota=100%\nIOWeight=20\nTasksMax=256\n")
    return {group: bounds.encode(), service: ("\n".join(lines) + "\n").encode()}


if __name__ == "__main__":
    try:
        need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
             and not sys.flags.optimize and sys.argv[1:] == ["--offline"])
        files = inputs()
        units = definitions("a" * 32)
        print("OFFLINE_ONLY", len(files), len(units), "FIELD_EXECUTION_HOLD")
    except Exception:
        print("HOLD")
        raise SystemExit(2)
