"""Synthetic WI062 PC/VPS contract. Windows only. No cloud, SSH or existing vault."""
import dataclasses
import functools
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import derive
import history as h
import witness_windows as w
from test_history import MemoryAPI, Objects, Error, REPOSITORY


def append(raw, previous, event):
    head = h.digest((previous + ":" + event).encode())
    return raw + f"{event} {head}\n".encode(), head


class TestCustody(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.base = Path(temp.name).resolve()
        cls.java = Path(shutil.which("java")).resolve()
        cls.classes = cls.base / "classes"
        cls.classes.mkdir()
        subprocess.run(["javac", "--release", "17", "-d", cls.classes,
                        HERE/"WitnessKey.java", HERE/"HistoryCrypto.java"], check=True, timeout=25)
        cls.crypto = staticmethod(functools.partial(h.jce, cls.java, cls.classes))

    def test_contract(self):
        root = self.base/"synthetic-witness"
        public, enrollment = w.initialize(root, self.java, self.classes)
        pilot, head = append(h.HEADER, "0"*64, "PILOT:"+secrets.token_hex(32))
        raw, _ = append(pilot, head, secrets.token_hex(32))
        deadline = int(time.time())+7200
        policy = h.Policy(REPOSITORY, h.digest(pilot), head, public, deadline)
        # Simulated VPS only. These inputs never enter a PC state record or a PC API call.
        secret = secrets.token_hex(32).encode()
        key = derive.derive_key(secret, policy.domain())
        store = Objects(REPOSITORY, MemoryAPI(), Error)
        mirror = h.Mirror(policy, key, self.crypto, store)
        first = mirror.publish(lambda: pilot, None, self.base)
        latest = mirror.publish(lambda: raw, first, self.base)
        connect = functools.partial(w.session, root, self.java, self.classes, policy)
        initial_proof = lambda nonce, prior: derive.fence_proof(
            nonce, mirror, first, lambda: pilot, lambda: True, prior)
        updated_proof = lambda nonce, prior: derive.fence_proof(
            nonce, mirror, latest, lambda: raw, lambda: True, prior)
        with connect(enrollment) as pc:
            with self.assertRaisesRegex(h.GateError, "BUSY"):
                with connect(enrollment):
                    self.fail("Concurrent lock accepted")
            with self.assertRaises(h.GateError):
                pc.respond(secrets.token_hex(32))
            with self.assertRaises(h.GateError):
                pc.fence(lambda nonce, prior: initial_proof("f"*64, prior))
            fenced = pc.fence(initial_proof)
            self.assertEqual(mirror.recover(first, pc.respond, deadline-60), (pilot, head))
            opened = pc.open_before_exposure()
            self.assertEqual(opened[0], 1)
        with self.assertRaises(h.GateError):
            pc.current()
        with self.assertRaises(h.GateError):
            with connect(fenced):
                self.fail("Stale anchor accepted")
        restarted = subprocess.run([sys.executable, "-I", "-S", "-B", Path(__file__).resolve(),
                                    "--restart", root, self.java, self.classes],
                                   input=w.protect_reference(policy, opened), capture_output=True, timeout=35)
        self.assertEqual((restarted.returncode, restarted.stdout.strip()), (0, b"OPEN_HELD"))
        with connect(opened) as pc:
            self.assertEqual(pc.current()[0], "OPEN")
            with self.assertRaisesRegex(h.GateError, "OPEN_OR_UNKNOWN"):
                mirror.recover(first, pc.respond, deadline-60)
            with self.assertRaises(h.GateError):
                pc.fence(lambda nonce, prior: derive.fence_proof(
                    nonce, mirror, first, lambda: raw, lambda: True, prior))
            self.assertEqual(pc.current()[0], "OPEN")
            final = pc.fence(updated_proof)
        with connect(final) as pc:
            self.assertEqual(pc.current(), ("FENCED", policy.domain(), latest))
            with self.assertRaises(h.GateError):
                mirror.recover(first, pc.respond, deadline-60)
            self.assertEqual(mirror.recover(latest, pc.respond, deadline-60)[0], raw)
        for file in root.glob("*.dpapi"):
            encrypted = file.read_bytes()
            for value in (secret, key, public, head.encode(), policy.domain().encode(), raw):
                self.assertNotIn(value, encrypted)
        with self.assertRaises(h.GateError):
            w.initialize(root, self.java, self.classes)
        # Corrupt an intermediate synthetic record. The valid final anchor alone must not suffice.
        event = root/"epoch-01.dpapi"
        data = bytearray(event.read_bytes())
        data[-1] ^= 1
        event.write_bytes(data)
        with self.assertRaisesRegex(h.GateError, "DPAPI"):
            with connect(final):
                self.fail("Corruption accepted")
        (root/"unexpected").write_bytes(b"")
        with self.assertRaisesRegex(h.GateError, "ACL"):
            w._acl(root)

    def test_separation(self):
        secret = secrets.token_hex(32).encode()
        policy = h.Policy(REPOSITORY, "e"*64, "b"*64, secrets.token_bytes(44), 1234567890)
        one = derive.derive_key(secret, policy.domain())
        self.assertEqual(one, derive.derive_key(secret, policy.domain()))
        self.assertNotEqual(one, derive.derive_key(secret, dataclasses.replace(
            policy, initial_sha256="f"*64).domain()))
        self.assertNotEqual(one, derive.derive_key(secret, dataclasses.replace(
            policy, repository=REPOSITORY+"-other").domain()))
        for invalid in (b"", b"a"*64, secret+b"\n", secret+b"\0"):
            with self.assertRaises(h.GateError):
                derive.derive_key(invalid, policy.domain())
        with self.assertRaisesRegex(h.GateError, "KEY_SOURCE"):
            derive.ledger_key({}, policy)

    def test_reference(self):
        policy = h.Policy(REPOSITORY, "e"*64, "b"*64, secrets.token_bytes(44), 1234567890)
        anchor = (2, secrets.token_hex(32))
        receipt = w.protect_reference(policy, anchor)
        self.assertNotIn(REPOSITORY.encode(), receipt)
        self.assertNotIn(anchor[1].encode(), receipt)
        self.assertEqual((policy, anchor), w.load_reference(receipt, REPOSITORY))
        with self.assertRaises(h.GateError):
            w.load_reference(receipt, REPOSITORY+"-other")
        with self.assertRaises(h.GateError):
            w.load_reference(receipt[:-1], REPOSITORY)
        with self.assertRaisesRegex(h.GateError, "EPOCH"):
            w.protect_reference(policy, (63, anchor[1]))


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "--restart":
        policy, anchor = w.load_reference(sys.stdin.buffer.read(4097), REPOSITORY)
        with w.session(*map(Path, sys.argv[2:]), policy, anchor) as pc:
            h.require(pc.current()[0] == "OPEN", "EXPECTED_OPEN")
            try:
                pc.respond(secrets.token_hex(32))
            except h.GateError as error:
                if str(error) == "HISTORY_OPEN_OR_UNKNOWN":
                    print("OPEN_HELD")
    else:
        unittest.main(verbosity=2)
