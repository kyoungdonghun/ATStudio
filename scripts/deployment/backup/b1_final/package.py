"""Render a library-only B1 one-shot capsule. No executable entry point or operator inputs."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import stat
import sys
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
B1 = BUILD / "WI-20261206-ATS-006/backup-candidate.zip"
BRIDGE = BUILD / "WI-20261212-ATS-036/b2-daily.zip"
ORIGINAL = BUILD / "WI-20261212-ATS-043/b1-final.zip"
ORIGINAL_SHA = "3c7fa0860b9daa6b49cec949b73e22e02ea5248a8fb1cd730ab937ecd2fafa54"
OUTPUT = BUILD / "WI-20261212-ATS-045/b1-final.zip"
B1_SHA = "be9994bc8b230c445bdb5472ec7420ef30180267a051bbcaf762e3ff85e47703"
BRIDGE_SHA = "4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4"
DENY = 'if __name__ == "__main__":\n    raise SystemExit(2)\n'


def sha(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def checked(path: Path, directory: bool = False) -> None:
    info = path.lstat()
    if (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISDIR(info.st_mode) if directory else
                    stat.S_ISREG(info.st_mode) and info.st_nlink == 1)):
        raise ValueError("UNSAFE_PATH")


def archive(path: Path, pin: str) -> dict:
    checked(path.parent, True)
    checked(path)
    raw = path.read_bytes()
    if sha(raw) != pin:
        raise ValueError("INPUT_SHA")
    with ZipFile(BytesIO(raw)) as source:
        pins = json.loads(source.read("custody.json"))
        if (sorted(source.namelist()) != sorted([*pins, "custody.json"])
                or any(sha(source.read(k)) != v for k, v in pins.items())):
            raise ValueError("SOURCE_CUSTODY")
        return {k: source.read(k).decode() for k in pins}


def once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise ValueError("SOURCE_ANCHOR")
    return text.replace(old, new)


def block(text: str, start: str, end: str, new: str) -> str:
    left = text.index(start)
    return once(text, text[left:text.index(end, left)], new)


def sources() -> dict:
    checked(BUILD, True)
    f = archive(B1, B1_SHA)
    f["b1_cutover.py"] = archive(BRIDGE, BRIDGE_SHA)["b1_cutover.py"]
    for name in ("final_policy.py", "final_job.py"):
        f[name] = (HERE / name).read_text(encoding="utf-8")
    for name in ("daily_receipt.py", "terms-evidence.md", "native-authority.md"):
        del f[name]

    # 이전 실행본의 날짜별 기동과 발행 경로는 포함하지 않는다.
    job = f.pop("daily_job.py")
    capture = job[job.index("def capture_scope()"):job.index("def export(")]
    capture = once(capture, "announce.write_text(inv)", "rt.create_bytes(announce, inv.encode())")
    f["final_scope.py"] = (
        "import os, re, time\nfrom pathlib import Path\nimport backup_runtime as rt\n"
        "from daily_observe import load, previous_config, require\n"
        'WORKER="atstudio-b1-final.service"\nWATCH=Path("/run/atstudio-b1-final-cache")\n'
        + capture.replace("atstudio-daily-worker", "atstudio-b1-final-worker"))
    f["daily_watch.py"] = (f["daily_watch.py"].replace("atstudio-daily-backup", "atstudio-b1-final")
                           .replace("atstudio-daily-", "atstudio-b1-final-"))
    outer = once(f["outer_recovery.py"], 'triggers = {"", "atstudio-daily-backup.timer"} if daily else {""}',
                 'triggers = {""}')
    if outer.count('"atstudio-daily-backup.service"') != 2:
        raise ValueError("OWNER_ANCHOR")
    outer = outer.replace('"atstudio-daily-backup.service"', '"atstudio-b1-final.service"')
    members = sorted(k for k in f if k.endswith(".py"))
    f["outer_recovery.py"] = block(outer, "MODULES = {", "RETAINED =", f"MODULES = set({members!r})\n")
    online = once(f["online_capture.py"], 'DAILY_COST_MODEL = "PILOT_DAILY_INTERNAL_V1"',
                  'DAILY_COST_MODEL = "B1_FINAL_INTERNAL_V1"')
    online = block(online, "def verify_pilot_cost(", "def verify_pilot_window(",
                   "from final_policy import verify_pilot_cost\n\n\n")
    online = once(online, 'context.get("daily_run")', 'context.get("final_run")')
    online = once(online, "/run/atstudio-daily-cache", "/run/atstudio-b1-final-cache")
    online = once(online, 'self.stage("VERIFY", snapshot_id=self.snapshot)',
                  '''require(self.snapshot not in self.config["final_ids"], "FINAL_REUSED_SNAPSHOT")
        self.stage("VERIFY", snapshot_id=self.snapshot)''')
    f["online_capture.py"] = online
    f["pilot_capture_inputs.py"] = once(f["pilot_capture_inputs.py"],
        "model = online.DAILY_COST_MODEL if schedule is not None else online.PILOT_COST_MODEL",
        'require(schedule is None, "FINAL_NO_SCHEDULE")\n    model = online.DAILY_COST_MODEL')

    obs = f["daily_observe.py"]
    obs = block(obs, "import boto3", "import backup_protocol", "import final_policy as final\n")
    obs = once(obs, 'gen = BASE / "release-bindings" / CODE.name',
               f'gen = BASE / "release-bindings" / "{B1_SHA}"')
    obs = once(obs, "def storage(config, evidence_dir, baseline):",
               """def storage(config, evidence_dir, baseline):
    import boto3
    from botocore import UNSIGNED
    from botocore.config import Config
    from botocore.exceptions import ClientError""")
    obs = block(obs, '    expected = baseline["original_snapshots"]', "    listing =",
                '''    expected = baseline["original_snapshots"]
    final.inventory(expected, snaps)
    require(all(rows["snapshots/"+sid][0] > 0 for sid in snaps), "FINAL_EMPTY_OBJECT")
''')
    obs = once(obs, '    good = load(Path(config["state_dir"])',
               '''    snapshots = json.loads(command(prefix+["snapshots","--json"],env))
    final.inventory(expected, [row["id"] for row in snapshots])
    good = load(Path(config["state_dir"])''')
    obs = once(obs, ' OR claimed_audio_file IS NOT NULL")=="0","DAILY_MEDIA_BUSY")',
               ''' OR claimed_audio_file IS NOT NULL OR audio_claim_token IS NOT NULL")=="0","DAILY_MEDIA_BUSY")
    require(query("SELECT COUNT(*) FROM "+schema+".storage_mutations WHERE state IS NULL OR state <> 'DONE'")=="0","FINAL_JOURNAL")''')
    obs = block(obs, "    scenario=dict(", "    cost=retain(",
                '    scenario=final.scenario(config["final_authority"],route)\n')
    f["daily_observe.py"] = once(obs, '(CODE/"native-authority.md").is_file()',
                                   'config["final_authority"]["freeze_accepted"] is True')
    for name in members:
        source = f[name]
        if "from __future__ import annotations" in source:
            f[name] = once(source, "from __future__ import annotations\n",
                           "from __future__ import annotations\n" + DENY)
        else:
            f[name] = DENY + source
        compile(f[name], name, "exec")
    return f


def package() -> bytes:
    data = {k: v.encode() for k, v in sources().items()}
    data["custody.json"] = json.dumps({k: sha(v) for k, v in data.items()}, sort_keys=True,
                                      separators=(",", ":")).encode()
    out = BytesIO()
    with ZipFile(out, "w") as archive_file:
        for name, raw in sorted(data.items()):
            member = ZipInfo(name, (2026, 12, 12, 0, 0, 0))
            member.create_system = 3
            member.external_attr = (0o100755 if name == "online_capture.py" else 0o100644) << 16
            archive_file.writestr(member, raw)
    return out.getvalue()


def main() -> None:
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit(2)
    raw = package()
    if not sys.argv[1:]:
        OUTPUT.parent.mkdir(exist_ok=True)
        checked(OUTPUT.parent, True)
        with OUTPUT.open("xb") as stream:
            stream.write(raw)
    checked(OUTPUT.parent, True)
    checked(OUTPUT)
    if OUTPUT.read_bytes() != raw:
        raise ValueError("OUTPUT_DRIFT")
    with ZipFile(BytesIO(raw)) as bundle:
        print(len(raw), sha(raw), sha(bundle.read("custody.json")))


if __name__ == "__main__":
    main()
