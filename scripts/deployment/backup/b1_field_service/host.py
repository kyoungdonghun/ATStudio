"""Local host half of a pinned, single-use B1 service deployment. No transport."""
from base64 import b64decode
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import stat
import subprocess
import sys
import time
from types import ModuleType
import zlib

EMBEDDED = ()
PLAN = "566daff5d99bec83e5b685615ec627858e10a92be3c02d53e474faa5353de826"
PYTHON = "e50d468e8b0adfb05733f5b87b3cff34829c4a8c1aea50c865aa8bdfe4bb150f"
SCOPE = "REQ-20261213-ATS-005/WI-20261213-ATS-038"
GENERATION = "be9994bc8b230c445bdb5472ec7420ef30180267a051bbcaf762e3ff85e47703"
GEN = Path("/var/lib/atstudio-backup/ats-pilot-20261205/release-bindings") / GENERATION
OLD = Path("/var/lib/atstudio-backup/wi009-pilot-20261203")
DAILY = "atstudio-daily-backup.service"
UNITS = Path("/etc/systemd/system")
CTL = "/usr/bin/systemctl"
BASE = Path("/var/lib/atstudio-b1-final")
CLAIM = BASE / "start-request.json"
AUTH = Path("/etc/atstudio/backup-b1-final/authority.json")
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "SYSTEMD_COLORS": "0"}
RUNTIME = ("work_dir", "temp_dir", "cache_dir")
SITE = Path("/usr/lib/python3/dist-packages")
PACKAGES = ("boto3", "botocore", "dateutil", "jmespath", "s3transfer", "six", "urllib3")


def need(ok: object, code: str) -> None:
    if not ok:
        raise Hold(code)


