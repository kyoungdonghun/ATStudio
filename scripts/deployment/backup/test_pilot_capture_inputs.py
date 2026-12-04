"""Offline Linux-path fixtures for WI009 assembler. No native reads or repository writes."""
from contextlib import ExitStack
from pathlib import PurePosixPath
import unittest
from unittest.mock import patch

from backup_protocol import GateError, digest, encoded, timestamp
import live_service_capture as live
import pilot_capture_inputs as pilot
import online_scheduled_dispatch as scheduler
from test_live_service_capture import fixture


class FixturePath(PurePosixPath):
    def is_file(self):
        return True

    def resolve(self):
        return self


class PilotInputTests(unittest.TestCase):
    def setUp(self):
        self.config, self.inner, attach, _, _, _ = fixture()
        self.now = timestamp("2026-12-03T18:10:00+09:00")
        self.run = "1"*32
        self.max_not_after = self.now + 1650
        self.sha = digest(b"fixture")
        self.config.update(pilot_min_start_seconds=1593, repository="s3:https://kridc.object.iwinv.kr/test", repository_layout="existing-bucket-root",
                           s3_bucket_lookup="path", hook_binary="/pilot/code/online_capture.py", hook_sha256=self.sha,
                           recovery_gate=dict(version=2, owner_unit="fixture-helper.service",
                                              source_units={k:v["unit"] for k,v in attach["services"].items()},
                                              python_sha256=self.sha, systemctl_sha256=self.sha))
        self.config["limits"].update(seconds=1800, projected_cost_krw=264, cost_limit_krw=264)
        self.obs = dict(observed_at=pilot.stamp(self.now-15), repository_id=self.config["repository_id"],
                        machine_sha256="d"*64, boot_sha256="e"*64,
                        services=attach["services"], app_jar=attach["app_jar"], app_jar_sha256=self.sha,
                        evidence=dict.fromkeys(("target","repository_acl","recovery_access","cost","runtime"),self.sha),
                        private_repository_verified=True, exact_snapshot_read_verified=True, recovery_snapshot_id=self.sha,
                        target_checks=dict.fromkeys(pilot.TARGET_CHECKS,True),
                        runtime_checks=dict.fromkeys(live.REQUIRED_ASSERTIONS,True), effective_mode=dict(live.EFFECTIVE_MODE),
                        scenario=dict(approval_ref="REQ-20261203-ATS-002/WI-20261203-ATS-009",new_storage_bytes=12_000_000_000,
                                      reference_days=30,estimate_krw=264,retained_until_review=True,
                                      internal_api_and_transfer_free=True,one_capture_only=True,no_automatic_prune=True,
                                      not_a_hard_cap=True,route_evidence_sha256=self.sha,terms_evidence_sha256=self.sha))

    def assemble(self, daily=False):
        with ExitStack() as stack:
            stack.enter_context(patch.object(pilot,"Path",FixturePath))
            stack.enter_context(patch.object(pilot,"checked_path",side_effect=lambda p,**kw:FixturePath(p)))
            stack.enter_context(patch.object(pilot.outer,"raw_state",return_value=b"historical state"))
            stack.enter_context(patch.object(pilot.outer,"read",return_value=b"fixture"))
            stack.enter_context(patch.object(pilot,"hash_file",return_value=(7,self.sha)))
            stack.enter_context(patch.object(pilot.sys,"executable","/usr/bin/python3.12"))
            schedule = None
            if daily:
                config, pins = pilot.bind_config(self.config, "/pilot/code", pilot.online.DAILY_COST_MODEL)
                schedule = scheduler.make_daily_policy("ats-pilot-20261205", "2026-12-05", config, pins)
                self.run = scheduler.window(schedule, self.now)[0]
            return pilot.assemble(self.config,self.obs,"/pilot/code","/pilot/inputs",self.run,self.now,
                                  max_not_after=self.max_not_after, schedule=schedule)

    def test_daily_assembly_preserves_stable_policy_and_binds_each_date(self):
        self.config.update(daily_app_jar=self.obs["app_jar"],
                           daily_source_baseline=dict(path="/pilot/baseline", sha256=self.sha))
        for row in self.obs["services"].values():
            row["installed_exe"] = row.pop("exe")
            row["installed_exe_sha256"] = row.pop("exe_sha256")
            row["baseline_sha256"] = self.sha
            row.pop("netns_inode")
        cost = self.obs["scenario"]
        cost.update(approval_ref="REQ-20261203-ATS-002/WI-20261204-ATS-001", max_daily_attempts=7)
        del cost["one_capture_only"]
        runs = []
        subjects = []
        for day in (5, 6):
            self.now = timestamp(f"2026-12-{day:02d}T03:00:05+09:00")
            self.max_not_after = self.now + 1735
            self.obs["observed_at"] = pilot.stamp(self.now - 4)
            rows = self.assemble(daily=True)
            runs.append(rows["online-approval.json"]["run_id"])
            subjects.append(rows["capture-proof-cost.json"]["subject_sha256"])
            self.assertEqual(rows["capture-proof-cost.json"]["prior_state_sha256"],digest(b"historical state"))
            self.assertEqual(timestamp(rows["online-approval.json"]["not_before"]), self.now - 5)
            self.assertEqual(timestamp(rows["online-approval.json"]["not_after"]), self.max_not_after)
        self.assertNotEqual(*runs)
        self.assertEqual(*subjects)

    def test_proofs_bound_to_actual_observations_and_existing_state(self):
        rows = self.assemble()
        self.assertEqual(len(rows),10)
        self.assertEqual(rows["capture-proof-cost.json"]["prior_state_sha256"],digest(b"historical state"))
        self.assertEqual(rows["online-approval.json"]["config_sha256"],digest(encoded(rows["online-v2.json"])))
        self.assertIs(rows["attachment-authority.json"]["service_control_authorized"],False)
        self.assertEqual(timestamp(rows["online-approval.json"]["not_after"]),self.max_not_after)

    def test_elapsed_preparation_cannot_extend_window_or_freeze(self):
        rows = self.assemble()
        with self.assertRaisesRegex(GateError, "PILOT_FREEZE_HEADROOM"):
            pilot.online.verify_pilot_window(rows["online-v2.json"], rows["online-approval.json"], self.now,
                                             monotonic_remaining=1592)
        self.max_not_after = self.now + 1592
        with self.assertRaisesRegex(GateError, "PILOT_FREEZE_HEADROOM"):
            self.assemble()
        self.max_not_after = self.now + 1800
        with self.assertRaisesRegex(GateError, "PILOT_SERVICE_DEADLINE"):
            self.assemble()

    def test_other_repository_stale_observation_or_unproven_fence(self):
        for key,value in (("repository_id","3"*64),("observed_at",pilot.stamp(self.now-451)),
                          ("target_checks",{**self.obs["target_checks"],"all_media_mutations_fenced":False})):
            with self.subTest(key=key), patch.dict(self.obs,{key:value}), self.assertRaises(GateError):
                self.assemble()
