"""Windows synthetic tests with isolated WI041 archives, no live endpoint."""

from datetime import date, datetime, timedelta, timezone
import hmac
import json
from pathlib import Path
import sqlite3
import ssl
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, Mock, patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prepare
from exercise import APPROVAL, FIRST, KEY, NAME, OPENSSL, OUT, PINS, pins

PC = OUT / "b2-evening-pc.zip"
prepare.build(FIRST.date(), check=True)
pins()
sys.path[:0] = [str(PC), str(HERE.parent)]
from evening_monitor import Enrollment, Monitor
from evening_transport import AlertRoute, ReceiptReader
import evening_transfer as transfer
from backup_protocol import GateError, digest, encoded

DAY = FIRST.date()
DUE = FIRST.timestamp() + 2100
PREFIX = "/.well-known/atstudio-backup-pilot/" + NAME + "/"
PROBE = f"ATSMON2 {NAME}\n".encode()
HEADER = b"ATSTUDIO-B2-EXCLUSIONS-V1\n"


def ledger(index: int) -> bytes:
    head, raw = "0" * 64, HEADER
    for i in range(index + 1):
        event = digest(encoded(["synthetic", i]))
        head = digest((head + ":" + event).encode())
        raw += f"{event} {head}\n".encode()
    return raw


