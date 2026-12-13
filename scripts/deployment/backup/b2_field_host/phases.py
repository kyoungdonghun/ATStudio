"""WI015 isolated in-memory orchestration. No CLI or automatic execution."""
import datetime as dt
import hashlib
import os
from pathlib import Path
import re
import secrets
import signal
import stat
import sys
import time
import types

import owner as o
from owner import c, e, need

SCRIPT = e.HERE.parent / "b2_field_db/db_smoke.py"
GUARD = e.BUILD / "WI-20261213-ATS-010/FixtureSockets.class"
WORKLOAD = {
    SCRIPT: (19154, "674b94fd7d839feeb859bd115f66158d6e3b8390ad529ce4c6ca479e61be8c8b"),
    GUARD: (2262, "ff3823f7b4493f95be4064fc62c91dc56413917f90d809fa3eac6c13c838eadd"),
}
DB_READY = b"SYNTHETIC_DB_READY_52_8\n"
FINAL = {"app": b"SYNTHETIC_B2_AUDIO_200_206_416\n",
         "db": DB_READY + b"SYNTHETIC_DB_STOPPED_52_8\n"}
SHARED = ("/usr/bin/env", "/usr/bin/python3.12", "/usr/lib/python3.12",
          "/usr/lib/x86_64-linux-gnu", "/usr/share/zoneinfo")
JAVA = "/usr/lib/jvm/java-17-openjdk-amd64"
TOOLS = {"db": ("/usr/sbin/mysqld", "/usr/bin/mysql"),
         "app": (JAVA, "/etc/java-17-openjdk")}
EXTRA = {"db": ("/usr/share/mysql", "/usr/share/mysql-8.0", "/usr/lib/mysql"),
         "app": ("/usr/share/java/timezone.jar", "/etc/ssl/certs/java/cacerts")}
EXES = ("/usr/bin/mysql", "/usr/sbin/mysqld", JAVA + "/bin/java", "/usr/bin/python3.12")
MARKER = b"/work/state\n/input/restored/public\n/input/restored/private\n"


def runtime(pins):
    """Caller supplies independently reviewed OS package pins."""
    need(type(pins) is dict and set(pins) == set(EXES) and o.PROBE.tools())
    for name in EXES:
        path = Path(name)
        need(o.PROBE.trusted(path, executable=True) and re.fullmatch("[a-f0-9]{64}", pins[name]))
        with path.open("rb") as source:
            need(0 < os.fstat(source.fileno()).st_size <= 256 * 1024**2 and
                 hashlib.file_digest(source, "sha256").hexdigest() == pins[name] and
                 os.path.samestat(os.fstat(source.fileno()), path.lstat()))
    need(Path("/usr/bin/java").resolve(strict=True) == Path(EXES[2]))
    packages = {}
    for role in TOOLS:
        selected = SHARED + TOOLS[role] + tuple(p for p in EXTRA[role] if not o.PROBE.absent(Path(p)))
        for name in selected:
            path = Path(name)
            need(path.resolve(strict=True) == path)
            if path.is_dir():
                o.directory(path)
            else:
                need(o.PROBE.trusted(path))
        packages[role] = selected
    return packages


def name_for(trial, role):
    need(role in TOOLS)
    return e.names(trial)[2].removesuffix("probe.service") + role + ".service"


def bind_map(role):
    need(role in TOOLS)
    result = {f"work-{role}": "/work", f"tmp-{role}": "/tmp", f"vartmp-{role}": "/var/tmp"}
    if role == "db":
        result.update({"mysql": "/var/lib/mysql", "mysql-run": "/run/mysqld"})
    return result


