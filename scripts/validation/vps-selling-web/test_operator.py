"""Local safety tests. A real SSH executable is never started."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("sale_web_operator", Path(__file__).with_name("operator.py"))
op = importlib.util.module_from_spec(spec)
spec.loader.exec_module(op)


class OperatorTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for name in ("PINS", "KEYS", "STATE", "HERE"):
            directory = root / name
            directory.mkdir()
            p = patch.object(op, name, directory)
            p.start()
            self.addCleanup(p.stop)
        p = patch.object(op, "ZIP", root / "candidate.zip")
        p.start()
        self.addCleanup(p.stop)
        op.ZIP.write_bytes(b"synthetic zip")
        (op.HERE / "control.sh").write_bytes(b"exit 0\n")
        self.zip_hash = op.sha(op.ZIP.read_bytes())
        self.control_hash = op.sha((op.HERE / "control.sh").read_bytes())
        (op.KEYS / "known_hosts.first-host").write_text("192.0.2.13 ssh-ed25519 c3ludGhldGlj\n")
        self.pin("ssh-host-file", (op.KEYS / "known_hosts.first-host").read_bytes())
        (op.STATE / "agent-socket").write_text("/tmp/ssh-synthetic/agent.42")

    def pin(self, role, value):
        (op.PINS / (role + ".sha256")).write_text(op.sha(value))

    def enroll_fixture(self, sk="test_sk_fixture"):
        pair = dict(clientKey="test_ck_fixture", secretKey=sk)
        for field, role in (("clientKey", "client"), ("secretKey", "secret")):
            self.pin("toss-test-" + role, pair[field].encode())
        (op.STATE / "merchant.dpapi").write_bytes(op.dpapi(json.dumps(pair).encode()))
        return pair

    def test_approved_pair_and_decrypted_role_validation(self):
        pair = self.enroll_fixture()
        self.assertEqual(pair, op.merchant())
        self.pin("toss-test-secret", b"someone-else")
        with self.assertRaises(op.Hold):
            op.merchant()

    def test_live_credential_rejected_even_if_pin_supplied(self):
        self.enroll_fixture("live_sk_fixture")
        with self.assertRaises(op.Hold):
            op.merchant()

    def test_tunnel_and_remote_options_are_bounded(self):
        args, _ = op.ssh(True)
        self.assertIn("127.0.0.1:19415:127.0.0.1:19415", args)
        self.assertIn("ExitOnForwardFailure=yes", args)
        self.assertNotIn("-R", args)
        self.assertIn("ClearAllForwardings=yes", op.ssh()[0])
        self.pin("ssh-host-file", b"foreign")
        with self.assertRaises(op.Hold):
            op.ssh()

    def test_control_and_archive_hashes_are_checked_before_ssh(self):
        with patch.object(op, "ssh", side_effect=AssertionError):
            for a, b in (("f"*64, self.control_hash), (self.zip_hash, "f"*64)):
                with self.assertRaises(op.Hold):
                    op.control("stage", a, b)

    def test_start_is_one_shot_and_secret_enters_stdin_only(self):
        pair = self.enroll_fixture()
        with patch.object(op.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = b"CANDIDATE_READY\n"
            op.control("start", self.zip_hash, self.control_hash)
            args, kwargs = run.call_args
            self.assertNotIn(pair["secretKey"], repr(args))
            payload = json.loads(kwargs["input"])
            self.assertEqual(pair["secretKey"], payload["secretKey"])
            self.assertFalse((op.STATE / "merchant.dpapi").exists())
            self.assertEqual(payload["password"], op.dpapi((op.STATE / "browser-password.dpapi").read_bytes(), True).decode())
            with self.assertRaises(op.Hold):
                op.control("start", self.zip_hash, self.control_hash)
            self.assertEqual(1, run.call_count)

    def test_ambiguous_start_preserves_claim_and_password(self):
        self.enroll_fixture()
        with patch.object(op.subprocess, "run", side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):
                op.control("start", self.zip_hash, self.control_hash)
        self.assertTrue((op.STATE / "start.claim").exists())
        self.assertTrue((op.STATE / "browser-password.dpapi").exists())


if __name__ == "__main__":
    unittest.main()
