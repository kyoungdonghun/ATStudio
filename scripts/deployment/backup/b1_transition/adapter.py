"""B1 final worker/cache adapter. Imported by a reviewed service owner, never a CLI."""
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import time
import zipfile

ZIP_SHA = "c27c4d2a90c55b4618f60484d16116e59db8569020cedbdc4fae6276e09d428d"
MANIFEST_SHA = "56f66dd84d148f8aae80d782de270110c650f382637ca588b6738bfcc5345c10"
SIZE = 343486
ROOT = Path("/usr/local/lib/atstudio-backup/b1-final") / ZIP_SHA
WORKER = "atstudio-b1-final.service"
CACHE = "atstudio-b1-final-cache.service"
EXPECTED = {"status": "REVIEW_REQUIRED", "original": 14, "added": 1, "restore_verified": False}


class Hold(Exception):
    pass


def need(ok):
    if not ok:
        raise Hold("B1_FINAL_HOLD")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def regular(path, limit):
    first = path.lstat()
    need(stat.S_ISREG(first.st_mode) and first.st_nlink == 1 and first.st_size <= limit
         and not getattr(first, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    with path.open("rb") as stream:
        need(os.path.samestat(first, os.fstat(stream.fileno())))
        raw = stream.read(limit + 1)
    last = path.lstat()
    need(len(raw) == first.st_size and os.path.samestat(first, last)
         and last.st_nlink == 1 and first.st_mtime_ns == last.st_mtime_ns
         and first.st_ctime_ns == last.st_ctime_ns)
    return raw


def members(raw):
    """Pin *before* parsing. Do not permit an adjacent archive to choose hashes."""
    need(len(raw) == SIZE and digest(raw) == ZIP_SHA)
    with zipfile.ZipFile(io.BytesIO(raw)) as source:
        manifest = source.read("custody.json")
        need(digest(manifest) == MANIFEST_SHA)
        pins = json.loads(manifest)
        pins["custody.json"] = MANIFEST_SHA
        need(sorted(source.namelist()) == sorted(pins))
        data = {name: source.read(name) for name in pins}
        for name, content in data.items():
            need(digest(content) == pins[name] and Path(name).name == name)
            if name.endswith(".py"):
                compile(content, name, "exec")
        return data


def checked_tree(base, *, native=True):
    """The cache process must see the same immutable tree as the worker."""
    need(base.is_absolute() and base.resolve(strict=True) == base)
    if native:
        need(base == ROOT)
        for parent in (*base.parents, base):
            info = parent.lstat()
            need(stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022)
    manifest = regular(base / "custody.json", 65536)
    need(digest(manifest) == MANIFEST_SHA)
    pins = json.loads(manifest)
    pins["custody.json"] = MANIFEST_SHA
    need(sorted(x.name for x in base.iterdir()) == sorted(pins))
    for name, sha in pins.items():
        file = base / name
        if native:
            info = file.lstat()
            mode = 0o755 if name == "online_capture.py" else 0o644
            need(info.st_uid == 0 and stat.S_IMODE(info.st_mode) == mode)
        need(digest(regular(file, SIZE)) == sha)
    return {x[:-3] for x in pins if x.endswith(".py")}


def load(base, unit, *, native=True):
    """Resolve only the two permitted entry points in a fresh isolated process."""
    need(unit in (WORKER, CACHE) and sys.flags.isolated and sys.flags.no_site
         and sys.dont_write_bytecode and not sys.flags.optimize and sys.pycache_prefix is None)
    names = checked_tree(base, native=native)
    need(not names.intersection(sys.modules) and str(base) not in sys.path)
    sys.path.insert(0, str(base))
    module = importlib.import_module("final_job" if unit == WORKER else "daily_watch")
    for name in names.intersection(sys.modules):
        imported = sys.modules[name]
        expected = base / (name + ".py")
        need(Path(imported.__file__) == expected and Path(imported.__spec__.origin) == expected)
    if unit == WORKER:
        need(module.CODE == base and module.policy.WORKER == unit)
        module.live.validate_source_custody()
    need(checked_tree(base, native=native) == names)
    return module


def dispatch(module, unit, external_pin):
    if unit == CACHE:
        need(external_pin is None and module.main() is None)
        return "CACHE_EXITED"
    need(unit == WORKER and type(external_pin) is str and re.fullmatch("[0-9a-f]{64}", external_pin))
    control = module.record(module.EXTERNAL / "authority.json", external_pin)
    now = time.time()
    module.policy.authorize(control, now)
    # The worker needs 1,650 s at attachment, plus up to 60 s of preflight.
    need(control["custody_sha256"] == MANIFEST_SHA
         and module.timestamp(control["not_after"]) - now >= 1710)
    result = module.run_once(external_pin)
    need(type(result) is dict and module.encoded(result) == module.encoded(EXPECTED))
    return "REVIEW_REQUIRED"


def service(unit, *, python_sha256, external_pin=None):
    """No activation interface. The caller authenticates both pins and dependency custody.

    Return a fixed result even after an uncertain write. Reconcile every HOLD outside
    this process. No retry, cleanup, timer, independent approval or restore assertion.
    """
    try:
        need(sys.platform == "linux" and unit in (WORKER, CACHE)
             and (os.geteuid() == 0) == (unit == WORKER)
             and Path("/proc/self/cgroup").read_text().strip() == "0::/system.slice/" + unit
             and re.fullmatch("[0-9a-f]{32}", os.environ.get("INVOCATION_ID", "")))
        need(digest(regular(Path(sys.executable).resolve(strict=True), 32 * 1024**2)) == python_sha256)
        module = load(ROOT, unit)
        if unit == WORKER:
            # Isolated mode omits site packages. Validate the owner's pre-approved
            # import path before a single-use claim. Never instantiate a client here.
            import boto3
            from botocore import UNSIGNED
            from botocore.config import Config
            from botocore.exceptions import ClientError
            need(callable(boto3.client) and UNSIGNED is not None and callable(Config)
                 and issubclass(ClientError, Exception))
        return dispatch(module, unit, external_pin)
    except (Exception, SystemExit):
        return "HOLD"


if __name__ == "__main__":
    raise SystemExit(2)