def definition(trial, role, tools):
    base, group, probe = e.names(trial)
    name = name_for(trial, role)
    need(tuple(tools)[:len(SHARED + TOOLS[role])] == SHARED + TOOLS[role] and
         set(tools) <= set(SHARED + TOOLS[role] + EXTRA[role]) and len(set(tools)) == len(tools))
    old = o.definitions(trial)[probe].decode().splitlines()
    pre = old[old.index("[Service]"):old.index("DynamicUser=yes")]
    need("PrivateNetwork=yes" in pre and "IPAddressDeny=any" in pre and "NoNewPrivileges=yes" in pre)
    lines = ["[Unit]", "Description=Offline B2 synthetic " + role]
    if role == "app":
        db = name_for(trial, "db")
        lines.extend(key + "=" + db for key in ("Requisite", "After", "BindsTo", "JoinsNamespaceOf"))
    ro = {"password": "/input/password", role + "-data": "/input/restored",
          "db_smoke.py": "/opt/lab/db_smoke.py", "seal.py": "/opt/lab/seal.py",
          "wait_work.py": "/opt/lab/wait_work.py"}
    if role == "app":
        ro["FixtureSockets.class"] = "/opt/lab/FixtureSockets.class"
    rw = bind_map(role)
    targets = " ".join("+" + path for path in rw.values())
    lines.extend([*pre, "DynamicUser=yes", "User=ats" + role[0] + trial[:8],
                  "Type=exec", "RemainAfterExit=yes", "PrivateTmp=no",
                  "RestrictAddressFamilies=AF_INET AF_UNIX", "IPAddressAllow=127.0.0.1/32",
                  *["BindReadOnlyPaths=" + path for path in tools],
                  *["BindReadOnlyPaths=" + base + "/" + key + ":" + path for key, path in ro.items()],
                  *["BindPaths=" + base + "/" + key + ":" + path for key, path in rw.items()],
                  "ReadWritePaths=" + targets, "NoExecPaths=" + targets,
                  "ExecStartPre=/usr/bin/python3 -I -B -S /opt/lab/wait_work.py",
                  "MemoryMax=1G", "MemorySwapMax=0", "TasksMax=112", "CPUQuota=100%",
                  "TimeoutStartSec=60", "RuntimeMaxSec=385", "TimeoutStopSec=22",
                  "LimitFSIZE=256M", "StandardError=null", "StandardOutput=file:" + base + "/result-" + role,
                  "ExecStart=/usr/bin/env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME=/work"
                  " /usr/bin/python3 -I -B -S /opt/lab/db_smoke.py " + role])
    return name, ("\n".join(lines) + "\n").encode("ascii")


def populate(host, packages):
    base = host.base
    need(host.owned(host.chain) and o.empty_group(o.CG / host.group / host.worker))
    seal = e.module(e.SRC / "seal.py")
    source = base / "db-input"
    need(o.directory(source) and source.resolve(strict=True) == source)
    seal.inventory(source)
    for path, pin in WORKLOAD.items():
        o.write_new(base / path.name, e.checked(path, pin), 0o444)
    o.write_new(base / "password", secrets.token_hex(24).encode("ascii"), 0o444)
    root = base / "rootfs"
    o.directory(root)
    def make(path):
        if path != root:
            make(path.parent)
            if not path.exists():
                path.mkdir(0o755)
                path.chmod(0o755)
            o.directory(path)
    for name in ("var/lib/mysql", "run/mysqld", "input/restored"):
        make(root / name)
    for name in ("input/password", "opt/lab/db_smoke.py", "opt/lab/FixtureSockets.class"):
        o.write_new(root / name, b"", 0o444)
    for name in set(packages["app"] + packages["db"]) - set(SHARED[:4]):
        dest = root / name[1:]
        if Path(name).is_dir():
            make(dest)
        else:
            make(dest.parent)
            o.write_new(dest, b"", 0o444)
    (root / "usr/bin/java").symlink_to(EXES[2])
    for role in TOOLS:
        target = base / (role + "-data")
        target.mkdir(0o700)
        for name, pin in seal.FILES.items():
            if name == "b2-daily.zip" or (name == "database.sql") != (role == "db"):
                continue
            item = target / name
            item.parent.mkdir(0o700, parents=True, exist_ok=True)
            o.write_new(item, e.checked(source / name, pin), 0o444)
        if role == "app":
            o.write_new(target / "private/.continuity-owner", MARKER, 0o444)
        for path in (*target.rglob("*"), target):
            if path.is_dir():
                path.chmod(0o555)
        for name in bind_map(role):
            scratch = base / name
            scratch.mkdir(0o700)
            if name.startswith(("tmp-", "vartmp-")):
                scratch.chmod(0o1777)
        o.write_new(base / ("result-" + role), b"", 0o600)
    need(host.owned(host.chain))


