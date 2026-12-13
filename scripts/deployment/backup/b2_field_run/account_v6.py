"""Private trial-only passwd backing. No host NSS operations or persistent account."""
ROOT_RECORD = b"root:x:0:0:root:/root:/bin/false\n"
NSS = b"passwd: files\ngroup: files\nhosts: files\n"


def app_record(unit):
    need(o.trial_role(unit) == "app" and unit.user)
    uid, gid = unit.user
    need(all(type(value) is int and 61184 <= value <= 65519 for value in (uid, gid)))
    name = "atsa" + unit.trial[:8]
    need(re.fullmatch("atsa[a-f0-9]{8}", name)
         and unit.body.splitlines().count(("User=" + name).encode("ascii")) == 1)
    return f"{name}:!:{uid}:{gid}:offline:/work:/usr/sbin/nologin\n".encode("ascii")


def verify_view(unit, pid, *, initial=False):
    need(type(pid) is int and pid > 1 and unit.host.same_lock())
    root = unit.base / "rootfs/etc"
    original, files = root / "passwd", root / "nsswitch.conf"
    need(o.directory(root) and o.regular(original, 0o444) and original.read_bytes() == ROOT_RECORD
         and o.regular(files, 0o444) and files.read_bytes() == NSS)
    backing = unit.base / "app-passwd"
    where = Path("/proc") / str(pid) / "root/etc"
    need((where / "nsswitch.conf").samefile(files))
    if o.trial_role(unit) == "app":
        need(not backing.samefile(original)
             and o.regular(backing, 0o600 if initial else 0o444) == unit.host.passwd_pin
             and backing.read_bytes() == ROOT_RECORD + (b"" if initial else app_record(unit))
             and (where / "passwd").samefile(backing)
             and os.statvfs(where / "passwd").f_flag & os.ST_RDONLY)
    else:
        need(unit.role == "db" and (where / "passwd").samefile(original))


def assign_account(unit, pid, peer):
    need(o.trial_role(unit) == "app" and peer and peer.role == "db" and unit.host is peer.host
         and peer.user[0] != unit.user[0] and peer.user[1] != unit.user[1])
    expected = dict(InvocationID=unit.invocation, ControlPID=str(pid), SubState="start-pre")
    def attest():
        unit.owned()
        unit.check_unit(unit.worker)
        need(unit.process(pid) == unit.user and o.fields(unit.worker, *expected) == expected)
        need(peer.running() == {"0100007F:4B6A"})
    attest()
    verify_view(unit, pid, initial=True)
    extra = app_record(unit)
    fd = os.open(unit.base / "app-passwd", os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        need((info.st_dev, info.st_ino) == unit.host.passwd_pin
             and info.st_dev == unit.base.stat().st_dev and info.st_nlink == 1 and info.st_uid == 0
             and stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600
             and info.st_size == len(ROOT_RECORD) and unit.host.same_lock()
             and o.fields(unit.worker, *expected) == expected)
        need(os.write(fd, extra) == len(extra))
        os.fchmod(fd, 0o444)
        os.fsync(fd)
    finally:
        os.close(fd)
    attest()
    verify_view(unit, pid)
