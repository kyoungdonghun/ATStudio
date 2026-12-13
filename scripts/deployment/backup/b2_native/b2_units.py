"""Pure rendering only. Worker's external approval separately pins all three files."""
import datetime as dt
import ipaddress
from pathlib import PurePosixPath
import re
import subprocess

from backup_protocol import require

CODE = "/usr/local/lib/atstudio-b2-daily"
BASE = "/var/lib/atstudio-b2-daily"
WORKER = "atstudio-b2-daily-backup.service"
CACHE = "atstudio-b2-daily-cache.service"
TIMER = "atstudio-b2-daily-backup.timer"


def effective(name, *extra):
    fields = ("FragmentPath", "DropInPaths", "NeedDaemonReload", "LoadState", "ActiveState", *extra)
    result = subprocess.run(["/usr/bin/systemctl", "show", "--all", "--no-pager",
                             "--property=" + ",".join(fields), "--", name],
                            capture_output=True, timeout=5, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    require(result.returncode == 0 and len(result.stdout) <= 32768, "B2_UNIT_SHOW")
    lines = result.stdout.decode().splitlines()
    row = dict(line.split("=", 1) for line in lines)
    require(len(lines) == len(fields) and set(row) == set(fields) and row["LoadState"] == "loaded"
            and row["ActiveState"] == "active" and row["FragmentPath"] == "/etc/systemd/system/" + name
            and row["NeedDaemonReload"] == "no" and not row["DropInPaths"], "B2_UNIT_EFFECTIVE")
    return row


def verify_running(inv):
    """Check the actual loaded fragments and active calendar after the supervisor handshake."""
    worker = effective(WORKER, "InvocationID", "TriggeredBy", "RefuseManualStart", "RuntimeMaxUSec")
    cache = effective(CACHE, "RefuseManualStart", "ControlGroup", "MainPID")
    timer = effective(TIMER, "Persistent", "Triggers")
    require(worker["InvocationID"] == inv and worker["TriggeredBy"] == TIMER
            and worker["RuntimeMaxUSec"] in {"30min", "1800s"}
            and worker["RefuseManualStart"] == cache["RefuseManualStart"] == "yes"
            and cache["ControlGroup"] == "/system.slice/" + CACHE and int(cache["MainPID"]) > 1
            and timer["Persistent"] == "no" and timer["Triggers"] == WORKER, "B2_UNIT_IDENTITY")


def render(config, services, first, egress):
    require(type(first) is dt.date and first >= dt.date(2026, 12, 13), "B2_CALENDAR")
    require(type(egress) is list and 0 < len(egress) == len(set(egress)) <= 32, "B2_EGRESS")
    for entry in egress:
        net = ipaddress.ip_network(entry)
        require(net.prefixlen == net.max_prefixlen and str(net) == entry and "%" not in entry
                and not (net.is_unspecified or net.is_multicast or net.is_link_local)
                and (not net.is_loopback or entry == "127.0.0.53/32"), "B2_EGRESS")
    require(set(services) == {"app", "db"} and services["app"]["pid"] != services["db"]["pid"]
            and all(type(row["pid"]) is int and row["pid"] > 1 for row in services.values()), "B2_MASKS")
    masks = [f"/proc/{services[role]['pid']}/{part}" for role in ("app", "db") for part in ("mem", "task")]
    bridge = config["online"]["bridge_dir"]
    require(re.fullmatch(r"/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+", bridge)
            and str(PurePosixPath(bridge)) == bridge and ".." not in PurePosixPath(bridge).parts
            and len(PurePosixPath(bridge).parts) > 2
            and not any(PurePosixPath(path).is_relative_to(bridge)
                        or PurePosixPath(bridge).is_relative_to(path)
                        for path in (BASE, CODE, "/etc", "/usr", "/proc", "/sys", "/dev",
                                     "/run/atstudio-operations", "/var/lib/atstudio-daily-receipts")), "B2_BRIDGE")
    spool = "/var/lib/atstudio-daily-receipts/ats-pilot-" + first.strftime("%Y%m%d")
    rw = [BASE + "/" + n for n in ("state", "work_dir", "cache_dir", "temp_dir", "inputs")]
    rw += [bridge, "/run/atstudio-operations/operations.lock", spool]
    common = ["[Unit]", "ConditionPathExists=/etc/atstudio/backup-b2-daily/armed.json"]
    hardening = ["[Service]", "Type=exec", "NoNewPrivileges=yes", "ProtectSystem=strict", "ProtectHome=yes",
                 "PrivateTmp=yes", "MemorySwapMax=0", "Restart=no", "KillMode=control-group", "UMask=0077",
                 "TimeoutStopSec=5", "LimitCORE=0", "Delegate=no", "ProtectControlGroups=yes", "IPAddressDeny=any"]
    worker = [*common, "RefuseManualStart=yes", "Wants=" + CACHE, *hardening, "User=root", "Group=root",
              "RuntimeDirectory=atstudio-b2-daily-worker", "RuntimeDirectoryMode=0755", "RuntimeMaxSec=1800",
              "MemoryHigh=768M", "MemoryMax=1G", "TasksMax=128", "CPUQuota=100%", "Nice=10", "IOWeight=25",
              "IOSchedulingClass=best-effort", "IOSchedulingPriority=7",
              "CapabilityBoundingSet=CAP_CHOWN CAP_DAC_OVERRIDE CAP_DAC_READ_SEARCH CAP_FOWNER",
              "SystemCallFilter=~ptrace process_vm_readv process_vm_writev", "SystemCallErrorNumber=EPERM",
              "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6", "IPAddressAllow=" + " ".join(egress),
              "InaccessiblePaths=" + " ".join(masks), "ReadWritePaths=" + " ".join(rw),
              "Environment=GOMAXPROCS=1", f"ExecStart=/usr/bin/python3 -I -B {CODE}/b2_job.py"]
    cache = [*common, "After=" + WORKER, "RefuseManualStart=yes", *hardening, "DynamicUser=yes",
             "PrivateDevices=yes", "PrivateNetwork=yes", "ProtectProc=invisible", "RestrictAddressFamilies=AF_UNIX",
             "RuntimeMaxSec=1810", "MemoryHigh=48M", "MemoryMax=96M", "CPUQuota=15%", "TasksMax=16",
             "CapabilityBoundingSet=", "RuntimeDirectory=atstudio-b2-daily-cache", "RuntimeDirectoryMode=0700",
             "RuntimeDirectoryPreserve=yes", "InaccessiblePaths=-/etc/atstudio -/etc/atstudio-backup -/opt/atstudio "
             "-/srv/atstudio -/var/lib/atstudio -/var/lib/atstudio-backup -/var/lib/mysql -" + BASE,
             "OpenFile=/sys/fs/cgroup/system.slice/" + WORKER + "/memory.reclaim:cache-reclaim",
             f"ExecStart=/usr/bin/python3 -I -B {CODE}/daily_watch.py"]
    timer = [*common, "[Timer]", "Unit=" + WORKER, "Persistent=false", "AccuracySec=1s",
             *[f"OnCalendar={first + dt.timedelta(days=i)} 03:00:00 Asia/Seoul" for i in range(7)]]
    return {k: ("\n".join(v) + "\n").encode() for k, v in ((WORKER, worker), (CACHE, cache), (TIMER, timer))}
