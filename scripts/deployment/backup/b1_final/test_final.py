"""Run only against a freshly rendered library in a closed local fixture."""
from io import BytesIO
import copy
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
builder = runpy.run_path(str(HERE / "package.py"))
OUT = builder["OUTPUT"].parent
OUT.mkdir(exist_ok=True)
builder["checked"](OUT, True)
ORIGINAL = "--original" in sys.argv
if ORIGINAL:
    sys.argv.remove("--original")
    builder["archive"](builder["ORIGINAL"], builder["ORIGINAL_SHA"])
    CAPSULE = builder["ORIGINAL"].read_bytes()
else:
    CAPSULE = builder["package"]()
    if builder["OUTPUT"].exists():
        if builder["OUTPUT"].read_bytes() != CAPSULE:
            raise ValueError("OUTPUT_DRIFT")
        CAPSULE = builder["OUTPUT"].read_bytes()
TMP = tempfile.TemporaryDirectory(dir=OUT)
unittest.addModuleCleanup(TMP.cleanup)
with ZipFile(BytesIO(CAPSULE)) as archive:
    archive.extractall(TMP.name)
sys.path[:0] = [TMP.name, str(HERE.parent)]
import final_job as job
import final_policy as policy
import live_service_capture as live
import online_capture as online
import outer_recovery as outer
from backup_protocol import GateError, digest, encoded, timestamp
from pilot_capture_inputs import stamp
import test_live_service_capture as services
import test_online_capture as synthetic
import test_outer_recovery as recovery
import test_pilot_capture_inputs as fixture

NOW = timestamp("2026-12-15T12:00:00+09:00")
HISTORY = sorted(digest(encoded(i)) for i in range(14))
WI041 = builder["BUILD"] / "WI-20261212-ATS-041/b2-daily.zip"
WI041_SHA = "4ef1e795b42f3cd3004352f4b7f3ccee143056e779c3f35e1a2cc93b55c72021"
WI047 = builder["BUILD"] / "WI-20261212-ATS-047/b2-daily.zip"
WI047_SHA = "312641af98ad9bc198e4695a78e34e80dcac303f07ea5f3dd8179a9838ed1a55"
WI047_02 = WI047.parent / "02" / WI047.name
WI047_02_SHA = "ffed2aa3d5219d8adda3e125912551707f9e9c8bd5d6f4816fea202fcf8fd4c3"
WI047_03 = WI047.parent / "03" / WI047.name
WI047_03_SHA = "a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a"
CONSUMERS = [(WI041, WI041_SHA), (WI047, WI047_SHA),
             (WI047_02, WI047_02_SHA), (WI047_03, WI047_03_SHA)]


def authority(config):
    a = dict.fromkeys(policy.PINS, digest(b"fixture"))
    a.update(dict.fromkeys(policy.ASSENTS, True))
    a.update(operation="B1_FINAL_ONCE", approval_ref="REQ-20261214-ATS-999/WI-20261214-ATS-999",
             issued_at=stamp(NOW-120), not_before=stamp(NOW-30), not_after=stamp(NOW+1700),
             run_id="1"*32, attempts=1, estimate_krw=411, repository_id=config["repository_id"],
             historical_sha256=digest(encoded(HISTORY)), prior_state_sha256=digest(b"historical state"))
    return a


def anchor(config, a, services, jar):
    for row in services.values():
        row["installed_exe"] = row.pop("exe")
        row["installed_exe_sha256"] = row.pop("exe_sha256")
        row.pop("netns_inode")
        row["baseline_sha256"] = a["baseline_sha256"]
    config["limits"].update(policy.LIMITS, projected_cost_krw=411, cost_limit_krw=411)
    config.update(daily_app_jar=jar, final_authority=a, final_listing_sha256=digest(b"fixture"),
                  daily_source_baseline=dict(path="/pilot/baseline", sha256=a["baseline_sha256"]),
                  final_ids=HISTORY, pilot_min_start_seconds=1650, repository_layout="existing-bucket-root",
                  repository="s3:https://kridc.object.iwinv.kr/test", s3_bucket_lookup="path",
                  cost_model=policy.MODEL)


