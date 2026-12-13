"""Build the unarmed B2 capsule locally. No install, commissioning or execution."""
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
BACKUP = HERE.parent
MODULES = ("backup_protocol", "backup_runtime", "online_capture", "outer_recovery",
           "scheduled_dispatch", "live_service_capture", "online_restore",
           "online_scheduled_dispatch", "pilot_capture_inputs", "daily_receipt",
           "online_monitor_evidence", "status_transfer", "alert_delivery")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def source(path):
    return path.read_bytes().replace(b"\r\n", b"\n").decode()


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError("B2_SOURCE_DRIFT")
    return text.replace(before, after)


def scope():
    job = source(BACKUP / "daily_native/daily_job.py")
    if sha(job.encode()) != "9e2270424d5a77c2c5d43a4e5a9ad584fa3d89ff05c2a64d1c7ca6a137ef3616":
        raise ValueError("NATIVE_ENTRY_DRIFT")
    # Keep invocation handshake, cgroup, syscall, mount, binary, unit and egress checks.
    part = job[:job.index("def config_for_day")] + job[job.index("def capture_scope"):job.index("def export")]
    part += "def preflight(config):\n" + job[job.index("    outer.native_owner"):job.index("    day=dt.datetime")]
    part = part[:part.index("from daily_observe")] + (
        "from b2_observe import BASE, JAR, load, previous_config, require, sha\n"
    ) + part[part.index("KST="):]
    part = part[:part.index("SPOOL=")] + part[part.index("MAP="):]
    part = once(part, 'BASE/"unit-pins.json"', 'BASE/"commission"/"unit-pins.json"')
    part = once(part, 'announce.write_text(inv)', 'rt.create_bytes(announce,inv.encode("ascii"))')
    part = once(part, '    require(observed.is_file()', '    from b2_checks import check_supervisor_file\n'
                '    check_supervisor_file(observed)\n    require(observed.is_file()')
    part = once(part, '["systemctl","show",WORKER,"-p",k,"--value"],text=True',
                '["/usr/bin/systemctl","show",WORKER,"-p",k,"--value"],text=True,timeout=5,stderr=subprocess.DEVNULL')
    part = once(part, '    subprocess.run([sys.executable,"-s","-B",str(CODE/"daily_receipt.py"),"--help"],stdout=subprocess.DEVNULL,check=True)\n', '')
    return part.replace("atstudio-daily-", "atstudio-b2-daily-")


