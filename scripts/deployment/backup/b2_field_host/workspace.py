"""Fixed tree for the already reserved WI008 volume. No mount, unit, or service actions."""
import os
from pathlib import Path
import stat

from envelope import definitions, inputs, module, names, need, PROBE
from control import validate_mount


def layout(trial):
    units = definitions(trial)
    files = inputs()
    files["result"] = b""
    dirs = {"work": 0o700, "tmp-probe": 0o1777, "vartmp-probe": 0o1777, "rootfs": 0o755}
    paths = ("tmp var var/tmp run root home dev proc sys etc input opt opt/lab usr usr/bin "
             "usr/lib usr/lib64 usr/lib/python3.12 usr/lib/x86_64-linux-gnu work")
    dirs.update({"rootfs/" + name: 0o755 for name in paths.split()})
    files.update({"rootfs/" + name: b"" for name in (
        "usr/bin/env", "usr/bin/restic", "usr/bin/python3.12", "input/synthetic.zip",
        "opt/lab/roundtrip.py", "opt/lab/seal.py", "opt/lab/wait_work.py")})
    files["rootfs/etc/passwd"] = b"root:x:0:0:root:/root:/bin/false\n"
    files["rootfs/etc/group"] = b"root:x:0:\n"
    files["rootfs/etc/nsswitch.conf"] = b"passwd: files\ngroup: files\nhosts: files\n"
    links = {"rootfs/bin": "usr/bin", "rootfs/lib": "usr/lib", "rootfs/lib64": "usr/lib64",
             "rootfs/usr/bin/python3": "python3.12",
             "rootfs/usr/lib64/ld-linux-x86-64.so.2": "/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2"}
    return dirs, files, links, units


def populate(trial, custody):
    """The caller owns the locked image. Failures leave partial contents inside that image."""
    base = Path(names(trial)[0])
    dirs, files, links, units = layout(trial)
    probe = module(PROBE)
    need(os.geteuid() == 0 and custody.same_lock() is True and custody.fresh_image(base) is True
         and probe.trusted(base) and probe.pinned_restic() is True)
    validate_mount(base, trial, custody.loop, Path("/proc/self/mountinfo").read_text(), custody.backing())
    fs = os.statvfs(base)
    need(not any(base.iterdir()) and fs.f_bavail * fs.f_frsize >= 1024**3)
    for name, mode in dirs.items():
        path = base / name
        path.mkdir(mode=mode)
        path.chmod(mode)
    for name, data in files.items():
        with (base / name).open("xb") as stream:
            need(stream.write(data) == len(data))
            stream.flush()
            os.fchmod(stream.fileno(), 0o600 if name == "result" else 0o444)
            os.fsync(stream.fileno())
    for name, target in links.items():
        (base / name).symlink_to(target)
    need(custody.same_lock() is True and custody.fresh_image(base) is True)
    return units


def assign_work(trial, pid, uid, gid, custody):
    """Called only while the pre-start process waits. Never accept a payload-supplied UID."""
    base, _, service = names(trial)
    need(all(type(i) is int and 61184 <= i <= 65519 for i in (uid, gid)))
    need(type(pid) is int and pid > 1 and custody.same_lock() is True
         and custody.pre_start_identity(service, pid, uid, gid) is True)
    path = Path(base) / "work"
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        need(stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700
             and info.st_uid == 0 and info.st_dev == Path(base).stat().st_dev and not os.listdir(fd)
             and custody.same_lock() is True and custody.pre_start_identity(service, pid, uid, gid) is True)
        os.fchown(fd, uid, gid)
    finally:
        os.close(fd)
