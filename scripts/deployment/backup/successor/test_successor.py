"""Run with Python unittest discovery restricted to this directory."""
from datetime import date
from hashlib import sha256
import hmac
import json
import sqlite3
import unittest
from unittest.mock import patch

import plan
import backup_runtime
from backup_protocol import GateError, digest, encoded
import daily_windows
from rehearsal import OfflineCycle, stamp
import test_b2_nginx as proxy_fixture
from test_daily_windows import fixture as prior_packet


class PlanTests(unittest.TestCase):
    def test_shifted_calendar_timer_windows_proxy_agree(self):
        for first in (plan.EXAMPLE, date(2026, 12, 29), date(2028, 2, 26)):
            p = plan.Plan(first)
            report = p.report()
            self.assertFalse(report["armed"])
            self.assertEqual(len({row["run_id"] for row in report["dates"]}), 7)
            self.assertIn("Persistent=false", p.timer())
            self.assertEqual(p.timer().count("OnCalendar="), 7)
            self.assertEqual(report["windows_draft"]["start"], str(first) + "T03:35:00+09:00")
            self.assertEqual(report["windows_draft"]["interval"], "PT5M")
            self.assertFalse(report["windows_draft"]["enabled"])
            self.assertEqual(report["windows_draft"]["runner"], "pythonw.exe")
            self.assertEqual(report["windows_draft"]["child_creation_flags"], "CREATE_NO_WINDOW")
            self.assertEqual(len(report["routes"]), 8)
            for d in p.days:
                self.assertIn(f"OnCalendar={d} 03:00:00 Asia/Seoul", p.timer())
                self.assertIn(f"location = {p.prefix}{d}.json {{", report["nginx_draft"])
        for day in (*plan.previous.DAYS, date(2026, 12, 12), date.max):
            with self.assertRaises(GateError):
                plan.Plan(day)

    def test_source_limits_and_schema_pin(self):
        self.assertLessEqual(plan.envelope(300, 11_040_000_000), 1650)
        for counts in ((0, 1), (1, 11_800_000_000), (1000, 11_040_000_000)):
            with self.assertRaises(GateError):
                plan.envelope(*counts)
        with patch.object(plan, "SCHEMA_SHA", "f" * 64), self.assertRaisesRegex(GateError, "SCHEMA_DRIFT"):
            plan.Plan().report()

    def test_proxy_preserves_historical_routes_and_drift_gates(self):
        p = plan.Plan()
        raw, http, upstream = proxy_fixture.fixture(), proxy_fixture.HTTP, proxy_fixture.UPSTREAM
        with self.assertRaisesRegex(ValueError, "PILOT_DRIFT"):
            plan.render_b2(p, raw, http, upstream, "8.8.8.8")
        # Only the public synthetic test fixture replaces the private active-site digest.
        with patch.object(plan.site, "PILOT_SHA", digest(raw)):
            old = plan.site.render_candidate(raw, http, upstream)
            result = plan.render_b2(p, raw, http, upstream, "8.8.8.8")
            fragment = plan.monitor_blocks(p, "8.8.8.8").encode()
            self.assertEqual(result.count(fragment), 1)
            self.assertEqual(result.replace(fragment, b""), old)
            self.assertEqual(result.count(plan.PREFIX.encode()), 16)
            for clause in (b"limit_except GET { deny all; }", b"satisfy all;", b"allow 8.8.8.8;",
                           b"        deny all;", b"private, no-store", b"auth_basic_user_file "):
                self.assertEqual(fragment.count(clause), 8)
            for name in p.names:
                self.assertIn(f"location = {p.prefix}{name} {{".encode(), fragment)
                self.assertIn(f"alias {plan.site.RECEIPTS}/{p.name}/{name};".encode(), fragment)
            for h, u, peer in ((http + b"!", upstream, "8.8.8.8"),
                               (http, upstream + b"!", "8.8.8.8"), (http, upstream, "1.1.1.1")):
                with self.assertRaises((GateError, ValueError)):
                    plan.render_b2(p, raw, h, u, peer)
        for peer in ("127.0.0.1", "0.0.0.0/0", "1.1.1.1; allow all"):
            with self.assertRaises((GateError, ValueError)):
                plan.monitor_blocks(p, peer)


