"""Isolated Windows PC candidate. Synthetic MIME, SQL verdict, monitor channel and Java exchange."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from email import policy
import os
from pathlib import Path
import sys
import tempfile
from threading import Barrier
import unittest
from unittest.mock import Mock, patch

import vps_smtp
from offline_bridge import offline_bridge
from pc_candidate import AlertHold, Approval, PcMail, ROOT, monitor, sales

sys.path.insert(0, str(ROOT))
try:
    from scripts.validation.sales_pc import test_pc_mail as fixture
finally:
    sys.path.pop(0)

DIST = ROOT / "build/WI-20261222-ATS-010/dist"
DAY = monitor.DAYS[-1]
NOW = monitor.timestamp(DAY, 23, 40)
OPS = "ops@example.invalid"
OK = dict(status="ACCEPTED", requestId="test", resultCode=0)


class PcTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        isolated = patch.dict(os.environ, {"LOCALAPPDATA": str(self.root)})
        isolated.start()
        self.addCleanup(isolated.stop)
        self.smtp = vps_smtp
        self.gmail = "offline.synthetic@gmail.com"
        self.sql = Mock(return_value="1")
        self.now = NOW
        self.bridge = Mock(route="PC", binding="a"*64,
                           admin_pin=sales.digest(OPS), trial_pin=sales.digest(self.gmail))
        self.bridge.submit.return_value = OK
        self.channel = Mock(side_effect=TimeoutError)
        self.public = {"test": True, "policy": monitor.POLICY}

    def client(self, **options):
        pc = self.bridge.route == "PC"
        target = OPS if pc else self.gmail
        approval = Approval(self.bridge.route, self.bridge.binding, sales.digest(target),
                            DAY if pc else "2026-12-20", 1 if pc else 2,
                            DAY if pc else "ats-pc-15-20261220", True,
                            monitor.POLICY if pc else "ats-pc-15-20261220")
        return PcMail(self.root, self.bridge, replace(approval, **options), target,
                      lambda: self.now + (0 if pc else 86400))

    def message(self, receipt=False, **kwargs):
        return fixture.MailTest.message(self, receipt, **kwargs).as_bytes()

    def receipt_channel(self, *, success=True, invalid=False):
        head = "a" * 64
        self.public["receipt"] = "c" * 64
        ticket = dict(data=dict(day=DAY, policy=monitor.POLICY, head=head))
        monitor.seal(self.root / (DAY + ".ticket.dpapi"), ticket)
        record = dict(kind="receipt", day=DAY, policy=monitor.POLICY, head=head,
                      at=monitor.timestamp(DAY, 23, 15), outcome="OK" if success else "FAIL",
                      ticket=monitor.digest(monitor.canonical(ticket)), bytes=int(success),
                      point="b" * 64 if success else monitor.ZERO)
        mac = monitor.ZERO if invalid else monitor.mac(record, self.public)
        packet = monitor.canonical(dict(data=record, mac=mac))
        return Mock(side_effect=[(200, monitor.PROBE), (200, packet)])

    def test_worker_pc(self):
        self.bridge = offline_bridge(DIST, "PC", admin=OPS)
        self.assertEqual(self.client().observe(self.public, self.channel), "UNKNOWN")
        self.assertEqual(self.client().alert_state(self.public), "ACCEPTED")
        self.assertTrue((self.root / (DAY + ".accepted.dpapi")).exists())
        self.assertEqual(self.client().lookup(22)["status"], "MATCHED")

    def test_worker_trial(self):
        self.bridge = offline_bridge(DIST, "TRIAL", trial=self.gmail)
        relay = self.client().trial(self.sql)
        # MimeMessageHelper(message, true, "UTF-8")의 mixed → related → HTML 구조
        verification = fixture.MailTest.message(self)
        verification.make_related()
        verification.make_mixed()
        relay.deliver(verification.as_bytes(policy=policy.SMTP), self.gmail)
        relay.deliver(self.message(True), self.gmail)
        self.sql.assert_called_once()
        for fragment in ("o.amount=9900", "o.provider='TOSS'", "n.status='CLAIMED'",
                         "o.provider_attempt=1", "o.billing_cycle='MONTHLY'", "ats-pc-15-20261220"):
            self.assertIn(fragment, self.sql.call_args.args[0])
        for kind in (1, 10):
            self.assertEqual(self.client().lookup(kind)["status"], "MATCHED")
            item = monitor.opened(self.client().file(kind, "attempt"))
            self.assertNotIn(self.gmail, str(item))
            self.assertNotIn("token=", str(item))
        with self.assertRaises(FileExistsError):
            relay.deliver(self.message(True), self.gmail)
        with self.assertRaises(RuntimeError):
            self.client().trial(self.sql)

    def test_verified_backup_needs_no_alert_or_budget(self):
        channel = self.receipt_channel()
        client = self.client(remaining=0)
        for _ in range(2):
            self.assertEqual(client.observe(self.public, channel), "VERIFIED")
            self.assertEqual(client.alert_state(self.public), "NONE")
        self.assertEqual(channel.call_count, 2)
        self.bridge.submit.assert_not_called()

    def test_reserve_only_one_new_alert_before_claim(self):
        reserve = Mock(return_value=1)
        client = self.client()
        for _ in range(2):
            self.assertEqual(client.observe(self.public, self.channel, reserve=reserve), "UNKNOWN")
        reserve.assert_called_once_with(DAY, DAY)
        self.bridge.submit.assert_called_once()

    def test_no_capacity_preserves_observation_and_never_submits(self):
        for units in (True, 0, 2):
            with self.assertRaises(AlertHold) as held:
                self.client().observe(self.public, self.channel, reserve=Mock(return_value=units))
            self.assertEqual(held.exception.backup_state, "UNKNOWN")
            self.assertFalse((self.root / (DAY + ".alert.dpapi")).exists())
        self.channel.assert_called_once()
        self.bridge.submit.assert_not_called()

    def test_signed_failure_and_invalid_mac_keep_distinct_faults(self):
        base = self.root
        for invalid, reason in [(False, "FAILED"), (True, "INVALID")]:
            self.root = base / reason
            self.root.mkdir()
            channel = self.receipt_channel(success=False, invalid=invalid)
            self.assertEqual(self.client().observe(self.public, channel), reason)
            self.assertIn(monitor.ERRORS[reason], self.bridge.submit.call_args.args[3])
            self.assertEqual(self.client().alert_state(self.public), "ACCEPTED")

    def test_pending_alert_remains_visible_after_backup_verifies(self):
        channel = self.receipt_channel()
        self.bridge.submit.side_effect = TimeoutError
        with self.assertRaises(AlertHold) as held:
            self.client().observe(self.public, self.channel)
        self.assertEqual(held.exception.backup_state, "UNKNOWN")
        self.now += 3600
        with self.assertRaises(AlertHold) as held:
            self.client().observe(self.public, channel)
        self.assertEqual(held.exception.backup_state, "VERIFIED")
        self.assertEqual(self.client().alert_state(self.public), "UNCONFIRMED")
        self.bridge.submit.assert_called_once()

    def test_independent_next_day_after_unconfirmed(self):
        prior = monitor.DAYS[-2]
        self.now = monitor.timestamp(prior, 23, 40)
        old = self.client(event=prior, usage_day=prior)
        self.bridge.submit.side_effect = [TimeoutError(), OK]
        with self.assertRaises(AlertHold):
            old.observe(self.public, self.channel)
        self.now = NOW
        with self.assertRaises(AlertHold):
            old.observe(self.public, self.channel)
        channel = Mock(side_effect=[(200, monitor.PROBE), (404, b"")])
        for _ in range(2):
            self.assertEqual(self.client().observe(self.public, channel), "MISSING")
        self.assertEqual(old.alert_state(self.public), "UNCONFIRMED")
        self.assertEqual(self.client().alert_state(self.public), "ACCEPTED")
        self.assertEqual(self.bridge.submit.call_count, 2)

    def test_legacy_accepted_and_mismatched_claim(self):
        def legacy(day):
            claim = dict(day=day, policy=monitor.POLICY, reason="UNKNOWN", at=self.now)
            monitor.seal(self.root / (day + ".alert.dpapi"), claim)
            monitor.seal(self.root / (day + ".accepted.dpapi"), claim)

        monitor.observe(self.root, self.public, self.channel, DAY, self.now, legacy)
        self.assertEqual(self.client().observe(self.public, self.channel), "UNKNOWN")
        self.assertEqual(self.client().alert_state(self.public), "LEGACY_ACCEPTED")
        path = self.root / (DAY + ".accepted.dpapi")
        path.write_bytes(monitor.dpapi(monitor.canonical(dict(monitor.opened(path), at=NOW-1))))
        with self.assertRaises(AlertHold):
            self.client().observe(self.public, self.channel)
        self.bridge.submit.assert_not_called()

    def test_mixed_legacy_claim_and_nhn_journal_not_accepted(self):
        client = self.client()
        client.observe(self.public, self.channel)
        legacy = dict(day=DAY, policy=monitor.POLICY, reason="UNKNOWN", at=self.now)
        for marker in ("alert", "accepted"):
            (self.root / f"{DAY}.{marker}.dpapi").write_bytes(monitor.dpapi(monitor.canonical(legacy)))
        self.assertEqual(client.alert_state(self.public), "UNCONFIRMED")
        with self.assertRaises(AlertHold):
            client.observe(self.public, self.channel)
        self.bridge.submit.assert_called_once()

    def test_partial_write_boundaries_consume_claim(self):
        base = self.root
        seal = monitor.seal
        for suffix, calls in [(".nhn.attempt.dpapi", 0), (".nhn.result.dpapi", 1),
                              (".accepted.dpapi", 1)]:
            self.root = base / ("state" + suffix)
            self.root.mkdir()
            self.bridge.submit.reset_mock()

            def stop(path, item):
                if path.name.endswith(suffix):
                    path.touch()
                    raise OSError()
                seal(path, item)

            with patch.object(monitor, "seal", stop), self.assertRaises(AlertHold):
                self.client().observe(self.public, self.channel)
            with self.assertRaises(AlertHold):
                self.client().observe(self.public, self.channel)
            self.assertEqual(self.bridge.submit.call_count, calls)
            self.assertEqual(self.client().alert_state(self.public), "UNCONFIRMED")
            if calls:
                self.bridge.lookup.return_value = dict(status="MATCHED", requestId="test",
                                                       mailSeq=0, mailStatusCode="SST1")
                self.assertEqual(self.client().lookup(22)["status"], "MATCHED")
                self.assertEqual(self.bridge.lookup.call_args.args[6],
                                 None if suffix == ".nhn.result.dpapi" else "test")
                self.assertEqual(self.client().alert_state(self.public), "UNCONFIRMED")

    def test_lone_lookup_or_lost_nhn_records_never_reopen(self):
        client = self.client()
        client.observe(self.public, self.channel)
        self.bridge.lookup.return_value = dict(status="UNKNOWN")
        client.lookup(22)
        for label in ["attempt", "result"]:
            client.file(22, label).unlink()
        self.assertEqual(client.alert_state(self.public), "UNCONFIRMED")
        for label in ["alert", "accepted"]:
            (self.root / f"{DAY}.{label}.dpapi").unlink()
        with self.assertRaises(AlertHold):
            client.observe(self.public, self.channel)
        self.bridge.submit.assert_called_once()

    def test_same_event_claim_race(self):
        monitor.observe(self.root, self.public, self.channel, DAY, NOW, lambda day: None)
        seal = monitor.seal
        gate = Barrier(2, timeout=5)

        def contend(path, item):
            if path.name.endswith(".alert.dpapi"):
                gate.wait()
            seal(path, item)

        def observe():
            try:
                return self.client().observe(self.public, self.channel)
            except AlertHold:
                return "HELD"

        with patch.object(monitor, "seal", contend), ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(observe) for _ in range(2)]
            self.assertCountEqual([j.result(timeout=10) for j in jobs], ["HELD", "UNKNOWN"])
        self.bridge.submit.assert_called_once()
        self.assertEqual(self.client().alert_state(self.public), "ACCEPTED")

    def test_successive_lookup_pins_and_status_conflict(self):
        self.bridge.submit.side_effect = TimeoutError
        with self.assertRaises(AlertHold):
            self.client().observe(self.public, self.channel)
        match = dict(status="MATCHED", requestId="first", mailSeq=0, mailStatusCode="SST7")
        self.bridge.lookup.return_value = match
        self.assertEqual(self.client().lookup(22), match)
        self.assertEqual(self.bridge.lookup.call_args.args[6:], (None, None))
        final = dict(match, mailStatusCode="SST2")
        self.bridge.lookup.return_value = final
        self.assertEqual(self.client().lookup(22), final)
        for delta in [dict(requestId="other"), dict(mailSeq=2), dict(mailStatusCode="SST3"),
                      dict(isReceived=1), dict(extra="ignored")]:
            self.bridge.lookup.return_value = dict(final, **delta)
            self.assertEqual(self.client().lookup(22), dict(status="UNKNOWN"))
            self.assertEqual(self.bridge.lookup.call_args.args[6:], ("first", 0))
        self.assertEqual(self.client().alert_state(self.public), "UNCONFIRMED")
        self.bridge.submit.assert_called_once()

    def test_refusal_consumes_claim_and_blocks_provider_lookup(self):
        self.bridge.submit.return_value = dict(status="REFUSED")
        for _ in range(2):
            with self.assertRaises(AlertHold):
                self.client().observe(self.public, self.channel)
        with self.assertRaises(RuntimeError):
            self.client().lookup(22)
        self.bridge.lookup.assert_not_called()
        self.bridge.submit.assert_called_once()

    def test_accepted_alert_with_delivery_failure_stays_visible(self):
        client = self.client()
        client.observe(self.public, self.channel)
        self.bridge.lookup.return_value = dict(status="MATCHED", requestId="test",
                                               mailSeq=5, mailStatusCode="SST3")
        client.lookup(22)
        self.assertEqual(client.alert_state(self.public), "ACCEPTED")
        self.assertEqual(client.delivery_state(22), "SST3")
        with self.assertRaises(AlertHold) as held:
            self.client().observe(self.public, self.channel)
        self.assertEqual(held.exception.backup_state, "UNKNOWN")
        self.bridge.submit.assert_called_once()

    def test_trial_delivery_holds_and_resolution(self):
        base = self.root
        self.bridge.route = "TRIAL"
        for status in ["SST3", "SST7", "UNKNOWN"]:
            self.root = base / status
            self.root.mkdir()
            self.bridge.submit.reset_mock()
            self.sql.reset_mock()
            client = self.client()
            relay = client.trial(self.sql)
            relay.deliver(self.message(), self.gmail)
            self.assertEqual(client.delivery_state(1), "UNCHECKED")
            self.bridge.lookup.return_value = dict(status="MATCHED", requestId="test",
                                                   mailSeq=5, mailStatusCode=status)
            if status == "UNKNOWN":
                self.bridge.lookup.return_value.update(requestId="other", mailStatusCode="SST2")
            client.lookup(1)
            self.assertEqual(client.delivery_state(1), status)
            with self.assertRaises(RuntimeError):
                relay.check_verification()
            with self.assertRaises(RuntimeError):
                relay.deliver(self.message(True), self.gmail)
            self.sql.assert_not_called()
            self.bridge.submit.assert_called_once()
            if status == "SST7":
                self.bridge.lookup.return_value.update(mailStatusCode="SST2")
                client.lookup(1)
                paths = list(self.root.glob("verification.nhn.lookup-*.dpapi"))
                for order in [paths, paths[::-1]]:
                    with patch.object(client, "_lookups", return_value=order):
                        self.assertEqual(client.delivery_state(1), "SST2")
                        relay.check_verification()
                relay.deliver(self.message(True), self.gmail)
                self.assertEqual(self.bridge.submit.call_count, 2)

    def test_lookup_enumeration_failure_blocks_trial(self):
        self.bridge.route = "TRIAL"
        relay = self.client().trial(self.sql)
        relay.deliver(self.message(), self.gmail)
        with patch("os.scandir", side_effect=PermissionError), self.assertRaises(PermissionError):
            relay.check_verification()
        self.bridge.submit.assert_called_once()

    def test_approval_rechecked_after_claim_across_midnight(self):
        seal = monitor.seal

        def pause(path, item):
            seal(path, item)
            if path.name.endswith(".nhn.attempt.dpapi"):
                self.now += 3600

        with patch.object(monitor, "seal", pause), self.assertRaises(AlertHold):
            self.client().observe(self.public, self.channel)
        with self.assertRaises(AlertHold):
            self.client(usage_day="2026-12-20").observe(self.public, self.channel)
        self.bridge.submit.assert_not_called()

    def test_approval_reserves_worker_time_until_kst_or_pc_window_end(self):
        base = self.root
        for label, end, day in [("midnight", monitor.timestamp(DAY, 23, 59) + 60, DAY),
                                ("event", monitor.timestamp(DAY, 23, 35) + 86400, "2026-12-20")]:
            with self.subTest(label=label):
                self.root = base / label
                self.root.mkdir()
                self.now = end - 20
                with self.assertRaises(AlertHold):
                    self.client(usage_day=day).observe(self.public, self.channel)
                self.bridge.submit.assert_not_called()

    def test_trial_worker_deadline_rechecked_after_attempt(self):
        self.bridge.route = "TRIAL"
        relay = self.client().trial(self.sql)
        self.now = monitor.timestamp(DAY, 23, 59) + 39
        seal = monitor.seal

        def pause(path, item):
            seal(path, item)
            if path.name.endswith(".nhn.attempt.dpapi"):
                self.now += 1

        with patch.object(monitor, "seal", pause), self.assertRaises(RuntimeError):
            relay.deliver(self.message(), self.gmail)
        self.assertTrue((self.root / "verification.claim").is_file())
        self.bridge.submit.assert_not_called()

    def test_checkout_stops_before_receipt_budget_is_exhausted(self):
        self.bridge.route = "TRIAL"
        relay = self.client().trial(self.sql)
        relay.deliver(self.message(), self.gmail)
        self.now = monitor.timestamp(DAY, 23, 58) + 10
        with self.assertRaises(RuntimeError):
            relay.check_verification()
        # An already approved order can still notify if the worker fits.
        relay.deliver(self.message(True), self.gmail)
        self.assertEqual(self.bridge.submit.call_count, 2)

    def test_mail_window_and_pin_before_claim(self):
        self.now = monitor.timestamp(DAY, 23, 35) + 86400
        with self.assertRaises(AlertHold):
            self.client(usage_day="2026-12-20").observe(self.public, self.channel)
        self.assertFalse((self.root / (DAY + ".alert.dpapi")).exists())
        approval = self.client().approval
        self.bridge.admin_pin = "b" * 64
        with self.assertRaises(RuntimeError):
            self.client()
        long_target = "a" * 64 + "@" + "b" * 32 + ".com"
        self.bridge.admin_pin = sales.digest(long_target)
        with self.assertRaises(RuntimeError):
            PcMail(self.root, self.bridge, replace(approval, target_hash=self.bridge.admin_pin),
                   long_target)
        self.bridge.submit.assert_not_called()

    def test_trial_requires_intact_verification_before_sql_and_receipt(self):
        self.bridge.route = "TRIAL"
        base = self.root
        for suffix in ["accepted", "claim", "nhn.attempt.dpapi", "nhn.result.dpapi"]:
            self.root = base / suffix
            self.root.mkdir()
            self.bridge.submit.reset_mock()
            relay = self.client().trial(self.sql)
            relay.deliver(self.message(), self.gmail)
            (self.root / ("verification." + suffix)).write_bytes(b"")
            with self.assertRaises(monitor.Hold):
                relay.deliver(self.message(True), self.gmail)
            self.sql.assert_not_called()
            self.bridge.submit.assert_called_once()
            self.assertFalse((self.root / "receipt.claim").exists())

    def test_trial_receipt_lost_reply_and_restart(self):
        self.bridge.route = "TRIAL"
        self.bridge.submit.side_effect = [OK, TimeoutError()]
        relay = self.client().trial(self.sql)
        relay.deliver(self.message(), self.gmail)
        with self.assertRaises(RuntimeError):
            relay.deliver(self.message(True), self.gmail)
        with self.assertRaises(FileExistsError):
            relay.deliver(self.message(True), self.gmail)
        with self.assertRaises(RuntimeError):
            self.client().trial(self.sql)
        self.assertEqual(self.bridge.submit.call_count, 2)
        self.assertFalse((self.root / "receipt.accepted").exists())
        self.bridge.lookup.return_value = dict(status="MATCHED", requestId="test",
                                               mailSeq=7, mailStatusCode="SST1")
        self.assertEqual(self.client().lookup(10)["status"], "MATCHED")
        self.assertFalse((self.root / "receipt.accepted").exists())

    def test_trial_verification_matches_accepted_link_only(self):
        self.bridge.route = "TRIAL"
        relay = self.client().trial(self.sql)
        raw = self.message()
        link = self.smtp.parse_message(raw, self.gmail, sales.ORIGIN, billing=True)[3]
        relay.deliver(raw, self.gmail)
        self.assertEqual(relay.check_verification(), sales.digest(link.split("token=")[1]))
        self.bridge.submit.assert_called_once()

    def test_trial_receipt_delay_before_worker_consumes_claim(self):
        self.bridge.route = "TRIAL"
        relay = self.client().trial(self.sql)
        relay.deliver(self.message(), self.gmail)
        receipt = self.message(True)
        with patch("pc_candidate.monotonic", return_value=100) as clock:
            def delayed_proof(statement):
                clock.return_value += 30
                return "1"

            self.sql.side_effect = delayed_proof
            with self.assertRaises(RuntimeError):
                relay.deliver(receipt, self.gmail)
            self.assertTrue((self.root / "receipt.claim").exists())
            self.assertFalse((self.root / "receipt.accepted").exists())
            with self.assertRaises(FileExistsError):
                relay.deliver(receipt, self.gmail)
        self.sql.assert_called_once()
        self.bridge.submit.assert_called_once()

    def test_lost_reply_and_changed_binding(self):
        def crash(kind, address, title, body, attempt, grouping):
            data = monitor.opened(self.client().file(kind, "attempt"))
            self.assertEqual((data["attempt"], data["grouping"]), (attempt, grouping))
            self.assertNotEqual(attempt, grouping)
            self.assertTrue((self.root / (DAY + ".alert.dpapi")).exists())
            raise TimeoutError()
        self.bridge.submit.side_effect = crash
        with self.assertRaises(RuntimeError):
            self.client().observe(self.public, self.channel)
        with self.assertRaises(AlertHold) as held:
            self.client().observe(self.public, self.channel)
        self.assertEqual(held.exception.backup_state, "UNKNOWN")
        self.bridge.submit.assert_called_once()
        self.assertEqual(monitor.opened(self.client().file(22, "result"))["status"], "UNKNOWN")
        self.assertFalse((self.root / (DAY + ".accepted.dpapi")).exists())
        self.bridge.binding = "b"*64
        with self.assertRaises(RuntimeError):
            self.client().lookup(22)
        self.bridge.binding = "a"*64
        other = "other@example.invalid"
        approval = replace(self.client().approval, target_hash=sales.digest(other))
        with self.assertRaises(RuntimeError):
            PcMail(self.root, self.bridge, approval, other).lookup(22)
        self.bridge.lookup.assert_not_called()

    def test_previous_claims(self):
        (self.root / (DAY + ".alert.dpapi")).touch()
        with self.assertRaises(AlertHold):
            self.client().observe(self.public, self.channel)
        self.bridge.route = "TRIAL"
        other = self.root / "trial"
        other.mkdir()
        (other / "receipt.claim").touch()
        with self.assertRaises(RuntimeError):
            PcMail(other, self.bridge, self.client().approval, self.gmail,
                   lambda: NOW).trial(self.sql)
        self.bridge.submit.assert_not_called()

    def test_trial_limits(self):
        self.bridge.route = "TRIAL"
        for options in [dict(remaining=1), dict(remaining=True), dict(usage_day=""),
                        dict(reconciled=False), dict(target_hash="f"*64), dict(event="other")]:
            with self.assertRaises(RuntimeError):
                self.client(**options).trial(self.sql)
        relay = self.client().trial(self.sql)
        with self.assertRaises(RuntimeError):
            relay.deliver(self.message(True), self.gmail)
        with self.assertRaises(RuntimeError):
            relay.deliver(self.message(), "offline.other@gmail.com")
        relay.deliver(self.message(), self.gmail)
        self.sql.return_value = "0"
        with self.assertRaises(RuntimeError):
            relay.deliver(self.message(True), self.gmail)
        self.sql.return_value = "1"
        self.now += 3600
        with self.assertRaises(RuntimeError):
            relay.deliver(self.message(True), self.gmail)
        self.bridge.submit.assert_called_once()

    def test_malformed_acceptance(self):
        self.bridge.route = "TRIAL"
        self.bridge.submit.return_value = dict(status="ACCEPTED", resultCode=False)
        relay = self.client().trial(self.sql)
        for receipt in (False, False, True):
            with self.assertRaises((RuntimeError, FileExistsError)):
                relay.deliver(self.message(receipt), self.gmail)
        self.assertFalse((self.root / "verification.accepted").exists())
        self.bridge.submit.assert_called_once()

    def test_separate_enrollment(self):
        day = "2027-01-03"
        other = monitor.module("synthetic_monitor", monitor.HERE / "pc_monitor.py")
        other.DAYS = (day,)
        other.POLICY = "synthetic-only"
        now = other.timestamp(day, 23, 40)
        a = replace(self.client().approval, policy=other.POLICY, event=day, usage_day=day)
        with self.assertRaises(RuntimeError):
            PcMail(self.root, self.bridge, a, OPS, lambda: now)
        client = PcMail(self.root, self.bridge, a, OPS, lambda: now, enrollment=other)
        with self.assertRaises(RuntimeError):
            client.observe(self.public, self.channel)
        self.bridge.submit.assert_not_called()
        client.observe({"policy": other.POLICY}, self.channel)
        self.bridge.submit.assert_called_once()
        self.assertNotIn(day, monitor.DAYS)

    def test_interrupt_before_reply(self):
        self.bridge.submit.side_effect = KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            self.client().observe(self.public, self.channel)
        self.assertFalse(self.client().file(22, "result").exists())
        with self.assertRaises(AlertHold):
            self.client().observe(self.public, self.channel)
        self.bridge.submit.assert_called_once()
        self.bridge.lookup.return_value = dict(status="UNKNOWN")
        self.assertEqual(self.client().lookup(22), dict(status="UNKNOWN"))
        self.assertFalse((self.root / (DAY + ".accepted.dpapi")).exists())
