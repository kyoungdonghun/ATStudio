"""Single-process Linux service entry. No provisioning or authorization minting."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import types

LIB = Path("/usr/local/lib/atstudio-backup")
APPROVAL = Path("/run/atstudio-b1-owner/authority.sha256")
WORKER = "atstudio-b1-final.service"
CACHE = "atstudio-b1-final-cache.service"


def need(value):
    if not value:
        raise ValueError("HOLD")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(value):
    need(type(value) is str and re.fullmatch("[a-f0-9]{64}", value) and value != "0" * 64)
    return value


def directory(path):
    need(path.is_absolute() and path.resolve(strict=True) == path)
    for parent in (*path.parents, path):
        info = parent.lstat()
        need(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022)


def read(path, limit, private=False):
    directory(path.parent)
    first = path.lstat()
    need(stat.S_ISREG(first.st_mode) and first.st_uid == 0 and first.st_nlink == 1
         and not first.st_mode & 0o022 and first.st_size <= limit)
    if private:
        need(stat.S_IMODE(first.st_mode) == 0o400 and stat.S_IMODE(path.parent.stat().st_mode) == 0o700)
    with path.open("rb") as file:
        need(os.path.samestat(first,os.fstat(file.fileno())))
        value = file.read(limit + 1)
    last = path.lstat()
    need(os.path.samestat(first,last) and first.st_ctime_ns == last.st_ctime_ns
         and first.st_mtime_ns == last.st_mtime_ns and last.st_nlink == 1 and len(value) == first.st_size)
    return value


def packages(root, expected):
    """Require a closed immutable vendor tree before adding it to the isolated path."""
    directory(root)
    pending = [root]
    hashes = {}
    total = count = 0
    while pending:
        folder = pending.pop()
        directory(folder)
        for path in folder.iterdir():
            count += 1
            need(count <= 20000 and path.name != "__pycache__"
                 and path.suffix.lower() not in (".pyc",".pyo",".pth"))
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode):
                pending.append(path)
                continue
            need(stat.S_ISREG(info.st_mode))
            total += info.st_size
            need(total <= 256 * 1024**2)
            hashes[path.relative_to(root).as_posix()] = digest(read(path, 32 * 1024**2))
    need({"boto3/__init__.py","botocore/__init__.py"} <= hashes.keys())
    need(digest(json.dumps(hashes, sort_keys=True, separators=(",",":")).encode()) == pin(expected))


def checked_entry(path, args):
    python, deps, adapter, unit = args
    need(unit in (WORKER, CACHE))
    need(len({pin(python),pin(deps),pin(adapter)}) == 3)
    owner = digest(read(path, 65536))
    need(path == LIB / "b1-owner" / owner / "entry.py")
    source = read(path.with_name("adapter.py"), 65536)
    need(digest(source) == adapter)
    need(digest(read(Path(sys.executable).resolve(strict=True), 32 * 1024**2)) == python)
    approval = None
    if unit == WORKER:
        approval = pin(read(APPROVAL,64,private=True).decode("ascii"))
        vendor = LIB / "b1-deps" / deps
        packages(vendor, deps)
        need("boto3" not in sys.modules and "botocore" not in sys.modules)
        sys.path.append(str(vendor))
    module = types.ModuleType("verified_b1_adapter")
    exec(compile(source, str(path.with_name("adapter.py")), "exec"), vars(module))
    result = module.service(unit, python_sha256=python, external_pin=approval)
    need(result == ("REVIEW_REQUIRED" if unit == WORKER else "CACHE_EXITED"))
    return result


def main():
    try:
        need(sys.platform == "linux" and sys.version_info[:2] == (3,12)
             and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
             and not sys.flags.optimize and sys.pycache_prefix is None and len(sys.argv) == 5)
        unit = sys.argv[-1]
        need(unit in (WORKER, CACHE) and (os.geteuid() == 0) == (unit == WORKER))
        need(Path("/proc/self/cgroup").read_text().strip() == "0::/system.slice/" + unit)
        # No system or user site fallback. The vendor directory is admitted separately.
        sys.path[:] = ["/usr/lib/python3.12", "/usr/lib/python3.12/lib-dynload"]
        print(checked_entry(Path(__file__),sys.argv[1:]))
        return 0
    except (Exception, SystemExit):
        print("HOLD")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
