"""Build and exercise the flat capsule, with no operating system or remote service calls."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = Path(__file__).resolve().parent


class CapsuleTests(unittest.TestCase):
    def test_capsule(self):
        sys.path.insert(0, str(HERE))
        self.addCleanup(sys.path.pop, 0)
        import package
        bundle = package.package()
        self.assertEqual(bundle, package.package())
        with tempfile.TemporaryDirectory(prefix="ats-b2-capsule-") as temp:
            root = Path(temp)
            with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
                archive.extractall(root)
            manifest = json.loads((root / "custody.json").read_bytes())
            self.assertEqual(manifest, {p.name: package.sha(p.read_bytes()) for p in root.iterdir()
                                        if p.name != "custody.json"})
            self.assertTrue(all(name.endswith(".py") for name in manifest))
            self.assertFalse(any(b"REQ-20261203-ATS-002" in p.read_bytes() for p in root.iterdir()))
            for name in manifest:
                result = subprocess.run([sys.executable, "-I", "-S", "-B", str(root / name), "--execute"],
                                        cwd=root, capture_output=True, timeout=10)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(result.stderr)
            result = subprocess.run([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), temp],
                                    cwd=root, capture_output=True, text=True, timeout=100)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Ran 20 tests", result.stderr)
            self.assertNotIn("skipped", result.stderr)
        self.assertFalse(root.exists())


if __name__ == "__main__" and len(sys.argv) == 2:
    from contextlib import ExitStack
    import time
    import os
    from unittest.mock import patch
    capsule = Path(sys.argv.pop())
    sys.path.insert(0, str(capsule))
    import b2_job as job
    import b2_observe as obs
    import backup_protocol as protocol
    from backup_protocol import GateError, digest, encoded
    import backup_runtime as rt
    import b2_checks as checks
    import live_service_capture as live
    import online_capture as online
    import pilot_capture_inputs as inputs
    import outer_recovery as outer
    import online_scheduled_dispatch as sched
    import online_restore as restore
    sys.path.extend([str(HERE.parent), str(HERE)])
    import test_daily_attached
    import test_online_capture as synthetic
    from test_live_service_capture import fixture
    from test_b2_receipt import fake_custody

    class Integrated(unittest.TestCase):
        def setUp(self):
            stack = self.stack = ExitStack()
            self.addCleanup(stack.close)
            for cmd in ("socket.socket", "subprocess.Popen"):
                stack.enter_context(patch(cmd, side_effect=AssertionError("external operation")))
            validator = online.validate_online
            self.backend_class = live.NativeBackend
            self.native_pins = outer.pins
            self.monitor = online.DailyMonitor
            self.monitor_base = rt.LinuxMonitor
            f = self.f = test_daily_attached.DailyTests()
            stack.callback(lambda: self.assertFalse(f.root.exists()))
            stack.callback(f.doCleanups)
            f.setUp()
            def mock(mod, key, value):
                stack.enter_context(patch.object(mod, key, value))
            mock(online, "validate_online", validator)
            def synthetic_config(c):
                self.assertEqual(c["lock_file"], str(f.root / "operations.lock"))
                protocol.validate_config(dict(c, lock_file="/run/atstudio-operations/operations.lock"))
            mock(online, "validate_config", synthetic_config)
            # Isolate native absolute paths and systemd files in this fixture.
            base = self.base = f.root
            com = base / "commission"
            com.mkdir()
            for p in ("inputs", "cache_dir", "temp_dir"):
                (base / p).mkdir()
            state = base / "state_dir"
            state.rename(base / "state")
            f.ledger = base / "state/live-service-ledger"
            f.ledger_dir = base / "state/online-scheduled-ledger"
            jar = base / "release_root/app.jar"
            mock(job, "BASE", base)
            mock(job.units, "CODE", str(capsule))
            mock(job, "JAR", jar)
            mock(job, "COMMISSION", com)
            mock(obs, "COMMISSION", com)
            mock(job, "ARM", base / "armed.json")
            def path(p, **kw):
                return base / Path(p).name if Path(p).name in job.UNITS else Path(p)
            for mod in (rt, live, inputs, online, checks):
                mock(mod, "checked_path", path)
            for mod in (protocol, inputs, live, online):
                original = mod.linux_path
                mock(mod, "linux_path", lambda p, original=original: p if Path(p).is_absolute() else original(p))
            mock(rt, "operations_lock", outer.operations_lock)
            mock(rt, "LinuxMonitor", unittest.mock.MagicMock())
            mock(online, "DailyMonitor", unittest.mock.MagicMock())
            mock(obs, "verify_erasure", lambda c: "4" * 64)
            mock(obs, "read_ledger", lambda c: b"ATSTUDIO-B2-EXCLUSIONS-V1\n")
            mock(time, "time", lambda: f.now)
            def write(name, obj):
                raw = encoded(obj)
                (com / name).write_bytes(raw)
                return digest(raw)
            terms = write("terms-evidence.md", {"synthetic": True})
            witness = write("witness.pem", {"synthetic": True})
            ids = [digest(encoded(i)) for i in range(14)]
            write("storage-baseline.json", dict(original_snapshots=ids, prior_snapshot_id=ids[-1]))
            config = fixture()[0]
            config.update(recovery_gate=f.config["recovery_gate"], state_dir=str(base / "state"), lock_file=f.config["lock_file"],
                          release_root=str(jar.parent), expected_filesystems={str(base): base.stat().st_dev},
                          repository="s3:https://kridc.object.iwinv.kr/synthetic", repository_layout="existing-bucket-root",
                          s3_bucket_lookup="path", **{k: str(base / k) for k in ("work_dir", "cache_dir", "temp_dir")})
            config["online"]["tables"] = obs.B2_TABLES
            for k in ("machine", "boot"):
                config["online"][k + "_sha256"] = write("../"+k, dict(synthetic=k))
            for key in ("mysql_defaults_file", "password_file", "aws_credentials_file"):
                write("../"+key, dict(synthetic=key))
                config[key] = str(base / key)
            config["recovery_gate"]["systemctl_sha256"] = write("../systemctl", {"synthetic": True})
            for key in ("restic", "mysql", "mysqldump"):
                values = config if key == "restic" else config["online"]
                values[key+"_sha256"] = write("../"+key, dict(synthetic=key))
            config.update(public_root=str(base / "public_root"), private_root=str(base / "private_root"),
                          settings=[str(base / "settings")], release_link=str(jar.parent))
            config["expected_filesystems"] = {
                v: Path(v).stat().st_dev for v in [
                    *(config[k] for k in ("public_root", "private_root", "release_root",
                                          "state_dir", "work_dir", "temp_dir", "cache_dir")),
                    *config["settings"]]}
            config["limits"].update(checks.MAXIMUMS, projected_cost_krw=42, cost_limit_krw=42, seconds=1800)
            config["recovery_gate"].update(owner_unit=job.native.WORKER, python_sha256=job.sha(Path(sys.executable)))
            baseline = write("source-baseline.json", dict(version=1, services=f.legacy,
                             **{k: config["online"][k] for k in ("machine_sha256", "boot_sha256")}))
            for row in f.attach["services"].values():
                row["baseline_sha256"] = baseline
            config.update(daily_source_baseline=dict(path=str(com / "source-baseline.json"), sha256=baseline))
            write("config.json", config)
            egress = ["192.0.2.17/32"]
            self.units = job.units.render(config, f.legacy, job.dt.date(2026, 12, 13), egress)
            for name, content in self.units.items():
                (base / name).write_bytes(content)
            write("unit-pins.json", {name: digest(content) for name, content in self.units.items()})
            identity = dict(version=1, snapshot_id=ids[-1], run_id="1"*32, capture_id="11111111-1111-1111-1111-111111111111",
                            manifest_sha256="2"*64, dump_sha256="3"*64)
            good = dict(identity, repository_id=config["repository_id"], status="VERIFIED", protocol="ats-online-v1",
                        content_manifest_sha256="4"*64, inventory_verified=True, helpers_ended=True, content_verified=True,
                        restore_verified=False, captured_at="2026-12-11T03:00:30+09:00", verified_at="2026-12-11T03:13:30+09:00")
            predecessor = write("../state/online-state.json", dict(identity, stage="COMPLETE",
                         receipt_sha256=digest(encoded(good)), last_good=good, updated_at="2026-12-11T03:15:00+09:00"))
            self.authority = dict(operation="B2_SEVEN_DAILY_CAPTURES", first_day="2026-12-13",
                        issued_at="2026-12-12T21:00:00+09:00", expires_at="2026-12-19T03:30:00+09:00",
                        approval_ref="REQ-20261212-ATS-999/WI-20261212-ATS-999", capture_authorized=True,
                        cost_authorized=True, internal_transfer_free=True, freeze_accepted=True, retention_accepted=True,
                        estimate_krw=42, attempts=7, bytes_per_attempt=12_000_000_000,
                        terms_sha256=terms, witness_public_key_sha256=witness, openssl_sha256="3"*64,
                        predecessor_sha256=predecessor, trial_ledger="/synthetic/erasures", egress=egress)
            write("authority.json", self.authority)
            f.config, f.policy, arm = job.material()
            job.ARM.write_bytes(encoded(arm))
            self.spool = fake_custody(stack, f)
            def observe(c, folder, baseline, held):
                ids = baseline["original_snapshots"] + baseline["completed_snapshots"]
                prior = obs.inventory(c["b2_baseline"], baseline, ids)
                return {}, dict(observed_at=inputs.stamp(f.now), evidence={k:"1"*64 for k in (
                    "target", "cost", "repository_acl", "recovery_access", "runtime")},
                    repository_id=c["repository_id"], machine_sha256=c["online"]["machine_sha256"],
                    boot_sha256=c["online"]["boot_sha256"], private_repository_verified=True,
                    exact_snapshot_read_verified=True, target_checks=dict.fromkeys(inputs.TARGET_CHECKS, True),
                    runtime_checks=dict.fromkeys(live.REQUIRED_ASSERTIONS, True), effective_mode=obs.B2_MODE,
                    recovery_snapshot_id=prior, erasure_sha256="4"*64, scenario=c["b2_cost"],
                    continuity_state_dir=str(base),
                    app_jar=str(jar), app_jar_sha256=job.sha(jar), services=f.attach["services"])
            mock(job, "observe", observe)
            def backend(c, inner, attach, paths, values):
                f.config, f.inner = c, inner
                return f.backend
            mock(live, "NativeBackend", backend)
            f.setup_day(0)

        def run_day(self, index):
            self.f.setup_day(index)
            job.execute(*job.commissioned(), "%032x" % (index+1), time.monotonic())

        def test_units(self):
            worker, cache, timer = [self.units[name].decode() for name in job.UNITS]
            self.assertIn("Unit=" + job.native.WORKER, timer)
            self.assertEqual(timer.count("OnCalendar="), 7)
            self.assertIn("2026-12-19 03:00:00 Asia/Seoul", timer)
            self.assertNotIn("[Install]", timer)
            for text, name in ((worker, "b2_job.py"), (cache, "daily_watch.py")):
                self.assertIn("ExecStart=/usr/bin/python3 -I -B " + str(capsule) + "/" + name, text)
                self.assertIn("RefuseManualStart=yes", text)
            with self.assertRaisesRegex(GateError, "B2_EGRESS"):
                job.units.render(self.f.config, self.f.legacy, job.dt.date(2026,12,13), ["0.0.0.0/0"])
            (self.base / job.native.WORKER).write_bytes(b"changed")
            with self.assertRaisesRegex(GateError, "B2_UNIT_DRIFT"):
                job.commissioned()

        def test_effective(self):
            from types import SimpleNamespace
            units = job.units
            inv = "d"*32
            values = {
                units.WORKER: dict(InvocationID=inv, TriggeredBy=units.TIMER, RefuseManualStart="yes",
                                   RuntimeMaxUSec="30min"),
                units.CACHE: dict(RefuseManualStart="yes", MainPID="200", ControlGroup="/system.slice/"+units.CACHE),
                units.TIMER: dict(Persistent="no", Triggers=units.WORKER),
            }
            def show(argv, **kw):
                self.assertEqual(argv[:2], ["/usr/bin/systemctl", "show"])
                self.assertEqual(kw["timeout"], 5)
                name = argv[-1]
                data = dict(FragmentPath="/etc/systemd/system/"+name, NeedDaemonReload="no",
                            DropInPaths="", LoadState="loaded", ActiveState="active")
                data.update(values[name])
                return SimpleNamespace(returncode=0, stdout="".join(k+"="+v+"\n" for k,v in data.items()).encode())
            with patch.object(subprocess, "run", show):
                units.verify_running(inv)
                for name, key, value in ((units.WORKER, "InvocationID", "a"*32), (units.CACHE, "ActiveState", "failed"),
                        (units.TIMER, "Persistent", "yes"), (units.WORKER, "NeedDaemonReload", "yes"),
                        (units.WORKER, "DropInPaths", "silent-override.conf"), (units.TIMER, "Triggers", "old")):
                    with self.subTest(name=name, key=key), patch.dict(values[name], {key:value}), self.assertRaises(GateError):
                        units.verify_running(inv)

        def test_seven(self):
            self.assertEqual(live.EFFECTIVE_MODE, obs.B2_MODE)
            self.assertFalse(live.EFFECTIVE_MODE["app.listening.enabled"])
            for i in range(7):
                self.run_day(i)
                self.assertEqual(self.f.backend.calls, ["show", "capture", "show", "helper-cleanup"])
                checks.check_new_snapshot(self.f.config, digest(self.f.inner["run_id"].encode()))
                with self.assertRaisesRegex(GateError, "B2_REUSED_SNAPSHOT"):
                    checks.check_new_snapshot(self.f.config, self.f.config["b2_baseline"]["original_snapshots"][0])
                with self.assertRaises(GateError):
                    self.run_day(i)
            self.assertEqual(len(list(self.spool.glob("*.json"))), 7)
            with self.assertRaises(GateError):
                self.run_day(7)

        def dump_bytes(self, tables):
            ddl = "".join("CREATE TABLE \x60%s\x60 (id int);\n" % t for t in tables).encode()
            return ddl + b"INSERT INTO \x60b2_trial_control\x60 VALUES (1,NULL,'" + b"0"*64 + b"');\n"

        def capture(self, suffix):
            f = self.f
            peer = synthetic.Peer(self.base / "mailbox")
            self.stack.callback(peer.close)
            runner = synthetic.Commands(f.config, peer)
            original = runner.run
            def run(argv, cap, output=None, **kw):
                if argv[0] == "/usr/bin/mysql":
                    return synthetic.result("".join(f"{t}\tBASE TABLE\tInnoDB\n" for t in obs.B2_TABLES).encode())
                if argv[0] == "/usr/bin/mysqldump":
                    self.assertEqual(peer.phase, "FROZEN")
                    raw = self.dump_bytes(obs.B2_TABLES) + suffix
                    rt.create_bytes(output, raw)
                    return synthetic.result(raw)
                return original(argv, cap, output, **kw)
            runner.run = run
            bridge = online.Mailbox(peer.path, lambda: None, 3)
            def state(phase="EMPTY", capture="-"):
                body = ("ATS-CONTINUITY-1\n"+capture+"\n"+phase+"\n").encode()
                if phase == "PINNED":
                    import base64
                    body += b"PUBLIC:" + base64.urlsafe_b64encode(b"tracks/source.wav").rstrip(b"=") + b"\n"
                (self.base / "capture.state").write_bytes(body + b"SHA256:" + digest(body).encode() + b"\nEND\n")
            self.persist = state
            state()
            request = bridge.request
            def exchange(action, capture, **kw):
                reply = request(action, capture, **kw)
                if action == "RELEASE":
                    state()
                else:
                    state(reply["status"], capture)
                return reply
            bridge.request = exchange
            self.bridge = bridge
            self.runner = runner
            f.backend.capture = lambda: online.OnlineCapture(f.config, f.inner, runner, bridge, lambda: None).run()
            self.stack.enter_context(patch.dict(os.environ, ATSTUDIO_BACKUP_STARTED_MONOTONIC=str(time.monotonic())))
            self.stack.enter_context(patch.object(online, "utc_now", lambda: inputs.stamp(f.now)))
            return peer

        def test_frozen(self):
            peer = self.capture(b"")
            job.execute(*job.commissioned(), "d"*32, time.monotonic())
            self.assertEqual(peer.actions, ["FREEZE", "SEAL", "RELEASE"])
            self.assertEqual(len(list(self.spool.glob("*.json"))), 1)

        def test_native_entry(self):
            """Run main, preflight, NativeBackend.capture and online.execute with synthetic OS boundaries."""
            import errno
            from types import SimpleNamespace
            from unittest.mock import Mock
            peer = self.capture(b"")
            base, stack, native = self.base, self.stack, job.native
            inv = "c"*32
            cache = base / "watcher"
            cache.mkdir()
            mock = lambda m, k, v: stack.enter_context(patch.object(m, k, v))
            config = self.f.config
            stack.enter_context(patch.dict(os.environ, {"INVOCATION_ID": inv}))
            files = {"/etc/machine-id":base/"machine", "/proc/sys/kernel/random/boot_id":base/"boot",
                     "/usr/bin/systemctl":base/"systemctl", config["restic_binary"]:base/"restic",
                     "/usr/bin/mysql":base/"mysql", "/usr/bin/mysqldump":base/"mysqldump",
                     config["online"]["bridge_dir"]:peer.path, "/proc/self/status":base/"status",
                     "/proc/self/cgroup":base/"cgroup", "/proc/self/mountinfo":base/"mountinfo",
                     "/run/atstudio-b2-daily-cache":cache,
                     "/run/atstudio-b2-daily-worker/invocation":base/"invocation",
                     "/etc/systemd/system":base}
            (base/"status").write_text("CapEff: f\nCapBnd: f\nNoNewPrivs: 1\nSeccomp: 2\n")
            (base/"cgroup").write_text("0::/system.slice/"+native.WORKER)
            (base/"mountinfo").write_text("".join(f"1 2 3 4 /proc/{p}/{f}\n"
                                                   for p in (101,102) for f in ("mem","task")))
            (cache/("armed-"+inv)).write_bytes(encoded(dict(scoped_cache=True)))
            def path(value, **kw):
                return files.get(Path(value).as_posix(), Path(value))
            for m in (native, online, outer):
                mock(m, "Path", path)
            for m in (rt, online, outer):
                def checked(value, **kw):
                    return base / Path(value).name if Path(value).name in job.UNITS else path(value)
                mock(m, "checked_path", checked)
            # Keep all path, module, approval, digest and ledger checks. Only emulate OS metadata.
            actual_stat = Path.stat
            def metadata(p, **kw):
                info = actual_stat(p, **kw)
                if p == peer.path or (p.parent == peer.path and p.is_relative_to(base)):
                    return SimpleNamespace(st_mode=0o40700, st_uid=1000, st_gid=1000)
                if p == cache or p.parent == cache:
                    return SimpleNamespace(st_mode=0o40700 if p == cache else 0o100600, st_uid=222,
                                           st_nlink=1, st_size=info.st_size)
                return info
            mock(Path, "stat", metadata)
            original_lstat = Path.lstat
            mock(Path, "lstat", lambda p: metadata(p) if p == cache or p.parent == cache else original_lstat(p))
            mock(native, "BASE", base)
            mock(native, "WATCH", cache)
            mock(outer, "pins", self.native_pins)
            mock(live, "NativeBackend", self.backend_class)
            mock(live.NativeBackend, "observe", lambda backend: self.f.attach["services"])
            mock(online, "DailyMonitor", self.monitor)
            mock(self.monitor_base, "__init__",
                 lambda monitor, c, deadline: setattr(monitor, "monotonic_end", time.monotonic() + 1740))
            mock(self.monitor_base, "tick", lambda monitor, **kw: None)
            heartbeat = cache/("heartbeat-"+inv)
            heartbeat.write_text(str(time.monotonic()))
            mock(online, "sys", SimpleNamespace(platform="linux"))
            mock(online.socket, "gethostname", lambda: config["target_host"])
            mock(online, "LinuxRunner", lambda *args: self.runner)
            mock(online, "Mailbox", lambda *args, **kw: self.bridge)
            mock(job.units, "verify_running", lambda token: self.assertEqual(token, inv))
            mock(native.subprocess, "check_output",
                 lambda argv, **kw: "0.0.0.0/0 ::/0" if "IPAddressDeny" in argv else "192.0.2.17/32")
            mock(native.socket, "socket", Mock(side_effect=PermissionError(errno.EPERM, "synthetic")))
            fake_os = Mock(wraps=os)
            fake_os.getenv = os.getenv
            fake_os.environ = os.environ
            fake_os.X_OK = os.X_OK
            fake_os.access.return_value = True
            fake_os.geteuid = lambda: 0
            for m in (native, online):
                mock(m, "os", fake_os)
            job.main()
            self.assertEqual(peer.actions, ["FREEZE", "SEAL", "RELEASE"])
            self.assertEqual(rt.read_json(outer.state_path(config))["stage"], "COMPLETE")
            self.assertEqual((base/"invocation").read_text(), inv)
            self.assertEqual(len(list(self.spool.glob("*.json"))), 1)
            heartbeat.write_text(str(time.monotonic() - 7))
            with self.assertRaisesRegex(GateError, "CACHE_SUPERVISOR_MISSING"):
                self.monitor(config, self.f.now + 100).tick()

        def release_mismatch(self, change):
            peer = self.capture(b"")
            original = self.bridge.request
            def respond(action, capture, **kw):
                reply = original(action, capture, **kw)
                if action == "RELEASE":
                    if change == "marker":
                        (peer.path / "captures" / capture / "release.json").write_bytes(b"{}")
                    elif change == "pending":
                        self.persist("PINNED", capture)
                    else:
                        reply["receipt_sha256"] = "f"*64
                return reply
            self.bridge.request = respond
            with self.assertRaisesRegex(GateError, "B2_RELEASE|B2_CONTINUITY"):
                job.execute(*job.commissioned(), "d"*32, time.monotonic())
            self.assertEqual(peer.actions, ["FREEZE", "SEAL", "RELEASE"])
            self.assertEqual(rt.read_json(outer.state_path(self.f.config))["stage"], "HOLD")

        def test_release_mismatch(self):
            self.release_mismatch("reply")

        def test_marker_mismatch(self):
            self.release_mismatch("marker")

        def test_release_pending(self):
            self.release_mismatch("pending")

        def test_witness_drift_before_freeze(self):
            peer = self.capture(b"")
            def verify(c):
                return ("5" if "cat" in self.runner.calls else "4") * 64
            with patch.object(obs, "verify_erasure", verify), self.assertRaisesRegex(GateError, "B2_WITNESS"):
                job.execute(*job.commissioned(), "d"*32, time.monotonic())
            self.assertEqual(peer.actions, [])

        def test_witness_drift_before_transfer(self):
            peer = self.capture(b"")
            def verify(c):
                return ("5" if "SEAL" in peer.actions else "4") * 64
            with patch.object(obs, "verify_erasure", verify), self.assertRaisesRegex(GateError, "B2_WITNESS"):
                job.execute(*job.commissioned(), "d"*32, time.monotonic())
            self.assertEqual(peer.actions, ["FREEZE", "SEAL"])
            self.assertNotIn("backup", self.runner.calls)

        def test_pending_dump(self):
            peer = self.capture(b"INSERT INTO \x60b2_trial_file_cleanup\x60 VALUES (1);")
            with self.assertRaisesRegex(GateError, "B2_DUMP_ERASURE"):
                job.execute(*job.commissioned(), "e"*32, time.monotonic())
            self.assertEqual(peer.actions, ["FREEZE"])
            self.assertNotIn("backup", self.runner.calls)

        def test_approval_scope(self):
            for ref in ("REQ-20261212-ATS-006/WI-20261212-ATS-028",
                        "REQ-20261212-ATS-007/WI-20261212-ATS-031"):
                with self.subTest(ref=ref), self.assertRaises(GateError):
                    checks.authorize(dict(self.authority, approval_ref=ref))

        def test_dispatch_trigger(self):
            row = dict(Restart="no", TriggeredBy=job.units.TIMER, Delegate="no", ProtectControlGroups="yes",
                       NoNewPrivileges="yes", KillMode="control-group",
                       CapabilityBoundingSet="cap_chown cap_dac_override cap_dac_read_search cap_fowner")
            outer.confinement(row, daily=True)
            for value in ("", "unrelated.timer"):
                with self.subTest(trigger=value), self.assertRaises(GateError):
                    outer.confinement(dict(row, TriggeredBy=value), daily=True)

        def test_filesystems(self):
            p = job.COMMISSION / "config.json"
            c = rt.read_json(p)
            del c["expected_filesystems"][c["release_root"]]
            p.write_bytes(encoded(c))
            with self.assertRaisesRegex(GateError, "B2_FILESYSTEM"):
                job.material()

        def test_unparseable_frozen(self):
            peer = self.capture(b"DELIMITER $$")
            with self.assertRaises(GateError):
                job.execute(*job.commissioned(), "e"*32, time.monotonic())
            self.assertEqual(peer.actions, ["FREEZE"])
            self.assertEqual(rt.read_json(outer.state_path(self.f.config))["stage"], "HOLD")
            self.assertEqual(rt.read_json(next(self.spool.glob("*.json")))["payload"]["dispatch_code"], "DISPATCH_FAILED")

        def test_authority(self):
            for mutation in (dict(approval_ref="REQ-20261203-ATS-002/WI-20261204-ATS-001"),
                    dict(approval_ref="REQ-20261212-ATS-005/WI-20261212-ATS-025"),
                    dict(cost_authorized=False), dict(capture_authorized=False), dict(attempts=8),
                    dict(issued_at="2026-12-13T03:01:00+09:00"), dict(bytes_per_attempt=12_000_000_001)):
                with self.assertRaises(GateError):
                    checks.authorize(dict(self.authority, **mutation))
            job.ARM.write_bytes(b"{}")
            with self.assertRaisesRegex(GateError, "B2_ARM_MISMATCH"):
                job.commissioned()
            job.ARM.unlink()
            with self.assertRaises((OSError, GateError)):
                job.commissioned()

        def test_drift(self):
            (job.COMMISSION / "terms-evidence.md").write_bytes(b"changed")
            with self.assertRaisesRegex(GateError, "B2_EXTERNAL_EVIDENCE"):
                self.run_day(0)

        def test_failed_preflight_consumes(self):
            with patch.object(obs, "verify_erasure", return_value="5"*64), self.assertRaisesRegex(GateError, "B2_WITNESS"):
                self.run_day(0)
            with self.assertRaises(FileExistsError):
                self.run_day(0)
            self.assertEqual(self.f.backend.calls, [])
            with self.assertRaises(GateError):
                self.run_day(1)

        def test_dump(self):
            tables = self.f.config["online"]["tables"]
            self.assertEqual(len(tables), 52)
            path = self.base / "database.sql"
            raw = self.dump_bytes(tables)
            path.write_bytes(raw)
            checks.check_dump(self.f.config, path, digest(raw))
            for data in (raw + b"DELIMITER $$", raw + b","*1000001, b"x" * (restore.MAX_SQL + 1)):
                path.write_bytes(data)
                with self.assertRaises(GateError):
                    checks.check_dump(self.f.config, path, digest(data))

        def test_bound(self):
            for key in checks.MAXIMUMS:
                with patch.dict(self.f.config["limits"], {key: checks.MAXIMUMS[key]+1}), self.assertRaisesRegex(GateError, "B2_BOUNDS"):
                    job.execute(self.f.config, self.f.policy, "a"*32, time.monotonic())

    unittest.main(defaultTest="Integrated", verbosity=2)
