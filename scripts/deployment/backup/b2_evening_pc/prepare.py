"""Build an inert PC library and preview from the reviewed WI038 sources."""

import argparse
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
BACKUP = HERE.parent
OUT = BACKUP.parents[2] / "build/WI-20261212-ATS-046"
KST = timezone(timedelta(hours=9))
PINS = {
    "b2_pc/adapter.py": "211dbea2b37f4adce3c8eebc0e6594e9f43f7f21a65a4aaa2851f1ad0bfa8804",
    "daily_windows.py": "8aa6ac67cc03b1cb2912fc15c602b8ef99e944fc2dac1879c8667d9878784181",
    "daily_receipt.py": "bb645286a27a481def75d50fe9e0511378b1e6da1c02e5bb81cbafc9155cef41",
    "backup_protocol.py": "4e7990ba8232f7871d9c3890149c63cd8611b0593e1ec60bf6a9255fd1eaa807",
    "backup_runtime.py": "d00a68da416547051a5c87d0c5085550706f05762c9efc764ebaf13ec2c097eb",
    "online_monitor_evidence.py": "a93d3b430a8bf15057bcc306a0e72bcea934e8f49c0f772d7a2dce5b3ae4ef29",
    "status_transfer.py": "6bf1dada788e08c8692315b6122aba998cac3bf6e3cd3c57f8684311b6f17a0e",
    "alert_delivery.py": "95de91de9771294375166803d94e478559eaba404840c8657500b4d345615fe6",
    "scheduled_dispatch.py": "50cd2cdc20c2184f7d2db3e77fc43bab4ec28d7854102c0aa0e44cc20283b8e8",
}


def archive() -> bytes:
    """Derive a separate module, leaving all historical code and records unchanged."""
    inputs = {name: (BACKUP / name).read_bytes() for name in PINS}
    if {name: sha256(raw).hexdigest() for name, raw in inputs.items()} != PINS:
        raise ValueError("PC_INPUT_DRIFT")
    source = inputs["b2_pc/adapter.py"].decode("utf8")
    for old, new in (
        ("ats-pilot-", "ats-b2e-"),
        ("daily-monitor-", "b2-evening-monitor-"),
        ("time(3)", "time(23)"),
        ("ATS-B2-PC-V1", "ATS-B2E-PC-V1"),
    ):
        if source.count(old) != 1:
            raise ValueError("PC_SOURCE_DRIFT")
        source = source.replace(old, new)
    files = {"_evening_base.py": source.encode("utf8")}
    for name in ("evening_monitor.py", "evening_transfer.py", "evening_transport.py"):
        files[name] = (HERE / name).read_bytes()
    for name, raw in files.items():
        compile(raw, name, "exec")
    inventory = dict(sources=PINS, members={k: sha256(v).hexdigest() for k, v in files.items()})
    files["custody.json"] = json.dumps(inventory, sort_keys=True).encode("ascii")
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as bundle:
        for name, raw in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, raw)
    return buffer.getvalue()


def preview(first: date) -> dict:
    """Return a disabled task and additive exact route draft with no live ACL."""
    if type(first) is not date or not date(2026, 12, 13) <= first <= date.max - timedelta(days=6):
        raise ValueError("FIRST_DAY")
    days = [first + timedelta(days=i) for i in range(7)]
    policy = f"ats-b2e-{first:%Y%m%d}"
    spool = "/var/lib/atstudio-daily-receipts"
    prefix = f"/.well-known/atstudio-backup-pilot/{policy}/"
    names = ["probe", *(f"{day}.json" for day in days)]
    routes = [prefix + name for name in names]
    nginx = "".join(f"""    location = {prefix}{name} {{
        limit_except GET {{ deny all; }}
        satisfy all;
        allow __PINNED_MONITOR_IPV4__;
        deny all;
        auth_basic "ATStudio backup monitor";
        auth_basic_user_file {spool}/{policy}.passwd;
        add_header Cache-Control "private, no-store" always;
        default_type application/octet-stream;
        alias {spool}/{policy}/{name};
    }}
""" for name in names)
    task = dict(enabled=False, registered=False, wake=False, runner="pythonw.exe",
                principal="Interactive/Limited", overlap="IgnoreNew",
                child_creation_flags="CREATE_NO_WINDOW", shell=False, policy=policy)
    signing = dict(task, name=f"ATStudio - B2 Evening Witness {policy}",
                   starts=[datetime.combine(d, time(22, 51), KST).isoformat() for d in days],
                   start_when_available=False, execution_limit="PT9M", catch_up=False)
    polling = dict(task, name=f"ATStudio - B2 Evening Monitor {policy}",
                   start=datetime.combine(first, time(23, 35), KST).isoformat(),
                   interval="PT5M", at_logon=True, start_when_available=True,
                   execution_limit="PT12M", stop_after="seven terminal outcomes",
                   unresolved_retry_seconds=3600, max_polls=8)
    return dict(status="SYNTHETIC_ONLY", policy_id=policy, armed=False, enrolled=False,
                delivery_authorized=False, timezone="Asia/Seoul", signing=signing, polling=polling,
                private_folder=f"b2-evening-monitor-{first:%Y%m%d}",
                probe=f"ATSMON2 {policy}\n", routes=routes, nginx_draft=nginx)


def build(first: date, check: bool) -> None:
    """Create once or check byte identity. Keep failed output for inspection."""
    raw = archive()
    report = dict(preview(first), pc_sha256=sha256(raw).hexdigest())
    files = {"b2-evening-pc.zip": raw,
             "preview.json": (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()}
    if not check:
        OUT.mkdir(parents=True, exist_ok=True)
        if any((OUT / name).exists() for name in files):
            raise FileExistsError("OUTPUT_COLLISION")
    for name, data in files.items():
        path = OUT / name
        if not check:
            with path.open("xb") as stream:
                stream.write(data)
        if path.is_symlink() or path.read_bytes() != data:
            raise ValueError("PREVIEW_DRIFT")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--first", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        first = date.fromisoformat(args.first)
        if first.isoformat() != args.first:
            raise ValueError("FIRST_DAY")
        build(first, args.check)
    except Exception:
        raise SystemExit("EVENING_PC_HOLD") from None
    print("EVENING_PC_CHECKED" if args.check else "EVENING_PC_PREPARED")
