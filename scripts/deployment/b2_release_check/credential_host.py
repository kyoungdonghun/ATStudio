"""WI048 stdin-only target. No standalone arbitrary paths or key arguments."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

NAME = "atstudio-b2-test"
PATH = Path("/etc/credstore.encrypted") / NAME
HOST = Path("/var/lib/systemd/credential.secret")
BIN = Path("/usr/bin/systemd-creds")
PINS = Path("/etc/atstudio/routing-pins")
ROLES = ("TOSS_CLIENT_KEY", "TOSS_SECRET_KEY")
FILES = ("toss-test-client.sha256", "toss-test-secret.sha256")
CLAIM = "ATSTUDIO_B2_TEST_V1"


def check(ok):
    if not ok:
        raise ValueError()


def verify(values, pins):
    check(type(values) is dict and set(values) == set(ROLES) and len(pins) == 2)
    for role, tag, digest in zip(ROLES, ("ck", "sk"), pins):
        v = values[role]
        check(type(v) is str and re.fullmatch("test_" + tag + r"_[a-zA-Z0-9_-]{8,200}", v))
        check(hmac.compare_digest(hashlib.sha256(v.encode()).hexdigest(), digest))
    return json.dumps(values, sort_keys=True, separators=(",", ":")).encode()


def trusted(path):
    for p in (path, *path.parents):
        s = p.lstat()
        check(s.st_uid == 0 and not stat.S_ISLNK(s.st_mode) and not s.st_mode & 0o022)


def preflight(pins):
    check(os.geteuid() == 0)
    for p in (PATH.parent, HOST, BIN):
        trusted(p)
    check(PATH.parent.is_dir() and stat.S_IMODE(PATH.parent.stat().st_mode) == 0o700)
    check(HOST.is_file() and HOST.stat().st_size and stat.S_IMODE(HOST.stat().st_mode) == 0o400)
    check(BIN.is_file() and os.access(BIN, os.X_OK))
    if any(os.path.lexists(PINS / name) for name in FILES):
        for name, digest in zip(FILES, pins):
            p = PINS / name
            trusted(p)
            check(p.is_file() and p.stat().st_size < 128)
            check(hmac.compare_digest(p.read_text(encoding="ascii").strip().lower(), digest))


def crypt(op, data):
    args = [str(BIN), op, "--name=" + NAME]
    if op == "encrypt":
        args += ["--with-key=host"]
    return subprocess.run(args + ["-", "-"], input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, check=True, timeout=12,
                          env={"PATH": "/usr/bin:/bin", "LANG": "C"}).stdout


def verify_cipher(cipher, pins):
    check(0 < len(cipher) <= 16384)
    raw = crypt("decrypt", cipher)
    check(hmac.compare_digest(raw, verify(json.loads(raw), pins)))


def state(pins):
    if not os.path.lexists(PATH):
        return "ABSENT"
    trusted(PATH)
    s = PATH.lstat()
    check(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and stat.S_IMODE(s.st_mode) == 0o600)
    check(0 < s.st_size <= 16384)
    verify_cipher(PATH.read_bytes(), pins)
    return "VERIFIED"


def commit(path, cipher):
    # Only ciphertext reaches the staging inode. link(2) is an atomic no-clobber publish.
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".b2-") as stage:
        os.fchmod(stage.fileno(), 0o600)
        stage.write(cipher)
        stage.flush()
        os.fsync(stage.fileno())
        os.link(stage.name, path)
    descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def execute(packet):
    check(type(packet) is dict and packet.get("claim") == CLAIM)
    mode = packet.get("mode")
    check(mode in ("check", "enroll"))
    check(set(packet) == ({"claim","mode","pins"} | ({"values"} if mode == "enroll" else set())))
    pins = packet["pins"]
    check(type(pins) is list and len(pins) == 2 and all(re.fullmatch("[0-9a-f]{64}", p) for p in pins))
    preflight(pins)
    if mode == "check":
        return state(pins)
    check(state(pins) == "ABSENT")
    plain = verify(packet["values"], pins)
    cipher = crypt("encrypt", plain)
    check(cipher != plain and all(s.encode() not in cipher for s in packet["values"].values()))
    verify_cipher(cipher, pins)
    commit(PATH, cipher)
    check(state(pins) == "VERIFIED")
    return "INSTALLED"


if __name__ == "__main__":
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        wire = sys.stdin.buffer.read(2049)
        check(0 < len(wire) <= 2048)
        print("WI048 " + execute(json.loads(wire)), flush=True)
    except Exception:
        sys.exit(1)
