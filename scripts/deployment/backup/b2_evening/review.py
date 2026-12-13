"""Reproduce the unarmed WI047 revision from the pinned WI041 release."""

import datetime as dt
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import stat
import sys
from types import ModuleType
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
PRIOR = BUILD / "WI-20261212-ATS-041"
ROOT = BUILD / "WI-20261212-ATS-047"
OUT = ROOT / "03"
WORKER = PRIOR / "b2-daily.zip"
SIGNER = PRIOR / "b2-witness.zip"
CHECK = PRIOR / "evening_host_check.py"
BUILDER = HERE / "package.py"
PINS = {
    WORKER: "4ef1e795b42f3cd3004352f4b7f3ccee143056e779c3f35e1a2cc93b55c72021",
    SIGNER: "8d8dc13a4344a523ba4e9510fc93c4b71ff36b7bba2d96c2a4c31d80bb841662",
    CHECK: "5dd1d0707102417f4d81f042f2d27a8e75a9e8e07347c16afa3ccdf268ddabd3",
    BUILDER: "9404ec1de4f7a22d70beeae0bfc620eb07ecb4c19e7ed84349965c68033fb1c7",
}


def pinned(path: Path) -> bytes:
    """Read each original once before parsing or running any of its code."""
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("SOURCE_TYPE")
    data = path.read_bytes()
    if sha256(data).hexdigest() != PINS[path]:
        raise ValueError("SOURCE_DRIFT")
    return data


def original() -> ModuleType:
    module = ModuleType("wi041")
    module.__file__ = str(BUILDER)
    exec(compile(pinned(BUILDER), str(BUILDER), "exec"), module.__dict__)
    return module


def modules(path: Path, count: int) -> dict[str, str]:
    with ZipFile(BytesIO(pinned(path))) as archive:
        pins = json.loads(archive.read("custody.json"))
        if (len(pins) != count or archive.namelist() != sorted([*pins, "custody.json"])
                or any(sha256(archive.read(k)).hexdigest() != v for k, v in pins.items())):
            raise ValueError("CUSTODY_DRIFT")
        return {k: archive.read(k).decode() for k in pins}


def check_reference(ref: str, latest: dt.date) -> None:
    """Validate the reference only. Independent custody and approval are still required."""
    import re
    from backup_protocol import require

    match = re.fullmatch(r"REQ-([0-9]{8})-ATS-([0-9]{3})/WI-([0-9]{8})-ATS-([0-9]{3})", ref)
    require(match and int(match[2]) and int(match[4]), "B2_NEW_DATED_APPROVAL")
    try:
        request = dt.date.fromisoformat(match[1])
        work = dt.date.fromisoformat(match[3])
    except ValueError:
        require(False, "B2_NEW_DATED_APPROVAL")
    require(dt.date(2026, 12, 13) <= request <= work <= latest, "B2_NEW_DATED_APPROVAL")


