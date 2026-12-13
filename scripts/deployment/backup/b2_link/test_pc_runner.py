"""Windows-only synthetic B2 exercise. No operational inputs or public sockets."""
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timezone
from hashlib import sha256
import hmac
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

SCRIPT = Path(__file__).resolve()
HERE = SCRIPT.parent
PREVIOUS = HERE.parent / "b2_evening_integration"
for name, pin in (
        ("stages.py", "60df192acebb14732584bb474dfa734852d8b26c514785dc5fd0705da3fae1c7"),
        ("memory_https.py", "bda9908967ef8323e86af57bcb565685c0729f5b40d2201b11bcd6ed03f201ac")):
    if sha256((PREVIOUS / name).read_bytes()).hexdigest() != pin:
        raise ValueError("FIXTURE_DRIFT")
sys.path[:0] = [str(HERE), str(PREVIOUS)]
from stages import (B1, B2, BUILD, DAYS, FIRST, KEY, LEDGER, NAME, OPENSSL, PINS, REF,
                    SIGNER, START, check, guard, openssl, sha, verify, worker_stage, b1_stage)

OUT = BUILD / "WI-20261213-ATS-005"
PYTHON_PIN = sha(Path(sys.executable).read_bytes())
DUE = START + 2100
PREFIX = f"/.well-known/atstudio-backup-pilot/{NAME}/"


def child(root, action):
    check(root.parent == OUT and root.name.startswith("tmp"), "TEMP_SCOPE")
    tempfile.tempdir = str(root)
    sys.addaudithook(guard)
    verify()
    if action == "b1":
        return b1_stage(root)
    if action == "seven":
        return worker_stage(root, action)
    check(action == "sign", "ACTION")
    sys.path.insert(0, str(SIGNER))
    import b2_witness as w
    import signer_bridge as bridge

    base = root / "independent"
    day = bridge.request(sys.stdin.buffer.read(12))
    now = START - 540 + DAYS.index(day) * 86400
    with patch.multiple(w, ROOT=base, MACHINE=base / "source", OPENSSL=OPENSSL), \
            patch.object(w, "checked_path", lambda p, **kw: p), \
            patch.object(bridge, "APPROVALS", base / "heads"), \
            patch.object(w.time, "time", return_value=now):
        frame = bridge.issue(w, day)
        check(os.write(1, frame) == len(frame), "FRAME")


if __name__ == "__main__" and len(sys.argv) == 4 and sys.argv[1] == "fixture":
    try:
        child(Path(sys.argv[2]).resolve(), sys.argv[3])
    except Exception as exc:
        import traceback
        trace = " ".join(f"{f.name}:{f.lineno}" for f in traceback.extract_tb(exc.__traceback__))
        raise SystemExit(type(exc).__name__ + " " + trace) from None
    raise SystemExit(0)

import pc_runner as pc
import evening_transfer as transfer
from memory_https import PASSWORD, connection, contexts
from backup_protocol import GateError, encoded


def command(root, action):
    return (sys.executable, "-I", "-S", "-B", str(SCRIPT), "fixture", str(root), action)


def stage(root, action):
    reply = subprocess.run(command(root, action), cwd=root, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=95, creationflags=pc.NO_WINDOW)
    check(reply.returncode == 0, action + "_HOLD " + reply.stderr.decode("ascii", "ignore")[:240])
    if action == "seven":
        check(reply.stdout.strip() == b"VERIFIER_CALLS 28", "WORKER_COUNT")


