"""WI048 packaged B1 -> signed B2 worker -> isolated TLS -> persistent PC observations."""

from contextlib import closing
import json
import os
from pathlib import Path
import runpy
import sqlite3
import ssl
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stages import (B1, B2, BACKUP, CHECK, DAYS, FIRST, KEY, LEDGER, NAME, OPENSSL, OUT, PC,
                    PINS, REF, SCRIPT, SIGNER, START, check, guard, openssl, sha, verify)
from memory_https import PASSWORD, connection, contexts

verify()
sys.path[:0] = [str(PC), str(BACKUP)]
import evening_transfer as transfer
from evening_monitor import Enrollment, Monitor
from evening_transport import ReceiptReader
from backup_protocol import GateError, encoded

PREFIX = "/.well-known/atstudio-backup-pilot/" + NAME + "/"
DUE = START + 2100


def child(root, action, *extra):
    reply = subprocess.run([sys.executable, "-I", "-S", "-B", SCRIPT, action, *extra],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           cwd=root, env=dict(os.environ, TMP=str(root), TEMP=str(root),
                                              TMPDIR=str(root)), timeout=95,
                           creationflags=subprocess.CREATE_NO_WINDOW)
    if reply.returncode != 0:
        message = reply.stderr.strip()
        if not message.startswith("SYNTHETIC_HOLD"):
            message = "CHILD_EXIT"
        raise ValueError(action + " " + message)
    check(reply.stdout.endswith("SYNTHETIC_OK\n") and not reply.stderr, "CHILD_OUTPUT")
    if reply.stdout.startswith("VERIFIER_CALLS "):
        print(action, reply.stdout.splitlines()[0], flush=True)


