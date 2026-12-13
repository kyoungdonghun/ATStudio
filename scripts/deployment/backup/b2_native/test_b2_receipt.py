"""Real local attached ledgers and PC journal with synthetic services, inputs and clocks."""
from contextlib import ExitStack
from datetime import date, timedelta
import json
import os
import runpy
from pathlib import Path
import secrets
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import b2_receipt as receipt
import b2_checks
from backup_protocol import GateError, digest, encoded
import daily_windows
from pilot_capture_inputs import stamp
from scheduled_dispatch import safe_path
import test_daily_attached


def fake_custody(stack, fixture):
    spool = fixture.root / "b2-spool"
    spool.mkdir()
    (spool / "probe").write_bytes(("ATSMON2 " + fixture.policy["policy_id"] + "\n").encode())
    stack.enter_context(patch.object(receipt, "_custody", return_value=(spool, secrets.token_bytes(32))))
    stack.enter_context(patch.object(receipt, "trusted", safe_path))
    stack.enter_context(patch.object(receipt, "_mode", lambda fd: None))
    stack.enter_context(patch.object(receipt, "utc_now", lambda: stamp(fixture.now)))

    def fake_owner(config):
        invocation = Path(config["online"]["proofs"]["target"]["path"]).parent.name
        return dict(version=2, properties=dict(InvocationID=invocation), unit=config["recovery_gate"]["owner_unit"],
                    machine_sha256=config["online"]["machine_sha256"], boot_sha256=config["online"]["boot_sha256"],
                    source={role: dict(process=row) for role, row in fixture.attach["services"].items()})

    stack.enter_context(patch.object(receipt.outer, "native_owner", fake_owner))
    return spool