def provision(root):
    verify()
    for archive, target in ((B1, "b1"), (B2, "capsule")):
        with ZipFile(archive) as bundle:
            bundle.extractall(root / target)
    stage(root, "b1")
    base, source = root / "independent", root / "source"
    for folder in (base, base / "archive", base / "out", base / "heads", source,
                   source / "witnesses", root / "tls"):
        folder.mkdir()
    (base / "source").write_bytes(b"synthetic-independent-host")
    (base / "archive/initial.ledger").write_bytes(LEDGER)
    (base / "latest.ledger").write_bytes(LEDGER)
    secret, public = base / "ed25519.key", base / "witness.pem"
    openssl("genpkey", "-algorithm", "ED25519", "-out", secret)
    openssl("pkey", "-in", secret, "-pubout", "-out", public)
    pin = sha(public.read_bytes())
    (source / "witness.pem").write_bytes(public.read_bytes())
    (root / "pc.pem").write_bytes(public.read_bytes())
    baseline = json.loads((root / "storage-baseline.json").read_bytes())
    repo = baseline["b1"]["state"]["last_good"]["repository_id"]
    machine = sha(encoded(dict(synthetic="machine")))
    config = encoded(dict(first_day=str(FIRST), policy_id=NAME, approval_ref=REF, repository_id=repo,
                          machine_sha256=machine, initial_sha256=sha(LEDGER),
                          signer_openssl_sha256=PINS[OPENSSL], witness_public_key_sha256=pin))
    (base / "policy.json").write_bytes(config)
    for day in DAYS:
        (base / "heads" / f"{day}.json").write_bytes(encoded(dict(
            day=str(day), policy_sha256=sha(config), ledger_sha256=sha(LEDGER), erasure_head="0"*64)))
    return transfer.Policy(FIRST, REF, repo, machine, pin)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        OUT.mkdir(exist_ok=True)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=OUT)))
        self.folder = self.root / "b2-evening-monitor-20261213"
        self.folder.mkdir()
        self.policy = transfer.Policy(FIRST, REF, "1"*64, "2"*64, "3"*64)
        self.now = START - 540
        self.files = {}

    def runner(self, submit=None):
        def route(path):
            return (200, self.files[path]) if path in self.files else (404, b"")

        return pc.Runner(self.policy, self.folder, KEY, PASSWORD, clock=lambda: self.now,
                         connect=connection(getattr(self, "server", None), route), submit=submit)

    def test_enrollment_and_missing_state(self):
        with self.assertRaises(GateError):
            self.runner().poll()
        self.assertEqual(list(self.folder.iterdir()), [])
        self.runner().enroll()
        with self.assertRaises(GateError):
            self.runner().enroll()
        with closing(sqlite3.connect(self.folder / "monitor.sqlite")) as db, db:
            db.execute("UPDATE b2_binding SET tag=x'01'")
        with self.assertRaises(GateError):
            self.runner().poll()

    def failed_receipt(self):
        payload = dict(version=1, source=NAME, target="windows-pilot", sequence=1,
                       exported_at=datetime.fromtimestamp(START, timezone.utc).isoformat(),
                       state=dict(attempt=dict(stage="FAILED", maintenance=False)),
                       dispatch_code="DISPATCH_FAILED")
        return encoded(dict(payload=payload, mac=hmac.digest(KEY, encoded(payload), "sha256").hex()))

    def observe_failure(self):
        self.runner().enroll()
        self.files[PREFIX + "probe"] = f"ATSMON2 {NAME}\n".encode()
        original = self.failed_receipt()
        self.files[PREFIX + f"{FIRST}.json"] = original
        client, self.server = contexts(self.root)
        self.now = DUE
        with patch("ssl.create_default_context", return_value=client):
            events, report = self.runner().poll()
        self.assertEqual(events, [(str(FIRST), "BACKUP_FAILED")])
        self.assertTrue(report["hold"])
        self.assertEqual(self.runner().verify_received(FIRST, original), "BACKUP_FAILED")
        return original

    def test_future_record_cannot_confirm_or_trigger_delivery(self):
        original = self.observe_failure()
        self.now = START - 540
        with self.subTest("receipt"), self.assertRaisesRegex(GateError, "^B2E_RECEIPT_HOLD$"):
            self.runner().verify_received(FIRST, original)
        with patch("secure_link.Client"), patch.object(pc.Handoff, "deliver") as deliver:
            with self.subTest("delivery"), self.assertRaisesRegex(GateError, "^B2E_DELIVERY_HOLD$"):
                self.runner().deliver(FIRST, None, public=None, command=(), exe_pin="", command_pin="")
            deliver.assert_not_called()

    def test_same_day_wrong_policy_cannot_confirm_or_poll(self):
        original = self.observe_failure()
        self.policy = replace(self.policy, repository_id="4"*64)
        with self.subTest("receipt"), self.assertRaisesRegex(GateError, "^B2E_RECEIPT_HOLD$"):
            self.runner().verify_received(FIRST, original)
        with self.subTest("poll"), self.assertRaisesRegex(GateError, "^B2E_POLL_HOLD$"):
            self.runner().poll()

    def test_route_cannot_use_previous_month_or_replay(self):
        self.runner().enroll()
        self.now = DUE
        send = Mock(return_value=True)
        route = pc.AlertRoute(FIRST, clock=lambda: DUE - 30 * 86400,
                              authorized=lambda p, m: m == "2026-11", send=send)
        with patch.object(pc.ReceiptReader, "__call__", return_value=(0, b"")):
            for _ in range(2):
                _, report = self.runner(route).poll()
                send.assert_not_called()
                self.assertEqual(report["alerts"],
                                 [(str(FIRST), "SUBMISSION_UNCERTAIN", "TRANSPORT_UNKNOWN")])
                self.now += 3600

    def test_clock_reversal_during_authorization_preserves_claim(self):
        self.runner().enroll()
        self.now = DUE
        send = Mock(return_value=True)

        def approve(*args):
            self.now -= 1
            return True

        route = pc.AlertRoute(FIRST, clock=lambda: self.now, authorized=approve, send=send)
        with patch.object(pc.ReceiptReader, "__call__", return_value=(0, b"")):
            _, report = self.runner(route).poll()
            self.assertEqual(report["alerts"],
                             [(str(FIRST), "SUBMISSION_UNCERTAIN", "TRANSPORT_UNKNOWN")])
            self.now = DUE + 3600
            self.assertEqual(self.runner(route).poll()[1]["alerts"], report["alerts"])
        send.assert_not_called()

    def test_authorized_callback_once_without_signer_channel(self):
        self.runner().enroll()
        send = Mock(return_value=True)
        route = pc.AlertRoute(FIRST, clock=lambda: self.now,
                              authorized=lambda p, m: (p, m) == (NAME, "2026-12"), send=send)
        with patch.object(pc.ReceiptReader, "__call__", return_value=(0, b"")), \
                patch.object(pc.Runner, "_handoff", side_effect=AssertionError) as handoff:
            for self.now in (DUE, DUE + 3600):
                _, report = self.runner(route).poll()
                self.assertEqual(report["alerts"], [(str(FIRST), "ACCEPTED", "TRANSPORT_UNKNOWN")])
                self.assertTrue(report["hold"])
        handoff.assert_not_called()
        send.assert_called_once()

    def test_bad_command_frames_and_pin(self):
        for code in ("print('PRIVATE')", "print('a'*9999)", "raise SystemExit(1)"):
            argv = (sys.executable, "-I", "-S", "-B", "-c", code)
            with self.assertRaisesRegex(GateError, "^B2E_SIGNER_HOLD$"):
                pc.issue(FIRST, argv, PYTHON_PIN, sha(encoded(argv)))
        with patch.object(subprocess, "Popen") as start, self.assertRaises(GateError):
            pc.issue(FIRST, argv, "0"*64, sha(encoded(argv)))
        start.assert_not_called()
        with patch.object(subprocess, "Popen") as start, self.assertRaises(GateError):
            pc.issue(FIRST, argv + ("unexpected",), PYTHON_PIN, sha(encoded(argv)))
        start.assert_not_called()

    def test_timeout_and_wrong_link_pin(self):
        argv = (sys.executable, "-I", "-S", "-B", "-c", "import time; time.sleep(10)")
        with patch.object(pc, "SIGNER_TIMEOUT", 0.1), self.assertRaises(GateError):
            pc.issue(FIRST, argv, PYTHON_PIN, sha(encoded(argv)))
        with patch.object(pc, "LINK_PIN", "0"*64), self.assertRaises(GateError):
            self.runner().compare(FIRST, None)

    def test_one_stderr_byte_rejects_clean_frame(self):
        code = "import sys; sys.stdout.buffer.write(b'{}\\n' + bytes(range(64)))"
        argv = (sys.executable, "-I", "-S", "-B", "-c", code)
        self.assertEqual(pc.issue(FIRST, argv, PYTHON_PIN, sha(encoded(argv))),
                         (b"{}", bytes(range(64))))
        noisy = (*argv[:-1], code + "; sys.stderr.buffer.write(b'x')")
        with self.assertRaisesRegex(GateError, "^B2E_SIGNER_HOLD$"):
            pc.issue(FIRST, noisy, PYTHON_PIN, sha(encoded(noisy)))

    def test_ack_lost_never_resends(self):
        from test_secure_link import loopback
        root = self.root
        self.policy = provision(root)
        self.runner().enroll()
        store = transfer.ProtectedStore(
            root / "source/witnesses", self.policy, pc.verifier(root / "source/witness.pem", root),
            lambda: self.now)
        deposit = store.deposit

        def lost(day, pair):
            deposit(day, pair)
            raise TimeoutError

        send = dict(public=root / "pc.pem", command=command(root, "sign"), exe_pin=PYTHON_PIN,
                    command_pin=sha(encoded(command(root, "sign"))))
        with patch.object(transfer, "checked_path", lambda p, **kw: p), \
                patch.object(store, "deposit", side_effect=lost) as pushes, \
                loopback(store, root / "tls") as context:
            with self.assertRaises(GateError):
                self.runner().deliver(FIRST, context, **send)
            self.assertEqual(self.runner().compare(FIRST, context), "DELIVERY_UNCERTAIN")
            with patch.object(pc, "issue") as repeat, self.assertRaises(GateError):
                self.runner().deliver(FIRST, context, **send)
            repeat.assert_not_called()
            self.assertEqual(pushes.call_count, 1)
            self.assertEqual(self.runner().compare(FIRST, context), "DELIVERY_UNCERTAIN")

    def test_seven_real_pairs_worker_receipts_and_restarts(self):
        from test_secure_link import loopback
        root = self.root
        self.policy = provision(root)
        self.runner().enroll()
        store = transfer.ProtectedStore(
            root / "source/witnesses", self.policy, pc.verifier(root / "source/witness.pem", root),
            lambda: self.now)
        send = dict(public=root / "pc.pem", command=command(root, "sign"), exe_pin=PYTHON_PIN,
                    command_pin=sha(encoded(command(root, "sign"))))
        with patch.object(transfer, "checked_path", lambda p, **kw: p), \
                loopback(store, root / "tls") as context:
            for i, day in enumerate(DAYS):
                self.now = START - 541 + i * 86400
                with self.assertRaises(GateError):
                    self.runner().deliver(day, context, **send)
                self.now += 1
                self.assertEqual(self.runner().deliver(day, context, **send), "DELIVERED")
                self.assertEqual(self.runner().compare(day, context), "DELIVERED")
                with self.assertRaises(GateError):
                    self.runner().deliver(day, context, **send)
        stage(root, "seven")
        self.files = {PREFIX + p.name: p.read_bytes() for p in (root / "seven").iterdir()}
        client, self.server = contexts(root)
        with patch("ssl.create_default_context", return_value=client):
            for i, day in enumerate(DAYS):
                self.now = DUE - 1 + i * 86400
                self.assertEqual(self.runner().poll()[0], [])
                self.now += 1
                events, report = self.runner().poll()
                self.assertEqual(events, [(str(day), "VERIFIED")])
                original = (root / "seven" / f"{day}.json").read_bytes()
                self.assertEqual(self.runner().verify_received(day, original), "VERIFIED")
                with self.assertRaises(GateError):
                    self.runner().verify_received(day, original + b"x")
                self.assertEqual(report["hold"], i < 6)
            self.assertEqual(report["verified"], 7)
            self.assertTrue(report["finished"])
            self.assertEqual(self.runner().poll()[0], [])

    def test_missing_retry_limit(self):
        self.runner().enroll()
        self.files[PREFIX + "probe"] = f"ATSMON2 {NAME}\n".encode()
        client, self.server = contexts(self.root)
        with patch("ssl.create_default_context", return_value=client):
            for i in range(8):
                self.now = DUE + i * 3600
                events, report = self.runner().poll()
                self.assertEqual(events, [(str(FIRST), "MISSING_RECEIPT")])
                self.assertEqual(report["alerts"], [(str(FIRST), "LOCAL_ONLY", "MISSING_RECEIPT")])
                self.now += 3599
                self.assertEqual(self.runner().poll()[0], [])
            self.now += 1
            self.assertEqual(self.runner().poll()[0], [])

    def test_uncertain_alert_claim_is_retained(self):
        self.runner().enroll()
        self.files[PREFIX + "probe"] = f"ATSMON2 {NAME}\n".encode()
        client, self.server = contexts(self.root)
        calls = []

        def send(policy, day, code, claim):
            calls.append((policy, day, code, claim))
            raise TimeoutError

        route = pc.AlertRoute(FIRST, clock=lambda: self.now, send=send,
                              authorized=lambda p, m: p == NAME and m == "2026-12")
        with patch("ssl.create_default_context", return_value=client):
            for i in range(2):
                self.now = DUE + i * 3600
                events, report = self.runner(route).poll()
                self.assertEqual(events, [(str(FIRST), "MISSING_RECEIPT")])
                self.assertEqual(report["alerts"],
                                 [(str(FIRST), "SUBMISSION_UNCERTAIN", "MISSING_RECEIPT")])
                self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
