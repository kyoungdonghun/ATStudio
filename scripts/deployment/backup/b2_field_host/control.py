"""Bounded WI008 checks and ordered recovery. No production driver or command transport."""
import datetime as dt
import os
import re
import stat
import time

from envelope import PROBE, module, need, interval, names

GIB = 1024 ** 3


def identity(probe):
    pilot = []
    for service in ("atstudio.service", "atstudio-db.service"):
        raw = probe.manager("show", "--all", "--property=MainPID,InvocationID,ActiveState,SubState,ControlPID",
                            "--", service).splitlines()
        fields = dict(line.split("=", 1) for line in raw)
        pid = fields.pop("MainPID")
        invocation = fields.pop("InvocationID")
        need(len(raw) == 5 and fields == dict(ActiveState="active", SubState="running", ControlPID="0")
             and pid.isdecimal() and int(pid) > 1 and re.fullmatch("[0-9a-f]{32}", invocation))
        pilot.append((int(pid), invocation))
    need(all(a != b for a, b in zip(*pilot)) and probe.backup_idle() is True)
    return tuple(pilot)


def host_sample(probe, original, now, *, initial=False):
    interval(probe, now)
    need(identity(probe) == original)
    fs = os.statvfs("/var/lib")
    total, free = fs.f_blocks * fs.f_frsize, fs.f_bavail * fs.f_frsize
    mem = re.findall(r"^MemAvailable:\s+([0-9]+) kB$", probe.read("/proc/meminfo"), re.M)
    need(len(mem) == 1 and int(mem[0]) * 1024 >= (5 if initial else 2) * GIB)
    disk, inodes = probe.capacity(total, free, fs.f_files, fs.f_favail)
    need(inodes and 2 * GIB + max(10 * GIB, total // 5) <= free <= total)
    if initial:
        need(disk and probe.assess(probe.collect()) == [])


def group_sample(trial, read):
    _, group, _ = names(trial)
    root = "/sys/fs/cgroup/" + group + "/"
    def value(name):
        return int(read(root + name).strip())
    events = dict(row.split() for row in read(root + "memory.events").splitlines())
    quota, period = map(int, read(root + "cpu.max").split())
    need(0 < value("memory.high") <= 1800 * 1024**2
         and value("memory.high") <= value("memory.max") <= 2 * GIB
         and 0 < value("memory.current") <= value("memory.max")
         and value("memory.swap.current") == value("memory.swap.max") == 0
         and 0 < value("pids.current") <= value("pids.max") <= 256
         and 0 < quota <= period
         and all(int(events[key]) == 0 for key in ("oom", "oom_kill", "max")))
    need(read(root + "io.weight").strip() == "default 20")


def validate_mount(base, trial, loop, mountinfo, backing):
    expected, _, _ = names(trial)
    need(str(base) == expected and re.fullmatch(r"/dev/loop[0-9]+", loop)
         and backing == expected + ".ext4")
    rows = [line.split() for line in mountinfo.splitlines()]
    selected = [row for row in rows if row[4] == expected or row[4].startswith(expected + "/")]
    need(len(selected) == 1)
    row = selected[0]
    split = row.index("-")
    need(row[3:5] == ["/", expected] and row[split+1:split+3] == ["ext4", loop]
         and {"rw", "nodev", "nosuid", "noexec"} <= set(row[5].split(",")))
    fs = os.statvfs(base)
    info = base.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and stat.S_IMODE(info.st_mode) == 0o700
         and f"{os.major(info.st_dev)}:{os.minor(info.st_dev)}" == row[2]
         and 512 * 1024**2 <= fs.f_blocks * fs.f_frsize <= 2 * GIB)


def monitor(trial, owner, original, deadline, *, clock=time.monotonic):
    """For a separately admitted, already supervised child. Any unknown state raises."""
    probe = module(PROBE)
    samples = 0
    while True:
        need(clock() < deadline and owner.same_lock() is True)
        host_sample(probe, original, dt.datetime.now(dt.timezone.utc))
        state = owner.state()
        if state == "exited":
            need(samples and owner.result() == (0, b"SYNTHETIC_FILES_VERIFIED_9\n")
                 and clock() < deadline and owner.same_lock() is True)
            return samples
        need(state == "running" and owner.effective(trial) is True)
        group_sample(trial, probe.read)
        samples += 1
        time.sleep(0.65)


def chain_for(trial):
    base, group, worker = names(trial)
    return (("mountpoint", base), ("image", base + ".ext4"), ("loop", base + ".ext4"),
             ("mount", base), ("slice", group), ("worker", worker))


def recover(trial, owner):
    """Converge only the proven acquisition prefix. Never replay an uncertain transition."""
    chain = chain_for(trial)
    receipt = owner.receipt()
    need(type(receipt) is tuple and receipt == chain[:len(receipt)])
    for index in reversed(range(len(receipt))):
        kind, target = receipt[index]
        need(owner.same_lock() is True and owner.owned(receipt[:index+1]) is True)
        if kind in ("worker", "slice"):
            need(owner.stop_and_verify_empty(target) is True and owner.same_lock() is True
                 and owner.owned(receipt[:index+1]) is True)
        need(owner.release(kind, target) is True and owner.gone(kind, target) is True
             and owner.receipt() == receipt[:index])
    need(owner.same_lock() is True and owner.empty() is True)


def supervise(trial, owner):
    """Host adapter protocol. The caller supplies a reviewed, exclusively held owner."""
    names(trial)
    probe = module(PROBE)
    start = time.monotonic()
    need(owner.same_lock() is True and owner.receipt() == ())
    original = identity(probe)
    host_sample(probe, original, dt.datetime.now(dt.timezone.utc), initial=True)
    try:
        need(owner.reserve_and_stage(trial) is True)
        need(time.monotonic() - start < 180 and owner.same_lock() is True)
        host_sample(probe, original, dt.datetime.now(dt.timezone.utc))
        need(owner.same_lock() is True and owner.receipt() == chain_for(trial)
             and owner.owned(chain_for(trial)) is True and time.monotonic() - start < 180)
        deadline = time.monotonic() + 420
        need(owner.start_once(trial) is True)
        count = monitor(trial, owner, original, deadline)
    finally:
        recover(trial, owner)
        host_sample(probe, original, dt.datetime.now(dt.timezone.utc))
        need(time.monotonic() - start < 1100)
    return count
