"""WI035. Operator-pinned stdin only. No transport, activation or production inputs."""
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
import time
import zipfile


ROOT = Path("/var/lib/atstudio-wi035")
INPUT = Path("/run/atstudio-b2-rehearsal-input")
LAB = "c60d7ecd68b6af7cf15be2212bc562974033c1a218c73ec462ffc20e5c432332"
WORKER = "a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a"
JAR = "bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2"
HOST = "scripts/deployment/backup/b2_field_host"
FIXTURE = "build/WI-20261213-ATS-007/synthetic.zip"
TOOLS = ("/usr/bin/mysql", "/usr/sbin/mysqld",
         "/usr/lib/jvm/java-17-openjdk-amd64/bin/java", "/usr/bin/python3.12")
COMMANDS = ("usr/sbin/mkfs.ext4", "usr/sbin/losetup", "usr/bin/mount", "usr/bin/umount",
            "usr/bin/findmnt", "usr/bin/env", "usr/bin/systemctl")


def require(ok):
    if not ok:
        raise ValueError("HOLD")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def arguments(args):
    require(len(args) == 6 and args[0] == "-" and args[1] in {"check", "run", "inspect"}
            and all(re.fullmatch("[a-f0-9]{64}", pin) for pin in args[2:])
            and len(set(args[2:])) == 4)
    return args[1], dict(zip(TOOLS, args[2:], strict=True))


def trusted_parent(path):
    require(path.is_absolute() and path.resolve(strict=True) == path)
    for entry in (*reversed(path.parents), path):
        st = entry.lstat()
        require(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o022)


def identity(path, folder=False):
    st = path.lstat()
    require(path.resolve(strict=True) == path and st.st_uid == 0)
    if folder:
        require(stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o700)
        return st.st_dev, st.st_ino
    require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and stat.S_IMODE(st.st_mode) == 0o600)
    return st.st_dev, st.st_ino, st.st_size, st.st_ctime_ns, st.st_mtime_ns


def read(path, maximum):
    stamp = identity(path)
    require(0 < stamp[2] <= maximum)
    with path.open("rb") as fp:
        require(os.path.samestat(os.fstat(fp.fileno()), path.lstat()))
        data = fp.read(maximum + 1)
    require(len(data) == stamp[2] and identity(path) == stamp)
    return data


def create(path, data):
    with path.open("xb") as fp:
        require(fp.write(data) == len(data))
        fp.flush()
        os.fsync(fp.fileno())
        require(os.path.samestat(os.fstat(fp.fileno()), path.lstat()))
    stamp = identity(path)
    require(read(path, len(data)) == data)
    return stamp


class Scratch:
    """Release only exclusively created, unmodified files and then empty directories."""
    def __init__(self, tree, proof):
        self.tree, self.proof = tree, proof
        self.dirs, self.files = {}, {}

    def put(self, path, data):
        require(self.tree in path.parents or path.parent == self.proof)
        for parent in reversed(path.parents):
            if parent in (self.tree, self.proof) or self.tree in parent.parents:
                if parent not in self.dirs:
                    parent.mkdir(0o700)
                    self.dirs[parent] = identity(parent, True)
                require(identity(parent, True) == self.dirs[parent])
        self.files[path] = create(path, data)

    def validate(self):
        owned = set(self.dirs) | set(self.files)
        for path, stamp in self.dirs.items():
            require(identity(path, True) == stamp and set(path.iterdir()) == {p for p in owned if p.parent == path})
        for path, stamp in self.files.items():
            require(identity(path) == stamp)

    def cleanup(self):
        self.validate()
        for path, stamp in reversed(self.files.items()):
            require(identity(path) == stamp)
            path.unlink()
        for path, stamp in reversed(self.dirs.items()):
            require(identity(path, True) == stamp)
            path.rmdir()
            require(not os.path.lexists(path))


