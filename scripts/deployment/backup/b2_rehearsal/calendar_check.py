"""Preview seven synthetic WI031 dates offline. Never install or arm a schedule."""
import argparse
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Any
from zipfile import ZipFile

SCRIPT = Path(__file__).resolve()
BACKUP = SCRIPT.parents[1]
ARCHIVE = BACKUP.parents[2] / "build/WI-20261212-ATS-031/b2-daily.zip"
ZIP_SHA = "4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b"
CUSTODY_SHA = "280c5c0e14b523f6ad3a140b0d5467339ff3a6374479a22b2c1bea25a4e33eb1"
KST = timezone(timedelta(hours=9))
MAX_PREVIEW = 64 * 1024
WORKER = "atstudio-b2-daily-backup.service"
CACHE = "atstudio-b2-daily-cache.service"
TIMER = "atstudio-b2-daily-backup.timer"
ARM = "ConditionPathExists=/etc/atstudio/backup-b2-daily/armed.json"
SPOOL = "/var/lib/atstudio-daily-receipts"


def _require(ok: bool, code: str) -> None:
    if not ok:
        raise ValueError(code)


def _first(value: str) -> date:
    _require(type(value) is str, "FIRST_DAY")
    day = date.fromisoformat(value)
    _require(day.isoformat() == value and date(2026, 12, 13) <= day <= date.max - timedelta(days=6),
             "FIRST_DAY")
    return day


def _capsule(path: Path) -> bytes:
    _require(path.is_file() and not path.is_symlink(), "MISSING_WI031")
    with path.open("rb") as stream:
        raw = stream.read(377_926 + 1)
    _require(len(raw) == 377_926 and sha256(raw).hexdigest() == ZIP_SHA, "WI031_ARCHIVE")
    with ZipFile(io.BytesIO(raw)) as archive:
        custody = archive.read("custody.json")
        _require(sha256(custody).hexdigest() == CUSTODY_SHA, "WI031_CUSTODY")
        pins = json.loads(custody)
        _require(len(pins) == 21 and archive.namelist() == sorted([*pins, "custody.json"])
                 and all(sha256(archive.read(name)).hexdigest() == pin for name, pin in pins.items()),
                 "WI031_CONTENTS")
    return raw


def _proxy(report: dict, policy: str, names: list[str]) -> list[dict]:
    """Require one protected location and matching spool file for each PC request."""
    prefix = "/.well-known/atstudio-backup-pilot/" + policy + "/"
    routes = [prefix + name for name in names]
    aliases = [f"{SPOOL}/{policy}/{name}" for name in names]
    pairs = [dict(route=route, alias=alias) for route, alias in zip(routes, aliases, strict=True)]
    expected = []
    for item in pairs:
        expected.extend([
            f"location = {item['route']} {{", "limit_except GET { deny all; }",
            "satisfy all;", "allow __PINNED_MONITOR_IPV4__;", "deny all;",
            'auth_basic "ATStudio backup monitor";',
            f"auth_basic_user_file {SPOOL}/{policy}.passwd;",
            'add_header Cache-Control "private, no-store" always;',
            "default_type application/octet-stream;", f"alias {item['alias']};", "}"])
    _require(len(pairs) == 8 and report["routes"] == routes and
             [line.strip() for line in report["nginx_draft"].splitlines()] == expected, "PROXY_BINDING")
    return pairs


