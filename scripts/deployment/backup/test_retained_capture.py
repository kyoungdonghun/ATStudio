"""First transfer of a synthetic sealed database, using the existing backup and release protocol."""
from datetime import datetime, timezone
from contextlib import nullcontext
import os
from pathlib import Path
import time
import unittest
from unittest.mock import patch
import uuid

from backup_protocol import GateError, digest, encoded
import backup_runtime as rt
import online_capture as online
import test_online_capture as fixtures


class RetainedTests(unittest.TestCase):
    def setUp(self):
        fixtures.OnlineCaptureTests.setUp(self)
        settings = Path(self.config["settings"][0])
        settings.unlink()
        settings.mkdir()
        self.approval["config_sha256"] = digest(encoded(self.config))
        original, self.peer, self.runner = fixtures.OnlineCaptureTests.capture(self)
        with patch.object(original, "files", side_effect=GateError("GROUP_MEMORY_PRESSURE")):
            with self.assertRaises(GateError):
                original.run()
        self.original = original
        self.prior = original.state_path.read_bytes()
        state = rt.read_json(original.state_path)
        self.directory = self.root / "completion" / self.approval["run_id"]
        self.directory.parent.mkdir()
        self.recovery = {k:state[k] for k in ("run_id","capture_id","captured_at","manifest_sha256","dump_sha256","config_sha256")}
        self.recovery.update(operation="complete-retained-online",resolution="COMPLETE_RETAINED_PRETRANSFER",
                    recovery_id=str(uuid.uuid4()),original_approval_sha256=digest(encoded(self.approval)),
                    state_sha256=digest(self.prior),completion_dir=str(self.directory),
                    not_before=datetime.now(timezone.utc).isoformat(),
                    not_after=datetime.fromtimestamp(time.time()+600, timezone.utc).isoformat(),
                    repository_id=self.config["repository_id"],settings_files_empty=True,
                    release_files_sha256=digest(encoded({"app.jar":digest(b"synthetic jar")})),
                    source_attestation_sha256="a"*64,repository_attestation_sha256="b"*64,termination_evidence_sha256="c"*64)

    def complete(self):
        with patch.object(online.outer,"require_owner"), patch.object(online,"checked_path",side_effect=lambda p,**kw:Path(p)):
            return online.complete_retained(self.config,self.approval,self.recovery,self.runner,
                    self.original.mailbox,lambda:None,self.directory,owner=object())

    def test_first_transfer_of_held_capture_and_replay(self):
        self.assertEqual(self.complete()["status"],"COMPLETE")
        state=rt.read_json(self.original.state_path)
        self.assertEqual(state["captured_at"],self.recovery["captured_at"])
        self.assertEqual(state["last_good"]["dump_sha256"],self.recovery["dump_sha256"])
        self.assertEqual((self.directory/"original-hold.json").read_bytes(),self.prior)
        self.assertFalse((self.original.directory/"manifest.json").exists())
        self.assertEqual(self.complete()["status"],"COMPLETE")
        self.assertEqual(self.runner.calls.count("backup"),1)
        self.assertEqual(self.peer.actions.count("RELEASE"),1)

    def test_lost_ack_after_java_release_has_no_second_transfer_or_release(self):
        release=online.RetainedCapture.release
        def interrupted(instance,*args):
            release(instance,*args)
            raise GateError("TEST_ACK_LOST")
        with patch.object(online.RetainedCapture,"release",interrupted),self.assertRaisesRegex(GateError,"TEST_ACK_LOST"):
            self.complete()
        self.assertEqual(self.original.state_path.read_bytes(),self.prior)
        self.assertEqual(self.complete()["status"],"COMPLETE")
        self.assertEqual(self.peer.actions.count("RELEASE"),1)
        self.assertEqual(self.runner.calls.count("backup"),1)

    def test_changed_jar_blocks_before_first_transfer(self):
        (Path(self.config["release_root"])/"app.jar").write_bytes(b"changed")
        with self.assertRaisesRegex(GateError,"RETAINED_(SOURCE|RELEASE)_CHANGED"):
            self.complete()
        self.assertNotIn("backup",self.runner.calls)
        self.assertEqual(self.original.state_path.read_bytes(),self.prior)

    def test_changed_setting_blocks_before_first_transfer(self):
        (Path(self.config["settings"][0])/"changed").write_bytes(b"changed")
        with self.assertRaisesRegex(GateError,"RETAINED_"):
            self.complete()
        self.assertNotIn("backup",self.runner.calls)
        self.assertEqual(self.original.state_path.read_bytes(),self.prior)

    def test_uncertain_prior_transfer_is_never_retried(self):
        (self.original.directory/"files.txt").write_text("unknown")
        with self.assertRaisesRegex(GateError,"RETAINED_TRANSFER_UNCERTAIN"):
            self.complete()
        self.assertEqual(self.original.state_path.read_bytes(),self.prior)
        self.assertNotIn("backup",self.runner.calls)

    def test_readback_failure_never_claims_success_or_releases(self):
        self.runner.failure = "content"
        with self.assertRaisesRegex(GateError,"SNAPSHOT_CONTENT_HASH"):
            self.complete()
        self.assertEqual(self.original.state_path.read_bytes(),self.prior)
        self.assertNotIn("RELEASE",self.peer.actions)
        with self.assertRaises((GateError,OSError)):
            self.complete()
        self.assertEqual(self.runner.calls.count("backup"),1)

    def test_verified_output_accepts_original_restore_reader(self):
        import online_restore
        # bind_capture also enforces POSIX member paths, unavailable on Windows fixtures.
        self.complete()
        params = {"limits":self.config["limits"],"online_state_path":str(self.original.state_path),
                  "repository_id":self.config["repository_id"],"capture_config_sha256":self.recovery["config_sha256"]}
        path_check = patch.object(online_restore,"linux_path",side_effect=lambda p:p) if os.name=="nt" else nullcontext()
        with path_check:
            receipt, members=online_restore.bind_capture(self.directory,params)
        self.assertEqual(receipt["captured_at"],self.recovery["captured_at"])
        self.assertIn(str(self.directory/"database.sql"),members)
