"""Reproduce the unarmed 23:00 KST worker, independent signer and read-only preflight."""
import ast
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import stat
import sys
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
OUT = BUILD / "WI-20261212-ATS-041"
WORKER = BUILD / "WI-20261212-ATS-036/b2-daily.zip"
PREFLIGHT = BUILD / "WI-20261212-ATS-037/host_check.py"
SIGNER = HERE.parent / "b2_native/b2_witness.py"
PINS = {
    WORKER: "4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4",
    PREFLIGHT: "37f60abf7d6ceb877441816737280d3cc36a9b627abdab355855fe720edb963d",
    SIGNER: "37a3d9f1548729c6470ea42c91ed47aa62d29d6982997b9d17d1c0afdf4d052b",
}
CUSTODY = "f6f1542f269ccf14e00734505c74940b92f98269f24f288fbe2b53b39107078c"


def sha(data: bytes) -> str:
    return sha256(data).hexdigest()


def checked(path: Path, directory: bool = False) -> None:
    info = path.lstat()
    if (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISDIR(info.st_mode) if directory else
                    stat.S_ISREG(info.st_mode) and info.st_nlink == 1)):
        raise ValueError("UNSAFE_PATH")


def pinned(path: Path) -> bytes:
    checked(path.parent, directory=True)
    checked(path)
    data = path.read_bytes()
    if sha(data) != PINS[path]:
        raise ValueError("INPUT_DRIFT")
    return data


def once(body: str, changes: dict[str, str]) -> str:
    for old, new in changes.items():
        if body.count(old) != 1:
            raise ValueError("SOURCE_ANCHOR")
        body = body.replace(old, new)
    return body


def evening() -> dict[str, str]:
    with ZipFile(BytesIO(pinned(WORKER))) as archive:
        custody = archive.read("custody.json")
        pins = json.loads(custody)
        if (sha(custody) != CUSTODY or archive.testzip() is not None or len(pins) != 22
                or archive.namelist() != sorted([*pins, "custody.json"])
                or pins != {k: sha(archive.read(k)) for k in pins}):
            raise ValueError("INPUT_CUSTODY")
        files = {name: archive.read(name).decode() for name in pins}
    prefix = {"ats-pilot-": "ats-b2e-"}
    changes = {
        "online_scheduled_dispatch.py": {
            **prefix, "replace(hour=3)": "replace(hour=23)", 'start_hhmm="03:00"': 'start_hhmm="23:00"'},
        "b2_units.py": {**prefix, "03:00:00 Asia/Seoul": "23:00:00 Asia/Seoul"},
        "b2_job.py": {**prefix, "ARM_B2_DAILY": "ARM_B2_EVENING"},
        "b2_checks.py": {
            "dt.time(3)": "dt.time(23)", "B2_SEVEN_DAILY_CAPTURES": "B2_SEVEN_EVENING_CAPTURES",
            '8 if match[1] == "20261212"': '9 if match[1] == "20261212"',
            '39 if match[3] == "20261212"': '43 if match[3] == "20261212"'},
        "b1_cutover.py": {"observed.hour == 3 ": "observed.hour == 23 "},
        "daily_receipt.py": {
            'POLICY = "ats-pilot-20261205"': 'POLICY = "UNCOMMISSIONED"',
            "DAYS = tuple(FIRST + timedelta(days=i) for i in range(7))": "DAYS = ()",
            "time(3)": "time(23)"},
        "b2_observe.py": {
            "local.hour == 2 ": "local.hour == 22 ", "local.hour == 3 ": "local.hour == 23 ",
            '    expected = dict(version=1, day=day, issued_at=issued, approval_ref=auth["approval_ref"],':
            '''    first = dt.date.fromisoformat(auth["first_day"])
    require(first <= dt.date.fromisoformat(day) < first + dt.timedelta(days=7), "B2_WITNESS_DATE")
    expected = dict(version=1, day=day, issued_at=issued, approval_ref=auth["approval_ref"],
                    policy_id="ats-b2e-" + first.strftime("%Y%m%d"),
                    witness_public_key_sha256=auth["witness_public_key_sha256"],'''},
    }
    for name, edits in changes.items():
        files[name] = once(files[name], edits)
    return files


def select(body: str, *names: str) -> str:
    """Reuse exact functions without shipping the capture or dispatch code to the signer."""
    parts = {}
    for node in ast.parse(body).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            parts[node.name] = ast.get_source_segment(body, node)
    return "\n\n\n".join(parts[k] for k in names) + "\n"