def unpack(scratch, raw):
    # The reviewed outer digest authenticates every name and byte before any write or import.
    require(len(raw) == 71648974 and sha(raw) == LAB)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = archive.namelist()
        require(len(set(names)) == len(names) == 14)
        for info in archive.infolist():
            name = info.filename
            require(re.fullmatch("[A-Za-z0-9_./-]+", name) and info.orig_filename == name
                    and set(name.split("/")).isdisjoint({"", ".", ".."})
                    and info.compress_type == zipfile.ZIP_STORED and info.external_attr >> 16 == 0o100400)
            scratch.put(scratch.tree / name, archive.read(info))
    scratch.validate()
    modules = ("phases", "owner", "control", "envelope", "workspace")
    require(not set(modules).intersection(sys.modules))
    host = scratch.tree / HOST
    sys.path.insert(0, str(host))
    try:
        import phases
    finally:
        sys.path.pop(0)
    for name in modules:
        require(Path(sys.modules[name].__file__) == host / (name + ".py"))
    require(phases.EXES == TOOLS and phases.e.ZIP == scratch.tree / FIXTURE)
    for path, pin in (phases.WORKLOAD | phases.e.PINS).items():
        phases.e.checked(path, pin)
    seal = phases.e.module(phases.e.SRC / "seal.py")
    seal.verify(phases.e.ZIP)
    require(seal.FILES["app.jar"] == (70622475, JAR))
    with zipfile.ZipFile(phases.e.ZIP) as fixture:
        old = fixture.read("b2-daily.zip")
    require(len(old) == 387216 and sha(old) == WORKER)
    return phases, old


def tools(phases, pins):
    owner = phases.o
    owner.directory(owner.SHARED.parent)
    owner.regular(owner.SHARED, 0o600)
    require(stat.S_ISCHR(Path("/dev/loop-control").lstat().st_mode))
    for name in COMMANDS:
        require(owner.PROBE.trusted(Path("/" + name).resolve(strict=True), executable=True))
    require(Path(owner.PROBE.INPUT) == INPUT / "b2-daily.zip")
    phases.runtime(pins)


def check_after(phases, original, status):
    probe = phases.o.PROBE
    status["unused"] = probe.lab_unused()
    status["continuity"] = phases.c.identity(probe) == original
    require(status["unused"] and status["continuity"])
    phases.c.host_sample(probe, original, dt.datetime.now(dt.timezone.utc))


def execute(mode, pins, scratch, status):
    status["phase"] = "archive"
    phases, worker = unpack(scratch, read(ROOT / "lab.zip", 71648974))
    probe = phases.o.PROBE
    status["phase"] = "tools"
    tools(phases, pins)
    status["phase"] = "before"
    require(probe.absent(INPUT))
    original = phases.c.identity(probe)
    status["pilot"] = sha(encode(original))
    status["blockers"] = probe.assess(probe.collect())
    require(status["blockers"] == ["ARCHIVE"])
    phases.e.interval(probe, dt.datetime.now(dt.timezone.utc))
    status["phase"] = "fixture"
    scratch.put(Path(probe.INPUT), worker)
    scratch.validate()
    status["blockers"] = probe.assess(probe.collect())
    require(not status["blockers"])
    phases.c.host_sample(probe, original, dt.datetime.now(dt.timezone.utc), initial=True)
    if mode == "run":
        status["phase"] = "supervise"
        try:
            count = phases.supervise_locked(pins)
            require(type(count) is int and count > 0)
            status["samples"] = count
        finally:
            check_after(phases, original, status)
    else:
        require(mode == "check")
        check_after(phases, original, status)
    status["phase"] = "after"
    tools(phases, pins)
    require(probe.check_archive(Path(probe.INPUT)) and sha(read(ROOT / "lab.zip", 71648974)) == LAB)


class Interrupted(BaseException):
    pass


def interrupt(*_args):
    raise Interrupted()


def failure(exc):
    # No exception messages, arguments, tracebacks with source, command output or paths.
    locations = []
    frame = exc.__traceback__
    while frame:
        stem = Path(frame.tb_frame.f_code.co_filename).stem
        if stem in {"<stdin>", "field", "phases", "workspace", "owner", "envelope",
                    "control", "evening_host_check", "seal", "native_ops"}:
            locations.append(("wrapper" if stem == "<stdin>" else stem) + "-" + str(frame.tb_lineno))
        frame = frame.tb_next
    return type(exc).__name__ + "_" + "_".join(locations[-7:])