def history(f, a):
    run = "2"*32
    with outer.gate(f.config) as owner:
        _, claim = outer.begin_capture(f.config, {"run_id": run}, owner)
        outer.call_capture(f.config, owner)
        prior = dict(version=1, run_id=run, capture_id=str(uuid.UUID(run)), snapshot_id=HISTORY[-1],
                     manifest_sha256="a"*64, dump_sha256="b"*64, captured_at=stamp(NOW-86400))
        good = dict(prior, protocol="ats-online-v1", status="VERIFIED", restore_verified=False,
                    helpers_ended=True, inventory_verified=True, content_verified=True,
                    verified_at=stamp(NOW-86399), repository_id=f.config["repository_id"],
                    content_manifest_sha256="c"*64)
        prior.update(stage="COMPLETE", updated_at=stamp(NOW-86000), config_sha256=digest(encoded(f.config)),
                     last_good=good, receipt_sha256=digest(encoded(good)))
        job.rt.atomic_json(outer.state_path(f.config), prior)
        result = outer.finish_capture(f.config, owner, dict(status="COMPLETE", run_id=run,
                    capture_id=prior["capture_id"], claim_sha256=digest(encoded(claim)),
                    kind="direct-inner", restore_verified=False))
        a.update(prior_state_sha256=digest(encoded(prior)), prior_result_sha256=digest(encoded(result)))
    return prior