class Hold(Exception):
    """Fixed public reason only."""


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def encode(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def module(name: str, raw: bytes, pin: str) -> ModuleType:
    need(digest(raw) == pin, "INPUT")
    obj = ModuleType(name)
    exec(compile(raw, name, "exec"), vars(obj))
    return obj


def unpack() -> tuple:
    raw, adapter, entry, archive = [zlib.decompress(b64decode(x, validate=True)) for x in EMBEDDED]
    p = module("verified_plan", raw, PLAN)
    a = module("verified_adapter", adapter, p.ADAPTER)
    e = module("verified_entry", entry, p.ENTRY)
    return p, a, e, {"adapter.py": adapter, "entry.py": entry}, a.members(archive)


def command(*args: str) -> str:
    result = subprocess.run(args, env=ENV, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=15, check=False)
    need(result.returncode == 0 and len(result.stdout) <= 65536, "COMMAND")
    return result.stdout.decode().strip()


def properties(unit: str, *names: str) -> dict:
    data = command(CTL, "show", "--all", "--property=" + ",".join(names), "--", unit)
    pairs = [line.split("=", 1) for line in data.splitlines()]
    need(len(pairs) == len(names) and set(dict(pairs)) == set(names), "PROPERTIES")
    return dict(pairs)


def absence(path: Path) -> bool:
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    return False


def sync(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def new_dir(path: Path, mode: int = 0o700) -> None:
    e.directory(path.parent)
    path.mkdir(mode=mode)
    path.chmod(mode)
    e.directory(path)
    sync(path.parent)


def create(path: Path, raw: bytes, mode: int = 0o600) -> None:
    e.directory(path.parent)
    with path.open("xb") as out:
        out.write(raw)
        out.flush()
        os.fchmod(out.fileno(), mode)
        os.fsync(out.fileno())
    sync(path.parent)
    need(e.read(path, len(raw)) == raw and stat.S_IMODE(path.stat().st_mode) == mode, "READBACK")


def vendor() -> tuple[dict, str]:
    """Validate distribution-owned module data, omitting caches and unrelated site files."""
    files = {}
    total = 0
    for package in PACKAGES:
        top = package if package != "six" else "six.py"
        meta = Path("/var/lib/dpkg/info") / ("python3-" + package + ".md5sums")
        found = False
        for row in e.read(meta, 4 * 1024**2).decode().splitlines():
            md5, name = row.split(None, 1)
            path = Path("/") / name
            if not path.is_relative_to(SITE / top):
                continue
            need(".." not in path.parts and "__pycache__" not in path.parts and
                 path.suffix.lower() not in {".pyc", ".pyo", ".pth"}, "VENDOR_PATH")
            raw = e.read(path, 32 * 1024**2)
            total += len(raw)
            rel = path.relative_to(SITE).as_posix()
            need(hashlib.md5(raw, usedforsecurity=False).hexdigest() == md5
                 and len(files) < 20000 and total <= 256 * 1024**2 and rel not in files,
                 "VENDOR_DISTRIBUTION")
            files[rel] = digest(raw)
            found = True
        need(found, "VENDOR_MISSING")
    return files, digest(encode(files))


def observed() -> tuple:
    """Measure immutable B1 configuration, current source, and previous route restrictions."""
    read = lambda f: e.read(f, 1024**2)
    marker = json.loads(read(OLD / "capture.entered"))
    need(marker["run"] == "d00f37964a464153aa98007f067dc009", "PILOT")
    matches = [read(f) for f in OLD.glob("inputs-*/online-v2.json")]
    original, = [raw for raw in matches if digest(raw) == marker["config_sha256"]]
    cfg = json.loads(original)
    gate, online = cfg["recovery_gate"], cfg["online"]
    need(socket.gethostname() == cfg["target_host"] and
         digest(Path("/etc/machine-id").read_bytes().strip()) == online["machine_sha256"] and
         digest(Path("/proc/sys/kernel/random/boot_id").read_bytes().strip()) == online["boot_sha256"],
         "HOST")
    py = digest(e.read(Path(sys.executable).resolve(strict=True), 32 * 1024**2))
    need(py == gate["python_sha256"] == PYTHON and digest(e.read(Path(CTL), 32 * 1024**2))
         == gate["systemctl_sha256"], "EXECUTABLE")
    baseline = read(GEN / "source-baseline.json")
    services = json.loads(baseline)["services"]
    for key, unit in (("app", "atstudio.service"), ("db", "atstudio-db.service")):
        ref = services[key]
        need(ref["unit"] == unit and properties(unit, "ActiveState", "MainPID", "InvocationID")
             == dict(ActiveState="active", MainPID=str(ref["pid"]), InvocationID=ref["invocation_id"]),
             "SERVICES")
    daily = read(UNITS / DAILY)
    need(digest(daily) == json.loads(read(GEN / "unit-pins.json"))[DAILY]
         and properties(DAILY, "ActiveState", "DropInPaths", "NeedDaemonReload")
         == dict(ActiveState="inactive", DropInPaths="", NeedDaemonReload="no"), "DAILY")
    scope, = [row.split("=", 1)[1] for row in daily.decode().splitlines()
              if row.startswith("IPAddressAllow=")]
    dns = tuple(sorted(line.split()[1] for line in Path("/etc/resolv.conf").read_text().splitlines()
                       if line.startswith("nameserver ")))
    ips = tuple(sorted({x[4][0] for x in socket.getaddrinfo("kridc.object.iwinv.kr", 443)}))
    source = p.Source(services["app"]["pid"], services["db"]["pid"], cfg["state_dir"],
                      online["bridge_dir"], cfg["lock_file"], dns, ips,
                      tuple(cfg[k] for k in ("aws_credentials_file", "password_file",
                                             "mysql_defaults_file")))
    source.validate()
    files, deps = vendor()
    binding = p.Binding(py, deps, p.ADAPTER, p.ENTRY)
    units = p.render(source, binding)
    need(("IPAddressAllow=" + scope) in units[p.WORKER].decode().splitlines(), "EGRESS")
    report = dict(python_sha256=py, dependencies_sha256=deps, files=len(files),
                  unit_sha256=digest(units[p.WORKER]), cache_unit_sha256=digest(units[p.CACHE]),
                  config_sha256=digest(original), baseline_sha256=digest(baseline))
    report["review_sha256"] = digest(encode(report))
    return source, binding, units, report, files


def destinations(binding: object) -> tuple:
    return (e.LIB / "b1-owner" / p.ENTRY, a.ROOT, e.LIB / "b1-deps" / binding.dependencies)


def fresh(binding: object) -> None:
    paths = (BASE, AUTH.parent, e.APPROVAL.parent, *destinations(binding),
             Path("/run/atstudio-b1-final-worker"), Path("/run/atstudio-b1-final-cache"))
    need(all(absence(path) for path in paths), "OCCUPIED")
    for name in (p.WORKER, p.CACHE):
        need(absence(UNITS / name) and
             properties(name, "LoadState", "ActiveState", "DropInPaths", "TriggeredBy") ==
             dict(LoadState="not-found", ActiveState="inactive", DropInPaths="", TriggeredBy=""),
             "UNIT_OCCUPIED")


def provision(binding: object, units: dict, files: dict) -> None:
    """Only create new objects. Preserve every partial deployment on interruption."""
    new_dir(BASE)
    for name in RUNTIME:
        new_dir(BASE / name)
    owner, root, deps = destinations(binding)
    for folder in (owner, root, deps):
        if absence(folder.parent):
            new_dir(folder.parent, 0o755)
        new_dir(folder, 0o755)
    for dest, data in ((owner, owners), (root, archive)):
        for name, raw in data.items():
            create(dest / name, raw, 0o755 if name == "online_capture.py" else 0o644)
    dirs = {deps}
    for name, pin in files.items():
        raw = e.read(SITE / name, 32 * 1024**2)
        need(digest(raw) == pin, "VENDOR_DRIFT")
        dest = deps / name
        for parent in reversed(dest.parents):
            if parent.is_relative_to(deps) and parent not in dirs:
                new_dir(parent, 0o755)
                dirs.add(parent)
        create(dest, raw, 0o644)
    check_code(binding)
    for name, raw in units.items():
        create(UNITS / name, raw, 0o644)
    command("/usr/bin/systemd-analyze", "verify", *(str(UNITS / name) for name in units))
    command(CTL, "daemon-reload")


def check_code(binding: object) -> None:
    owner, root, deps = destinations(binding)
    e.packages(deps, binding.dependencies)
    a.checked_tree(root)
    for name, raw in owners.items():
        need(e.read(owner / name, 65536) == raw, "ENTRY")
    need({x.name for x in owner.iterdir()} == set(owners), "ENTRY_SET")
    sys.path.append(str(deps))
    import boto3
    from botocore import UNSIGNED
    from botocore.config import Config
    from botocore.exceptions import ClientError
    need(callable(boto3.client) and UNSIGNED is not None and callable(Config)
         and issubclass(ClientError, Exception), "VENDOR_IMPORT")


def check_units(source: object, binding: object, report: dict) -> None:
    observed_units = {}
    for name in (p.WORKER, p.CACHE):
        observed_units[name] = e.read(UNITS / name, 65536)
        expected = dict(LoadState="loaded", ActiveState="inactive", NeedDaemonReload="no",
                        DropInPaths="", FragmentPath=str(UNITS / name), TriggeredBy="",
                        Restart="no", NoNewPrivileges="yes", KillMode="control-group",
                        ProtectControlGroups="yes", Delegate="no", MemorySwapMax="0")
        need(properties(name, *expected) == expected, "UNIT_DRIFT")
    approved = {p.WORKER: report["unit_sha256"], p.CACHE: report["cache_unit_sha256"]}
    p.reconcile(source, binding, p.Binding(report["python_sha256"], report["dependencies_sha256"],
                                          p.ADAPTER, p.ENTRY), observed_units, approved)
    props = properties(p.WORKER, "IPAddressAllow", "IPAddressDeny", "RuntimeMaxUSec")
    allowed, = [line.split("=")[1].split() for line in observed_units[p.WORKER].decode().splitlines()
                if line.startswith("IPAddressAllow=")]
    need(set(props["IPAddressAllow"].split()) == set(allowed)
         and set(props["IPAddressDeny"].split()) == {"0.0.0.0/0", "::/0"}
         and props["RuntimeMaxUSec"] in {"30min", "1800s"}, "EFFECTIVE_EGRESS")


def prestart(pin: str, report: dict) -> None:
    """Check the authorized inputs without taking a backup or creating an attempt."""
    need(absence(CLAIM) and absence(BASE / "attempt") and absence(e.APPROVAL.parent), "CONSUMED")
    job = a.load(a.ROOT, a.WORKER)
    auth = job.record(AUTH, pin)
    job.policy.authorize(auth, time.time())
    need(auth["approval_ref"] == SCOPE and auth["custody_sha256"] == a.MANIFEST_SHA and
         all(auth[k] == report[k] for k in ("unit_sha256", "cache_unit_sha256",
                                              "config_sha256", "baseline_sha256")), "INPUT_DRIFT")
    ids = job.record(AUTH.parent / "historical.json", auth["historical_sha256"])
    need(len(ids) == 14 and ids == sorted(ids)
         and digest(e.read(AUTH.parent / "terms.md", 1024**2)) == auth["terms_sha256"], "TERMS")
    job.policy.inventory(ids, ids)
    config = job.prepare_config(auth, ids)
    job.live.daily_services(config, str(job.observe.JAR))
    now = time.time()
    job.policy.authorize(auth, now)
    need(job.timestamp(auth["not_after"]) - now >= 1725, "WINDOW")


def dispatch(pin: str, review: str) -> dict:
    """Retain a durable claim before exposing the approved digest or contacting PID 1."""
    create(CLAIM, encode(dict(authority_sha256=pin, review_sha256=review)))
    new_dir(e.APPROVAL.parent)
    create(e.APPROVAL, pin.encode(), 0o400)
    need(e.read(e.APPROVAL, 64, private=True) == pin.encode(), "PIN")
    command(CTL, "start", "--no-block", p.WORKER)
    return dict(status="REQUESTED_RECONCILE")


def status() -> dict:
    result = dict(status="RECONCILE", requested=not absence(CLAIM),
                  attempt=not absence(BASE / "attempt"), pin_present=not absence(e.APPROVAL))
    for key, unit in (("worker", p.WORKER), ("cache", p.CACHE)):
        row = properties(unit, "LoadState", "ActiveState", "Result", "MainPID", "ControlPID")
        need(row["LoadState"] == "loaded" and row["ActiveState"] in
             {"inactive", "active", "activating", "deactivating", "failed"}, "STATE")
        result[key] = dict(state=row["ActiveState"], successful=row["Result"] == "success",
                           idle=row["MainPID"] == row["ControlPID"] == "0")
    result["handoff_present"] = all(not absence(BASE / "attempt" / name)
                                    for name in ("storage-baseline.json", "b1-pins.json"))
    return result


def seal(pin: str, review: str) -> dict:
    """Withdraw the temporary activation pin after verified inactive completion only."""
    row = status()
    need(row["handoff_present"] and row["attempt"] and row["requested"] and
         all(row[k] == dict(state="inactive", successful=True, idle=True)
             for k in ("worker", "cache")), "UNRESOLVED")
    need(e.read(CLAIM, 1024) == encode(dict(authority_sha256=pin, review_sha256=review)) and
         digest(e.read(AUTH, 65536)) == pin and
         e.read(e.APPROVAL, 64, private=True) == pin.encode(), "PIN")
    e.APPROVAL.unlink()
    sync(e.APPROVAL.parent)
    need(absence(e.APPROVAL), "PIN_REMAINS")
    return dict(status="PIN_WITHDRAWN_REVIEW_REQUIRED")


def run(args: list[str]) -> dict:
    need(args and len(args) == {"probe": 1, "provision": 2, "start": 3, "status": 1,
                                "seal": 3}.get(args[0]), "ARGUMENTS")
    action = args[0]
    for value in args[1:]:
        e.pin(value)
    if action == "status":
        return status()
    if action == "seal":
        return seal(args[2], args[1])
    if action != "probe":
        local = datetime.now(timezone(timedelta(hours=9)))
        need(local.hour >= 4 or local.hour * 60 + local.minute < 85, "QUIET_WINDOW")
    source, binding, units, report, files = observed()
    if action != "start":
        fresh(binding)
    if action == "probe":
        return dict(status="REVIEW_REQUIRED", **report)
    need(args[1] == report["review_sha256"], "REVIEW")
    if action == "provision":
        provision(binding, units, files)
        check_units(source, binding, report)
        return dict(status="STAGED_INACTIVE", **report)
    check_code(binding)
    check_units(source, binding, report)
    prestart(args[2], report)
    return dispatch(args[2], args[1])


def timeout(signum: int, frame: object) -> None:
    raise Hold("TIMEOUT_RECONCILE")


if __name__ == "__main__":
    try:
        need(sys.platform == "linux" and sys.version_info[:2] == (3, 12)
             and os.geteuid() == 0 and sys.flags.isolated and sys.flags.no_site
             and sys.dont_write_bytecode and not sys.flags.optimize and sys.pycache_prefix is None
             and Path(sys.executable).resolve() == Path("/usr/bin/python3.12"), "NATIVE")
        os.umask(0o077)
        signal.signal(signal.SIGALRM, timeout)
        signal.alarm(120)
        sys.path[:] = ["/usr/lib/python3.12", "/usr/lib/python3.12/lib-dynload"]
        p, a, e, owners, archive = unpack()
        need(digest(e.read(Path("/usr/bin/python3.12"), 32 * 1024**2)) == PYTHON, "PYTHON")
        print(encode(run(sys.argv[1:])).decode())
    except (Exception, SystemExit) as exc:
        tb = exc.__traceback__
        while tb.tb_next and tb.tb_next.tb_frame.f_globals is globals():
            tb = tb.tb_next
        print(encode(dict(status="HOLD", reason=str(exc) if type(exc) is Hold else "CHECK",
                          line=tb.tb_lineno)).decode())
        raise SystemExit(2)
