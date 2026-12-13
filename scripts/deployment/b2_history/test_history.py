"""Synthetic only. No S3 library, network, real member or system settings required."""
import dataclasses
from functools import partial
import io
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import history as h
from iwinv import Objects

JAR = HERE.parents[2] / "build/WI-20261213-ATS-044/reg/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar"
FIXTURE = "com.atstudio.atstudio.service.Fixture"
REPOSITORY = "s3:https://kridc.object.iwinv.kr/fixture"


class Error(Exception):
    def __init__(self, status, code):
        self.response = dict(ResponseMetadata=dict(HTTPStatusCode=status), Error=dict(Code=code))


class MemoryAPI:
    def __init__(self):
        self.objects = {"config": b"existing", "b2-initial-v1/config": b"preserve"}
        self.writes = 0
        self.failure = None

    def get_object(self, Bucket, Key):
        if self.failure == "forbidden":
            raise Error(403, "AccessDenied")
        if Bucket != "fixture" or Key not in self.objects:
            raise Error(404, "NoSuchKey")
        body = self.objects[Key]
        return dict(ResponseMetadata=dict(HTTPStatusCode=200), ContentLength=len(body), Body=io.BytesIO(body))

    def put_object(self, Bucket, Key, Body, ContentLength):
        if Bucket != "fixture" or Key in self.objects or len(Body) != ContentLength:
            raise AssertionError()
        self.writes += 1
        if self.failure != "before":
            self.objects[Key] = Body
        if self.failure:
            raise TimeoutError()
        return dict(ResponseMetadata=dict(HTTPStatusCode=200))