class Role:
    process = o.Owner.process
    state = o.Owner.state
    check_unit = o.Owner.check_unit

    def __init__(self, host, role, tools):
        self.host, self.role = host, role
        self.trial, self.base, self.group = host.trial, host.base, host.group
        self.worker, self.body = definition(self.trial, role, tools)
        self.unit = o.UNITS / self.worker
        self.result_file = self.base / ("result-" + role)
        self.result_pin = o.regular(self.result_file, 0o600)
        self.pin = self.user = self.invocation = self.pid = self.net = None
        self.started = False

    def owned(self):
        need(self.host.owned(self.host.chain) and self.pin and o.directory(o.UNITS)
             and o.regular(self.unit, 0o644) == self.pin and self.unit.read_bytes() == self.body
             and o.regular(self.result_file, 0o600) == self.result_pin)

    def stage(self):
        need(self.pin is None and self.host.owned(self.host.chain) and o.PROBE.absent(self.unit)
             and not o.PROBE.manager("list-units", "--all", "--", self.worker)
             and re.fullmatch(r"basic\.target[ \t]+static(?:[ \t]+-)?",
                              o.PROBE.manager("list-unit-files", "--", self.worker, "basic.target")))
        self.pin = o.write_new(self.unit, self.body, 0o644)
        self.owned()

    def assign(self, pid):
        # The pre-start gate waits on /work. Transfer it last.
        for name in (["mysql", "mysql-run"] if self.role == "db" else []) + ["work-" + self.role]:
            self.owned()
            fd = os.open(self.base / name, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
            try:
                info = os.fstat(fd)
                need(info.st_dev == self.base.stat().st_dev and info.st_uid == 0
                     and stat.S_IMODE(info.st_mode) == 0o700 and not os.listdir(fd)
                     and self.process(pid) == self.user
                     and o.fields(self.worker, "InvocationID", "ControlPID", "SubState") ==
                     dict(InvocationID=self.invocation, ControlPID=str(pid), SubState="start-pre"))
                os.fchown(fd, *self.user)
            finally:
                os.close(fd)

    def start(self, tick, peer=None):
        self.owned()
        self.check_unit(self.worker)
        need(not self.started and o.empty_group(o.CG / self.group / self.worker) and
             o.fields(self.worker, "ActiveState", "Job") == dict(ActiveState="inactive", Job=""))
        tick()
        self.started = True
        o.command("systemctl", "start", "--no-block", self.worker)
        until = time.monotonic() + 23
        while time.monotonic() < until:
            need(self.host.same_lock())
            f = o.fields(self.worker, "SubState", "ControlPID", "InvocationID")
            if self.user is None and f["SubState"] == "start-pre" and int(f["ControlPID"]) > 1:
                self.invocation = f["InvocationID"]
                need(re.fullmatch("[0-9a-f]{32}", self.invocation))
                pid = int(f["ControlPID"])
                self.user = self.process(pid)
                if peer:
                    need(self.user[0] != peer.user[0] and self.user[1] != peer.user[1])
                self.assign(pid)
            if self.user and f["SubState"] == "running":
                self.running()
                if peer:
                    need(peer.net == self.net)
                return
            time.sleep(.12)
        raise RuntimeError("PRESTART_HOLD")

    def running(self):
        self.owned()
        self.check_unit(self.worker)
        need(self.state() == "running")
        pid = int(o.fields(self.worker, "MainPID")["MainPID"])
        need(self.process(pid) == self.user)
        root = Path("/proc") / str(pid)
        net = (root / "ns/net").stat().st_ino
        need(self.pid in (None, pid) and self.net in (None, net))
        self.pid, self.net = pid, net
        for folder, dest in bind_map(self.role).items():
            need((root / "root" / dest[1:]).samefile(self.base / folder))
        need((root / "root/input/restored").samefile(self.base / (self.role + "-data")))
        rows = (root / "net/tcp").read_text().splitlines()[1:]
        ports = [row.split()[1] for row in rows if row.split()[3] == "0A"]
        need(set(ports) <= {"0100007F:4B6A", "0100007F:4C18"} and len(set(ports)) == len(ports))
        tcp6 = root / "net/tcp6"
        need(not tcp6.exists() or all(line.split()[3] != "0A" for line in tcp6.read_text().splitlines()[1:]))
        return set(ports)

    def output(self):
        self.owned()
        need(self.result_file.stat().st_size <= 96)
        return self.result_file.read_bytes()

    def finish(self):
        self.owned()
        need(self.state() == "exited" and o.empty_group(o.CG / self.group / self.worker) and
             o.fields(self.worker, "ExecMainCode", "ExecMainStatus", "InvocationID") ==
             dict(ExecMainCode="1", ExecMainStatus="0", InvocationID=self.invocation)
             and self.output() == FINAL[self.role])

    def stop(self):
        self.owned()
        self.check_unit(self.worker)
        if self.started:
            need(self.invocation and o.fields(self.worker, "InvocationID") == {"InvocationID": self.invocation})
            o.command("systemctl", "stop", self.worker, timeout=27)
        self.idle()

    def idle(self):
        self.owned()
        need(o.fields(self.worker, "ActiveState", "Job") == dict(ActiveState="inactive", Job="")
             and o.empty_group(o.CG / self.group / self.worker))

    def release(self):
        self.idle()
        self.unit.unlink()


def smoke(db, app, tick):
    db.start(tick)
    while True:
        tick()
        ports = db.running()
        output = db.output()
        if output == DB_READY:
            need(ports == {"0100007F:4B6A"})
            break
        need(output == b"")
        time.sleep(.35)
    app.start(tick, db)
    while app.state() == "running":
        tick()
        app.running()
        need("0100007F:4B6A" in db.running())
        time.sleep(.4)
    app.finish()
    tick()
    fd = os.pidfd_open(db.pid)
    try:
        need(db.running() == {"0100007F:4B6A"} and db.output() == DB_READY)
        signal.pidfd_send_signal(fd, signal.SIGUSR1)
    finally:
        os.close(fd)
    while db.state() == "running":
        tick()
        time.sleep(.35)
    db.finish()


def cleanup(roles):
    for role in reversed(roles):
        role.stop()
    for role in reversed(roles):
        role.release()
    if roles:
        o.command("systemctl", "daemon-reload", timeout=20)
        for role in roles:
            need(o.PROBE.absent(role.unit) and not o.PROBE.manager("list-units", "--all", "--", role.worker))


def launch(host, original, pins):
    """Consume only verified file handoff. Uncertain ownership stops parent recovery."""
    packages = runtime(pins)
    until = min(host.created + 935, time.monotonic() + 390)
    need(until - time.monotonic() >= 315 and host.owned(host.chain))
    def tick():
        need(time.monotonic() < until and host.same_lock())
        c.host_sample(o.PROBE, original, dt.datetime.now(dt.timezone.utc))
        if not o.empty_group(o.CG / host.group):
            c.group_sample(host.trial, o.PROBE.read)
    tick()
    populate(host, packages)
    roles = [Role(host, role, packages[role]) for role in ("db", "app")]
    staged = []
    try:
        for role in roles:
            tick()
            try:
                role.stage()
            except BaseException:
                if not o.PROBE.absent(role.unit):
                    host.pending = True
                raise
            staged.append(role)
        o.command("systemctl", "daemon-reload", timeout=20)
        need(runtime(pins) == packages)
        smoke(*roles, tick)
    finally:
        try:
            cleanup(staged)
        except BaseException:
            host.pending = True
            raise
    tick()


def supervise(host, pins):
    need(type(host) is o.Owner and not host.started and not host.prepared and not host.receipt()
         and host.same_lock() and time.monotonic() - host.created < 5)
    runtime(pins)
    original = c.identity(o.PROBE)
    c.host_sample(o.PROBE, original, dt.datetime.now(dt.timezone.utc), initial=True)
    try:
        need(host.reserve_and_stage(host.trial) and host.owned(host.chain))
        c.host_sample(o.PROBE, original, dt.datetime.now(dt.timezone.utc))
        need(host.start_once(host.trial))
        count = c.monitor(host.trial, host, original, time.monotonic() + 420)
        launch(host, original, pins)
        return count
    finally:
        c.recover(host.trial, host)
        c.host_sample(o.PROBE, original, dt.datetime.now(dt.timezone.utc))
        need(time.monotonic() - host.created < 1100)


def supervise_locked(pins):
    """No default pins. External admission and package identity are required first."""
    import fcntl
    need(sys.platform == "linux" and os.geteuid() == 0 and sys.flags.isolated and sys.dont_write_bytecode
         and not sys.flags.optimize and os.stat("/proc/self/ns/mnt").st_ino == os.stat("/proc/1/ns/mnt").st_ino)
    source = e.PLAN.with_name("native_ops.py")
    data = source.read_bytes()
    need(hashlib.sha256(data).hexdigest() == "066b472394668d034c6af2be526eac04e590a1246d6b6c731170a43b23aaae64")
    native = types.ModuleType("reviewed_native")
    exec(compile(data, str(source), "exec"), vars(native))
    o.directory(o.SHARED.parent)
    o.regular(o.SHARED, 0o600)
    with os.fdopen(os.open(o.SHARED, os.O_RDWR | os.O_NOFOLLOW), "r+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return supervise(o.Owner(secrets.token_hex(16), lock.fileno(), native), pins)