class FinalTests(unittest.TestCase):
    def setUp(self):
        for api in ("socket.socket", "subprocess.Popen"):
            self.enterContext(patch(api, side_effect=AssertionError("external effect")))
        self.enterContext(patch.object(tempfile, "tempdir", str(OUT)))

    def test_custody_rebuild_and_no_cli(self):
        if not ORIGINAL:
            self.assertEqual(CAPSULE, builder["package"]())
        self.assertEqual(job.CODE, Path(TMP.name))
        self.enterContext(patch.object(job.rt, "checked_path", side_effect=lambda p, **kw: Path(p)))
        job.custody(digest((job.CODE / "custody.json").read_bytes()))
        with self.assertRaises(GateError):
            job.custody("a"*64)
        with self.assertRaisesRegex(ValueError, "INPUT_SHA"):
            builder["archive"](builder["B1"], "a"*64)
        for source in job.CODE.glob("*.py"):
            with self.subTest(module=source.name), self.assertRaises(SystemExit) as error:
                runpy.run_path(str(source), run_name="__main__")
            self.assertEqual(error.exception.code, 2)

    def test_expired_or_incomplete_authority(self):
        a = authority(services.fixture()[0])
        policy.authorize(a, NOW)
        for key in a:
            with self.subTest(missing=key), self.assertRaises(GateError):
                policy.authorize({k:v for k,v in a.items() if k != key}, NOW)
        for change in (dict(attempts=True), dict(attempts=2), dict(freeze_accepted=False),
                       dict(approval_ref="REQ-20261212-ATS-009/WI-20261212-ATS-043"),
                       dict(not_after=stamp(NOW)), dict(not_before=stamp(NOW+1)),
                       dict(estimate_krw=0), dict(max_daily_attempts=7)):
            with self.subTest(fields=list(change)), self.assertRaises(GateError):
                policy.authorize(dict(a, **change), NOW)

    def test_preparation_is_not_capture_authority(self):
        a = authority(services.fixture()[0])
        for ref in ("REQ-20261212-ATS-010/WI-20261212-ATS-045",
                    "REQ-20261212-ATS-010/WI-20261213-ATS-002",
                    "REQ-20261213-ATS-００１/WI-20261213-ATS-００２",
                    "REQ-20261213-ATS-000/WI-20261213-ATS-001",
                    "REQ-20261213-ATS-001/WI-20261213-ATS-000"):
            with self.subTest(ref=ref), self.assertRaises(GateError):
                policy.authorize(dict(a, approval_ref=ref), NOW)

    def test_approval_calendar_and_issue_date(self):
        a = authority(services.fixture()[0])
        policy.authorize(dict(a, approval_ref="REQ-20261213-ATS-001/WI-20261213-ATS-001"), NOW)
        for dates in (("20261216", "20261216"), ("20261214", "20261213"), ("20261232", "20261232")):
            with self.subTest(dates=dates), self.assertRaises(GateError):
                policy.authorize(dict(a, approval_ref="REQ-%s-ATS-001/WI-%s-ATS-001" % dates), NOW)

    def test_assembly_subject_cost_and_conflicts(self):
        f = fixture.PilotInputTests()
        f.setUp()
        a = authority(f.config)
        anchor(f.config, a, f.obs["services"], f.obs["app_jar"])
        f.now, f.max_not_after = NOW, NOW+1699
        f.obs.update(observed_at=stamp(NOW-3), scenario=policy.scenario(a, f.sha))
        rows = f.assemble()
        self.assertEqual(len(rows), 10)
        self.assertFalse(rows["attachment-authority.json"]["service_control_authorized"])
        self.assertEqual(rows["online-approval.json"]["config_sha256"], digest(encoded(rows["online-v2.json"])))
        for mapping, change in ((f.obs["scenario"], dict(estimate_krw=264)),
                                (f.obs, dict(observed_at=stamp(NOW-451))),
                                (f.config, dict(final_listing_sha256="d"*64)),
                                (f.config["limits"], dict(source_bytes=12_000_000_000)),
                                (f.config, dict(repository="s3:https://invalid.example/any")),
                                (f.config, dict(s3_bucket_lookup="dns")),
                                (a, dict(prior_state_sha256="e"*64))):
            with self.subTest(fields=list(change)), patch.dict(mapping, change), self.assertRaises(GateError):
                f.assemble()
        f.max_not_after = NOW + 1649
        with self.assertRaisesRegex(GateError, "PILOT_FREEZE_HEADROOM"):
            f.assemble()

    def prepare(self, failure=None):
        f = recovery.RecoveryTests()
        self.addCleanup(f.doCleanups)
        f.setUp()
        a = authority(f.config)
        self.prior = history(f, a)
        config, inner, attachment, auth, proof, _ = services.fixture()
        f.config["online"].update({k: config["online"][k] for k in ("app_uid", "app_gid", "tables")})
        f.config["recovery_gate"]["source_units"] = {k:v["unit"] for k,v in attachment["services"].items()}
        jar = f.root / "release_root/app.jar"
        attachment.update(app_jar=str(jar), app_jar_sha256=digest(jar.read_bytes()))
        anchor(f.config, a, attachment["services"], str(jar))
        for row in (inner, auth):
            row.update(not_before=stamp(NOW-1), not_after=stamp(NOW+1699))
        proof.update(observed_at=stamp(NOW-2), expires_at=stamp(NOW+1900),
                     services_sha256=digest(encoded(attachment["services"])))
        pins = {str(f.review): digest(f.review.read_bytes())}
        f.inner, f.attachment, f.authority, f.proof, f.pins = inner, attachment, auth, proof, pins
        services.LiveServiceTests.bind(f)
        f.approval = inner
        backend = services.Backend(attachment["services"], inner["run_id"])
        capture, peer, runner = f.capture(failure)
        backend.capture = capture.run
        run = runner.run

        def db(argv, cap, output=None, **kwargs):
            tables = f.config["online"]["tables"]
            if argv[0] == "synthetic-mysql":
                return synthetic.result("".join(t + "\tBASE TABLE\tInnoDB\n" for t in tables).encode())
            if argv[0] == "synthetic-dump":
                self.assertEqual(peer.phase, "FROZEN")
                if failure == "dump":
                    return synthetic.result(b"", 1)
                data = "".join(f"CREATE TABLE `{t}` (id bigint);\n" for t in tables).encode()
                job.rt.create_bytes(output, data)
                return synthetic.result(data)
            return run(argv, cap, output, **kwargs)

        runner.run = db
        path = live.linux_path
        self.enterContext(patch.object(live, "linux_path", lambda p: p if p == str(jar) else path(p)))
        self.enterContext(patch.object(outer, "pins"))
        self.enterContext(patch.object(online, "validate_online"))
        self.enterContext(patch.object(online, "utc_now", return_value=stamp(NOW)))
        self.enterContext(patch.object(online.time, "time", return_value=NOW))
        self.enterContext(patch.dict(os.environ, ATSTUDIO_BACKUP_STARTED_MONOTONIC=str(time.monotonic())))
        self.rows = dict(config=f.config, online_approval=inner, attachment=attachment, authority=auth,
                         runtime_proof=proof, pins=pins)
        self.backend, self.f = backend, f
        f.entry = f.ledger / ("attempt-" + inner["run_id"])
        f.capture_instance, f.peer, f.runner = capture, peer, runner
        return f

    def execute(self, inventory=lambda x: list(reversed(x))):
        return job.capture_once(self.rows, self.backend, self.prior, stamp(NOW-2), inventory, lambda: NOW)

    def entry(self, fault=None):
        """Exercise the real archive entry through attach_v2, NativeBackend.capture and execute.

        Replace platform, service, storage and process calls with closed Windows fixtures.
        """
        f = self.prepare()
        cfg = f.config
        a = cfg["final_authority"]
        a["custody_sha256"] = digest((job.CODE / "custody.json").read_bytes())
        cfg.pop("final_listing_sha256")
        f.base = f.root / "final"
        f.base.mkdir()
        f.folder = f.base / "attempt"
        controls = f.root / "external"
        controls.mkdir()
        (controls / "terms.md").write_bytes(b"fixture")
        (controls / "authority.json").write_bytes(encoded(a))
        (controls / "historical.json").write_bytes(encoded(HISTORY))
        f.pin = digest(encoded(a))
        def replace(target, key, value):
            return self.enterContext(patch.object(target, key, value, create=True))

        replace(job, "BASE", f.base)
        elapsed = [0]
        replace(job, "time", SimpleNamespace(time=lambda: NOW + elapsed[0],
                                             monotonic=lambda: time.monotonic() + elapsed[0]))
        replace(job, "EXTERNAL", controls)
        replace(job, "confinement", lambda *_: None)
        replace(job.final_scope, "capture_scope", lambda: None)
        replace(job.rt, "checked_path", lambda p, **kw: Path(p))
        replace(job.inputs, "checked_path", job.rt.checked_path)
        replace(job.inputs, "linux_path", lambda p: p)
        replace(live, "checked_path", job.rt.checked_path)
        linux_path = live.linux_path
        replace(live, "linux_path", lambda p: p if Path(p).parent == f.folder else linux_path(p))
        replace(live.NativeBackend, "observe", lambda _: copy.deepcopy(f.attachment["services"]))
        replace(sys, "platform", "linux")
        replace(sys, "executable", str(f.review))
        replace(os, "geteuid", lambda: 0)
        replace(os, "umask", lambda _: 0)
        replace(online.signal, "signal", lambda *args: None)
        replace(online.socket, "gethostname", lambda: cfg["target_host"])
        replace(online, "LinuxRunner", lambda *_: f.runner)
        replace(online, "Mailbox", lambda *args, **kwargs: f.capture_instance.mailbox)
        replace(online, "DailyMonitor", lambda *_: SimpleNamespace(
            monotonic_end=time.monotonic() + 1740, tick=lambda **kw: None))
        replace(online, "checked_setting_source", lambda *args: None)
        replace(os, "access", lambda *_: True)

        for key in ("cache_dir", "temp_dir"):
            directory = f.root / key
            directory.mkdir()
            cfg[key] = str(directory)
        for key in ("password_file", "aws_credentials_file", "mysql_defaults_file"):
            cfg[key] = str(f.review)
        cfg["recovery_gate"]["python_sha256"] = digest(f.review.read_bytes())
        cfg["hook_binary"] = str(job.CODE / "online_capture.py")
        cfg["hook_sha256"] = digest(Path(cfg["hook_binary"]).read_bytes())
        cfg["restic_binary"] = str(f.review)
        cfg["restic_sha256"] = cfg["recovery_gate"]["python_sha256"]
        on = cfg["online"]
        on["bridge_seconds"] = 1
        on["proofs"] = {}
        on["machine_sha256"], on["boot_sha256"] = digest(b"machine"), digest(b"boot")
        for key in ("mysql", "mysqldump"):
            on[key + "_sha256"] = cfg["restic_sha256"]
        roots = [cfg[k] for k in ("public_root", "private_root", "release_root", "state_dir",
                                  "work_dir", "cache_dir", "temp_dir")] + cfg["settings"]
        cfg["expected_filesystems"] = {p: Path(p).stat().st_dev for p in roots}
        prepared, _ = job.inputs.bind_config(cfg, job.CODE, policy.MODEL)
        replace(job, "prepare_config", lambda *_: copy.deepcopy(prepared))

        class HostPath(type(Path())):
            def read_bytes(self):
                if self.as_posix() == "/etc/machine-id":
                    return b"machine"
                if self.as_posix() == "/proc/sys/kernel/random/boot_id":
                    return b"boot"
                return super().read_bytes()

            def stat(self, **kwargs):
                if self.is_relative_to(f.peer.path):
                    return SimpleNamespace(st_uid=on["app_uid"], st_gid=on["app_gid"], st_mode=0o40700)
                return super().stat(**kwargs)

        replace(online, "Path", HostPath)
        replace(online, "checked_path", lambda p, **kw: HostPath(
            f.review if p in ("synthetic-mysql", "synthetic-dump") else p))
        observer = fixture.PilotInputTests()
        observer.setUp()
        listing = dict(snapshots=HISTORY)
        obs = dict(observer.obs, observed_at=stamp(NOW-1), services=f.attachment["services"],
                   app_jar=f.attachment["app_jar"], app_jar_sha256=f.attachment["app_jar_sha256"],
                   machine_sha256=on["machine_sha256"], boot_sha256=on["boot_sha256"],
                   scenario=policy.scenario(a, digest(encoded(listing))), recovery_snapshot_id=HISTORY[-1])
        f.stages = []
        def checkpoint(stage):
            f.stages.append((stage, len(f.locks)))
            if fault == stage:
                lock = Path(cfg["lock_file"])
                lock.rename(lock.with_suffix(".original"))
                lock.write_bytes(b"")

        def observe(*_):
            checkpoint("observe")
            if fault == "late":
                elapsed[0] = 60
            return listing, obs

        assemble = job.inputs.assemble
        def bind(*args, **kwargs):
            checkpoint("assemble")
            result = assemble(*args, **kwargs)
            if fault == "drift":
                result["online-v2.json"]["target_host"] = "changed"
            return result

        def storage(*_):
            checkpoint("storage")
            ids = HISTORY + [synthetic.SNAPSHOT]
            if fault == "post":
                ids[0] = ids[1]
            if fault == "expiry":
                elapsed[0] = 1700
            if fault == "release":
                path = f.peer.path / "captures" / str(uuid.UUID(a["run_id"])) / "release.json"
                path.rename(path.with_suffix(".original"))
                path.write_bytes(b"{}")
            return dict(snapshots=ids), None, None, None, ids[-1]

        create = job.rt.create_bytes
        def publish(path, data):
            if path.name in {"storage-baseline.json", "b1-pins.json"}:
                checkpoint(path.name)
            create(path, data)

        replace(job.observe, "observe", observe)
        replace(job.inputs, "assemble", bind)
        replace(job.observe, "storage", storage)
        replace(job.rt, "create_bytes", publish)
        return f

    def test_entry_continuous_gate_and_single_claim(self):
        f = self.entry()
        self.assertEqual(job.run_once(f.pin), dict(status="REVIEW_REQUIRED", original=14,
                                                   added=1, restore_verified=False))
        self.assertEqual(f.stages, [(s, 2) for s in ("observe", "assemble", "storage",
                                                     "storage-baseline.json", "b1-pins.json")])
        self.assertFalse(f.locks)
        baseline = job.record(f.folder / "storage-baseline.json")
        pins = job.record(f.folder / "b1-pins.json")
        self.check_consumers(baseline, pins, f.config["repository_id"])
        with self.assertRaises(FileExistsError):
            job.run_once(f.pin)
        self.assertEqual(f.runner.calls.count("backup"), 1)

    def test_entry_lock_replaced_before_capture(self):
        f = self.entry("assemble")
        with self.assertRaisesRegex(GateError, "OPERATIONS_LOCK_REPLACED"):
            job.run_once(f.pin)
        self.assertFalse(f.peer.actions)
        self.assertFalse(f.entry.exists())

    def test_entry_configuration_drift_stops_before_claim(self):
        f = self.entry("drift")
        with self.assertRaisesRegex(GateError, "FINAL_CONFIG_DRIFT"):
            job.run_once(f.pin)
        self.assertFalse(f.peer.actions)
        self.assertFalse(f.entry.exists())

    def test_entry_observation_outside_start_grace(self):
        f = self.entry("late")
        with self.assertRaisesRegex(GateError, "FINAL_START_GRACE"):
            job.run_once(f.pin)
        self.assertFalse(f.peer.actions)
        self.assertFalse(f.entry.exists())

    def test_entry_expired_during_post_read(self):
        f = self.entry("expiry")
        with self.assertRaisesRegex(GateError, "FINAL_SEQUENCE"):
            job.run_once(f.pin)
        self.assertTrue((f.entry / "result.json").is_file())
        self.assertFalse((f.folder / "b1-pins.json").exists())

    def test_entry_release_drift_during_post_read(self):
        f = self.entry("release")
        with self.assertRaisesRegex(GateError, "FINAL_MAILBOX_CHANGED"):
            job.run_once(f.pin)
        self.assertTrue((f.entry / "result.json").is_file())
        self.assertFalse((f.folder / "b1-pins.json").exists())

    def test_entry_lock_replaced_during_post_read(self):
        f = self.entry("storage")
        with self.assertRaisesRegex(GateError, "OPERATIONS_LOCK_REPLACED"):
            job.run_once(f.pin)
        self.assertTrue((f.entry / "result.json").is_file())
        self.assertFalse((f.folder / "storage-baseline.json").exists())

    def test_entry_post_read_conflict_retains_capture(self):
        f = self.entry("post")
        with self.assertRaisesRegex(GateError, "FINAL_INVENTORY"):
            job.run_once(f.pin)
        self.assertTrue((f.entry / "result.json").is_file())
        self.assertFalse((f.folder / "b1-pins.json").exists())
        with self.assertRaises(FileExistsError):
            job.run_once(f.pin)
        self.assertEqual(f.runner.calls.count("backup"), 1)

    def check_consumers(self, baseline, pins, repository):
        authority = dict(pins, issued_at=stamp(NOW+3))
        expected = HISTORY + [synthetic.SNAPSHOT]
        checks = [policy.b1_cutover.approved]
        for path, pin in CONSUMERS:
            evening = builder["archive"](path, pin)["b1_cutover.py"]
            context = {"__name__": "evening_bridge"}
            exec(compile(evening, path.parent.name + "/b1_cutover.py", "exec"), context)
            checks.append(context["approved"])
        for accept in checks:
            self.assertEqual(accept(baseline, authority, repository), expected)
            with self.assertRaises(GateError):
                accept(baseline, dict(authority, b1_result_sha256="b"*64), repository)

    def test_capture_exact_handoff_and_no_replay(self):
        f = self.prepare()
        baseline, pins = self.execute()
        self.assertEqual(f.peer.actions, ["FREEZE", "SEAL", "RELEASE"])
        self.check_consumers(baseline, pins, f.config["repository_id"])
        with self.assertRaisesRegex(GateError, "FINAL_CHANGED"):
            self.execute()
        self.assertEqual(f.runner.calls.count("backup"), 1)

    def test_predecessor_and_orphan_hold(self):
        f = self.prepare()
        a = f.config["final_authority"]
        for key in ("prior_state_sha256", "historical_sha256", "prior_result_sha256"):
            with patch.dict(a, {key:"c"*64}), self.assertRaises(GateError):
                self.execute()
        (f.ledger / ("attempt-" + "3"*32)).mkdir()
        with self.assertRaises(GateError):
            self.execute()
        self.assertEqual(f.peer.actions, [])
        self.assertEqual(outer.raw_state(f.config), encoded(self.prior))

    def test_ambiguous_post_listing_never_retries(self):
        f = self.prepare()
        with self.assertRaisesRegex(GateError, "FINAL_INVENTORY"):
            self.execute(lambda x: x[:-1] + [x[0]])
        self.assertTrue((f.entry / "result.json").is_file())
        with self.assertRaises(GateError):
            self.execute()
        self.assertEqual(f.runner.calls.count("backup"), 1)

    def test_failed_transfer(self):
        f = self.prepare("transfer")
        with self.assertRaises(GateError):
            self.execute()
        self.assertEqual(f.peer.actions, ["FREEZE", "SEAL"])
        self.assertTrue((f.entry / "hold.json").is_file())
        self.assertEqual(f.runner.calls.count("backup"), 1)
        with self.assertRaises(GateError):
            self.execute()
        self.assertEqual(f.runner.calls.count("backup"), 1)

    def test_reused_snapshot_stops_before_release(self):
        f = self.prepare()
        with patch.object(synthetic, "SNAPSHOT", HISTORY[0]), self.assertRaisesRegex(GateError, "FINAL_REUSED_SNAPSHOT"):
            self.execute()
        self.assertTrue((f.entry / "hold.json").is_file())
        self.assertEqual(f.peer.actions, ["FREEZE", "SEAL"])

    def test_inventory_requires_exact_members(self):
        policy.inventory(HISTORY, list(reversed(HISTORY)))
        for actual in (HISTORY[1:], HISTORY + ["a"*64], HISTORY[1:] + [HISTORY[1]],
                       HISTORY[:-1] + ["a"*64], HISTORY[:-1] + [HISTORY[-1].upper()]):
            with self.assertRaises(GateError):
                policy.inventory(HISTORY, actual)

    def test_lost_release_cannot_be_replayed(self):
        f = self.prepare("lost-release")
        with self.assertRaises(GateError):
            self.execute()
        self.assertTrue((f.entry / "hold.json").is_file())
        self.assertFalse((f.entry / "result.json").exists())
        with self.assertRaises(GateError):
            self.execute()
        self.assertEqual(f.peer.actions, ["FREEZE", "SEAL", "RELEASE"])
        self.assertEqual(f.runner.calls.count("backup"), 1)

    def test_identity_drift_holds_after_release(self):
        f = self.prepare()
        self.backend.change_after = True
        with self.assertRaises(GateError):
            self.execute()
        self.assertTrue((f.entry / "hold.json").is_file())
        self.assertFalse((f.entry / "result.json").exists())
        self.assertEqual(f.peer.actions, ["FREEZE", "SEAL", "RELEASE"])

    def test_failed_dump_separate_recovery_preserves_hold(self):
        f = self.prepare("dump")
        with self.assertRaises(GateError):
            self.execute()
        self.assertEqual(f.peer.actions, ["FREEZE"])
        held = (f.entry / "hold.json").read_bytes()
        approval = f.make_approval("INNER_RECONCILED", "ABANDON_BEFORE_SEAL")
        resolution = f.dispose(approval, clock=lambda: NOW)
        self.assertFalse(resolution["capture_success_asserted"])
        self.assertEqual(f.dispose(approval, clock=lambda: NOW), resolution)
        self.assertEqual(f.calls, 1)
        self.assertEqual((f.entry / "hold.json").read_bytes(), held)
        self.assertNotIn("backup", f.runner.calls)


if __name__ == "__main__":
    unittest.main()