def attempt(mode, pins):
    scratch = Scratch(ROOT / "tree", INPUT)
    status = dict(phase="begin", result="HOLD", cleanup=False, unused=False, continuity=False)
    try:
        execute(mode, pins, scratch, status)
    except BaseException as exc:
        status["error"] = failure(exc)
    try:
        scratch.cleanup()
        require(not os.path.lexists(INPUT) and not os.path.lexists(scratch.tree))
        status["cleanup"] = True
    except BaseException as exc:
        status["cleanup_error"] = failure(exc)
    if "error" not in status and status["cleanup"]:
        status["result"] = "READY" if mode == "check" else "VERIFIED"
    return status


def watchdog(pid, deadline):
    while time.monotonic() < deadline:
        done, status = os.waitpid(pid, os.WNOHANG)
        if done:
            require(done == pid and os.waitstatus_to_exitcode(status) == 0)
            return
        time.sleep(.2)
    # The worker is still our unreaped child. Never kill a process group or a service.
    os.kill(pid, signal.SIGKILL)
    raise TimeoutError()


def bounded(mode, pins):
    soft, hard = (990, 1100) if mode == "run" else (55, 80)
    deadline = time.monotonic() + hard
    read_fd, write_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        try:
            os.close(read_fd)
            for sig in (signal.SIGALRM, signal.SIGINT, signal.SIGTERM):
                signal.signal(sig, interrupt)
            signal.alarm(soft)
            data = encode(attempt(mode, pins))
            require(len(data) <= 2048 and os.write(write_fd, data) == len(data))
        except BaseException:
            os._exit(2)
        os._exit(0)
    os.close(write_fd)
    try:
        watchdog(pid, deadline)
        return json.loads(os.read(read_fd, 2049))
    finally:
        os.close(read_fd)


def record(name, obj):
    create(ROOT / name, encode(obj))
    fd = os.open(ROOT, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def inspect(claim):
    require(read(ROOT / "claim.json", 2048) == encode(claim))
    result = json.loads(read(ROOT / "result.json", 4096))
    require(result["claim"] == sha(encode(claim)))
    return result


def dispatch(mode, pins):
    initial = identity(ROOT, True)
    lab = ROOT / "lab.zip"
    stamp = identity(lab)
    require(sha(read(lab, 71648974)) == LAB)
    claim = dict(wi="WI035", lab=LAB, root=initial, archive=stamp, pins=sha(encode(pins)))
    if mode == "inspect":
        return inspect(claim)
    require(mode in {"check", "run"} and set(ROOT.iterdir()) == {lab})
    if mode == "run":
        record("claim.json", claim)
    try:
        outcome = bounded(mode, pins)
        require(identity(ROOT, True) == initial and identity(lab) == stamp)
    except BaseException as exc:
        outcome = dict(result="HOLD", error=failure(exc), cleanup=False)
    outcome.update(mode=mode, claim=sha(encode(claim)))
    if mode == "run":
        require(identity(ROOT, True) == initial and read(ROOT / "claim.json", 2048) == encode(claim))
        record("result.json", outcome)
    return outcome


def main():
    require(sys.platform == "linux" and sys.version_info[:2] == (3, 12)
            and os.getuid() == os.geteuid() == 0 and sys.flags.isolated and sys.dont_write_bytecode
            and not sys.flags.no_site and not sys.flags.optimize and sys.pycache_prefix is None
            and Path(sys.executable).resolve(strict=True) == Path(TOOLS[-1])
            and os.stat("/proc/self/ns/mnt").st_ino == os.stat("/proc/1/ns/mnt").st_ino)
    import fcntl
    mode, pins = arguments(sys.argv)
    os.umask(0o077)
    os.chdir("/")
    trusted_parent(ROOT)
    trusted_parent(INPUT.parent)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    fd = os.open(ROOT, os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
    try:
        if mode != "inspect":
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(os.path.samestat(os.fstat(fd), ROOT.lstat()))
        return dispatch(mode, pins)
    finally:
        os.close(fd)


if __name__ == "__main__":
    try:
        report = main()
    except BaseException as error:
        report = dict(result="HOLD", error=failure(error))
    print(encode(report).decode("ascii").strip(), flush=True)
    raise SystemExit(0 if report["result"] in {"READY", "VERIFIED"} else 2)