def package():
    files = {name + ".py": source(BACKUP / (name + ".py")) for name in MODULES}
    for name in ("b2_observe.py", "b2_receipt.py", "b2_job.py", "b2_checks.py", "b2_units.py"):
        files[name] = source(HERE / name)
    files["daily_scope.py"] = scope()
    files["daily_watch.py"] = source(BACKUP / "daily_native/daily_watch.py").replace("atstudio-daily-", "atstudio-b2-daily-")
    files["daily_watch.py"] = once(files["daily_watch.py"], "sys.path.insert(",
        'if (sys.platform != "linux" or len(sys.argv) != 1 or sys.flags.optimize\n'
        '        or not sys.flags.isolated or not sys.dont_write_bytecode or os.getuid() == 0\n'
        '        or Path(__file__) != Path("/usr/local/lib/atstudio-b2-daily/daily_watch.py")):\n'
        '    raise SystemExit(2)\n\nsys.path.insert(')
    files["scope_cache.py"] = source(BACKUP / "pilot_native/scope_cache.py")
    prev = files["outer_recovery.py"]
    if prev.count("atstudio-daily-backup") != 3:
        raise ValueError("OWNER_SCOPE_DRIFT")
    prev = once(prev, '{"", "atstudio-daily-backup.timer"}', '{"atstudio-daily-backup.timer"}')
    prev = once(prev, '        require(unit == "atstudio-daily-backup.service", "DAILY_OWNER_UNIT")',
                '        require(row["InvocationID"] == os.environ.get("INVOCATION_ID")\n'
                '                and unit == "atstudio-daily-backup.service", "DAILY_OWNER_UNIT")')
    files["outer_recovery.py"] = prev.replace("atstudio-daily-backup", "atstudio-b2-daily-backup")
    mode, = [ast.literal_eval(n.value) for n in ast.parse(files["b2_observe.py"]).body
             if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "B2_MODE"]
    live = files["live_service_capture.py"]
    files["live_service_capture.py"] = live[:live.index("EFFECTIVE_MODE =")] + "EFFECTIVE_MODE = " + repr(mode) + live[live.index("\n\n\ndef subject"):]
    online = once(files["online_capture.py"], "PILOT_DAILY_INTERNAL_V1", "B2_DAILY_INTERNAL_V1")
    online = once(online, "atstudio-daily-cache", "atstudio-b2-daily-cache")
    online = once(online, '        with self.heartbeat.open("rb") as stream:',
                  '        check_supervisor_file(self.heartbeat)\n        with self.heartbeat.open("rb") as stream:')
    online = online[:online.index("def verify_pilot_cost")] + (
        "from b2_checks import (verify_pilot_cost, check_dump, check_witness, check_new_snapshot,\n"
        "                       transition, continuity, check_binding, check_supervisor_file)\n\n\n"
    ) + online[online.index("def verify_pilot_window"):]
    online = once(online, '            self.stage("FREEZE_REQUESTED")',
                  '            continuity(self.config)\n            transition(self.config, self.tick)\n'
                  '            verify_pilot_window(self.config, self.approval, time.time(),\n'
                  '                monotonic_remaining=pilot_monotonic_deadline(DAILY_COST_MODEL) - time.monotonic())\n'
                  '            self.stage("FREEZE_REQUESTED")')
    online = once(online, '            raw, references = self.mailbox.reference_manifest(self.capture_id, frozen)',
                  '            continuity(self.config, "FROZEN", self.capture_id)\n'
                  '            raw, references = self.mailbox.reference_manifest(self.capture_id, frozen)')
    online = once(online, "            dump, dump_sha = self.dump()",
                  "            dump, dump_sha = self.dump()\n"
                  "            check_dump(self.config, dump, dump_sha)\n"
                  '            continuity(self.config, "FROZEN", self.capture_id)\n'
                  "            transition(self.config, self.tick)")
    online = once(online, '            self.stage("PINNED", dump_sha256=dump_sha)',
                  '            check_binding(self.mailbox, self.capture_id, ref_sha, dump_sha)\n'
                  '            continuity(self.config, "PINNED", self.capture_id, references["refs"])\n'
                  '            self.stage("PINNED", dump_sha256=dump_sha)')
    online = once(online, "        verified_at = utc_now()", "        check_witness(self.config)\n        verified_at = utc_now()")
    online = once(online, '        self.stage("TRANSFER")',
                  '        continuity(self.config, "PINNED", self.capture_id, references["refs"])\n'
                  '        transition(self.config, self.tick)\n        self.stage("TRANSFER")')
    online = once(online, "        self.snapshot = backup_snapshot(reply.data, reply.code)",
                  "        self.snapshot = backup_snapshot(reply.data, reply.code)\n"
                  "        check_new_snapshot(self.config, self.snapshot)")
    online = once(online, "        released = self.release(ref_sha, dump_sha, receipt_sha)\n"
                  '        require(released.get("status") == "RELEASED", "RELEASE_NOT_CONFIRMED")',
                  '        check_binding(self.mailbox, self.capture_id, ref_sha, dump_sha)\n'
                  '        continuity(self.config, "PINNED", self.capture_id, references["refs"])\n'
                  '        transition(self.config, self.tick)\n'
                  '        released = self.release(ref_sha, dump_sha, receipt_sha)\n'
                  '        require(released.get("status") == "RELEASED" and\n'
                  '                released.get("receipt_sha256") == receipt_sha, "B2_RELEASE_REPLY")\n'
                  '        check_binding(self.mailbox, self.capture_id, ref_sha, dump_sha, receipt_sha)\n'
                  '        continuity(self.config)\n        self.tick()')
    files["online_capture.py"] = online
    files["pilot_capture_inputs.py"] = once(files["pilot_capture_inputs.py"],
            "            proof.update(target)",
            '            proof.update(target, erasure_sha256=exact_id(observation["erasure_sha256"]),\n'
            '                         continuity_state_dir=linux_path(observation["continuity_state_dir"]),\n'
            '                         prior_snapshots=observation["prior_snapshots"])')
    # Only the worker and its scoped watcher are executable entry points.
    for key in files.keys() - {"b2_job.py", "daily_watch.py"}:
        original = files[key]
        first = next(n for n in ast.parse(original).body if isinstance(n, (ast.Import, ast.ImportFrom))
                     and getattr(n, "module", None) != "__future__")
        lines = original.splitlines(keepends=True)
        lines.insert(first.lineno - 1, 'if __name__ == "__main__":\n    raise SystemExit(2)\n')
        files[key] = "".join(lines)
    raw = {}
    for name, text in files.items():
        compile(text, name, "exec")
        raw[name] = text.encode()
    raw["custody.json"] = json.dumps({k: sha(v) for k, v in raw.items()}, sort_keys=True).encode()
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name, data in sorted(raw.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 12, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name == "online_capture.py" else 0o100644) << 16
            archive.writestr(info, data)
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    target = parser.parse_args().output
    blob = package()
    if target.is_symlink() or (target.exists() and target.read_bytes() != blob):
        raise ValueError("OUTPUT_COLLISION")
    if not target.exists():
        with target.open("xb") as stream:
            stream.write(blob)
    if target.read_bytes() != blob:
        raise ValueError("OUTPUT_DRIFT")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        print("archive", sha(blob), "custody", sha(z.read("custody.json")))


if __name__ == "__main__":
    main()