class LocalCase(unittest.TestCase):
    def setUp(self) -> None:
        guard = patch("socket.socket", side_effect=AssertionError("NETWORK"))
        sock = guard.start()
        self.addCleanup(guard.stop)
        self.addCleanup(sock.assert_not_called)
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.reply = {PREFIX + "probe": (200, PROBE)}
        self.paths = []

        def connect(host: str, *, timeout: int, context: ssl.SSLContext) -> Mock:
            self.assertEqual((host, timeout), ("atmusic.co.kr", 10))
            self.assertTrue(context.check_hostname)
            conn, response = MagicMock(), MagicMock()

            def request(method: str, path: str, *, headers: dict) -> None:
                self.assertEqual(method, "GET")
                self.assertTrue(headers["Authorization"].startswith("Basic "))
                self.assertEqual(headers["Cache-Control"], "no-cache")
                self.paths.append(path)
                response.status, data = self.reply.get(path, (404, b""))
                response.read.side_effect = lambda n: data[:n]

            conn.request.side_effect = request
            conn.getresponse.return_value.__enter__.return_value = response
            return conn

        tls = patch("ssl.create_default_context", side_effect=lambda:
                    ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
        tls.start()
        self.addCleanup(tls.stop)
        self.reader = ReceiptReader(DAY, NAME, "x" * 43, connect=connect)
        self.monitor = Monitor(DAY, Enrollment(NAME, KEY), self.db, self.reader)


class MonitorTests(LocalCase):
    def test_artifact_preview_and_legacy_separation(self) -> None:
        self.assertEqual(PC.read_bytes(), prepare.archive())
        draft = prepare.preview(DAY)
        self.assertEqual(draft["private_folder"], self.monitor.private_folder)
        self.assertEqual(draft["probe"].encode(), PROBE)
        self.assertEqual(draft["polling"]["start"], f"{DAY}T23:35:00+09:00")
        self.assertEqual(draft["signing"]["starts"],
                         [f"{d}T22:51:00+09:00" for d in self.monitor.days])
        for task in (draft["polling"], draft["signing"]):
            self.assertFalse(task["enabled"] or task["registered"] or task["shell"])
            self.assertEqual(task["runner"], "pythonw.exe")
            self.assertEqual(task["child_creation_flags"], "CREATE_NO_WINDOW")
        nginx = draft["nginx_draft"]
        self.assertEqual(len(set(draft["routes"])), 8)
        for path in draft["routes"]:
            name = path.rsplit("/", 1)[1]
            self.assertEqual(nginx.count(f"location = {path} "), 1)
            self.assertEqual(nginx.count(f"alias /var/lib/atstudio-daily-receipts/{NAME}/{name};"), 1)
        for text in ("deny all;", "satisfy all;", "allow __PINNED_MONITOR_IPV4__;",
                     f"auth_basic_user_file /var/lib/atstudio-daily-receipts/{NAME}.passwd;"):
            self.assertEqual([line.strip() for line in nginx.splitlines()].count(text), 8)
        with self.assertRaises(FileExistsError):
            prepare.build(DAY, check=False)
        with self.assertRaises(ValueError):
            prepare.build(DAY + timedelta(days=1), check=True)
        with self.assertRaises(GateError):
            self.reader(PREFIX + "../probe")
        with self.assertRaises(GateError):
            ReceiptReader(DAY, "atstudio-monitor", "x" * 43, connect=Mock())
        with self.assertRaises(GateError):
            Monitor(DAY, Enrollment("ats-pilot-20261229", KEY), self.db, self.reader)

    def test_bad_probe_never_fetches_day(self) -> None:
        self.reply[PREFIX + "probe"] = (200, b"ATSMON2 ats-pilot-20261229\n")
        self.assertEqual(self.monitor.poll(DUE), [(str(DAY), "TRANSPORT_UNKNOWN")])
        self.assertEqual(self.paths, [PREFIX + "probe"])
        self.assertTrue(self.monitor.summary()["hold"])

    def test_new_billing_month_checked_before_single_attempt(self) -> None:
        now = DUE + 3 * 86400
        approved = Mock(return_value=False)
        submit = Mock()
        route = AlertRoute(DAY, clock=lambda: now, authorized=approved, send=submit)
        monitor = Monitor(DAY, Enrollment(NAME, KEY), self.db, self.reader, submit=route)
        self.assertEqual(len(monitor.poll(now)), 4)
        self.assertEqual(len(monitor.poll(now + 3600)), 4)
        self.assertEqual(approved.call_count, 4)
        approved.assert_called_with(NAME, "2027-01")
        submit.assert_not_called()
        self.assertEqual({s for _, s, _ in monitor.summary()["alerts"]}, {"SUBMISSION_UNCERTAIN"})

    def test_uncertain_submission_does_not_repeat_on_restart(self) -> None:
        send = Mock(side_effect=TimeoutError("PRIVATE"))
        route = AlertRoute(DAY, clock=lambda: DUE, authorized=lambda *_: True, send=send)
        for now in (DUE, DUE + 3600):
            monitor = Monitor(DAY, Enrollment(NAME, KEY), self.db, self.reader, submit=route)
            monitor.poll(now)
        send.assert_called_once_with(NAME, str(DAY), "CAPTURE_MISSED",
                                     digest(encoded([NAME, str(DAY), "B2_EVENING_BACKUP_ALERT"])))
        self.assertNotIn("PRIVATE", repr(monitor.summary()))

    def test_redirect_and_oversized_packet(self) -> None:
        self.reply[PREFIX + "probe"] = (302, PROBE)
        self.assertEqual(self.monitor.poll(DUE), [(str(DAY), "TRANSPORT_UNKNOWN")])
        self.reply[PREFIX + "probe"] = (200, PROBE)
        self.reply[PREFIX + f"{DAY}.json"] = (200, b"x" * 34000)
        self.assertEqual(self.monitor.poll(DUE + 3600), [(str(DAY), "INVALID_RECEIPT")])
        self.assertEqual(self.paths, [PREFIX + "probe", PREFIX + "probe", PREFIX + f"{DAY}.json"])
        self.assertEqual(self.monitor.summary()["alerts"],
                         [(str(DAY), "LOCAL_ONLY", "TRANSPORT_UNKNOWN")])

    def test_clock_and_history_require_exact_binding(self) -> None:
        self.assertEqual(self.monitor.window(DAY), (FIRST.timestamp(), DUE - 300))
        self.assertEqual(self.monitor.poll(DUE - 1), [])
        self.assertEqual(self.paths, [])
        with self.assertRaisesRegex(GateError, "B2_BINDING"):
            Monitor(DAY, Enrollment(NAME, KEY[::-1]), self.db, self.reader)
        self.assertEqual(self.paths, [])


class HandoffTests(LocalCase):
    def setUp(self) -> None:
        super().setUp()
        temp = TemporaryDirectory(dir=OUT)
        self.root = Path(temp.name)
        self.addCleanup(lambda: self.assertFalse(self.root.exists()))
        self.addCleanup(temp.cleanup)
        private = self.private = self.root / "independent"
        host = self.host = self.root / "receiver"
        for folder in (private, host, private / "archive", private / "out", host / "witnesses"):
            folder.mkdir()
        (private / "id").write_bytes(b"synthetic-independent")
        (private / "archive/initial.ledger").write_bytes(HEADER)
        key, pub = private / "ed25519.key", private / "witness.pem"
        self.openssl("genpkey", "-algorithm", "ED25519", "-out", key)
        self.openssl("pkey", "-in", key, "-pubout", "-out", pub)
        self.public = host / "witness.pem"
        self.public.write_bytes(pub.read_bytes())
        self.policy = transfer.Policy(DAY, APPROVAL, "a" * 64, "c" * 64, digest(pub.read_bytes()))
        policy = dict(approval_ref=APPROVAL, first_day=str(DAY), policy_id=NAME,
                      repository_id="a" * 64, machine_sha256="c" * 64, initial_sha256=digest(HEADER),
                      signer_openssl_sha256=PINS[OPENSSL], witness_public_key_sha256=digest(pub.read_bytes()))
        (private / "policy.json").write_bytes(encoded(policy))
        self.journal = sqlite3.connect(":memory:")
        self.addCleanup(self.journal.close)
        self.now = FIRST.timestamp() - 540
        custody = patch.object(transfer, "checked_path", lambda p, **kw: p)
        custody.start()
        self.addCleanup(custody.stop)
        self.store = transfer.ProtectedStore(host / "witnesses", self.policy, self.verify,
                                             lambda: self.now)
        self.handoff = transfer.Handoff(self.policy, self.journal, clock=lambda: self.now,
                                         issue=self.issue, verify=self.verify,
                                         deposit=self.store.deposit, readback=self.store.read)
        self.set_ledger(0)

    def set_ledger(self, index: int) -> None:
        (self.private / "latest.ledger").write_bytes(ledger(index))
        (self.host / "synthetic-source.ledger").write_bytes(ledger(index))

    def openssl(self, *args: object) -> None:
        subprocess.run([OPENSSL, *args], capture_output=True, timeout=10, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)

    def verify(self, pin: str, data: bytes, sig: bytes) -> bool:
        self.assertEqual(digest(self.public.read_bytes()), pin)
        with TemporaryDirectory(dir=self.root) as temp:
            msg, signature = Path(temp) / "msg", Path(temp) / "sig"
            msg.write_bytes(data)
            signature.write_bytes(sig)
            self.openssl("pkeyutl", "-verify", "-pubin", "-inkey", self.public, "-rawin",
                         "-in", msg, "-sigfile", signature)
        return True

    def child(self, mode: str, index: int, error: str = "") -> None:
        result = subprocess.run([sys.executable, "-I", "-S", "-B", str(HERE / "exercise.py"),
                                 mode, str(index)], cwd=self.root, timeout=25, capture_output=True,
                                text=True, creationflags=subprocess.CREATE_NO_WINDOW)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "SYNTHETIC_OK")

    def issue(self, day: date) -> transfer.Pair:
        self.child("issue", (day - DAY).days)
        pair = self.private / "out" / f"{day}.json"
        return pair.read_bytes(), pair.with_suffix(".json.sig").read_bytes()

    def test_seven_signed_handoffs_worker_and_pc(self) -> None:
        for i, day in enumerate(self.monitor.days):
            self.now = FIRST.timestamp() + 86400 * i - 540
            self.set_ledger(i)
            self.assertEqual(self.handoff.deliver(day), "DELIVERED")
            self.assertEqual(self.handoff.compare(day), "DELIVERED")
            self.child("worker", i)
            raw = (self.host / f"{day}.packet").read_bytes()
            self.reply[PREFIX + f"{day}.json"] = (200, raw)
            due = DUE + 86400 * i
            self.assertEqual(self.monitor.poll(due - 1), [])
            self.assertEqual(self.monitor.poll(due), [(str(day), "VERIFIED")])
            self.assertEqual(self.monitor.verify_received(day, raw), "VERIFIED")
            self.assertEqual(self.monitor.finished(), i == 6)
        self.assertFalse(self.monitor.summary()["hold"])
        self.assertEqual(len(self.paths), 14)
        self.assertEqual(len(list((self.host / "witnesses").iterdir())), 14)
        self.assertFalse((self.host / "ed25519.key").exists())
        with self.assertRaisesRegex(GateError, "B2E_DAY"):
            self.handoff.deliver(DAY + timedelta(days=7))

    def test_elapsed_or_early_window_and_history_gap_no_claim(self) -> None:
        for delta in (-541, 0):
            self.now = FIRST.timestamp() + delta
            with self.assertRaisesRegex(GateError, "B2E_DELIVERY_WINDOW"):
                self.handoff.deliver(DAY)
        self.now = FIRST.timestamp() + 86400 - 540
        with self.assertRaisesRegex(GateError, "B2E_HISTORY"):
            self.handoff.deliver(DAY + timedelta(days=1))
        self.assertEqual(self.journal.execute("SELECT COUNT(*) FROM b2e_handoff").fetchone(), (0,))

    def test_delivered_but_uncertain_no_second_submission(self) -> None:
        def uncertain(day: date, pair: transfer.Pair) -> None:
            self.store.deposit(day, pair)
            raise TimeoutError("PRIVATE_RESPONSE")

        self.handoff.deposit = Mock(side_effect=uncertain)
        with self.assertRaisesRegex(GateError, "^B2E_HANDOFF_HOLD$"):
            self.handoff.deliver(DAY)
        changes = self.journal.total_changes
        self.assertEqual(self.handoff.compare(DAY), "DELIVERY_UNCERTAIN")
        with self.assertRaisesRegex(GateError, "B2E_HISTORY"):
            self.handoff.deliver(DAY)
        self.assertEqual(self.journal.total_changes, changes)
        self.handoff.deposit.assert_called_once()
        with self.assertRaisesRegex(GateError, "B2E_OCCUPIED"):
            self.store.deposit(DAY, self.store.read(DAY))

    def test_signature_corruption_and_drift_preserve_consumed_claim(self) -> None:
        msg, sig = self.issue(DAY)
        self.handoff.issue = Mock(return_value=(msg, sig[::-1]))
        with self.assertRaisesRegex(GateError, "B2E_HANDOFF_HOLD"):
            self.handoff.deliver(DAY)
        self.assertIsNone(self.store.read(DAY))
        with self.assertRaisesRegex(GateError, "B2E_HISTORY"):
            self.handoff.deliver(DAY)
        self.handoff.issue.assert_called_once()
        for change in (dict(policy_id="ats-pilot-20261229"),
                       dict(witness_public_key_sha256="b" * 64), dict(repository_id="f" * 64)):
            with self.assertRaisesRegex(GateError, "B2E_SIGNATURE"):
                self.store.deposit(DAY, (encoded(dict(json.loads(msg), **change)), sig))
        self.assertIsNone(self.store.read(DAY))

    def test_partial_pair_and_elapsed_clock_fail_closed(self) -> None:
        pair = self.issue(DAY)
        self.handoff.issue = Mock(return_value=pair)
        self.handoff.clock = Mock(side_effect=[self.now, self.now, self.now, FIRST.timestamp()])
        with self.assertRaisesRegex(GateError, "B2E_HANDOFF_HOLD"):
            self.handoff.deliver(DAY)
        self.assertIsNone(self.store.read(DAY))
        path = self.host / "witnesses" / f"{DAY}.json"
        path.write_bytes(pair[0])
        with self.assertRaisesRegex(GateError, "B2E_PARTIAL"):
            self.store.deposit(DAY, pair)
        self.assertEqual(path.read_bytes(), pair[0])

    def test_replayed_ledger_or_invalid_prior_signature(self) -> None:
        self.handoff.deliver(DAY)
        (self.private / "latest.ledger").write_bytes(HEADER)
        self.child("issue", 1, "WITNESS_HISTORY")
        self.set_ledger(1)
        prior = self.private / "out" / f"{DAY}.json.sig"
        prior.write_bytes(prior.read_bytes()[::-1])
        self.child("issue", 1, "WITNESS_SIGNATURE")
        self.assertEqual(len(list((self.private / "out").iterdir())), 2)

    def test_worker_rejects_stale_or_disagreeing_ledger(self) -> None:
        self.handoff.deliver(DAY)
        self.child("stale", 0, "B2_STALE_WITNESS")
        (self.host / "synthetic-source.ledger").write_bytes(HEADER)
        self.child("worker", 0, "B2_STALE_WITNESS")
        self.assertFalse((self.host / f"{DAY}.packet").exists())

    def test_evening_failure_and_approved_mock_alert_only_once(self) -> None:
        self.handoff.deliver(DAY)
        self.child("failure", 0)
        raw = (self.host / f"{DAY}.packet").read_bytes()
        self.reply[PREFIX + f"{DAY}.json"] = (200, raw)
        send = Mock(return_value=True)
        route = AlertRoute(DAY, clock=lambda: DUE, authorized=lambda *_: True, send=send)
        monitor = Monitor(DAY, Enrollment(NAME, KEY), self.db, self.reader, submit=route)
        self.assertEqual(monitor.poll(DUE), [(str(DAY), "BACKUP_FAILED")])
        self.assertEqual(monitor.poll(DUE + 3600), [])
        self.assertEqual(monitor.summary()["alerts"], [(str(DAY), "ACCEPTED", "BACKUP_FAILED")])
        self.assertTrue(monitor.summary()["hold"])
        self.assertEqual(send.call_count, 1)
        self.assertEqual(send.call_args.args[2], "CAPTURE_FAILED")

    def test_morning_rejected_and_late_recovery_after_midnight(self) -> None:
        self.handoff.deliver(DAY)
        self.child("worker", 0)
        raw = (self.host / f"{DAY}.packet").read_bytes()
        payload = json.loads(raw)["payload"]
        captured = datetime.fromisoformat(payload["state"]["last_good"]["captured_at"])
        payload["state"]["last_good"]["captured_at"] = (captured - timedelta(hours=20)).isoformat()
        packet = encoded(dict(payload=payload, mac=hmac.digest(KEY, encoded(payload), "sha256").hex()))
        self.reply[PREFIX + f"{DAY}.json"] = (200, packet)
        self.assertEqual(self.monitor.poll(DUE), [(str(DAY), "INVALID_RECEIPT")])
        self.reply[PREFIX + f"{DAY}.json"] = (200, raw)
        self.assertEqual(self.monitor.poll(DUE + 3599), [])
        self.assertEqual(self.monitor.poll(DUE + 3600), [(str(DAY), "VERIFIED")])
        self.assertEqual(self.monitor.verify_received(DAY, raw), "VERIFIED")
        with self.assertRaisesRegex(GateError, "B2_RECEIPT_CONFLICT"):
            self.monitor.verify_received(DAY, packet)
