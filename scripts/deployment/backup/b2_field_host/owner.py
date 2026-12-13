"""WI009. Host-only owner for WI008. No CLI, transport, persistent installation or live inputs."""
import datetime as dt
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

import control as c
import envelope as e
import workspace
from envelope import need

UNITS = Path("/run/systemd/system")
SHARED = Path("/run/atstudio-operations/operations.lock")
CG = Path("/sys/fs/cgroup")
PROBE = e.module(e.PROBE)
MOUNTINFO = Path("/proc/self/mountinfo")


def directory(path):
    for part in (*reversed(path.parents), path):
        s = part.lstat()
        need(stat.S_ISDIR(s.st_mode) and s.st_uid == 0 and not s.st_mode & 0o022)
    return stamp(path)


def stamp(path):
    s = path.lstat()
    return s.st_dev, s.st_ino


def regular(path, mode):
    s = path.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_uid == 0 and stat.S_IMODE(s.st_mode) == mode)
    return s.st_dev, s.st_ino


def command(name, *args, timeout=12):
    tool = Path("/usr/sbin" if name in ("losetup", "mkfs.ext4") else "/usr/bin") / name
    need(PROBE.trusted(tool.resolve(strict=True), executable=True))
    result = subprocess.run([str(tool), *map(str, args)], timeout=timeout, check=True,
                            capture_output=True, stdin=subprocess.DEVNULL,
                            env=dict(PATH="/usr/sbin:/usr/bin", LC_ALL="C", SYSTEMD_COLORS="0"))
    need(len(result.stdout) <= 8192)
    return result.stdout.decode("ascii").strip()


def write_new(path, data, mode):
    with path.open("xb") as stream:
        need(stream.write(data) == len(data))
        stream.flush()
        os.fchmod(stream.fileno(), mode)
        os.fsync(stream.fileno())
        need(os.path.samestat(os.fstat(stream.fileno()), path.lstat()))
    return regular(path, mode)


def fields(name, *keys):
    lines = PROBE.manager("show", "--all", "--property=" + ",".join(keys), "--", name).splitlines()
    data = dict(line.split("=", 1) for line in lines)
    need(len(data) == len(lines) == len(keys) and set(data) == set(keys))
    return data


def empty_group(group):
    events = group / "cgroup.events"
    return (PROBE.absent(group) or
            dict(row.split() for row in PROBE.read(events).splitlines())["populated"] == "0")


def definitions(trial):
    units = e.definitions(trial)
    _, _, worker = e.names(trial)
    need(units[worker].count(b"Type=exec\n") == 1 and b"RemainAfterExit" not in units[worker])
    units[worker] = units[worker].replace(b"Type=exec\n", b"Type=exec\nRemainAfterExit=yes\n")
    return units


def handoff(base):
    """Copy only pinned restored bytes after stop. No dynamic UID crosses into the next unit."""
    seal = e.module(e.SRC / "seal.py")
    src = base / "work/restored"
    need(src.resolve(strict=True) == src)
    seal.inventory(src)
    out = base / "db-input"
    out.mkdir(mode=0o700)
    for name, pin in seal.FILES.items():
        path = out / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        write_new(path, e.checked(src / name, pin), 0o444)
    seal.inventory(out)
    for path in (*out.rglob("*"), out):
        if path.is_dir():
            path.chmod(0o555)
    return out