class TestHistory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        java = Path(shutil.which("java")).resolve()
        if h.digest(JAR.read_bytes()) != "39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876":
            raise ValueError("WI044_PIN")
        with zipfile.ZipFile(JAR) as package:
            for suffix in ("", "$Snapshot"):
                member = "com/atstudio/atstudio/service/B2TrialExclusions"+suffix+".class"
                dest = root / member
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(package.read("BOOT-INF/classes/"+member))
        subprocess.run(["javac", "--release", "17", "-cp", root, "-d", root,
                        HERE/"Fixture.java", HERE/"HistoryCrypto.java"], check=True, timeout=20)
        cls.command = [java, "-cp", root, FIXTURE]
        keys = subprocess.check_output(cls.command + [root], timeout=20)
        if len(keys) != 92:
            raise ValueError("FIXTURE_KEY")
        cls.pilot, cls.withdrawn, cls.closed = [(root/name).read_bytes()
                                                for name in ("pilot", "withdrawal", "fixture")]
        cls.required = int(time.time())+3600
        cls.policy = h.Policy(REPOSITORY, h.digest(cls.pilot), h.observer.ledger_head(cls.pilot)[0],
                              keys[:44], cls.required+3600)
        cls.private = keys[44:]
        cls.crypto = staticmethod(partial(h.jce, java, root))
        cls.key = secrets.token_bytes(32)
        cls.api = MemoryAPI()
        cls.store = Objects(REPOSITORY, cls.api, Error)
        cls.mirror = h.Mirror(cls.policy, cls.key, cls.crypto, cls.store)
        cls.first = cls.mirror.publish(lambda: cls.pilot, None, root)
        cls.next = cls.mirror.publish(lambda: cls.withdrawn, cls.first, root)
        cls.final = cls.mirror.publish(lambda: cls.closed, cls.next, root)

    def sign(self, message):
        return self.crypto("sign", self.private+message)

    def witness(self, state):
        return partial(h.respond, self.policy, lambda: state, self.sign)

    def fenced(self, point):
        return self.witness(("FENCED", self.policy.domain(), point))

    def test_roundtrip_wi044(self):
        previous = None
        for raw, point in [(self.pilot, self.first), (self.withdrawn, self.next), (self.closed, self.final)]:
            state = h.finalize(self.mirror, point, lambda: raw, lambda: True, previous)
            self.assertEqual((raw, point.head), self.mirror.recover(point, self.witness(state), self.required))
            previous = point
        self.assertEqual(3, self.api.writes)
        self.assertEqual(b"existing", self.api.objects["config"])
        self.assertEqual(b"preserve", self.api.objects["b2-initial-v1/config"])
        for name, value in self.api.objects.items():
            if name.startswith(h.PREFIX):
                self.assertEqual(len(value), 172)
                self.assertNotIn(b"PILOT", value)

    def test_independent_fence(self):
        for state in [None, ("OPEN",), ("UNKNOWN",), ("ENABLED",), ("CLOSED",)]:
            with self.assertRaises(h.GateError):
                self.mirror.recover(self.first, self.witness(state), self.required)
        with self.assertRaises(h.GateError):
            h.finalize(self.mirror, self.first, lambda: self.pilot, lambda: False, None)
        with self.assertRaises(h.GateError):
            h.finalize(self.mirror, self.first, lambda: self.withdrawn, lambda: True, None)
        with self.assertRaises(h.GateError):
            h.finalize(self.mirror, self.first, lambda: self.pilot, lambda: True, self.next)
        responses = iter([self.fenced(self.next), self.witness(("OPEN",))])
        with self.assertRaisesRegex(h.GateError, "OPEN_OR_UNKNOWN"):
            self.mirror.recover(self.next, lambda nonce: next(responses)(nonce), self.required)

    def test_durable_independent_epoch(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = h.IndependentJournal(self.policy, Path(directory))
            journal.fence(0, self.mirror, self.first, lambda: self.pilot, lambda: True)
            journal.open_before_exposure(0)
            journal = h.IndependentJournal(self.policy, Path(directory))
            with self.assertRaisesRegex(h.GateError, "STALE_EPOCH"):
                journal.read(0)
            open_state = partial(h.respond, self.policy, lambda: journal.read(1), self.sign)
            with self.assertRaisesRegex(h.GateError, "OPEN_OR_UNKNOWN"):
                self.mirror.recover(self.first, open_state, self.required)
            with self.assertRaises(h.GateError):
                journal.fence(2, self.mirror, self.first, lambda: self.withdrawn, lambda: True)
            self.assertEqual(journal.read(1)[0], "OPEN")
            journal.fence(2, self.mirror, self.next, lambda: self.withdrawn, lambda: True)
            sealed = partial(h.respond, self.policy, lambda: journal.read(2), self.sign)
            self.assertEqual(self.withdrawn, self.mirror.recover(self.next, sealed, self.required)[0])
            with self.assertRaises(h.GateError):
                self.mirror.recover(self.first, sealed, self.required)

    def test_stale_and_replay(self):
        with self.assertRaises(h.GateError):
            self.mirror.recover(self.first, self.fenced(self.next), self.required)
        with self.assertRaisesRegex(h.GateError, "STALE"):
            self.mirror.recover(self.first, self.fenced(self.first), self.required, lambda: self.withdrawn)
        recorded = self.fenced(self.next)("1"*64)
        with self.assertRaises(h.GateError):
            self.mirror.recover(self.next, lambda _: recorded, self.required)
        with self.assertRaises(h.GateError):
            self.mirror.recover(dataclasses.replace(self.next, head=""), self.fenced(self.next), self.required)

    def test_retention(self):
        for invalid in (0, self.policy.retain_through+1, None):
            with self.assertRaisesRegex(h.GateError, "RETENTION"):
                self.mirror.recover(self.next, self.fenced(self.next), invalid)

    def test_object_identity(self):
        obj = h.PREFIX + self.first.objects[0]
        with self.assertRaises(h.GateError):
            self.store.put(obj, b"z"*172)
        with self.assertRaises(h.GateError):
            self.store.get("config")
        for bad in (None, b"short", b"x"*172):
            alt = MemoryAPI()
            if bad:
                alt.objects[obj] = bad
            mirror = h.Mirror(self.policy, self.key, self.crypto, Objects(REPOSITORY, alt, Error))
            with self.assertRaises(h.GateError):
                mirror._audit(self.first)
        wrong = h.Mirror(self.policy, secrets.token_bytes(32), self.crypto, self.store)
        with self.assertRaises(h.GateError):
            wrong._audit(self.first)
        with self.assertRaises(h.GateError):
            self.mirror._audit(dataclasses.replace(self.next, objects=self.next.objects[::-1]))

    def test_unknown_write_and_no_repetition(self):
        for failure in ["before", "after", "forbidden"]:
            api = MemoryAPI()
            api.failure = failure
            mirror = h.Mirror(self.policy, self.key, self.crypto, Objects(REPOSITORY, api, Error))
            with tempfile.TemporaryDirectory() as directory:
                journal = Path(directory)
                with self.assertRaises((h.GateError, Error)):
                    mirror.publish(lambda: self.pilot, None, journal)
                pending = next(journal.glob("*.pending")).read_bytes()
                api.failure = None
                if failure == "after":
                    point = mirror.reconcile(lambda: self.pilot, None, pending)
                    self.assertEqual(self.first.head, point.head)
                else:
                    with self.assertRaises(h.GateError):
                        mirror.reconcile(lambda: self.pilot, None, pending)
                with self.assertRaises(FileExistsError):
                    mirror.publish(lambda: self.pilot, None, journal)
                self.assertEqual(api.writes, 0 if failure == "forbidden" else 1)

    def test_limit_chain_and_closure(self):
        for invalid in [h.HEADER, self.pilot[:-1], self.closed[:-2]+b"z\n", self.closed+b"x\n"]:
            with self.assertRaises(h.GateError):
                h.parse(self.policy, invalid)
        with self.assertRaises(h.GateError):
            self.mirror.extension(self.closed, self.first)
        data = bytearray(self.pilot)
        head = self.first.head
        for n in range(1, h.LIMIT+1):
            event = h.digest(str(n).encode())
            head = h.digest((head+":"+event).encode())
            data.extend((event+" "+head+"\n").encode())
            if n == h.LIMIT-1:
                self.assertEqual(head, h.parse(self.policy, bytes(data))[1])
        with self.assertRaisesRegex(h.GateError, "LIMIT_HOLD"):
            h.parse(self.policy, bytes(data))


if __name__ == "__main__":
    unittest.main(verbosity=2)
