"""Independent isolated unittest discovery only. Temporary synthetic state."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
LAB = BUILD / "WI-20261213-ATS-004"
ZIP = BUILD / "WI-20261212-ATS-047/03/b2-witness.zip"
OPENSSL = Path(r"C:\Program Files\Git\usr\bin\openssl.exe")
FIRST = datetime(2026, 12, 29, 22, 51, tzinfo=timezone(timedelta(hours=9)))
sys.path.insert(0, str(HERE))
import signer_bridge as bridge

if (sha256(ZIP.read_bytes()).hexdigest() != bridge.PIN or sha256(OPENSSL.read_bytes()).hexdigest()
        != "21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b"):
    raise ValueError("FIXTURE_DRIFT")
sys.path.insert(0, str(ZIP))
import b2_witness as w
from backup_protocol import GateError

if any(Path(m.__file__).parent != ZIP for m in (w, w.observer, sys.modules["backup_protocol"])):
    raise ValueError("REQUIRE_FRESH_DISCOVERY")


class BridgeTests(unittest.TestCase):
    def setUp(self):
        LAB.mkdir(exist_ok=True)
        temp = TemporaryDirectory(dir=LAB)
        self.addCleanup(temp.cleanup)
        root = self.root = Path(temp.name)
        for name in ("archive", "out", "pins"):
            (root / name).mkdir()
        self.enterContext(patch.object(bridge, "APPROVALS", root / "pins"))
        self.enterContext(patch.multiple(w, ROOT=root, MACHINE=root / "id", OPENSSL=OPENSSL))
        self.enterContext(patch.object(w, "checked_path", lambda p, **kw: p))
        self.clock = self.enterContext(patch.object(w.time, "time", return_value=FIRST.timestamp()))
        (root / "id").write_bytes(b"local-test")
        key = root / "ed25519.key"
        pub = root / "witness.pem"
        w.openssl("genpkey", "-algorithm", "ED25519", "-out", key)
        w.openssl("pkey", "-in", key, "-pubout", "-out", pub)
        raw = w.observer.HEADER
        (root / "archive/initial.ledger").write_bytes(raw)
        self.policy = root / "policy.json"
        self.policy.write_bytes(w.encoded(dict(
            first_day=str(FIRST.date()), policy_id="ats-b2e-20261229", repository_id="a"*64,
            initial_sha256=w.digest(raw), machine_sha256="b"*64,
            approval_ref="REQ-20261213-ATS-999/WI-20261213-ATS-999",
            signer_openssl_sha256=w.observer.sha(OPENSSL),
            witness_public_key_sha256=w.observer.sha(pub))))
        self.latest = root / "latest.ledger"
        self.latest.write_bytes(raw)
        self.enroll(0)

    def enroll(self, offset):
        when = FIRST + timedelta(days=offset)
        self.clock.return_value = when.timestamp()
        self.day = when.date()
        self.pin = bridge.APPROVALS / f"{self.day}.json"
        raw = self.latest.read_bytes()
        self.pin.write_bytes(w.encoded(dict(day=str(self.day), ledger_sha256=w.digest(raw),
                policy_sha256=w.observer.sha(self.policy), erasure_head=w.observer.ledger_head(raw)[0])))

    def append_event(self):
        event = "d"*64
        head = w.digest(("0"*64+":"+event).encode())
        self.latest.write_bytes(w.observer.HEADER + f"{event} {head}\n".encode())

    def test_request(self):
        self.assertEqual(bridge.request(b"2026-12-29\n"), self.day)
        for raw in (b"", b"20261229\n", b"2026-12-29\r\n", b"2026-12-29\n0", b"2026-12-29", b"\xff"):
            with self.assertRaises(ValueError):
                bridge.request(raw)

    def test_frame_and_replay(self):
        self.append_event()
        self.enroll(0)
        data, sig = bridge.issue(w, self.day).split(b"\n", 1)
        self.assertTrue(data == (self.root / f"out/{self.day}.json").read_bytes())
        self.assertTrue(len(sig) == 64 and sig == (self.root / f"out/{self.day}.json.sig").read_bytes())
        with self.assertRaises(ValueError):
            bridge.issue(w, self.day)

    def test_missing_pin(self):
        self.pin.rename(self.root / "other")
        with self.assertRaisesRegex(GateError, "WITNESS_FILE"):
            bridge.issue(w, self.day)

    def test_stale_mirror_and_policy(self):
        original = self.latest.read_bytes()
        self.append_event()
        with self.assertRaises(ValueError):
            bridge.issue(w, self.day)
        self.latest.write_bytes(original)
        self.policy.write_bytes(self.policy.read_bytes() + b" ")
        with self.assertRaises(ValueError):
            bridge.issue(w, self.day)
        self.assertFalse(list((self.root / "out").iterdir()))

    def test_pinned_rollback(self):
        self.append_event()
        self.enroll(0)
        bridge.issue(w, self.day)
        self.latest.write_bytes(w.observer.HEADER)
        self.enroll(1)
        with self.assertRaisesRegex(GateError, "WITNESS_HISTORY"):
            bridge.issue(w, self.day)

    def test_tampered_history(self):
        bridge.issue(w, self.day)
        (self.root / f"out/{self.day}.json.sig").write_bytes(bytes(64))
        self.enroll(1)
        with self.assertRaisesRegex(GateError, "WITNESS_SIGNATURE"):
            bridge.issue(w, self.day)

    def test_changed_after_claim(self):
        real = w.issue
        def change():
            real()
            self.append_event()
        with patch.object(w, "issue", change), self.assertRaises(ValueError):
            bridge.issue(w, self.day)
        self.latest.write_bytes(w.observer.HEADER)
        with self.assertRaises(ValueError):
            bridge.issue(w, self.day)

    def test_boundaries(self):
        for shift in (-1, 540, 86400):
            self.clock.return_value = FIRST.timestamp() + shift
            with self.assertRaises(GateError):
                bridge.issue(w, self.day)
        self.enroll(7)
        with self.assertRaises(ValueError):
            bridge.issue(w, self.day)

    def test_clock_jump_cannot_consume_a_different_day(self):
        self.enroll(1)
        later = self.day
        self.enroll(0)
        self.pin.rename(self.root / "unused")
        now = self.clock.return_value
        self.clock.side_effect = [now + 86400] + [now] * 5
        with self.assertRaises((ValueError, GateError, OSError)):
            bridge.issue(w, later)
        self.assertEqual(list((self.root / "out").iterdir()), [])
        self.assertEqual(list((self.root / "archive").iterdir()), [self.root / "archive/initial.ledger"])

    def test_incomplete_claim(self):
        (self.root / f"archive/{self.day}.ledger").touch()
        with self.assertRaises(ValueError):
            bridge.issue(w, self.day)

    def test_windows_fails_closed(self):
        result = subprocess.run([sys.executable, "-I", "-S", "-B", HERE / "signer_bridge.py"],
                                input=b"2026-12-29\n", capture_output=True, timeout=10)
        self.assertEqual((result.returncode, len(result.stdout), len(result.stderr)), (2, 0, 0))