def keep_owner(base: ModuleType, files: dict[str, str]) -> None:
    """Reuse the guard and operations locks from initial admission to publication."""
    files["b2_job.py"] = base.once(files["b2_job.py"], {
        "def begin(config, policy, day, run, inv):": "def begin(config, policy, day, run, inv, owner):",
        "    with outer.gate(config) as owner:": "    with outer.gate(config, owner) as owner:",
        "    folder, baseline = begin(config, policy, day, run, inv)":
        '''    with outer.gate(config) as owner:
        run_owned(config, policy, inv, started, day, run, start, end, owner)


def run_owned(config, policy, inv, started, day, run, start, end, owner):
    folder, baseline = begin(config, policy, day, run, inv, owner)''',
        '''    with rt.operations_lock(Path(config["lock_file"])) as held:
        launch_clock()
        listing, observation = observe(config, folder, baseline, held)''':
        '''    lock = outer.require_owner(owner, config)["operations"]
    launch_clock()
    listing, observation = observe(config, folder, baseline, (lock["device"], lock["inode"]))
    outer.require_owner(owner, config)''',
        '''    for name, value in rows.items():''':
        '''    context = outer.require_owner(owner, config)
    candidate = rows["online-v2.json"]
    require(context["attempt"] is None and
            online.config_subject(candidate) == online.config_subject(config) == policy["config_subject_sha256"]
            and set(candidate["online"]["proofs"]) == {"target", "repository_acl", "recovery_access", "cost"},
            "B2_CONFIG_DRIFT")
    context["config"] = digest(encoded(candidate))
    outer.require_owner(owner, candidate)
    for name, value in rows.items():''',
        "launch_clock=launch_clock, clock=time.time)": "owner=owner, launch_clock=launch_clock, clock=time.time)",
        "            receipt.export(c, policy, day)": "            receipt.export(c, policy, day, owner)",
        "    receipt.export(c, policy, day)": "    receipt.export(c, policy, day, owner)",
    })
    files["online_scheduled_dispatch.py"] = base.once(files["online_scheduled_dispatch.py"], {
        "*, launch_clock, clock=time.time):": "*, owner, launch_clock, clock=time.time):",
        '''    with outer.gate(config) as owner:
        outer.pins(config)
        outer.scan(config, owner)
        def execute():''':
        '''    outer.require_owner(owner, config)
    with outer.gate(config, owner) as owner:
        outer.pins(config)
        outer.scan(config, owner)
        def execute():''',
    })
    files["b2_receipt.py"] = base.once(files["b2_receipt.py"], {
        "def _check(config, policy, day, publish):": "def _check(config, policy, day, publish, owner=None):",
        '                    require(_read(outer.state_path(config)) == raw, "TIP_CHANGED")':
        '''                    require(_read(outer.state_path(config)) == raw, "TIP_CHANGED")
                outer.require_owner(owner, config)''',
        "def export(config, policy, day):": "def export(config, policy, day, owner):",
        "    _check(config, policy, day, True)": '''    outer.require_owner(owner, config)
    _check(config, policy, day, True, owner)
    outer.require_owner(owner, config)''',
    })


