"""Offline producer, SMTP timeout, claim and recovery regressions."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager
import smtplib
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_vps as fixtures
import vps
import vps_backup as backup
from vps_smtp import Refusal, SENDER, sha


PASSWORD = b"x" * 43
ADMIN = fixtures.ADMIN
CONFIG = dict(transport="sens-relay", host="127.0.0.1", port=19125, sender=SENDER,
              recipient=ADMIN, credential_ref="offline")


class BackupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.case = fixtures.Tests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.peer = self.case.peer().open()
        self.relay = self.case.open()
        self.root = self.case.ledger.parent
        self.claim = backup.backup_reserver(self.root)
        self.fake = self.case.fake
        self.config = dict(password=PASSWORD, recipient=ADMIN, window="backup",
                           codes=["CAPTURE_FAILED"], reserve_fn=self.claim, timeout_ms=45000)
        vps.prepare_backup(self.relay, self.peer)

    def notify(self, **changes: object) -> str:
        result = backup.notify_backup(self.relay, **(self.config | changes))
        self.assertEqual("UNVERIFIED", result["recipient_received"])
        return result["delivery"]

    def delay_ack(self, seconds: float) -> None:
        deliver = self.relay.deliver
        clock = self.enterContext(patch("vps_backup.monotonic", return_value=100.0))

        def delayed(*args: object) -> None:
            deliver(*args)
            clock.return_value += seconds

        self.relay.deliver = delayed

    def test_original_producer_times_out_after_commit(self) -> None:
        self.delay_ack(21)
        server = SimpleNamespace()
        vps.wire(server, self.relay, PASSWORD, client_timeout_ms=45000)
        observed = []

        def factory(host: str, port: int, *, timeout: int) -> AbstractContextManager[smtplib.SMTP]:
            observed.append((host, port, timeout))
            return backup._memory_smtp(server, timeout)

        result = backup.alert_delivery.notify(
            {"alerts": self.config["codes"]}, "backup", "offline", CONFIG,
            lambda _: ("atstudio-app", PASSWORD.decode()), smtp_factory=factory,
            reserve_fn=self.claim,
        )
        self.assertEqual([("127.0.0.1", 19125, 20)], observed)
        self.assertEqual("OUTCOME_UNKNOWN_HOLD", result["delivery"])
        self.assertEqual([("accepted",)], self.case.query("SELECT status FROM requests"))
        self.assertEqual("RESERVED_HOLD", self.notify())
        self.assertEqual(1, len(self.fake.calls))

    def test_injected_client_is_restricted_and_failure_is_consumed(self) -> None:
        calls = []

        def unavailable(host: str, port: int, *, timeout: float) -> None:
            calls.append((host, port, timeout))
            raise TimeoutError()

        factory = backup.backup_smtp_factory(unavailable, timeout_ms=45000)
        for host, port, seconds in (("localhost", 19125, 20), ("127.0.0.1", 19437, 20),
                                    ("127.0.0.1", 19125, 30)):
            with self.assertRaisesRegex(Refusal, "PRODUCER"):
                factory(host, port, timeout=seconds)
        for expected in ("OUTCOME_UNKNOWN_HOLD", "RESERVED_HOLD"):
            result = backup.alert_delivery.notify(
                {"alerts": self.config["codes"]}, "backup", "offline", CONFIG,
                lambda _: ("atstudio-app", PASSWORD.decode()), smtp_factory=factory,
                reserve_fn=self.claim,
            )
            self.assertEqual(expected, result["delivery"])
        self.assertEqual([("127.0.0.1", 19125, 45)], calls)
        self.assertFalse(self.fake.calls)

    def test_timed_producer_uses_actual_smtp_client_and_original_identity(self) -> None:
        self.delay_ack(21)
        codes = ["CAPTURE_MISSED", "CAPTURE_FAILED", "CAPTURE_FAILED"]
        with patch("socket.socket") as socket, patch("socket.getfqdn") as dns:
            self.assertEqual("SMTP_ACCEPTED", self.notify(codes=codes, test_id="offline"))
            socket.assert_not_called()
            dns.assert_not_called()
        identity = dict(window="backup", codes=sorted(set(codes)), test_id="offline",
                        smtp={k: CONFIG[k] for k in ("host", "port", "sender", "recipient")})
        event = sha(backup.backup_protocol.encoded(identity).decode())
        self.assertTrue((self.root / (sha(event) + ".reserved")).is_file())
        token = sha("billing|" + sha("backup|" + event))
        self.assertEqual([(token, "accepted")],
                         self.case.query("SELECT fingerprint,status FROM requests"))
        self.assertEqual("RESERVED_HOLD", self.notify(codes=identity["codes"], test_id="offline"))
        self.assertEqual(1, len(self.fake.calls))
        self.assertEqual(backup.alert_delivery.sens_alert_body(codes, True), self.fake.calls[0][3])

    def test_read_deadline_holds_even_after_commit(self) -> None:
        self.delay_ack(45)
        self.assertEqual("OUTCOME_UNKNOWN_HOLD", self.notify())
        self.assertEqual("RESERVED_HOLD", self.notify())
        self.assertEqual([("accepted",)], self.case.query("SELECT status FROM requests"))
        self.relay = self.case.open()
        self.assertEqual("SMTP_ACCEPTED", self.notify(reserve_fn=lambda *_: True))
        self.assertEqual(1, len(self.fake.calls))

    def test_missing_response_cannot_repeat_or_bypass_via_new_window(self) -> None:
        self.fake.reply = TimeoutError()
        self.assertEqual("OUTCOME_UNKNOWN_HOLD", self.notify())
        self.relay = self.case.open()
        self.case.now += 60
        self.assertEqual("RESERVED_HOLD", self.notify())
        self.assertEqual("OUTCOME_UNKNOWN_HOLD", self.notify(reserve_fn=lambda *_: True))
        self.assertEqual("OUTCOME_UNKNOWN_HOLD", self.notify(window="later"))
        self.assertEqual([("unknown",)], self.case.query("SELECT submission FROM nhn_attempt"))
        self.assertEqual(1, len(self.fake.calls))

    def test_reject_before_claim(self) -> None:
        for value in (20000, 44999, True, 45000.0, "45000", 45001):
            with self.subTest(value=value), self.assertRaisesRegex(Refusal, "CLIENT_TIMEOUT"):
                self.notify(timeout_ms=value)
        with self.assertRaises(Refusal):
            self.notify(recipient=ADMIN.upper())
        with self.assertRaises(Refusal):
            backup.notify_backup(self.peer, **self.config)
        self.assertEqual("NO_ALERT", self.notify(codes=[]))
        self.assertFalse(list(self.root.glob("*.reserved")))
        self.assertFalse(self.fake.calls)

    def test_concurrent_producer_and_restart(self) -> None:
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda _: self.notify(), range(8)))
        self.assertCountEqual(results, ["SMTP_ACCEPTED"] + ["RESERVED_HOLD"] * 7)
        self.assertEqual("RESERVED_HOLD", self.notify(reserve_fn=backup.backup_reserver(self.root)))
        self.assertEqual(1, len(self.fake.calls))

    def test_changed_day_before_dispatch_consumes_claim(self) -> None:
        reserve = self.relay.reserve

        def rollover(*args: object) -> tuple:
            claim = reserve(*args)
            self.case.now += 10
            return claim

        self.relay.reserve = rollover
        self.assertEqual("OUTCOME_UNKNOWN_HOLD", self.notify())
        self.assertEqual("RESERVED_HOLD", self.notify())
        self.assertEqual([("2026-12-31", "refused")], self.case.query(
            "SELECT day,submission FROM requests JOIN nhn_attempt USING(fingerprint)"))
        self.assertFalse(self.fake.calls)

    def test_late_reservation_does_not_start_worker(self) -> None:
        with patch("vps.monotonic", side_effect=(100, 110)):
            self.assertEqual("OUTCOME_UNKNOWN_HOLD", self.notify())
        self.assertEqual([("refused",)], self.case.query("SELECT submission FROM nhn_attempt"))
        self.assertFalse(self.fake.calls)

    def test_metered_contract(self) -> None:
        recorded = []

        def submit(*args: object, day: str, deadline: float) -> dict:
            recorded.append((day, deadline))
            return self.fake.reply

        self.fake.submit_claim = submit
        with patch("vps.monotonic", side_effect=(100, 109)):
            self.assertEqual("SMTP_ACCEPTED", self.notify())
        self.assertEqual([("2026-12-31", 110)], recorded)
        self.assertFalse(self.fake.calls)

    def test_original_mime_through_offline_worker(self) -> None:
        self.case.now -= 60
        self.relay = self.case.open(fixtures.offline_bridge(fixtures.DIST, "B2", ADMIN))
        self.assertEqual("SMTP_ACCEPTED", self.notify())
        self.assertEqual("RESERVED_HOLD", self.notify())
        self.assertEqual([("accepted", 0, 1)],
                         self.case.query("SELECT submission, code, seq FROM nhn_attempt"))
