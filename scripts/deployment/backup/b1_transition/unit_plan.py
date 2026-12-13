"""Render and compare two B1 final units in memory. No installer or process invocation."""
from dataclasses import dataclass
import hashlib
import ipaddress
import re

WORKER = "atstudio-b1-final.service"
CACHE = "atstudio-b1-final-cache.service"
ADAPTER = "585b5c2d774a6ffd38ce3fae4a2e75a68fe98cb244034f804c366d5a3a3a56f4"
ENTRY = "50ef8c30a913953920f0b2fe2b88f83cf65c50c7dd1bde41d2f7d5512fae40d6"
APPROVED_ROOT = "/var/lib/atstudio-online-trial/c6c509b3d6ed48c09d772e48389a2667"
LOCK = "/run/atstudio-operations/operations.lock"
BASE = "/var/lib/atstudio-b1-final"
PYTHON = "/usr/bin/python3"


def need(ok):
    if not ok:
        raise ValueError("B1_UNIT_HOLD")


@dataclass(frozen=True)
class Binding:
    python: str
    dependencies: str
    adapter: str
    entry: str

    def validate(self):
        hashes = (self.python, self.dependencies, self.adapter, self.entry)
        need(all(type(x) is str and re.fullmatch("[0-9a-f]{64}", x)
                 and x != "0" * 64 for x in hashes))
        need(len(set(hashes)) == 4 and self.adapter == ADAPTER and self.entry == ENTRY)


@dataclass(frozen=True)
class Source:
    app_pid: int
    db_pid: int
    state: str
    mailbox: str
    lock: str
    dns: tuple[str, ...]
    endpoints: tuple[str, ...]
    private_files: tuple[str, ...]

    def validate(self):
        need(self.state == APPROVED_ROOT + "/state_dir" and self.mailbox == APPROVED_ROOT + "/mailbox"
             and self.lock == LOCK)
        need(all(type(pid) is int and 1 < pid <= 4194304 for pid in (self.app_pid, self.db_pid))
             and self.app_pid != self.db_pid)
        need(type(self.dns) is tuple and 1 <= len(self.dns) <= 2
             and set(self.dns) <= {"127.0.0.53", "127.0.0.54"} and len(set(self.dns)) == len(self.dns))
        need(type(self.endpoints) is tuple and 1 <= len(self.endpoints) <= 4
             and len(set(self.endpoints)) == len(self.endpoints))
        for item in self.endpoints:
            need(type(item) is str and "%" not in item)
            ip = ipaddress.ip_address(item)
            need(str(ip) == item and not (ip.is_loopback or ip.is_multicast
                 or ip.is_link_local or ip.is_unspecified or ip.is_reserved
                 or getattr(ip, "ipv4_mapped", None)))
        need(type(self.private_files) is tuple and len(self.private_files) == 3
             and len(set(self.private_files)) == 3)
        for path in self.private_files:
            need(type(path) is str and len(path) <= 512
                 and re.fullmatch(r"/(?:etc|opt|var/lib|run)/[a-zA-Z0-9_./-]+", path)
                 and not {"", ".", ".."}.intersection(path.split("/")[1:]))


def render(source, binding):
    need(type(source) is Source and type(binding) is Binding)
    source.validate()
    binding.validate()
    # entry.py is a separate operator-reviewed owner. Its path identifies exact bytes.
    # The independently authenticated worker approval cannot be a unit argument:
    # the approval itself pins both unit files.
    entry = (f"{PYTHON} -I -B -S /usr/local/lib/atstudio-backup/b1-owner/{binding.entry}/entry.py"
             f" {binding.python} {binding.dependencies} {binding.adapter}")
    masks = [f"/proc/{pid}/{member}" for pid in (source.app_pid, source.db_pid)
             for member in ("mem", "task")]
    allowed = sorted(f"{ip}/{ipaddress.ip_address(ip).max_prefixlen}"
                     for ip in (*source.dns, *source.endpoints))
    common = ["[Service]", "Type=exec", "NoNewPrivileges=yes", "ProtectSystem=strict",
              "ProtectHome=yes", "PrivateTmp=yes", "MemorySwapMax=0", "Restart=no",
              "KillMode=control-group", "UMask=0077", "TimeoutStopSec=5", "LimitCORE=0",
              "Delegate=no", "ProtectControlGroups=yes", "IPAddressDeny=any"]
    worker = [
        "[Unit]", "Description=ATStudio final B1 capture", "Wants=" + CACHE,
        *common, "User=root", "Group=root", "RuntimeDirectory=atstudio-b1-final-worker",
        "RuntimeDirectoryMode=0755", "RuntimeMaxSec=1800", "MemoryHigh=768M", "MemoryMax=1G",
        "TasksMax=128", "CPUQuota=100%", "Nice=10", "IOWeight=25", "IOSchedulingClass=best-effort",
        "IOSchedulingPriority=7",
        "CapabilityBoundingSet=CAP_CHOWN CAP_DAC_OVERRIDE CAP_DAC_READ_SEARCH CAP_FOWNER",
        "SystemCallFilter=~ptrace process_vm_readv process_vm_writev", "SystemCallErrorNumber=EPERM",
        "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6", "IPAddressAllow=" + " ".join(allowed),
        "InaccessiblePaths=" + " ".join(masks),
        "ReadWritePaths=" + " ".join((BASE, source.state, source.mailbox, source.lock)),
        "Environment=GOMAXPROCS=1 PYTHONDONTWRITEBYTECODE=1",
        "ExecStart=" + entry + " " + WORKER,
    ]
    deny = {"/etc/atstudio", "/opt/atstudio", "/srv/atstudio", "/var/lib/atstudio",
            "/var/lib/atstudio-online-trial", "/var/lib/atstudio-backup", "/var/lib/mysql",
            BASE, *source.private_files}
    cache = [
        "[Unit]", "Description=ATStudio final B1 cache observer", "After=" + WORKER,
        "RefuseManualStart=yes", *common, "DynamicUser=yes", "PrivateDevices=yes",
        "PrivateNetwork=yes", "ProtectProc=invisible", "RestrictAddressFamilies=AF_UNIX",
        "RuntimeMaxSec=1810", "MemoryHigh=48M", "MemoryMax=96M", "CPUQuota=15%",
        "TasksMax=16", "CapabilityBoundingSet=", "RuntimeDirectory=atstudio-b1-final-cache",
        "RuntimeDirectoryMode=0700", "RuntimeDirectoryPreserve=yes",
        "InaccessiblePaths=" + " ".join("-" + path for path in sorted(deny)),
        f"OpenFile=/sys/fs/cgroup/system.slice/{WORKER}/memory.reclaim:cache-reclaim",
        "ExecStart=" + entry + " " + CACHE,
    ]
    return {name: ("\n".join(parts) + "\n").encode("ascii")
            for name, parts in ((WORKER, worker), (CACHE, cache))}


def reconcile(source, reviewed, observed, fragments, approved_hashes):
    """Match independent runtime measurements, exact units and pre-existing approvals."""
    need(type(reviewed) is Binding and type(observed) is Binding and reviewed == observed)
    expected = render(source, reviewed)
    need(type(fragments) is dict and type(approved_hashes) is dict
         and set(expected) == set(fragments) == set(approved_hashes))
    for name, raw in expected.items():
        need(type(fragments[name]) is bytes and raw == fragments[name]
             and hashlib.sha256(raw).hexdigest() == approved_hashes[name])
    return "FRAGMENTS_MATCH"