def deliver(root, dates=DAYS):
    """Run the WI047 signer separately for each date, using the WI046 custody interface."""
    private, source = root / "independent", root / "source"
    for folder in (private, private / "out", private / "archive", source, source / "witnesses"):
        folder.mkdir()
    (private / "source").write_bytes(b"synthetic-independent-host")
    (private / "archive/initial.ledger").write_bytes(LEDGER)
    (private / "latest.ledger").write_bytes(LEDGER)
    secret, public = private / "ed25519.key", private / "witness.pem"
    openssl("genpkey", "-algorithm", "ED25519", "-out", secret)
    openssl("pkey", "-in", secret, "-pubout", "-out", public)
    pin = sha(public.read_bytes())
    recipient = source / "witness.pem"
    recipient.write_bytes(public.read_bytes())
    baseline = json.loads((root / "storage-baseline.json").read_bytes())
    repository = baseline["b1"]["state"]["last_good"]["repository_id"]
    machine = sha(encoded(dict(synthetic="machine")))
    policy = transfer.Policy(FIRST, REF, repository, machine, pin)
    config = dict(first_day=str(FIRST), policy_id=NAME, approval_ref=REF, repository_id=repository,
                  machine_sha256=machine, initial_sha256=sha(LEDGER), signer_openssl_sha256=PINS[OPENSSL],
                  witness_public_key_sha256=pin)
    (private / "policy.json").write_bytes(encoded(config))

    def issue(day):
        child(root, "issue", str(DAYS.index(day)))
        path = private / "out" / f"{day}.json"
        return path.read_bytes(), path.with_suffix(".json.sig").read_bytes()

    def verify_signature(expected, data, signature):
        check(expected == sha(recipient.read_bytes()), "PUBLIC_PIN")
        with TemporaryDirectory(dir=root) as temp:
            message, sig = Path(temp) / "message", Path(temp) / "signature"
            message.write_bytes(data)
            sig.write_bytes(signature)
            openssl("pkeyutl", "-verify", "-pubin", "-inkey", recipient, "-rawin",
                    "-in", message, "-sigfile", sig)
        return True

    now = START - 540
    store = transfer.ProtectedStore(source / "witnesses", policy, verify_signature, lambda: now)
    folder = root / "b2-evening-monitor-20261213"
    folder.mkdir()
    with patch.object(transfer, "checked_path", lambda p, **kw: p):
        for i, day in enumerate(dates):
            now = START + i * 86400 - 540
            with closing(sqlite3.connect(folder / "handoff.sqlite")) as db:
                handoff = transfer.Handoff(policy, db, clock=lambda: now, issue=issue,
                                            verify=verify_signature, deposit=store.deposit,
                                            readback=store.read, initialize=i == 0)
                check(handoff.deliver(day) == handoff.compare(day) == "DELIVERED", "HANDOFF")
    check(len(list((source / "witnesses").iterdir())) == len(dates) * 2, "HANDOFF_COUNT")


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        verify()
        check(OUT.resolve() == OUT and OUT.is_dir(), "OUTPUT_SCOPE")
        temp = TemporaryDirectory(dir=OUT)
        cls.root = Path(temp.name)
        cls.addClassCleanup(lambda: check(not cls.root.exists(), "TEMP_CLEANUP"))
        cls.addClassCleanup(temp.cleanup)
        for archive, folder in ((B1, "b1"), (B2, "capsule")):
            with ZipFile(archive) as source:
                source.extractall(cls.root / folder)
        cls.client, cls.server = contexts(cls.root)
        child(cls.root, "b1")
        print("B1_14_PLUS_1_REVIEW_REQUIRED", flush=True)
        deliver(cls.root)
        print("SEVEN_SIGNED_PAIRS_DELIVERED", flush=True)
        child(cls.root, "seven")
        cls.originals = {PREFIX + p.name: p.read_bytes() for p in (cls.root / "seven").iterdir()}
        check(len(cls.originals) == 8 and cls.originals[PREFIX + "probe"] == f"ATSMON2 {NAME}\n".encode(),
              "SEVEN_PACKETS")

    def setUp(self):
        self.files = dict(self.originals)
        self.calls = []
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.factory = self.enterContext(patch("ssl.create_default_context", return_value=self.client))
        self.reader = ReceiptReader(FIRST, NAME, PASSWORD, connect=connection(self.server, self.route))

    def route(self, path):
        self.calls.append(path)
        return (200, self.files[path]) if path in self.files else (404, b"")

    def monitor(self, **kwargs):
        return Monitor(FIRST, Enrollment(NAME, KEY), self.db, self.reader, **kwargs)

    def test_candidate_identity(self):
        self.assertTrue(runpy.run_path(str(CHECK))["check_archive"](B2))
        self.assertFalse(runpy.run_path(str(CHECK))["check_archive"](SIGNER))
        for name in ("evening_monitor", "evening_transport", "evening_transfer", "_evening_base"):
            self.assertEqual(Path(sys.modules[name].__file__).parent, PC)
        for name in ("b2_job", "b2_witness", "b2_receipt", "final_job"):
            self.assertNotIn(name, sys.modules)

    def test_seven_tls_receipts_and_restarts(self):
        folder = self.root / "b2-evening-monitor-20261213"
        for i, day in enumerate(DAYS):
            self.db.close()
            self.db = sqlite3.connect(folder / "monitor.sqlite")
            self.addCleanup(self.db.close)
            monitor = self.monitor(initialize=i == 0)
            now = DUE + i * 86400
            self.assertEqual(monitor.poll(now - 1), [])
            self.assertEqual(monitor.poll(now), [(str(day), "VERIFIED")])
            original = (self.root / "seven" / f"{day}.json").read_bytes()
            self.assertEqual(monitor.verify_received(day, original), "VERIFIED")
            self.assertEqual(monitor.finished(), i == 6)
        self.assertEqual(len(self.calls), 14)
        self.assertFalse(self.monitor().summary()["hold"])
        self.assertEqual(self.monitor().poll(DUE + 7 * 86400), [])

    def test_late_pc_missing_date_and_restart(self):
        path = PREFIX + f"{DAYS[1]}.json"
        raw = self.files.pop(path)
        now = DUE + 6 * 86400
        monitor = self.monitor()
        self.assertEqual(monitor.poll(now)[1], (str(DAYS[1]), "MISSING_RECEIPT"))
        self.assertEqual(monitor.summary()["verified"], 6)
        self.files[path] = raw
        self.assertEqual(self.monitor().poll(now + 3599), [])
        self.assertEqual(self.monitor().poll(now + 3600), [(str(DAYS[1]), "VERIFIED")])
        self.assertEqual(self.monitor().summary()["verified"], 7)
        self.assertTrue(self.monitor().summary()["hold"])

    def test_tls_trust_and_hostname_fail_before_request(self):
        self.factory.return_value = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        self.assertEqual(self.reader(PREFIX + "probe"), (0, b""))
        self.factory.return_value = self.client
        wrong = ReceiptReader(FIRST, NAME, PASSWORD,
                              connect=connection(self.server, self.route, hostname="wrong.invalid"))
        self.assertEqual(wrong(PREFIX + "probe"), (0, b""))
        self.assertEqual(self.calls, [])

    def test_packet_conflict_and_later_recovery(self):
        path = PREFIX + f"{FIRST}.json"
        raw = self.files[path]
        self.files[path] = self.files[PREFIX + f"{DAYS[1]}.json"]
        self.assertEqual(self.monitor().poll(DUE), [(str(FIRST), "INVALID_RECEIPT")])
        self.files[path] = encoded(dict(json.loads(raw), mac="0" * 64))
        self.assertEqual(self.monitor().poll(DUE + 3600), [(str(FIRST), "INVALID_RECEIPT")])
        self.files[path] = raw
        self.assertEqual(self.monitor().poll(DUE + 7200), [(str(FIRST), "VERIFIED")])
        with self.assertRaisesRegex(GateError, "B2_RECEIPT_CONFLICT"):
            self.monitor().verify_received(FIRST, self.files[PREFIX + f"{DAYS[1]}.json"])
        self.assertEqual(self.monitor().verify_received(FIRST, raw), "VERIFIED")

    def test_unreleased_worker_packet_is_failure(self):
        child(self.root, "failure")
        self.files = {PREFIX + p.name: p.read_bytes() for p in (self.root / "failure").iterdir()}
        send = Mock(side_effect=TimeoutError())
        self.assertEqual(self.monitor(submit=send).poll(DUE), [(str(FIRST), "BACKUP_FAILED")])
        self.assertEqual(self.monitor(submit=send).poll(DUE + 3600), [])
        send.assert_called_once_with(NAME, str(FIRST), "BACKUP_FAILED")
        self.assertTrue(self.monitor().summary()["hold"])
        self.assertEqual(self.monitor().summary()["alerts"],
                         [(str(FIRST), "SUBMISSION_UNCERTAIN", "BACKUP_FAILED")])
        self.assertEqual(self.monitor().verify_received(FIRST, self.files[PREFIX + f"{FIRST}.json"]),
                         "BACKUP_FAILED")

    def test_reused_b1_snapshot_cannot_be_success(self):
        child(self.root, "reuse")
        self.files = {PREFIX + p.name: p.read_bytes() for p in (self.root / "reuse").iterdir()}
        self.assertEqual(self.monitor().poll(DUE), [(str(FIRST), "BACKUP_FAILED")])
        self.assertTrue(self.monitor().summary()["hold"])
        self.assertEqual(self.monitor().summary()["verified"], 0)

    def test_witness_conflict_prevents_publication(self):
        with TemporaryDirectory(dir=OUT) as temp:
            root = Path(temp)
            with ZipFile(B2) as archive:
                archive.extractall(root / "capsule")
            sig = Path(f"source/witnesses/{FIRST}.json.sig")
            for rel in (Path("b1-pins.json"), Path("storage-baseline.json"), Path("source/witness.pem"),
                        Path(f"source/witnesses/{FIRST}.json"), sig):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                raw = (self.root / rel).read_bytes()
                (root / rel).write_bytes(raw[::-1] if rel == sig else raw)
            child(root, "corrupt")
            self.files = {PREFIX + p.name: p.read_bytes() for p in (root / "corrupt").iterdir()}
        self.assertEqual(self.monitor().poll(DUE), [(str(FIRST), "MISSING_RECEIPT")])
        self.assertTrue(self.monitor().summary()["hold"])


if __name__ == "__main__":
    sys.addaudithook(guard)
    unittest.main(verbosity=2)
