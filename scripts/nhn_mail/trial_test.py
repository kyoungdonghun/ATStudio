"""Regression tests for the local PC edge. No listeners or outbound requests."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import Mock, patch

SALES = Path(__file__).resolve().parents[1] / "validation/sales_pc"
HAS_TRIAL = all((SALES / name).is_file() for name in ("edge.py", "rehearse.py"))
if HAS_TRIAL:
    import trial
    from package_runner import Reservations, SAMPLE
    from trial import Approval, PcMail, Purchase, STEPS, VERIFIED, edge, monitor, pc


@unittest.skipUnless(HAS_TRIAL, "Separate sales trial requires sales_pc/edge.py and rehearse.py")
class PurchaseTest(unittest.TestCase):
    def setUp(self):
        self.relay = Mock()
        self.relay.check_verification.return_value = "b" * 64
        self.sql = Mock(return_value="1")
        self.gate = Purchase(self.relay, self.sql)
        self.dispatch = Mock(return_value=(201, "application/json", b"{}"))

    def test_no_acceptance(self):
        self.relay.check_verification.side_effect = RuntimeError()
        with self.assertRaises(RuntimeError):
            self.gate.forward(STEPS[0], self.dispatch)
        self.sql.assert_not_called()
        self.dispatch.assert_not_called()

    def test_no_verified_account_or_ambiguous(self):
        for count in ("0", "2", None):
            gate = Purchase(self.relay, Mock(return_value=count))
            with self.assertRaises(RuntimeError):
                gate.forward(STEPS[0], self.dispatch)
        self.dispatch.assert_not_called()
        for term in ("t.used=1", "u.is_verified=1", "u.id=3", edge.OFFLINE_USER, pc.RELEASE):
            self.assertIn(term, VERIFIED)

    def test_recheck_before_confirmation(self):
        for step in STEPS[:2]:
            self.gate.forward(step, self.dispatch)
        self.relay.check_verification.side_effect = RuntimeError()
        with self.assertRaises(RuntimeError):
            self.gate.forward(STEPS[2], self.dispatch)
        self.assertEqual(self.dispatch.call_count, 2)

    def test_exact_link_required_and_approval_rechecked_after_sql(self):
        digest = self.relay.check_verification.return_value
        self.relay.check_verification.side_effect = [digest, RuntimeError()]
        with self.assertRaises(RuntimeError):
            self.gate.forward(STEPS[0], self.dispatch)
        self.assertIn("BINARY SHA2(t.token,256)='" + digest + "'", self.sql.call_args.args[0])
        self.assertIn("COUNT(*) FROM email_verification_tokens", self.sql.call_args.args[0])
        self.dispatch.assert_not_called()

    def test_no_queued_consent_while_preparing(self):
        started, finish = Event(), Event()

        def prepare():
            started.set()
            self.assertTrue(finish.wait(5))
            return self.dispatch()

        with ThreadPoolExecutor(2) as pool:
            first = pool.submit(self.gate.forward, STEPS[0], prepare)
            try:
                self.assertTrue(started.wait(2))
                second = pool.submit(self.gate.forward, STEPS[1], self.dispatch)
                with self.assertRaises(RuntimeError):
                    second.result(timeout=2)
            finally:
                finish.set()
            first.result(timeout=2)
        self.dispatch.assert_called_once()

    def test_trial_uses_partitioned_two_unit_share(self):
        day = "2026-12-22"
        bridge = Mock(route="TRIAL", binding="a"*64, trial_pin=edge.OFFLINE_USER)
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            for index, plan in enumerate((replace(SAMPLE, spent=(0, 0, 0, 1)),
                                          replace(SAMPLE, allocation=(2, 1, 2, 1)),
                                          replace(SAMPLE, month="2027-01"))):
                book = Reservations.fixture(root / str(index), "TRIAL", plan)
                with self.assertRaises(RuntimeError):
                    trial.reserve_trial(book, day, bridge)
            path = root / "quota.sqlite"
            book = Reservations.fixture(path, "TRIAL", SAMPLE)
            self.assertEqual(trial.reserve_trial(book, day, bridge).remaining, 2)
            with self.assertRaises(RuntimeError):
                trial.reserve_trial(Reservations(path, "TRIAL", SAMPLE), day, bridge)
        bridge.submit.assert_not_called()

    def test_slow_browser_fixture_preserves_prior_checks_and_restores_context(self):
        original = pc.HERE
        source = (original / "browser.cjs").read_bytes()
        with TemporaryDirectory() as temp:
            target = Path(temp).resolve() / "nhn-browser"

            def check(inbox):
                self.assertEqual(pc.HERE, target)
                copy = (target / "browser.cjs").read_bytes()
                self.assertEqual(copy.count(b"page.setDefaultTimeout(115000);"), 2)
                for duration in (115000, 12000):
                    copy = copy.replace(f" page.setDefaultTimeout({duration});".encode(), b"")
                self.assertEqual(copy, source.replace(b" page.setDefaultTimeout(12000);", b""))
                raise TimeoutError()

            with patch.object(pc, "_browser", check), self.assertRaises(TimeoutError):
                trial.slow_browser(target, pc.Inbox())
            self.assertEqual(pc.HERE, original)
            self.assertEqual((original / "browser.cjs").read_bytes(), source)

    def test_no_replay_after_refusal_or_lost_reply(self):
        for result in ((409, "application/json", b"{}"), TimeoutError()):
            gate = Purchase(self.relay, self.sql)
            dispatch = Mock(side_effect=[result])
            try:
                gate.forward(STEPS[0], dispatch)
            except TimeoutError:
                pass
            for step in STEPS:
                with self.assertRaises(RuntimeError):
                    gate.forward(step, dispatch)
            dispatch.assert_called_once()

    def test_only_one_concurrent_checkout(self):
        def request(target):
            try:
                self.gate.forward(target, self.dispatch)
                return True
            except RuntimeError:
                return False

        self.assertFalse(request(STEPS[-1]))
        with ThreadPoolExecutor(4) as pool:
            for step in STEPS:
                self.assertEqual(sum(pool.map(request, [step]*4)), 1)
        self.assertFalse(request(STEPS[-1]))
        self.assertEqual(self.relay.check_verification.call_count, 6)
        for mock in (self.dispatch, self.sql):
            self.assertEqual(mock.call_count, 3)

    def test_new_year_budget_and_nonempty_state(self):
        now = datetime(2027, 1, 1, 12, tzinfo=monitor.KST).timestamp()
        bridge = Mock(route="TRIAL", binding="a"*64, trial_pin=edge.OFFLINE_USER)
        approved = Approval("TRIAL", bridge.binding, bridge.trial_pin, "2027-01-01",
                            2, pc.RELEASE, True, pc.RELEASE)
        with TemporaryDirectory() as temp:
            def trial(**changes):
                return PcMail(Path(temp).resolve(), bridge, replace(approved, **changes),
                              pc.GMAIL, lambda: now).trial(self.sql)

            for changes in (dict(remaining=1), dict(usage_day="2026-12-31"), dict(reconciled=False)):
                with self.assertRaises(RuntimeError):
                    trial(**changes)
            trial()
            with self.assertRaises(RuntimeError):
                trial()
        bridge.submit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