def _render(first: date, capsule: Path) -> dict[str, Any]:
    """Only invoked in a disposable interpreter with an authenticated ZIP copy."""
    sys.path.insert(0, str(capsule))
    import b2_checks as checks
    import b2_observe as observe
    import b2_receipt as receipt
    import b2_units as units
    import daily_receipt as legacy
    import online_scheduled_dispatch as schedule

    sys.path.append(str(BACKUP / "successor"))
    import plan

    for module in (checks, observe, receipt, units, legacy, schedule, plan.online):
        _require(Path(module.__file__).parent == capsule, "CAPSULE_ORIGIN")
    _require(plan.schedule is schedule and plan.online.DAILY_COST_MODEL == checks.MODEL
             and observe.B2_MODE == plan.B2_MODE and observe.JAR_SHA == plan.JAR, "B2_MODEL")
    _require(plan.SCHEMA_SHA == observe.SCHEMA_SHA and plan.tables() == observe.B2_TABLES,
             "B2_SCHEMA")
    # The old planner budgets 64 MiB for SQL. Adapt the isolated child only.
    limits = dict(checks.MAXIMUMS, seconds=1800)
    _require(limits["dump_bytes"] == 16 * 2**20 and
             plan.encoded(plan.LIMITS) == plan.encoded(dict(limits, dump_bytes=64 * 2**20)),
             "B2_LIMITS")
    plan.LIMITS = limits
    rendered = units.render({"online": {"bridge_dir": "/synthetic/b2/bridge"}},
                            {"app": {"pid": 41001}, "db": {"pid": 41002}},
                            first, ["192.0.2.1/32"])
    _require(set(rendered) == {WORKER, CACHE, TIMER}
             and all(raw.decode().splitlines()[:2] == ["[Unit]", ARM] for raw in rendered.values()),
             "B2_UNITS")

    class B2Plan(plan.Plan):
        def timer(self) -> str:
            return rendered[TIMER].decode("ascii")

    calendar = B2Plan(first)
    report = calendar.report()
    days = [first + timedelta(days=i) for i in range(7)]
    policy = "ats-pilot-" + first.strftime("%Y%m%d")
    spool = f"{SPOOL}/{policy}"
    _require(calendar.name == policy and receipt.SPOOL_ROOT.as_posix() == SPOOL
             and spool in rendered[WORKER].decode().split()
             and report["probe"] == f"ATSMON2 {policy}\n", "B2_SPOOL")
    _require(report["timer_draft"].splitlines() == [
        "[Unit]", ARM, "[Timer]", "Unit=" + WORKER, "Persistent=false", "AccuracySec=1s",
        *[f"OnCalendar={day} 03:00:00 Asia/Seoul" for day in days]], "B2_TIMER")

    # Rebind only a private copy of the previous PC receipt calendar in this child.
    pc = importlib.util.module_from_spec(legacy.__spec__)
    legacy.__spec__.loader.exec_module(pc)
    pc.FIRST, pc.POLICY, pc.DAYS = first, policy, tuple(days)
    task = report["windows_draft"]
    _require(task["start"] == f"{first}T03:35:00+09:00" and task["enabled"] is False
             and task["interval"] == "PT5M" and task["wake"] is False and plan.GRACE == 300
             and task["private_folder"] == "daily-monitor-" + first.strftime("%Y%m%d"), "PC_TASK")
    names = ["probe", *(f"{day}.json" for day in days)]
    routes = _proxy(report, policy, names)
    model = schedule.make_daily_policy(policy, str(first), {"cost_model": checks.MODEL, "online": {}}, {})
    _require(model["budget"] == report["budget"] == dict(max_attempts=7, per_attempt_bytes=12_000_000_000)
             and model["start_grace_seconds"] == report["start_grace_seconds"] == 60, "B2_BUDGET")

    for day, row in zip(days, report["dates"], strict=True):
        start = datetime.combine(day, time(3), KST)
        run, since, end = schedule.window(model, start.timestamp())
        witness = since - 9 * 60
        observe.witness_issued(str(day), observe.stamp(witness))
        _require(row["day"] == str(day) and row["sequence"] == pc.DAYS.index(day) + 1
                 and row["start"] == start.isoformat() and row["run_id"] == run == pc.run_id(day)
                 and pc.window(day) == (since, since + 1800) == calendar.window(day)
                 and end == since + 1740 and calendar.due(day) == since + 2100
                 and (row["dispatch_before"], row["publish_by"], row["check_from"])
                 == ("03:29", "03:30", "03:35"), "KST_WINDOW")
        row.update(witness_from="02:51", witness_before="03:00", start_before="03:01",
                   receipt=f"{day}.json")
    return dict(status="SYNTHETIC_ONLY", armed=False, installed=False, timezone="Asia/Seoul",
                runnable_timer=False, pc_enrollment_created=False, historical_pc_direct_use=False,
                requires_new_pc_adapter=True, requires_new_alert_approval=True,
                first_day=str(first), policy_id=policy, archive_sha256=ZIP_SHA, custody_sha256=CUSTODY_SHA,
                schema_sha256=observe.SCHEMA_SHA, tables=len(observe.B2_TABLES), limits=plan.LIMITS,
                budget=model["budget"], dates=report["dates"], timer_draft=report["timer_draft"],
                synthetic_unit_sha256={name: plan.digest(raw) for name, raw in rendered.items()},
                windows_draft=task, probe=report["probe"], proxy=routes, nginx_draft=report["nginx_draft"])


def _child(first: date) -> dict:
    raw = _capsule(ARCHIVE)
    with TemporaryDirectory(prefix="ats-wi033-") as temp:
        capsule = Path(temp) / "b2-daily.zip"
        capsule.write_bytes(raw)
        return _render(first, capsule)


def preview(first: str) -> dict[str, Any]:
    """Keep packaged flat imports and the successor planner out of the caller."""
    _first(first)
    result = subprocess.run([sys.executable, "-I", "-S", "-B", str(SCRIPT), "--first", first],
                            capture_output=True, stdin=subprocess.DEVNULL, timeout=15)
    _require(result.returncode == 0 and len(result.stdout) <= MAX_PREVIEW, "CALENDAR_HOLD")
    return json.loads(result.stdout)


def _compare(report: dict, expected: dict) -> None:
    _require(json.dumps(report, sort_keys=True, allow_nan=False)
             == json.dumps(expected, sort_keys=True, allow_nan=False), "PREVIEW_DRIFT")


def verify(report: dict, first: str) -> None:
    """The independently supplied date must match the entire regenerated preview."""
    _compare(report, preview(first))


def _unique(items: list[tuple[str, Any]]) -> dict:
    _require(len(dict(items)) == len(items), "DUPLICATE_KEY")
    return dict(items)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--first", required=True, help="Synthetic first KST date, YYYY-MM-DD")
    parser.add_argument("--check", type=Path, help="Compare an existing local preview JSON")
    args = parser.parse_args()
    try:
        first = _first(args.first)
        if (__name__ == "__main__" and sys.flags.isolated and sys.flags.no_site
                and sys.dont_write_bytecode):
            report = _child(first)
        else:
            report = preview(args.first)
        if args.check is None:
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            path = args.check
            _require(not path.drive.startswith("\\\\") and not path.is_symlink()
                     and path.is_file() and path.suffix == ".json", "PREVIEW_FILE")
            with path.open("rb") as stream:
                raw = stream.read(MAX_PREVIEW + 1)
            _require(len(raw) <= MAX_PREVIEW, "PREVIEW_SIZE")
            _compare(json.loads(raw, object_pairs_hook=_unique), report)
            print("SYNTHETIC_CALENDAR_MATCH")
        return 0
    except Exception:
        print("CALENDAR_HOLD", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
