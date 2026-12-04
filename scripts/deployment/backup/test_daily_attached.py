"""Finite schedule integration on real local ledgers with synthetic OS/services."""
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import copy
import io
import json
import subprocess
import sys
import unittest
import zipfile

import backup_runtime as runtime
import live_service_capture as live
import online_capture as online
import online_scheduled_dispatch as sched
import outer_recovery as outer
from backup_protocol import GateError, digest, encoded, timestamp
from daily_native.manage import package
from pilot_capture_inputs import stamp
from test_live_service_capture import Backend, fixture
import test_outer_recovery as recovery_fixtures


class DailyTests(unittest.TestCase):
    def setUp(self):
        recovery_fixtures.RecoveryTests.setUp(self)
        original, _, self.attach, self.auth, self.proof, _ = fixture()
        self.config["online"]["app_uid"] = original["online"]["app_uid"]
        self.config["online"]["app_gid"] = original["online"]["app_gid"]
        self.config["online"]["tables"] = original["online"]["tables"]
        self.config["release_root"] = original["release_root"]
        self.config["daily_app_jar"] = self.attach["app_jar"]
        self.config["recovery_gate"]["source_units"] = {k:v["unit"] for k,v in self.attach["services"].items()}
        self.config["cost_model"] = online.DAILY_COST_MODEL
        self.config["limits"].update(seconds=1800,source_bytes=11_000_000_000,dump_bytes=10**7,metadata_bytes=10**7)
        self.config["daily_source_baseline"] = dict(path="/private/baseline", sha256="e"*64)
        self.legacy = copy.deepcopy(self.attach["services"])
        for row in self.attach["services"].values():
            row["installed_exe"] = row.pop("exe")
            row["installed_exe_sha256"] = row.pop("exe_sha256")
            row.pop("netns_inode")
            row["baseline_sha256"] = "e"*64
        self.ledger_dir = Path(self.config["state_dir"]) / "online-scheduled-ledger"
        self.ledger_dir.mkdir(mode=0o700)
        self.pins = {str(self.review): digest(self.review.read_bytes())}
        self.policy = sched.make_daily_policy("ats-pilot-20261205","2026-12-05",self.config,self.pins)
        self.setup_day(0)
        self.mocks = ExitStack()
        self.addCleanup(self.mocks.close)
        # Linux-only input and module custody are covered by their native paths;
        # signed attachments, policy, ownership, file ledgers and state are real here.
        self.mocks.enter_context(patch.object(outer, "pins"))
        self.mocks.enter_context(patch.object(online, "validate_online"))

    def setup_day(self, n):
        self.now = timestamp(self.policy["not_before"]) + 86400*n + 2
        run, start, end = sched.window(self.policy,self.now)
        self.inner = dict(operation="online-capture",run_id=run,config_sha256=digest(encoded(self.config)),
                          not_before=stamp(start),not_after=stamp(end),release_authorized=True)
        self.attach.update(online_config_sha256=self.inner["config_sha256"],online_approval_sha256=digest(encoded(self.inner)),
                           pins_sha256=digest(encoded(self.pins)))
        self.proof.update(run_id=run,subject_sha256=live.subject(self.attach),services_sha256=digest(encoded(self.attach["services"])),
                          observed_at=stamp(start),expires_at=stamp(end+10))
        self.attach["runtime_proof"]["sha256"] = digest(encoded(self.proof))
        self.auth.update(run_id=run,attachment_sha256=digest(encoded(self.attach)),not_before=stamp(start),not_after=stamp(end))
        self.backend = Backend(self.attach["services"],run)
        enter = self.backend.capture
        def capture():
            context = outer.require_owner(self.backend.owner,self.config)
            self.assertEqual(context["daily_run"],run)
            self.assertIsNotNone(context["attempt"])
            receipt = enter()
            good = dict(version=1,protocol=online.PROTOCOL,status="VERIFIED",restore_verified=False,run_id=run,
                        capture_id=receipt["capture_id"],snapshot_id=digest(run.encode()),helpers_ended=True,
                        inventory_verified=True,content_verified=True,captured_at=stamp(self.now),
                        verified_at=stamp(self.now),repository_id=self.config["repository_id"],manifest_sha256="a"*64,
                        dump_sha256="b"*64,content_manifest_sha256="c"*64)
            state = {k:good[k] for k in ("version","run_id","capture_id","snapshot_id","manifest_sha256","dump_sha256")}
            state.update(stage="COMPLETE", updated_at=stamp(self.now), config_sha256=self.inner["config_sha256"],
                         last_good=good,receipt_sha256=digest(encoded(good)))
            runtime.atomic_json(outer.state_path(self.config),state)
            return receipt
        self.backend.capture = capture

    def run_daily(self):
        return sched.dispatch_attached(self.ledger_dir,self.config,self.inner,self.policy,self.pins,self.attach,
                       self.auth,self.proof,self.backend,self.now,clock=lambda:self.now)

    def test_seven_dates_verified_once_under_one_shared_owner(self):
        for day in range(7):
            self.setup_day(day)
            self.assertEqual(self.run_daily()["run_id"],self.inner["run_id"])
            self.assertEqual(self.backend.calls,["show","capture","show","helper-cleanup"])
            with self.assertRaisesRegex(GateError,"DUPLICATE_ATTEMPT|ATTEMPT_BUDGET_EXHAUSTED"):
                self.run_daily()
        with self.assertRaisesRegex(GateError,"POLICY_EXPIRED"):
            self.setup_day(7)
        self.assertEqual(len(list(self.ledger_dir.glob("attempt-*"))),7)

    def test_missed_day_never_catches_up_or_skips_to_next_day(self):
        self.run_daily()
        self.setup_day(2)
        with self.assertRaisesRegex(GateError,"MISSING_DAILY_PREDECESSOR"):
            self.run_daily()
        self.assertEqual(self.backend.calls,[])

    def test_packaged_exporter_validates_two_actual_ledger_results_in_isolation(self):
        # Only the installed archive and standard library are importable. Files from
        # the working checkout cannot silently satisfy a packaging omission.
        bundle = self.root / "candidate"
        with zipfile.ZipFile(io.BytesIO(package())) as archive:
            archive.extractall(bundle)
        program = """
import json, pathlib, runpy, sys
bundle, state_dir, run, day_number, observed = sys.argv[1:]
sys.path.insert(0, bundle)
sys.argv = [str(pathlib.Path(bundle) / "daily_receipt.py"), "--help"]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit as ex:
    assert ex.code == 0
import daily_receipt as receipt
from backup_protocol import encoded
from status_transfer import verify_artifact
root = pathlib.Path(state_dir)
outer = root / "live-service-ledger" / ("attempt-" + run)
sched = root / "online-scheduled-ledger" / ("attempt-" + run)
raw = (root / "online-state.json").read_bytes()
read = lambda path: json.loads(path.read_bytes())
day = receipt.DAYS[int(day_number)]
key = bytes(range(32))
wire = receipt.daily_packet(day, json.loads(raw), raw, read(sched/"claim.json"),
    read(sched/"result.json"), read(outer/"result.json"), read(outer/"claim.json"),
    None, key, observed)
payload = verify_artifact(wire, key, receipt.POLICY, receipt.TARGET, receipt.timestamp(observed))
assert payload["sequence"] == int(day_number) + 1
assert payload["state"]["last_good"]["snapshot_id"] == json.loads(raw)["snapshot_id"]
"""
        policy_hash = digest(encoded(self.policy))
        for day_number in (0, 1):
            self.setup_day(day_number)
            self.run_daily()
            arg = [sys.executable,"-I","-S","-B","-c",program,str(bundle),self.config["state_dir"],
                   self.inner["run_id"],str(day_number),stamp(self.now)]
            result = subprocess.run(arg, cwd=bundle, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads((self.ledger_dir/"identity.json").read_bytes())["policy_sha256"],policy_hash)

    def test_failure_stops_ledger_and_other_days_without_writing_success(self):
        self.backend.capture_error = GateError("GROUP_MEMORY_PRESSURE")
        with self.assertRaisesRegex(GateError,"GROUP_MEMORY_PRESSURE"):
            self.run_daily()
        entry = self.ledger_dir / ("attempt-"+self.inner["run_id"])
        self.assertTrue((entry/"claim.json").is_file())
        self.assertFalse((entry/"result.json").exists())
        self.assertTrue((self.ledger/entry.name/"hold.json").is_file())
        self.setup_day(1)
        with self.assertRaises((GateError,OSError)):
            self.run_daily()
        self.assertEqual(self.backend.calls,[])

    def test_fixture_legacy_proof_and_unattached_executor_not_valid_daily_inputs(self):
        with self.assertRaisesRegex(GateError,"DAILY_ATTACHMENT_REQUIRED"):
            sched.dispatch(self.ledger_dir,self.config,self.inner,self.policy,self.pins,lambda:None,self.now)
        self.attach["services"] = self.legacy
        with self.assertRaisesRegex(GateError,"SERVICE_SHAPE"):
            self.run_daily()

    def test_modified_policy_cannot_extend_or_spend_more(self):
        for change in ({"start_grace_seconds":61},{"start_grace_seconds":45},{"budget":{"max_attempts":8,"per_attempt_bytes":12_000_000_000}},
                       {"expires_at":"2027-01-20T03:29:00+09:00"}):
            with self.subTest(change=change), self.assertRaises(GateError):
                sched.validate_inputs(self.config,self.inner,dict(self.policy,**change),self.pins,self.now)

    def test_daily_owner_rejects_extra_capability_or_different_timer(self):
        row = dict(Restart="no",TriggeredBy="atstudio-daily-backup.timer",Delegate="no",
                   ProtectControlGroups="yes",NoNewPrivileges="yes",KillMode="control-group",CapabilityBoundingSet="cap_chown")
        outer.confinement(row,daily=True)
        for key, value in (("TriggeredBy","other.timer"),("CapabilityBoundingSet","cap_sys_ptrace")):
            with self.assertRaisesRegex(GateError,"OWNER_CONFINEMENT"):
                outer.confinement(dict(row,**{key:value}),daily=True)

    def test_daily_cache_monitor_receives_only_a_fresh_monotonic_heartbeat(self):
        monitor = object.__new__(online.DailyMonitor)
        monitor.heartbeat = self.ledger_dir / "heartbeat"
        with patch.object(online.time, "monotonic", return_value=100.0), patch.object(online.LinuxMonitor, "tick") as regular:
            monitor.heartbeat.write_bytes(b"95.0")
            monitor.tick(force=True)
            regular.assert_called_once_with(force=True)
            for value in (b"94.0", b"101.0", b"nan", b"1"*65):
                monitor.heartbeat.write_bytes(value)
                with self.subTest(value=value), self.assertRaisesRegex(GateError,"CACHE_SUPERVISOR_MISSING"):
                    monitor.tick()
            monitor.heartbeat.unlink()
            with self.assertRaises(OSError):
                monitor.tick()
