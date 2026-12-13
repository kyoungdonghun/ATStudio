"""Offline private JVM diagnostic tests. No JVM launch, host calls or network."""
from pathlib import Path
import signal
import stat
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v5 as builder
from test_v4 import Guard, Mask, OfflineV2, old


class JavaCodes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Mask.setUpClass()
        cls.db, cls.phase = Mask.db, Mask.phase

    def setUp(self):
        self.db.DIAG = {"my": [], "rc": 0, "category": 0, "client": 0}
        self.db.JAVA["identity"] = 0
        self.db.classify_java(b"")

    def test_cause_and_frame(self):
        self.db.classify_java(
            b"Caused by: org.springframework.beans.factory.BeanCreationException: sensitive detail\n"
            b"Caused by: java.lang.IllegalStateException: Private capture control rejected\n"
            b"  at com.atstudio.atstudio.service.storage.StorageCaptureMailbox.secure(StorageCaptureMailbox.java:288)\n"
            b"  at user.secret.Arbitrary.untrusted(Arbitrary.java:111)\nCaused by: private.Example: hidden")
        self.db.JAVA["identity"] = 2
        data = (self.db.java_failure(ValueError("private original")) + "\n").encode()
        self.assertLessEqual(len(data), 96)
        diagnostic = self.phase.decode_java(data)
        self.assertEqual(diagnostic["identity"], "NUMERIC_MISMATCH")
        self.assertEqual(diagnostic["causes"][-1], "java.lang.IllegalStateException")
        self.assertEqual(diagnostic["issues"], ["MAILBOX"])
        self.assertEqual(diagnostic["frames"], [
            "com.atstudio.atstudio.service.storage.StorageCaptureMailbox.secure#288"])
        for token in ("sensitive", "private", "hidden", "untrusted", "secret"):
            self.assertNotIn(token, str(diagnostic))
        unit = Mock(started=True, invocation="a"*32, role="app")
        unit.output.return_value = data
        self.phase.o.fields = Mock(return_value={"InvocationID": unit.invocation})
        self.phase.capture([unit])
        self.assertEqual(self.phase.DIAGNOSTICS["app"], diagnostic)

    def test_maximum(self):
        raw = b"HOLDJ|XCT|999,999,999,999,999,999|-999|9999|1|01010101|" + b"019999"*4 + b"|010101\n"
        self.assertLessEqual(len(raw), 96)
        self.assertEqual(len(self.phase.decode_java(raw)["frames"]), 4)
        with self.assertRaises(ValueError):
            self.phase.decode_java(raw + b"arbitrary string")
        with self.assertRaises(IndexError):
            self.phase.decode_java(raw.replace(b"01010101", b"99999999"))

    def test_specific_issues(self):
        for message, code in ((b"Read-only file system", "READ_ONLY"), (b"command denied to user", "DB_COMMAND"),
                              (b"UnknownHostException", "HOST"), (b"ZoneRulesException", "ZONE_RULE"),
                              (b"Storage integrity startup audit failed", "INTEGRITY")):
            self.db.classify_java(message)
            raw = (self.db.java_failure(RuntimeError()) + "\n").encode()
            self.assertEqual(self.phase.decode_java(raw)["issues"], [code])

    def test_probe_contract(self):
        db = self.db
        with tempfile.TemporaryDirectory(dir=old.TEMP) as temp, patch.object(db, "WORK", Path(temp)), \
                patch.object(db.subprocess, "run") as run, patch.object(db.socket, "gethostname", return_value="lab"), \
                patch.object(db.os, "getuid", create=True, return_value=Path(temp).stat().st_uid), \
                patch.object(stat, "S_IMODE", return_value=0o600):
            run.return_value = Mock(stdout=b"NUMERIC_MISMATCH\n", stderr=b"FIXTURE_SOCKET_POLICY_READY")
            db.identity_probe()
            self.assertEqual(db.JAVA["identity"], 2)
            self.assertIn("-Djava.security.manager=FixtureSockets", run.call_args.args[0])
            self.assertEqual(run.call_args.kwargs["timeout"], 12)
            self.assertEqual(list(Path(temp).iterdir()), [])
            run.return_value.stdout = b"identifying data"
            with self.assertRaises(ValueError):
                db.identity_probe()
            run.return_value.stdout = b"MATCH\n"
            run.return_value.stderr = b"FIXTURE_SOCKET_DENIAL"
            with self.assertRaises(ValueError):
                db.identity_probe()


if __name__ == "__main__":
    sys.addaudithook(old.deny)
    entry = types.ModuleType("field_v5")
    raw = builder.OUT.read_bytes()
    builder.require(raw == builder.derive())
    exec(compile(raw, "field_v5.py", "exec"), vars(entry))
    old.f = entry
    with patch.object(signal, "SIGKILL", 9, create=True), patch.object(old.f.os, "WNOHANG", 1, create=True):
        unittest.main()