def signer(files: dict[str, str]) -> dict[str, str]:
    source = once(pinned(SIGNER).decode().replace("\r\n", "\n"), {
        "sys.path[:0] = [str(HERE), str(HERE.parent)]": "sys.path.insert(0, str(HERE))",
        "/var/lib/atstudio-independent-witness": "/var/lib/atstudio-evening-witness",
        "local.hour == 2 ": "local.hour == 22 ",
        '    exact_id(policy["repository_id"])': '''    require(policy_raw == encoded(policy) and set(policy) == {
        "approval_ref", "first_day", "repository_id", "machine_sha256", "initial_sha256",
        "signer_openssl_sha256", "witness_public_key_sha256", "policy_id"}, "WITNESS_POLICY")
    exact_id(policy["repository_id"])''',
        "    date = local.date()": '''    require(first.isoformat() == policy["first_day"] and first >= dt.date(2026, 12, 13)
            and policy["policy_id"] == "ats-b2e-" + first.strftime("%Y%m%d"), "WITNESS_POLICY")
    date = local.date()''',
        "expected = dict(version=1, day=day,": '''expected = dict(version=1, day=day, policy_id=policy["policy_id"],
                        witness_public_key_sha256=policy["witness_public_key_sha256"],''',
        "data = encoded(dict(version=1,day=day,": '''data = encoded(dict(version=1,day=day,policy_id=policy["policy_id"],
                        witness_public_key_sha256=policy["witness_public_key_sha256"],''',
    })
    guard = 'if __name__ == "__main__":\n    raise SystemExit(2)\n'
    observe = files["b2_observe.py"]
    const = "".join(line for line in observe.splitlines(keepends=True)
                    if line.startswith(("KST = ", "LEDGER_MAX = ", "HEADER = ")))
    return {
        "b2_witness.py": source,
        "backup_protocol.py": files["backup_protocol.py"],
        "backup_runtime.py": guard + """import os
from pathlib import Path
import stat
from backup_protocol import require
""" + select(files["backup_runtime.py"], "checked_path", "create_bytes"),
        "scheduled_dispatch.py": guard + "import os\n" + select(files["scheduled_dispatch.py"], "sync_dir"),
        "online_restore.py": guard + """from pathlib import Path
import stat
from backup_protocol import require
""" + select(files["online_restore.py"], "bounded_read"),
        "b2_observe.py": guard + """import base64
from datetime import datetime, timezone
import datetime as dt
import hashlib
from pathlib import Path
import re
import backup_protocol as protocol
import online_restore as restore
require = protocol.require
""" + const + select(files["pilot_capture_inputs.py"], "stamp")
        + select(observe, "sha", "ledger_head", "public_key", "witness_issued"),
    }


def pack(files: dict[str, str]) -> bytes:
    payload = {k: v.encode() for k, v in files.items()}
    for name, body in payload.items():
        compile(body, name, "exec")
    payload["custody.json"] = json.dumps({k: sha(v) for k, v in payload.items()}, sort_keys=True).encode()
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for name, raw in sorted(payload.items()):
            info = ZipInfo(name, (2026, 12, 12, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name == "online_capture.py" else 0o100644) << 16
            archive.writestr(info, raw)
    return stream.getvalue()


def artifacts() -> dict[str, bytes]:
    files = evening()
    worker = pack(files)
    host = once(pinned(PREFLIGHT).decode(), {
        "Never arms WI036.": "Never arms WI041.", PINS[WORKER]: sha(worker),
        "ARCHIVE_SIZE = 385271": f"ARCHIVE_SIZE = {len(worker)}",
        "    return here + dt.timedelta(minutes=95) < start or here >= start + dt.timedelta(hours=2)":
        '''    signing = here.replace(hour=22, minute=51, second=0, microsecond=0)
    check = here.replace(hour=23, minute=35, second=0, microsecond=0)
    end = here + dt.timedelta(minutes=95)
    return ((end < start or here >= start + dt.timedelta(hours=2))
            and (end < signing or here > check))''',
    })
    compile(host, "evening_host_check.py", "exec")
    return {"b2-daily.zip": worker, "b2-witness.zip": pack(signer(files)),
            "evening_host_check.py": host.encode()}


def main() -> None:
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit(2)
    checked(BUILD, directory=True)
    outputs = artifacts()
    if len(sys.argv) == 1:
        OUT.mkdir(exist_ok=True)
    checked(OUT, directory=True)
    for name, data in outputs.items():
        path = OUT / name
        if not path.exists() and len(sys.argv) == 1:
            with path.open("xb") as stream:
                stream.write(data)
        checked(path)
        if path.read_bytes() != data:
            raise ValueError("OUTPUT_DRIFT")
        print(name, len(data), sha(data))
        if name.endswith(".zip"):
            with ZipFile(BytesIO(data)) as archive:
                print("custody", sha(archive.read("custody.json")))


if __name__ == "__main__":
    main()