class CycleTests(unittest.TestCase):
    def setUp(self):
        self.c = OfflineCycle()
        self.c.__enter__()
        self.addCleanup(self.cleanup_cycle)
        self.p, self.f = self.c.plan, self.c.fixture
        self.first, self.second = self.p.days[:2]

    def cleanup_cycle(self):
        self.c.__exit__()
        self.assertFalse(self.f.root.exists())
        with self.assertRaises(sqlite3.ProgrammingError):
            self.c.db.execute("SELECT 1")

    def capture(self, day):
        self.c.dispatch(day)
        return self.c.publish(day, stamp(self.f.now + 100))

    def inject_signed(self, raw, day, **changes):
        payload = dict(json.loads(raw)["payload"], **changes)
        mac = hmac.new(self.c.secret, encoded(payload), sha256).hexdigest()
        self.c.spool[self.p.prefix + str(day) + ".json"] = (200, encoded(dict(payload=payload, mac=mac)))

    def test_seven_real_ledger_pairs_one_pc_resume(self):
        for day in self.p.days:
            wire = self.capture(day)
            self.assertEqual(json.loads(wire)["payload"]["sequence"], self.p.days.index(day) + 1)
            self.assertEqual(self.c.publish(day, stamp(self.f.now + 100)), wire)
            with self.assertRaisesRegex(GateError, "IMMUTABLE_RECEIPT"):
                self.c.publish(day, stamp(self.f.now + 101))
            with self.assertRaisesRegex(GateError, "DUPLICATE_ATTEMPT|ATTEMPT_BUDGET_EXHAUSTED"):
                self.c.dispatch(day)
            with self.assertRaisesRegex(GateError, "DUPLICATE_ATTEMPT|ATTEMPT_BUDGET_EXHAUSTED"):
                self.f.run_daily()
        end = self.p.due(self.p.days[-1])
        self.assertEqual(self.c.poll(end), [(str(d), "VERIFIED") for d in self.p.days])
        self.assertEqual(self.c.reads, self.p.report()["routes"])
        self.assertEqual(self.c.poll(end + 300), [])
        self.assertFalse(self.c.active)
        self.assertEqual(self.c.alerts, [])
        self.assertEqual(len(set(self.c.published.values())), 7)
        self.p.inventory(self.c.history, self.c.published, [*self.c.history, *self.c.published.values()], 7)
        self.assertEqual(daily_windows.POLICY, "ats-pilot-20261205")
        self.assertEqual(plan.previous.FIRST, date(2026, 12, 5))

    def test_clock_grace_deadlines_and_predecessor(self):
        start, end = self.p.window(self.first)
        self.assertEqual(plan.schedule.window(self.f.policy, start + 59)[2], end - 60)
        for now in (start - 1, start + 60, end, start + 7 * 86400):
            with self.assertRaises(GateError):
                plan.schedule.window(self.f.policy, now)
        with self.assertRaisesRegex(GateError, "DAILY_HISTORY_GAP"):
            self.c.dispatch(self.second)
        with self.assertRaisesRegex(GateError, "MISSING_DAILY_PREDECESSOR"):
            self.f.run_daily()
        self.assertEqual(self.f.backend.calls, [])
        self.c.dispatch(self.first)
        for instant in (start - 1, end + 1, start + 1):
            with self.assertRaisesRegex(GateError, "PUBLICATION_WINDOW|RELEASE_WINDOW"):
                self.c.publish(self.first, stamp(instant))

    def test_b2_preflight_rejects_pilot_stale_service_and_inventory_drift(self):
        proof = self.c.proof(self.first)
        now = self.p.window(self.first)[0] + 2

        def check(row):
            return self.p.preflight(self.f.config, self.f.pins, self.f.policy, self.first,
                                    now, row, self.c.history, self.c.published)

        self.assertLessEqual(check(proof), 1650)
        for k, value in plan.B2_MODE.items():
            mode = dict(plan.B2_MODE)
            mode[k] = not value if type(value) is bool else "invalid"
            with self.subTest(property=k), self.assertRaisesRegex(GateError, "B2_REQUIRED"):
                check(dict(proof, mode=mode))
        ids = proof["snapshots"]
        for changes in (dict(observed_at=now - 86400), dict(run=plan.previous.run_id(plan.previous.FIRST)),
                        dict(policy_sha256="f"*64), dict(services_sha256="e"*64),
                        dict(b2_marker=False), dict(toss_mode="LIVE"), dict(exclusive_writer=False),
                        dict(capture_quiescent=False), dict(independent_history=False),
                        dict(snapshots=ids[1:]), dict(snapshots=ids + ["c"*64]),
                        dict(snapshots=ids[1:] + [ids[-1]]), dict(snapshots=ids[1:] + ["d"*64]),
                        dict(bytes=11_800_000_000), dict(files=2000)):
            with self.assertRaises(GateError):
                check(dict(proof, **changes))

    def test_real_or_old_authority_and_drift_are_rejected(self):
        cfg = self.f.config
        for updates in (dict(target_host="other"), dict(limits=dict(cfg["limits"], source_bytes=12_000_000_001)),
                        dict(approval_ref="REQ-20261203-ATS-002/WI-20261204-ATS-001"),
                        dict(online=dict(cfg["online"], tables=plan.tables()[:43])),
                        dict(successor_fixture=dict(self.p.binding(), prune=True)),
                        dict(successor_fixture=dict(self.p.binding(), live=True)),
                        dict(successor_fixture=dict(self.p.binding(),
                             approval_ref="REQ-20261203-ATS-002/WI-20261204-ATS-001"))):
            with self.assertRaises(GateError):
                self.p.policy(dict(cfg, **updates), self.f.pins)
        self.f.attach["app_jar_sha256"] = "f" * 64
        with self.assertRaisesRegex(GateError, "POLICY_DRIFT"):
            self.c.dispatch(self.first)

    def test_previous_policy_ledger_unchanged(self):
        self.f.policy = plan.schedule.make_daily_policy(plan.previous.POLICY, str(plan.previous.FIRST),
                                                       self.f.config, self.f.pins)
        self.f.setup_day(0)
        self.f.run_daily()
        root = self.f.ledger_dir
        before = {f: f.read_bytes() for f in root.rglob("*") if f.is_file()}
        self.f.policy = self.p.policy(self.f.config, self.f.pins)
        with self.assertRaisesRegex(GateError, "POLICY_IDENTITY_CHANGED"):
            self.c.dispatch(self.first)
        self.assertEqual({f: f.read_bytes() for f in root.rglob("*") if f.is_file()}, before)

    def test_corrupt_claim_rejected_before_signing(self):
        self.c.dispatch(self.first)
        path = self.f.ledger_dir / ("attempt-" + self.f.inner["run_id"]) / "claim.json"
        claim = json.loads(path.read_bytes())
        path.write_bytes(encoded(dict(claim, run_id=plan.previous.run_id(plan.previous.FIRST))))
        with self.assertRaisesRegex(GateError, "CLAIM_BINDING"):
            self.c.publish(self.first, stamp(self.f.now))
        self.assertEqual(self.c.spool, {})

    def test_wrong_repository_with_consistent_receipt_digest_cannot_be_signed(self):
        atomic_json = backup_runtime.atomic_json

        def substitute_repository(path, state):
            if "last_good" in state:
                state["last_good"]["repository_id"] = "d" * 64
                state["receipt_sha256"] = digest(encoded(state["last_good"]))
            atomic_json(path, state)

        with patch.object(backup_runtime, "atomic_json", substitute_repository):
            self.c.dispatch(self.first)
        with self.assertRaisesRegex(GateError, "REPOSITORY_MISMATCH"):
            self.c.publish(self.first, stamp(self.f.now))
        self.assertEqual(self.c.spool, {})
        self.assertEqual(self.c.poll(self.p.due(self.first)), [(str(self.first), "MISSING_RECEIPT")])

    def test_failed_dispatch_signed_and_claim_consumed(self):
        self.f.setup_day(0)
        self.f.backend.capture_error = GateError("SIMULATED_HOLD")
        with self.assertRaisesRegex(GateError, "SIMULATED_HOLD"):
            self.f.run_daily()
        self.c.publish(self.first, stamp(self.f.now))
        self.assertEqual(self.c.poll(self.p.due(self.first)), [(str(self.first), "BACKUP_FAILED")])
        for day in (self.first, self.second):
            with self.assertRaises((GateError, OSError)):
                self.c.dispatch(day)
            self.assertEqual(self.f.backend.calls, [])

    def test_tamper_old_policy_invalid_sequence_and_stale_receipt(self):
        wire = self.capture(self.first)
        now = self.p.due(self.first)
        path = self.p.prefix + str(self.first) + ".json"
        self.assertEqual(self.c.poll(now - 1), [])
        self.assertEqual(self.c.reads, [])
        for i, data in enumerate((wire[:-1], prior_packet(plan.previous.FIRST, secret=self.c.secret))):
            self.c.spool[path] = (200, data)
            self.assertEqual(self.c.poll(now + i * 3600)[0][1], "INVALID_RECEIPT")
        for i, update in enumerate((dict(sequence=2), dict(exported_at=stamp(now))), 2):
            self.inject_signed(wire, self.first, **update)
            self.assertEqual(self.c.poll(now + i * 3600)[0][1], "INVALID_RECEIPT")
        self.c.spool[path] = (200, wire)
        self.assertEqual(self.c.poll(now + 4 * 3600)[0][1], "VERIFIED")
        self.assertEqual(len(self.c.alerts), 1)

    def test_duplicate_and_historical_snapshot_rejected_independently(self):
        self.capture(self.first)
        wire = self.capture(self.second)
        now = self.p.due(self.second)
        for i, sid in enumerate((self.c.published[self.first], next(iter(self.c.history)))):
            state = json.loads(wire)["payload"]["state"]
            state["last_good"]["snapshot_id"] = sid
            self.inject_signed(wire, self.second, state=state)
            self.assertEqual(self.c.poll(now + i * 3600)[-1], (str(self.second), "INVALID_RECEIPT"))
        self.assertEqual(self.c.db.execute("SELECT count(*) FROM receipts").fetchone(), (1,))

    def test_valid_mac_with_late_capture_is_invalid_and_network_is_unnecessary(self):
        day = self.first
        with patch("socket.socket", side_effect=AssertionError("NO_SOCKET")), \
                patch("subprocess.Popen", side_effect=AssertionError("NO_PROCESS")):
            wire = self.capture(day)
            state = json.loads(wire)["payload"]["state"]
            start, deadline = self.p.window(day)
            state["last_good"]["captured_at"] = stamp(start + 1740)
            self.inject_signed(wire, day, state=state, exported_at=stamp(deadline))
            self.assertEqual(self.c.poll(self.p.due(day)), [(str(day), "INVALID_RECEIPT")])
            with self.assertRaisesRegex(GateError, "UNKNOWN_PATH"):
                self.c.get("../" + str(day) + ".json")

    def test_missing_then_late_older_day_and_probe_failure(self):
        self.capture(self.first)
        self.capture(self.second)
        now = self.p.due(self.second)
        path = self.p.prefix + str(self.first) + ".json"
        late = self.c.spool.pop(path)
        self.c.probe = (200, b"ATSMON1\n")
        self.assertEqual(self.c.poll(now), [(str(d), "TRANSPORT_UNKNOWN") for d in self.p.days[:2]])
        self.assertEqual(self.c.reads, [self.p.prefix + "probe"])
        self.c.probe = (200, self.p.probe)
        self.assertEqual(self.c.poll(now + 300), [])
        self.assertEqual(self.c.poll(now + 3600), [(str(self.first), "MISSING_RECEIPT"),
                                                 (str(self.second), "VERIFIED")])
        self.c.spool[path] = late
        self.assertEqual(self.c.poll(now + 7200), [(str(self.first), "VERIFIED")])
        self.assertEqual(len(self.c.alerts), 2)

    def test_uncertain_alert_never_replayed_and_polls_end(self):
        now = self.p.due(self.first)
        with self.assertRaisesRegex(TimeoutError, "SIMULATED_TIMEOUT"):
            self.c.poll(now, uncertain=True)
        now = self.p.due(self.p.days[-1])
        for n in range(9):
            self.c.poll(now + 3600 * n)
        self.assertEqual(len(self.c.alerts), 7)
        self.assertFalse(self.c.active)
        self.assertEqual(self.c.db.execute("SELECT min(polls),max(polls) FROM observations").fetchone(), (8, 8))
        self.assertEqual(self.c.db.execute("SELECT status FROM alerts WHERE day=?",
                                           (str(self.first),)).fetchone(), ("SUBMISSION_UNCERTAIN",))