def artifacts(*, revision: int = 3) -> dict[str, bytes]:
    """Apply the same reference rule to both independent archives."""
    base = original()
    base.checked(PRIOR, directory=True)
    files = modules(WORKER, 22)
    signer = modules(SIGNER, 6)
    reference = base.select(Path(__file__).read_text(encoding="utf-8"), "check_reference")
    for package in (files, signer):
        package["b2_observe.py"] += "\n\n" + reference
    files["b2_checks.py"] = base.once(files["b2_checks.py"], {
        r'''    match = re.fullmatch(r"REQ-([0-9]{8})-ATS-([0-9]{3})/WI-([0-9]{8})-ATS-([0-9]{3})", a["approval_ref"])''':
        '    from b2_observe import check_reference',
        '''    require(match and MINIMUM <= first and first.isoformat() == a["first_day"]
            and MINIMUM - dt.timedelta(days=1) <= dt.datetime.strptime(match[1], "%Y%m%d").date()
            <= dt.datetime.strptime(match[3], "%Y%m%d").date() <= dt.datetime.fromtimestamp(issued, KST).date()
            and int(match[2]) > (9 if match[1] == "20261212" else 0)
            and int(match[4]) > (43 if match[3] == "20261212" else 0)''':
        '''    check_reference(a["approval_ref"], dt.datetime.fromtimestamp(issued, KST).date())
    require(MINIMUM <= first and first.isoformat() == a["first_day"]''',
    })
    files["b2_observe.py"] = base.once(files["b2_observe.py"], {
        '''    require(first <= dt.date.fromisoformat(day) < first + dt.timedelta(days=7), "B2_WITNESS_DATE")''':
        '''    check_reference(auth["approval_ref"], first)
    require(0 <= (dt.date.fromisoformat(day) - first).days < 7, "B2_WITNESS_DATE")''',
    })
    files["b2_job.py"] = base.once(files["b2_job.py"], {
        '''    with rt.operations_lock(Path(config["lock_file"])) as held:
        require(schedule.window(policy, time.time()) == (run, start, end)
                and time.monotonic() - started < 60, "B2_GRACE")''':
        '''    def launch_clock() -> float:
        observed = time.time()
        require(schedule.window(policy, observed) == (run, start, end)
                and 0 <= time.monotonic() - started < 60, "B2_GRACE")
        return observed

    with rt.operations_lock(Path(config["lock_file"])) as held:
        launch_clock()''',
        '''    now = time.time()
    require(schedule.window(policy, now) == (run, start, end) and time.monotonic() - started < 60, "B2_GRACE")''':
        '    now = launch_clock()',
        '''backend, time.time(), clock=time.time)''':
        '''backend, launch_clock(),
                    launch_clock=launch_clock, clock=time.time)''',
    })
    files["online_scheduled_dispatch.py"] = base.once(files["online_scheduled_dispatch.py"], {
        '*, clock=time.time):': '*, launch_clock, clock=time.time):',
        'validate_inputs(config, inner, policy, pins, clock())':
        'validate_inputs(config, inner, policy, pins, launch_clock())',
        'return _dispatch(root, config, inner, policy, pins, execute, clock())':
        'return _dispatch(root, config, inner, policy, pins, execute, launch_clock())',
    })
    if revision not in (1, 2, 3):
        raise ValueError("REVISION")
    if revision >= 2:
        files["online_scheduled_dispatch.py"] = base.once(files["online_scheduled_dispatch.py"], {
            'backend, clock, owner)': 'backend, clock, owner, launch_clock=launch_clock)',
        })
        files["live_service_capture.py"] = base.once(files["live_service_capture.py"], {
            'pins, backend, clock, owner=None):': 'pins, backend, clock, owner=None, *, launch_clock=None):',
            '''            outer.call_capture(config, owner)
            value = backend.capture()''':
            '''            daily = config.get("cost_model") == online.DAILY_COST_MODEL
            if daily:
                require(callable(launch_clock), "B2_GRACE")
                launch_clock()
            outer.call_capture(config, owner)
            if daily:
                launch_clock()
            value = backend.capture()''',
        })
    if revision == 3:
        keep_owner(base, files)
    signer["b2_witness.py"] = base.once(signer["b2_witness.py"], {
        '    date = local.date()': '''    observer.check_reference(policy["approval_ref"], first)
    date = local.date()''',
        'first <= date < first + dt.timedelta(days=7)': '0 <= (date-first).days < 7',
        '    observer.witness_issued(day, observer.stamp(time.time()))':
        '''    checked = time.time()
    require(checked >= now, "WITNESS_CLOCK")
    observer.witness_issued(day, observer.stamp(checked))''',
        '''            and bounded_read(saved, observer.LEDGER_MAX) == raw, "WITNESS_CHANGED")''':
        '''            and bounded_read(saved, observer.LEDGER_MAX) == raw
            and observer.sha(protected(pub)) == policy["witness_public_key_sha256"]
            and bounded_read(protected(ROOT/"policy.json"), 4096) == policy_raw, "WITNESS_CHANGED")
    completed = time.time()
    require(completed >= checked, "WITNESS_CLOCK")
    observer.witness_issued(day, observer.stamp(completed))''',
    })
    worker = base.pack(files)
    host = base.once(pinned(CHECK).decode(), {
        "Never arms WI041.": "Never arms WI047.",
        PINS[WORKER]: base.sha(worker),
        "ARCHIVE_SIZE = 385525": f"ARCHIVE_SIZE = {len(worker)}",
    })
    compile(host, CHECK.name, "exec")
    return {WORKER.name: worker, SIGNER.name: base.pack(signer), CHECK.name: host.encode()}


if __name__ == "__main__":
    builder = original()
    builder.checked(BUILD, directory=True)
    if len(sys.argv) == 1:
        ROOT.mkdir(exist_ok=True)
    builder.checked(ROOT, directory=True)
    builder.OUT = OUT
    builder.artifacts = artifacts
    builder.main()