class ReceiptTests(unittest.TestCase):
    first = date(2026, 12, 29)

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        for api in ("socket.socket", "subprocess.Popen"):
            stack.enter_context(patch(api, side_effect=AssertionError("unexpected external effect")))
        f = self.f = test_daily_attached.DailyTests()
        stack.callback(lambda: self.assertFalse(f.root.exists()))
        stack.callback(f.doCleanups)
        f.setUp()
        self.baseline = [digest(encoded(["prior", i])) for i in range(14)]
        f.config["b2_baseline"] = dict(original_snapshots=self.baseline, prior_snapshot_id=self.baseline[-1])
        f.config["b2_authority"] = dict(predecessor_sha256="a" * 64)
        self.check_witness = stack.enter_context(patch.object(b2_checks, "check_witness"))
        linux_path = receipt.live.linux_path
        def fixture_path(value):
            path = Path(value)
            if path.parent.parent == f.root / "inputs" and path.name == "attachment-runtime-proof.json":
                return value
            return linux_path(value)

        stack.enter_context(patch.object(receipt.live, "linux_path", fixture_path))
        self.pc = daily_windows.load_file("offline_pc", HERE.parent / "daily_windows.py")
        self.pc.POLICY = "ats-pilot-20261229"
        self.pc.DAYS = tuple(self.first + timedelta(days=i) for i in range(7))
        self.pc.window = lambda day: (self.start(day), self.start(day) + 1800)
        self.db = self.pc.sqlite3.connect(":memory:")
        stack.callback(self.db.close)
        f.policy = receipt.schedule.make_daily_policy("ats-pilot-20261229", str(self.first), f.config, f.pins)
        self.spool = fake_custody(stack, f)
        self.state = receipt.outer.state_path(f.config)
        self.select(0)

    def start(self, day):
        return receipt.timestamp(self.f.policy["not_before"]) + (day - self.first).days * 86400

    def evaluate(self):
        day = date.fromisoformat(self.day)
        return self.pc.evaluate(self.db, self.public.read_bytes(), day,
                                receipt._custody.return_value[1], self.start(day) + 2100)

    def select(self, index):
        f = self.f
        self.day = str(self.first + timedelta(days=index))
        self.inputs = self.state.parent.parent / "inputs"
        self.folder = self.inputs / ("%032x" % (index + 1))
        self.folder.mkdir(parents=True, exist_ok=True)
        prior = f.config["b2_authority"]["predecessor_sha256"]
        ids = list(self.baseline)
        for n in range(index):
            path = self.state.parent / ("b2-" + str(self.first + timedelta(days=n)) + ".json")
            if path.exists() and "snapshot_id" in json.loads(path.read_bytes()):
                prior = digest(path.read_bytes())
                ids.append(json.loads(path.read_bytes())["snapshot_id"])
        rows = dict(target=dict(prior_snapshots=ids), cost=dict(prior_state_sha256=prior),
                    recovery_access=dict(snapshot_id=ids[-1]), repository_acl=dict(access="PRIVATE_VERIFIED"))
        proofs = f.config["online"]["proofs"] = {}
        for kind, value in rows.items():
            path = self.folder / ("capture-proof-" + kind + ".json")
            path.write_bytes(encoded(value))
            proofs[kind] = dict(path=str(path), sha256=digest(encoded(value)))
        f.attach["runtime_proof"]["path"] = str(self.folder / "attachment-runtime-proof.json")
        f.setup_day(index)
        self.opportunity = self.inputs / (self.day + ".json")
        self.opportunity.write_bytes(encoded(dict(invocation=self.folder.name, run=f.inner["run_id"],
                                                  policy=digest(encoded(f.policy)))))
        for name, value in (("online-v2", f.config), ("online-approval", f.inner), ("attachment", f.attach),
                            ("attachment-authority", f.auth), ("attachment-runtime-proof", f.proof),
                            ("code-pins", f.pins)):
            (self.folder / (name + ".json")).write_bytes(encoded(value))
        self.public = self.spool / (self.day + ".json")
        self.private = self.state.parent / ("b2-" + self.public.name)
        self.outer = self.f.ledger / ("attempt-" + self.f.inner["run_id"])
        self.sched = self.f.ledger_dir / self.outer.name
        self.args = self.f.config, self.f.policy, self.day

    def test_exact_nginx_targets_for_probe_and_all_seven_days(self):
        with patch.object(sys, "path", sys.path.copy()):
            scope = runpy.run_path(str(HERE.parent / "successor" / "plan.py"))
        plan = scope["Plan"](self.first)
        routes = scope["monitor_blocks"](plan, "__PINNED_MONITOR_IPV4__")
        folder = receipt.SPOOL_ROOT / self.f.policy["policy_id"]
        self.assertEqual((self.spool / "probe").read_bytes(), plan.probe)
        for name in plan.names:
            self.assertIn(f"alias {(folder / name).as_posix()};", routes)

    def test_seven_days_immutable_and_minimal(self):
        completed = []
        for i in range(7):
            self.select(i)
            self.assertEqual(receipt.guard(*self.args), completed)
            self.f.run_daily()
            receipt.export(*self.args)
            packet = self.public.read_bytes()
            payload = json.loads(packet)["payload"]
            self.assertEqual(payload["sequence"], i + 1)
            self.assertEqual(set(payload["state"]["last_good"]), {"snapshot_id", "captured_at"})
            self.assertNotIn(self.f.config["repository_id"].encode(), packet)
            self.assertEqual(self.state.read_bytes(), self.private.read_bytes())
            self.assertEqual(self.evaluate(), "VERIFIED")
            self.f.now += 1
            receipt.export(*self.args)
            self.assertEqual(packet, self.public.read_bytes())
            self.assertEqual(self.evaluate(), "VERIFIED")
            with self.assertRaises(GateError):
                receipt.guard(*self.args)
            completed.append(payload["state"]["last_good"]["snapshot_id"])
        self.assertEqual(len(set(self.baseline + completed)), 21)
        self.assertEqual(self.db.execute("SELECT count(*) FROM receipts").fetchone()[0], 7)

    def test_hold_before_state_and_block_next(self):
        self.f.backend.observe_error_at = 1
        with self.assertRaises(OSError):
            self.f.run_daily()
        self.assertFalse(self.state.exists())
        receipt.export(*self.args)
        payload = json.loads(self.public.read_bytes())["payload"]
        self.assertEqual(payload["dispatch_code"], "DISPATCH_FAILED")
        self.assertEqual(self.evaluate(), "BACKUP_FAILED")
        self.assertEqual(payload["state"], {"attempt": {"maintenance": False, "stage": "FAILED"}})
        self.select(1)
        with self.assertRaises(GateError):
            receipt.guard(*self.args)

    def test_uncertain_hold(self):
        self.f.backend.capture_error = OSError()
        with self.assertRaises(OSError):
            self.f.run_daily()
        (self.outer / "hold.json").write_bytes(encoded({"status": "HOLD"}))
        with self.assertRaisesRegex(GateError, "UNCERTAIN_HOLD"):
            receipt.export(*self.args)
        self.assertFalse(self.public.exists())

    def rewrite(self, **fields):
        value = json.loads(self.state.read_bytes())
        value["last_good"].update(fields)
        if "snapshot_id" in fields:
            value["snapshot_id"] = fields["snapshot_id"]
        value["receipt_sha256"] = digest(encoded(value["last_good"]))
        self.state.write_bytes(encoded(value))
        result = self.outer / "result.json"
        result.write_bytes(encoded(dict(json.loads(result.read_bytes()), state_sha256=digest(encoded(value)))))

    def test_wrong_repository_rehashed(self):
        self.f.run_daily()
        self.rewrite(repository_id="f" * 64)
        with self.assertRaisesRegex(GateError, "REPOSITORY_MISMATCH"):
            receipt.export(*self.args)
        self.assertFalse(self.public.exists())

    def test_reused_snapshot(self):
        self.f.run_daily()
        self.rewrite(snapshot_id=self.baseline[0])
        with self.assertRaisesRegex(GateError, "SNAPSHOT_REUSED"):
            receipt.export(*self.args)

    def test_late_export(self):
        self.f.run_daily()
        self.f.now += 1800
        with self.assertRaisesRegex(GateError, "PUBLICATION_WINDOW"):
            receipt.export(*self.args)

    def test_approval_mismatch(self):
        self.f.run_daily()
        path = self.sched / "claim.json"
        path.write_bytes(encoded(dict(json.loads(path.read_bytes()), approval_sha256="a" * 64)))
        with self.assertRaisesRegex(GateError, "CLAIM_BINDING"):
            receipt.export(*self.args)

    def test_previous_private_and_ledger_tamper(self):
        self.f.run_daily()
        receipt.export(*self.args)
        paths = [self.private, self.state, self.sched / "result.json", self.outer / "result.json"]
        self.select(1)
        for path in paths:
            with self.subTest(path=path.name):
                raw = path.read_bytes()
                path.write_bytes(encoded(dict(json.loads(raw), status="HOLD")))
                with self.assertRaises(GateError):
                    receipt.guard(*self.args)
                path.write_bytes(raw)

    def test_re_signed_false_history(self):
        self.f.run_daily()
        receipt.export(*self.args)
        public = self.public
        payload = json.loads(public.read_bytes())["payload"]
        secret = receipt._custody.return_value[1]
        self.select(1)
        for field, replacement in (("sequence", 2), ("exported_at", stamp(self.f.now))):
            changed = dict(payload, **{field: replacement})
            packet = encoded(dict(payload=changed, mac=receipt.hmac.digest(secret, encoded(changed), "sha256").hex()))
            public.write_bytes(packet)
            with self.assertRaises(GateError):
                receipt.guard(*self.args)

    def test_bad_mac_and_missing_public(self):
        self.f.run_daily()
        receipt.export(*self.args)
        public = self.public
        public.write_bytes(encoded(dict(json.loads(public.read_bytes()), mac="0" * 64)))
        with self.assertRaisesRegex(GateError, "AUTHENTICATION_FAILED"):
            receipt.export(*self.args)
        self.select(1)
        with self.assertRaisesRegex(GateError, "AUTHENTICATION_FAILED"):
            receipt.guard(*self.args)
        public.unlink()
        with self.assertRaisesRegex(GateError, "RECEIPT_HISTORY"):
            receipt.guard(*self.args)

    def test_skipped_day_and_wrong_probe(self):
        self.select(1)
        with self.assertRaises((GateError, FileNotFoundError)):
            receipt.guard(*self.args)
        self.select(0)
        (self.spool / "probe").write_bytes(b"wrong")
        with self.assertRaisesRegex(GateError, "SPOOL_IDENTITY"):
            receipt.guard(*self.args)

    def test_interrupted_publication_leaves_witness_and_blocks_retry(self):
        self.f.run_daily()
        with patch.object(receipt, "utc_now", side_effect=[stamp(self.f.now), stamp(self.f.now + 1800)]):
            with self.assertRaisesRegex(GateError, "PUBLICATION_WINDOW"):
                receipt.export(*self.args)
        self.assertTrue(self.private.exists())
        self.assertFalse(self.public.exists())
        with self.assertRaisesRegex(GateError, "RECEIPT_HISTORY"):
            receipt.export(*self.args)

    def test_re_signed_in_window_conflicts_on_pc_and_server(self):
        self.f.run_daily()
        receipt.export(*self.args)
        self.assertEqual(self.evaluate(), "VERIFIED")
        self.f.now += 1
        payload = dict(json.loads(self.public.read_bytes())["payload"], exported_at=stamp(self.f.now))
        secret = receipt._custody.return_value[1]
        self.public.write_bytes(encoded(dict(payload=payload, mac=receipt.hmac.digest(
            secret, encoded(payload), "sha256").hex())))
        with self.assertRaisesRegex(GateError, "SEQUENCE_CONFLICT"):
            self.evaluate()
        with self.assertRaisesRegex(GateError, "PRIVATE_RECEIPT_CONFLICT"):
            receipt.export(*self.args)
        self.select(1)
        with self.assertRaisesRegex(GateError, "PRIVATE_RECEIPT_CONFLICT"):
            receipt.guard(*self.args)

    def test_unexpected_outer_attempt_blocks_export(self):
        self.f.run_daily()
        (self.f.ledger / ("attempt-" + "a" * 32)).mkdir()
        with self.assertRaises(GateError):
            receipt.export(*self.args)
        self.assertFalse(self.public.exists())

    def test_non_directory_dispatch_lock_cannot_confirm_hold(self):
        self.f.backend.observe_error_at = 1
        with self.assertRaises(OSError):
            self.f.run_daily()
        lock = self.f.ledger_dir / "dispatch.lock"
        lock.rmdir()
        lock.write_bytes(b"")
        with self.assertRaises(GateError):
            receipt.export(*self.args)
        self.assertFalse(self.public.exists())

    def test_hold_stage_requires_matching_invocation_evidence(self):
        self.f.backend.observe_error_at = 1
        with self.assertRaises(OSError):
            self.f.run_daily()
        path = self.outer / "hold.json"
        path.write_bytes(encoded(dict(json.loads(path.read_bytes()), failed_stage="OBSERVE_AFTER")))
        with self.assertRaises(GateError):
            receipt.export(*self.args)

    def test_old_private_online_state_rehashed_after_export(self):
        self.f.run_daily()
        receipt.export(*self.args)
        self.rewrite(content_manifest_sha256="f" * 64)
        self.private.write_bytes(self.state.read_bytes())
        self.select(1)
        with self.assertRaisesRegex(GateError, "PRIVATE_RECEIPT_CONFLICT"):
            receipt.guard(*self.args)

    def test_before_and_after_changed_together(self):
        self.f.run_daily()
        services = self.f.attach["services"]
        services["app"]["start_ticks"] += 1
        for name in ("before.json", "after.json"):
            (self.outer / name).write_bytes(encoded(services))
        with self.assertRaises(GateError):
            receipt.export(*self.args)

    def test_staged_approval_changed(self):
        self.f.run_daily()
        (self.folder / "online-approval.json").write_bytes(encoded(dict(self.f.inner, release_authorized=False)))
        with self.assertRaises(GateError):
            receipt.export(*self.args)

    def test_first_record_requires_empty_predecessor(self):
        self.f.run_daily()
        path = self.outer / "claim.json"
        pred = dict(record_sha256="1"*64, state_sha256="2"*64)
        path.write_bytes(encoded(dict(json.loads(path.read_bytes()), predecessor=pred)))
        for name in ("capture-call.json", "result.json"):
            bound = self.outer / name
            bound.write_bytes(encoded(dict(json.loads(bound.read_bytes()), claim_sha256=digest(path.read_bytes()))))
        with self.assertRaises(GateError):
            receipt.export(*self.args)

    def test_different_owner_invocation_rehashed(self):
        self.f.run_daily()
        owner = self.outer / "owner.json"
        launch = json.loads(owner.read_bytes())
        launch["properties"]["InvocationID"] = "f" * 32
        owner.write_bytes(encoded(launch))
        claim = self.outer / "claim.json"
        owner_sha = digest(owner.read_bytes())
        claim.write_bytes(encoded(dict(json.loads(claim.read_bytes()), owner_sha256=owner_sha)))
        for name in ("capture-call.json", "result.json"):
            bound = self.outer / name
            record = dict(json.loads(bound.read_bytes()), claim_sha256=digest(claim.read_bytes()))
            if name == "capture-call.json":
                record["owner_sha256"] = owner_sha
            bound.write_bytes(encoded(record))
        with self.assertRaisesRegex(GateError, "OWNER_BINDING"):
            receipt.export(*self.args)

    def test_pending_private_link_blocks_new_publication(self):
        self.f.run_daily()
        (self.state.parent / (".pending-" + "c" * 32)).write_bytes(b"incomplete")
        with self.assertRaises(GateError):
            receipt.export(*self.args)

    def test_final_witness_drift_stops_public_link(self):
        self.f.run_daily()
        self.check_witness.side_effect = GateError("B2_WITNESS_CHANGED")
        with self.assertRaisesRegex(GateError, "B2_WITNESS_CHANGED"):
            receipt.export(*self.args)
        self.assertFalse(self.public.exists())

    def test_pc_rejects_changed_mac_without_persisting(self):
        self.f.run_daily()
        receipt.export(*self.args)
        original = self.public.read_bytes()
        self.public.write_bytes(encoded(dict(json.loads(original), mac="f" * 64)))
        with self.assertRaisesRegex(GateError, "AUTHENTICATION_FAILED"):
            self.evaluate()
        self.assertIsNone(self.db.execute("SELECT 1 FROM sqlite_master WHERE name='receipts'").fetchone())

    def test_post_capture_service_change_is_negative_even_with_complete_state(self):
        self.f.backend.change_after = True
        with self.assertRaisesRegex(GateError, "SERVICE_IDENTITY_AFTER"):
            self.f.run_daily()
        self.assertEqual(json.loads(self.state.read_bytes())["stage"], "COMPLETE")
        receipt.export(*self.args)
        self.assertEqual(self.private.read_bytes(), encoded({}))
        self.assertEqual(self.evaluate(), "BACKUP_FAILED")
        self.assertNotIn("last_good", json.loads(self.public.read_bytes())["payload"]["state"])

    def test_failure_after_success_has_separate_pc_slot(self):
        self.f.run_daily()
        receipt.export(*self.args)
        self.assertEqual(self.evaluate(), "VERIFIED")
        previous = self.public.read_bytes()
        self.select(1)
        self.f.backend.capture_error = OSError()
        with self.assertRaises(OSError):
            self.f.run_daily()
        receipt.export(*self.args)
        self.assertEqual(self.evaluate(), "BACKUP_FAILED")
        self.assertEqual(self.db.execute("SELECT count(*) FROM receipts").fetchone()[0], 2)
        self.assertEqual((self.spool / (str(self.first) + ".json")).read_bytes(), previous)
        self.select(2)
        with self.assertRaises(GateError):
            receipt.guard(*self.args)

    def test_seal_interrupted_after_private_link(self):
        self.f.run_daily()
        link = os.link

        def interrupted(source, dest, **kwargs):
            if dest == self.private.with_suffix(".seal"):
                raise OSError("simulated write failure")
            return link(source, dest, **kwargs)

        with patch.object(os, "link", interrupted), self.assertRaises(OSError):
            receipt.export(*self.args)
        self.assertTrue(self.private.exists())
        self.assertFalse(self.public.exists())
        self.assertEqual(list(self.private.parent.glob(".pending-*")), [])
        with self.assertRaisesRegex(GateError, "RECEIPT_HISTORY"):
            receipt.export(*self.args)

    def test_private_seal_modified_or_missing(self):
        self.f.run_daily()
        receipt.export(*self.args)
        seal = self.private.with_suffix(".seal")
        seal.write_bytes(bytes(32))
        with self.assertRaisesRegex(GateError, "PRIVATE_RECEIPT_CONFLICT"):
            receipt.export(*self.args)
        seal.unlink()
        self.select(1)
        with self.assertRaisesRegex(GateError, "RECEIPT_HISTORY"):
            receipt.guard(*self.args)

    def test_public_link_never_replaces_racing_evidence(self):
        self.f.run_daily()
        self.check_witness.side_effect = lambda config: self.public.write_bytes(b"conflict")
        with self.assertRaises(FileExistsError):
            receipt.export(*self.args)
        self.assertEqual(self.public.read_bytes(), b"conflict")
        self.assertEqual(list(self.spool.glob(".pending-*")), [])
        with self.assertRaises(GateError):
            receipt.export(*self.args)

    def test_lost_ack_after_public_link_verifies_same_bytes_without_rewrite(self):
        self.f.run_daily()
        link = os.link

        def lost_ack(source, dest, **kwargs):
            link(source, dest, **kwargs)
            if dest == self.public:
                raise OSError("simulated lost acknowledgement")

        with patch.object(os, "link", lost_ack), self.assertRaises(OSError):
            receipt.export(*self.args)
        artifact = self.public.read_bytes()
        self.f.now += 1
        with patch.object(os, "link", side_effect=AssertionError("attempted overwrite")):
            receipt.export(*self.args)
        self.assertEqual(self.public.read_bytes(), artifact)
        self.assertEqual(self.evaluate(), "VERIFIED")

    def test_state_drift_during_publication(self):
        self.f.run_daily()
        self.check_witness.side_effect = lambda config: self.state.write_bytes(b"changed")
        with self.assertRaisesRegex(GateError, "TIP_CHANGED"):
            receipt.export(*self.args)
        self.assertFalse(self.public.exists())

    def test_ledger_drift_during_publication(self):
        self.f.run_daily()
        self.check_witness.side_effect = lambda config: (self.sched / "result.json").write_bytes(encoded({}))
        with self.assertRaisesRegex(GateError, "UNCERTAIN_ATTEMPT"):
            receipt.export(*self.args)
        self.assertFalse(self.public.exists())

    def test_release_cutoff_strict_export_deadline_inclusive(self):
        self.f.run_daily()
        start = self.start(self.first)
        self.f.now = start + 1800
        state = json.loads(self.state.read_bytes())
        state["updated_at"] = stamp(start + 1740)
        self.state.write_bytes(encoded(state))
        self.rewrite()
        with self.assertRaisesRegex(GateError, "RELEASE_WINDOW"):
            receipt.export(*self.args)
        state["updated_at"] = stamp(start + 1739.999)
        self.state.write_bytes(encoded(state))
        self.rewrite()
        receipt.export(*self.args)
        self.assertEqual(self.evaluate(), "VERIFIED")

    def test_clock_rollback_before_public_link(self):
        self.f.run_daily()
        with patch.object(receipt, "utc_now", side_effect=[stamp(self.f.now), stamp(self.f.now - 1)]):
            with self.assertRaisesRegex(GateError, "PUBLICATION_WINDOW"):
                receipt.export(*self.args)
        self.assertFalse(self.public.exists())

    def test_admission_and_proofs_immutable_on_replay(self):
        self.f.run_daily()
        receipt.export(*self.args)
        paths = [self.opportunity, *self.folder.glob("*.json")]
        self.assertEqual(len(paths), 11)
        self.select(1)
        self.assertEqual(len(receipt.guard(*self.args)), 1)
        for path in paths:
            with self.subTest(path=path.name):
                raw = path.read_bytes()
                path.write_bytes(encoded(dict(json.loads(raw), changed=True)))
                with self.assertRaises(GateError):
                    receipt.guard(*self.args)
                path.write_bytes(raw)
