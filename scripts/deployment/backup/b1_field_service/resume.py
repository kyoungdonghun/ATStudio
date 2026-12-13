"""Emit the single successor for the exact WI036/03 interruption after dependency copy."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[3] / "build/WI-20261213-ATS-036/03/host.py"
PIN = "b5c2b077ad599010936c1986d4159cba63d6ba247cdab252c7a2942ed0fef085"
RECOVERY = '''
ADDITIONS = ("certifi", "chardet", "idna", "requests")
VENDOR_PIN = "6f821c529982bad456c107d0656750eb638e70d0b5aa92d987b8b151cb944cfd"


def exact_dir(path: Path, mode: int) -> None:
    e.directory(path)
    need(stat.S_IMODE(path.stat().st_mode) == mode and path.stat().st_gid == 0, "MODE")


def partial(old: object, current: object) -> None:
    """Require exactly the base, empty runtime directories, two trees and first vendor."""
    exact_dir(BASE, 0o700)
    need({x.name for x in BASE.iterdir()} == set(RUNTIME), "BASE")
    for name in RUNTIME:
        exact_dir(BASE / name, 0o700)
        need(not any((BASE / name).iterdir()), "RUNTIME")
    owner, root, previous = destinations(old)
    for folder in (owner, root, previous):
        exact_dir(folder, 0o755)
    a.checked_tree(root)
    e.packages(previous, old.dependencies)
    need({f.name for f in owner.iterdir()} == set(owners), "OWNER")
    for name, raw in owners.items():
        need(e.read(owner / name, 65536) == raw and
             stat.S_IMODE((owner / name).stat().st_mode) == 0o644, "ENTRY")
    paths = (AUTH.parent, e.APPROVAL.parent, destinations(current)[2],
             Path("/run/atstudio-b1-final-worker"), Path("/run/atstudio-b1-final-cache"))
    need(all(absence(path) for path in paths), "OCCUPIED")
    for name in (p.WORKER, p.CACHE):
        need(absence(UNITS / name) and
             properties(name, "LoadState", "ActiveState", "DropInPaths", "TriggeredBy") ==
             dict(LoadState="not-found", ActiveState="inactive", DropInPaths="", TriggeredBy=""),
             "UNIT_OCCUPIED")


def amended(source: object, old: object, prior: dict, files: dict) -> tuple:
    extra, _ = vendor(ADDITIONS)
    need(len(files) == 1857 and not files.keys() & extra.keys()
         and digest(encode(files)) == old.dependencies, "PRIOR_DEPENDENCIES")
    combined = {**files, **extra}
    need(len(combined) == 1939 and digest(encode(combined)) == VENDOR_PIN
         and old.dependencies != VENDOR_PIN, "VENDOR_SET")
    binding = p.Binding(old.python, VENDOR_PIN, p.ADAPTER, p.ENTRY)
    units = p.render(source, binding)
    report = dict(prior, dependencies_sha256=VENDOR_PIN, files=len(combined),
                  unit_sha256=digest(units[p.WORKER]), cache_unit_sha256=digest(units[p.CACHE]))
    report.pop("review_sha256")
    report["review_sha256"] = digest(encode(report))
    return binding, units, report, combined


def finish_stage(binding: object, units: dict, files: dict) -> None:
    deps = destinations(binding)[2]
    new_dir(deps, 0o755)
'''
RUN = '''
def run(args: list[str]) -> dict:
    need(args and len(args) == {"reconcile": 2, "continue": 3, "start": 3, "status": 1,
                                "seal": 3}.get(args[0]), "ARGUMENTS")
    action = args[0]
    for value in args[1:]:
        e.pin(value)
    if action == "status":
        return status()
    if action == "seal":
        return seal(args[2], args[1])
    if action != "reconcile":
        local = datetime.now(timezone(timedelta(hours=9)))
        need(local.hour >= 4 or local.hour * 60 + local.minute < 85, "QUIET_WINDOW")
    source, old, _, prior, files = observed()
    if action != "start":
        need(args[1] == prior["review_sha256"], "PRIOR_REVIEW")
    binding, units, report, combined = amended(source, old, prior, files)
    if action != "start":
        partial(old, binding)
        if action == "reconcile":
            return dict(status="REVIEW_REQUIRED", **report)
        need(args[2] == report["review_sha256"], "REVIEW")
        finish_stage(binding, units, combined)
        check_units(source, binding, report)
        return dict(status="STAGED_INACTIVE", **report)
    need(args[1] == report["review_sha256"], "REVIEW")
    check_code(binding)
    check_units(source, binding, report)
    prestart(args[2], report)
    return dispatch(args[2], args[1])


'''


def render() -> bytes:
    raw = OLD.read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("ORIGINAL")
    source = raw.decode()
    source = source.replace("def vendor()", "def vendor(packages: tuple = PACKAGES)")
    source = source.replace("for package in PACKAGES:", "for package in packages:")
    source = source[:source.index("def fresh(")] + RECOVERY + source[source.index("    dirs = {deps}"):]
    source = source[:source.index("def run(args:")] + RUN + source[source.index("def timeout("):]
    compiled = {"__name__": "offline_resume"}
    exec(compile(source, "resume", "exec"), compiled)
    compiled["unpack"]()
    if "provision" in compiled or "fresh" in compiled:
        raise ValueError("UNEXPECTED_ACTION")
    return source.encode()


if __name__ == "__main__":
    if len(sys.argv) != 1 or not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit(2)
    sys.stdout.buffer.write(render())
