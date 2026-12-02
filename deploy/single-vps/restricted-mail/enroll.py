"""Install one host-bound encrypted credential. Never replace an existing credential."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile


STORE = Path("/etc/credstore.encrypted/atstudio-restricted-mail")
CREDS = "/usr/bin/systemd-creds"
HOST_KEY = Path("/var/lib/systemd/credential.secret")


def routing_pin(name):
    directory = (Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private/routing-pins"
                 if os.name == "nt" else Path("/etc/atstudio/routing-pins"))
    try:
        return (directory / (name + ".sha256")).read_text(encoding="ascii").strip()
    except FileNotFoundError:
        return ""  # No digest can match an absent approval.


SERVICE_HASH = routing_pin("service")
NAME = "provider.json"
TARGET = NAME + ".cred"


def trusted(path):
    for p in (path, *path.parents):
        s = p.lstat()
        if s.st_uid or stat.S_ISLNK(s.st_mode) or s.st_mode & 0o022:
            raise ValueError()


def preflight():
    if os.geteuid() or os.path.lexists(STORE / TARGET):
        raise ValueError()
    for p in (STORE, HOST_KEY, Path(CREDS), Path(__file__).absolute()):
        trusted(p)
    if not STORE.is_dir() or stat.S_IMODE(STORE.stat().st_mode) != 0o700 or any(STORE.iterdir()):
        raise ValueError()
    key = HOST_KEY.stat()
    if not stat.S_ISREG(key.st_mode) or key.st_size == 0 or key.st_mode & 0o077:
        raise ValueError()


def read_fields(stream):
    values = []
    for _ in range(3):
        prefix = stream.read(4)
        length = int.from_bytes(prefix, "big")
        if len(prefix) != 4 or not 1 <= length <= 512:
            raise ValueError()
        data = stream.read(length)
        if len(data) != length or not all(33 <= c <= 126 for c in data):
            raise ValueError()
        values.append(data.decode("ascii"))
    if stream.read(1) or hashlib.sha256(values[0].encode()).hexdigest() != SERVICE_HASH:
        raise ValueError()
    return json.dumps(dict(zip(("serviceId", "accessKey", "secretKey"), values))).encode()


def install(directory, credential, encrypt):
    with tempfile.NamedTemporaryFile(dir=directory, prefix=".install-") as staging:
        encrypt(credential, staging)
        staging.flush()
        if staging.tell() < 1:
            raise ValueError()
        os.fsync(staging.fileno())
        os.link(staging.name, directory / TARGET)
        fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def encrypt(plain, out):
    subprocess.run([CREDS, "encrypt", "--with-key=host", "--name=" + NAME, "-", "-"],
                   input=plain, stdout=out, stderr=subprocess.DEVNULL, check=True, timeout=20,
                   env={"PATH": "/usr/bin:/bin", "LANG": "C"})


if __name__ == "__main__":
    try:
        preflight()
        print("WI005 READY", flush=True)
        install(STORE, read_fields(sys.stdin.buffer), encrypt)
        print("WI005 INSTALLED", flush=True)
    except Exception:
        sys.exit(1)
