import hashlib
import importlib.util
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[3] / "deploy/single-vps/restricted-mail/enroll.py"
SPEC = importlib.util.spec_from_file_location("enroll", PATH)
enroll = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(enroll)


class EnrollmentTest(unittest.TestCase):
    def setUp(self):
        self.fields = [b"test-service", b"test-access", b"test-secret"]
        self.frame = b"".join(len(x).to_bytes(4, "big") + x for x in self.fields)

    def test_fields_and_scope(self):
        with patch.object(enroll, "SERVICE_HASH", hashlib.sha256(self.fields[0]).hexdigest()):
            self.assertEqual(enroll.json.loads(enroll.read_fields(io.BytesIO(self.frame))),
                             dict(zip(("serviceId", "accessKey", "secretKey"), (v.decode() for v in self.fields))))
            for bad in (self.frame[:-1], self.frame + b"!", self.frame[:-3] + b"\nxx", b"\xff" * 4):
                with self.assertRaises(ValueError):
                    enroll.read_fields(io.BytesIO(bad))
        with self.assertRaises(ValueError):
            enroll.read_fields(io.BytesIO(self.frame))

    def test_atomic_replacement_refusal_and_encrypt_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / enroll.TARGET
            def reject(data, file):
                file.write(b"partial")
                raise ValueError()
            with self.assertRaises(ValueError):
                enroll.install(root, b"test-secret", reject)
            self.assertEqual(list(root.iterdir()), [])
            def ciphertext(data, file):
                file.write(b"ciphertext fixture")
            # Windows cannot open directories using os.open; only skip directory fsync there.
            if os.name == "nt":
                with self.assertRaises(OSError):
                    enroll.install(root, b"test-secret", ciphertext)
            else:
                enroll.install(root, b"test-secret", ciphertext)
            self.assertEqual(target.read_bytes(), b"ciphertext fixture")
            with self.assertRaises(FileExistsError):
                enroll.install(root, b"another fixture", ciphertext)
            self.assertEqual(list(root.iterdir()), [target])


if __name__ == "__main__":
    unittest.main()