class Owner:
    def __init__(self, trial, descriptor, native):
        self.trial = trial
        base, self.group, self.worker = e.names(trial)
        self.base, self.image = Path(base), Path(base + ".ext4")
        self.chain = c.chain_for(trial)
        self.fd, self.pid = descriptor, os.getpid()
        self.guard = regular(SHARED, 0o600)
        self.native = native
        self.stack, self.pins = [], {}
        self.loop = self.user = self.root = self.invocation = None
        self.started = self.pending = self.prepared = False
        self.definitions = definitions(trial)
        self.created = time.monotonic()
        need(self.same_lock())

    def same_lock(self):
        directory(SHARED.parent)
        current = os.fstat(self.fd)
        return (os.getpid() == self.pid and regular(SHARED, 0o600) == self.guard
                == (current.st_dev, current.st_ino) and current.st_nlink == 1)

    def receipt(self):
        return tuple(self.stack)

    def remember(self, kind, pin):
        row = self.chain[len(self.stack)]
        need(row[0] == kind)
        self.pins[kind] = pin
        self.stack.append(row)
        self.pending = False

    def backing(self):
        need(re.fullmatch(r"/dev/loop[0-9]+", self.loop))
        return command("losetup", "-n", "-O", "BACK-FILE", self.loop)

    def unique_loop(self):
        return (self.backing() == str(self.image)
                and command("losetup", "-j", self.image, "-n", "-O", "NAME") == self.loop
                and stat.S_ISBLK(Path(self.loop).lstat().st_mode)
                and stamp(Path(self.loop)) == self.pins["loop"])

    def fresh_image(self, base):
        return base == self.base and "mount" in self.pins and self.owned(self.receipt())

    def owned(self, prefix):
        need(not self.pending and self.same_lock() and prefix == self.receipt() == self.chain[:len(prefix)])
        if self.root:
            need(directory(self.base.parent) == self.root)
        if "image" in self.pins:
            need(regular(self.image, 0o600) == self.pins["image"])
        if "loop" in self.pins:
            need(self.unique_loop())
        if "mount" in self.pins:
            need(stamp(self.base) == self.pins["mount"])
            c.validate_mount(self.base, self.trial, self.loop, MOUNTINFO.read_text(), self.backing())
        elif "mountpoint" in self.pins:
            need(not self.base.is_mount() and directory(self.base) == self.pins["mountpoint"])
        for kind, name in prefix[4:]:
            target = UNITS / name
            need(directory(UNITS) and regular(target, 0o644) == self.pins[kind]
                 and target.read_bytes() == self.definitions[name])
        return True

    def fence(self):
        need(self.same_lock() and time.monotonic() - self.created < 180)
        e.interval(PROBE, dt.datetime.now(dt.timezone.utc))
        need(PROBE.backup_idle())

    def reserve_and_stage(self, trial):
        need(self.trial == trial and not self.prepared and not self.stack)
        self.prepared = True
        self.fence()
        directory(UNITS)
        directory(self.base.parent.parent)
        need(self.native.identities_absent(trial) and PROBE.lab_unused())
        self.base.parent.mkdir(0o700)
        self.root = directory(self.base.parent)
        self.base.mkdir(0o700)
        self.remember("mountpoint", directory(self.base))
        with self.image.open("xb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            self.remember("image", regular(self.image, 0o600))
            os.posix_fallocate(stream.fileno(), 0, 2*c.GIB)
            os.fsync(stream.fileno())
        meta = self.image.lstat()
        need(meta.st_size == 2*c.GIB and meta.st_blocks*512 >= meta.st_size and self.owned(self.receipt()))
        # Format only the newly allocated, private regular file, never an external block device.
        command("mkfs.ext4", "-q", "-F", "-m", "1", "-E",
                "nodiscard,lazy_itable_init=0,lazy_journal_init=0", self.image, timeout=60)
        self.fence()
        need(self.owned(self.receipt()) and not command("losetup", "-j", self.image))
        self.pending = True
        self.loop = command("losetup", "--find", "--show", "--nooverlap", self.image)
        need(re.fullmatch(r"/dev/loop[0-9]+", self.loop) and self.backing() == str(self.image))
        self.remember("loop", stamp(Path(self.loop)))
        need(self.owned(self.receipt()))
        self.pending = True
        command("mount", "-t", "ext4", "-o", "nodev,nosuid,noexec,noatime", self.loop, self.base)
        need(self.base.is_mount() and command("findmnt", "-n", "--mountpoint", self.base, "-o", "SOURCE") == self.loop)
        self.base.chmod(0o700)
        self.remember("mount", directory(self.base))
        need(self.fresh_image(self.base))
        (self.base / "lost+found").rmdir()
        self.fence()
        self.populate()
        for kind, name in self.chain[4:]:
            need(self.owned(self.receipt()))
            self.pending = True
            self.remember(kind, write_new(UNITS/name, self.definitions[name], 0o644))
        command("systemctl", "daemon-reload", timeout=20)
        for _, name in self.chain[4:]:
            self.check_unit(name)
            need(fields(name, "ActiveState")["ActiveState"] == "inactive")
        return self.owned(self.receipt())

    def populate(self):
        # WI047 trusted() is file-only. Validate the mounted directory with directory() instead.
        need(self.fresh_image(self.base) and directory(self.base) and PROBE.pinned_restic())
        fs = os.statvfs(self.base)
        need(not any(self.base.iterdir()) and fs.f_bavail * fs.f_frsize >= c.GIB)
        dirs, files, links, units = workspace.layout(self.trial)
        need(units == e.definitions(self.trial) and definitions(self.trial) == self.definitions)
        for name, mode in dirs.items():
            path = self.base/name
            path.mkdir(mode)
            path.chmod(mode)
        for name, content in files.items():
            write_new(self.base/name, content, 0o600 if name == "result" else 0o444)
        for name, target in links.items():
            (self.base/name).symlink_to(target)
        need(self.fresh_image(self.base))

    def check_unit(self, name):
        need(fields(name, "Id", "FragmentPath", "LoadState", "DropInPaths", "NeedDaemonReload")
             == dict(Id=name, FragmentPath=str(UNITS/name), LoadState="loaded",
                     DropInPaths="", NeedDaemonReload="no"))

    def process(self, pid):
        need(pid > 1)
        root = Path("/proc") / str(pid)
        status = dict(row.split(":", 1) for row in (root/"status").read_text().splitlines())
        ids = []
        for key in ("Uid", "Gid"):
            values = list(map(int, status[key].split()))
            need(len(values) == 4 and len(set(values)) == 1 and 61184 <= values[0] <= 65519)
            ids.append(values[0])
        need(status["NoNewPrivs"].strip() == "1" and status["Seccomp"].strip() == "2"
             and all(int(status[k], 16) == 0 for k in ("CapEff", "CapBnd", "CapAmb", "CapInh", "CapPrm"))
             and (root/"cgroup").read_text().strip() == f"0::/{self.group}/{self.worker}"
             and os.path.samestat((root/"root").stat(), (self.base/"rootfs").lstat()))
        for kind in ("mnt", "net", "ipc"):
            need((root/"ns"/kind).stat().st_ino != Path("/proc/1/ns", kind).stat().st_ino)
        return tuple(ids)

    def pre_start_identity(self, name, pid, uid, gid):
        return (name == self.worker and fields(name, "SubState", "ControlPID", "InvocationID") ==
                dict(SubState="start-pre", ControlPID=str(pid), InvocationID=self.invocation)
                and self.process(pid) == (uid, gid) == self.user)

    def start_once(self, trial):
        need(trial == self.trial and not self.started and self.owned(self.chain))
        self.fence()
        self.check_unit(self.worker)
        self.check_unit(self.group)
        need(fields(self.worker, "ActiveState", "Job") == dict(ActiveState="inactive", Job="")
             and empty_group(CG/self.group/self.worker))
        self.started = True
        command("systemctl", "start", "--no-block", self.worker)
        limit = time.monotonic() + 23
        while time.monotonic() < limit:
            need(self.same_lock())
            f = fields(self.worker, "SubState", "ControlPID", "InvocationID")
            if f["SubState"] == "start-pre" and int(f["ControlPID"]) > 1 and self.user is None:
                self.invocation = f["InvocationID"]
                need(re.fullmatch("[0-9a-f]{32}", self.invocation))
                pid = int(f["ControlPID"])
                self.user = self.process(pid)
                workspace.assign_work(trial, pid, *self.user, self)
            if self.user and f["SubState"] == "running":
                return True
            time.sleep(0.1)
        return False

    def state(self):
        f = fields(self.worker, "ActiveState", "SubState", "Result", "InvocationID")
        need(f["InvocationID"] == self.invocation and f["Result"] == "success")
        return {("active", "running"): "running", ("active", "exited"): "exited"}[
            f["ActiveState"], f["SubState"]]

    def effective(self, trial):
        self.check_unit(self.worker)
        return (trial == self.trial and self.user is not None and
                self.process(int(fields(self.worker, "MainPID")["MainPID"])) == self.user)

    def result(self):
        f = fields(self.worker, "ExecMainCode", "ExecMainStatus", "Result", "InvocationID")
        need(f == dict(ExecMainCode="1", ExecMainStatus="0", Result="success", InvocationID=self.invocation)
             and empty_group(CG/self.group/self.worker) and self.owned(self.chain))
        path = self.base/"result"
        need(regular(path, 0o600) and path.stat().st_size <= 64)
        data = path.read_bytes()
        need(data == b"SYNTHETIC_FILES_VERIFIED_9\n")
        handoff(self.base)
        return 0, data

    def stop_and_verify_empty(self, name):
        need(name == self.stack[-1][1] and self.owned(self.receipt()))
        self.check_unit(name)
        if name == self.worker:
            if not self.started:
                need(fields(name, "ActiveState", "Job") == dict(ActiveState="inactive", Job="")
                     and empty_group(CG/self.group/name))
                return True
            need(self.invocation and fields(name, "InvocationID")["InvocationID"] == self.invocation)
        if name == self.group:
            need(empty_group(CG/self.group))
        command("systemctl", "stop", name, timeout=25)
        f = fields(name, "ActiveState", "Job")
        return (f["ActiveState"] == "inactive" and f["Job"] == "" and
                empty_group(CG/self.group if name == self.group else CG/self.group/name))

    def release(self, kind, target):
        need(self.stack[-1] == (kind, target) and self.owned(self.receipt()))
        if kind in ("worker", "slice"):
            (UNITS / target).unlink()
            command("systemctl", "daemon-reload", timeout=20)
        elif kind == "mount":
            command("umount", self.base, timeout=45)
        elif kind == "loop":
            need(not self.base.is_mount() and self.unique_loop())
            command("losetup", "-d", self.loop)
        elif kind == "image":
            need(not self.base.is_mount() and not command("losetup", "-j", self.image))
            self.image.unlink()
        else:
            need(kind == "mountpoint")
            self.base.rmdir()
        self.stack.pop()
        del self.pins[kind]
        return True

    def gone(self, kind, target):
        if kind in ("worker", "slice"):
            return PROBE.absent(UNITS / target) and not PROBE.manager("list-units", "--all", "--", target)
        if kind == "loop":
            return not command("losetup", "-j", self.image)
        if kind == "mount":
            return not self.base.is_mount() and directory(self.base) == self.pins["mountpoint"]
        return PROBE.absent(Path(target))

    def empty(self):
        need(not self.stack and not self.pending and self.same_lock())
        if self.root is not None:
            need(self.root == directory(self.base.parent))
            self.base.parent.rmdir()
            self.root = None
        return PROBE.lab_unused() and self.native.identities_absent(self.trial)


def supervise_files():
    """For a separately admitted host wrapper with pinned sources. No automatic invocation."""
    import fcntl
    import types
    import secrets
    need(sys.platform == "linux" and os.geteuid() == 0 and sys.flags.isolated and sys.dont_write_bytecode
         and not sys.flags.optimize and os.stat("/proc/self/ns/mnt").st_ino == os.stat("/proc/1/ns/mnt").st_ino)
    source = e.PLAN.with_name("native_ops.py")
    data = source.read_bytes()
    need(hashlib.sha256(data).hexdigest() == "066b472394668d034c6af2be526eac04e590a1246d6b6c731170a43b23aaae64")
    native = types.ModuleType("reviewed_native")
    exec(compile(data, str(source), "exec"), vars(native))
    trial = secrets.token_hex(16)
    directory(SHARED.parent)
    regular(SHARED, 0o600)
    with os.fdopen(os.open(SHARED, os.O_RDWR | os.O_NOFOLLOW), "r+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return c.supervise(trial, Owner(trial, lock.fileno(), native))

