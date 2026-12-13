"""WI066. Paired in-memory pipes, disposable PC and restic, mock storage, synthetic DB."""
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from queue import Queue
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import point_owner as o
import point_owner_pc as pc
import test_058 as t

h, p, w = o.h, o.p, pc.w
REPO = "s3:" + o.storage.ENDPOINT + "/test-bucket"


class Missing(Exception):
    response = dict(ResponseMetadata=dict(HTTPStatusCode=404), Error=dict(Code="NoSuchKey"))


class Service(t.Fake):
    def put_object(self, Bucket, Key, Body, **options):
        if not self.claimed:
            raise AssertionError("PUT_BEFORE_PC")
        if not Key.startswith(h.PREFIX):
            return super().put_object(Bucket, Key, Body, **options)
        if Key in self.rows or Key != h.PREFIX+h.digest(Body) or len(Body) != h.SEALED:
            raise AssertionError("HISTORY_COLLISION")
        self.calls.append(Key)
        self.rows[Key] = [len(Body), h.digest(Body)]
        self.added[Key] = Body
        return t.ok()

    def get_object(self, Bucket, Key):
        if Key not in self.added:
            raise Missing()
        return super().get_object(Bucket, Key)


class Joined(unittest.TestCase):
    def test_exchange(self):
        self._scenario(False)

    def test_unknown_first_write(self):
        self._scenario(True)

    def _scenario(self, lose_ack):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            roots, password = t.fixture.inputs(base)
            claims = base/"claims"
            claims.mkdir()
            java = Path(shutil.which("java")).resolve()
            classes = base/"classes"
            classes.mkdir()
            subprocess.run(["javac", "--release", "17", "-d", classes, h.HERE/"HistoryCrypto.java",
                            h.HERE/"WitnessKey.java"], check=True, timeout=25)
            keys = base/"key"
            receipts = base/"receipts"
            public, enrollment = w.initialize(keys, java, classes)
            api = Service()
            if lose_ack:
                api.fault = "lost"
            api.claimed = False
            store = t.store(t.fixture.session(base, password), api)
            prior = o.storage.baseline(api.rows, store.rid)
            expected = p.catalog(roots, store.ctx.tick)[2]
            raw = (roots["authority"]/"exclusions.v1").read_bytes()
            expiry = int(time.time())+7200
            secret = password.read_bytes()
            wire = []
            to_pc, to_host = Queue(), Queue()
            actions = []

            def build(policy):
                return h.Mirror(policy, o.derive.derive_key(secret, policy.domain()),
                                partial(h.jce, java, classes), o.iwinv.Objects(REPO, api, Missing))

            def relay(queue, msg):
                self.assertNotIn(raw, msg)
                self.assertNotIn(secret, msg)
                self.assertNotIn(REPO.encode(), msg)
                self.assertNotIn(b"INSERT INTO", msg)
                fields = p.canonical(msg)
                if fields[0] == "claimed":
                    self.assertFalse(api.calls)
                    self.assertTrue((receipts/"pending.dpapi").exists())
                    self.assertTrue((receipts/"digest.dpapi").exists())
                    api.claimed = True
                wire.append(fields[0])
                queue.put(msg)

            def replay(directory, digest, latest):
                self.assertNotEqual(roots["db"], directory)
                self.assertEqual(p.digest((directory/"bindings.json").read_bytes()), digest)
                self.assertEqual(latest(), (raw, expected["seal"]))
                self.assertEqual(p.database(directory, directory.parent/"authority/exclusions.v1"), latest()[1])
                actions.append("replay")
                return True

            def release(pin, digest):
                self.assertEqual(actions, ["replay"])
                self.assertEqual(digest, expected["db"])
                self.assertEqual(wire.count("signed"), 4)
                actions.append("permitted")
                return True

            def peer():
                try:
                    return pc.serve(partial(relay, to_host), lambda: to_pc.get(timeout=120), keys, receipts,
                                    java, classes, public, enrollment, REPO, expiry, prior, expected, release)
                except BaseException:
                    to_host.put(None)
                    raise

            def operate():
                return o.run(partial(relay, to_pc), lambda: to_host.get(timeout=120),
                             store, roots, expected, prior, REPO, expiry, expiry-60, build, claims,
                             lambda: raw, lambda: True, replay)

            with self.assertRaisesRegex(p.Hold, "FENCE"):
                o.run(None, None, store, roots, expected, prior, REPO, expiry, expiry-60, build, claims,
                      lambda: raw, lambda: False, replay)
            self.assertFalse(api.calls)
            with ThreadPoolExecutor(1) as threads:
                result = threads.submit(peer)
                try:
                    ack = operate()
                except TimeoutError:
                    to_pc.put(None)
                    self.assertTrue(lose_ack)
                    with self.assertRaisesRegex(p.Hold, "FRAME_SIZE"):
                        result.result()
                    self.assertEqual(wire, ["pending", "claimed"])
                    self.assertEqual(len(api.calls), 1)
                    receipt, pin = pc.load_pending(receipts, prior, expected, REPO)
                    fresh = t.store(t.fixture.session(base/"reconcile", password), api)
                    with self.assertRaisesRegex(p.Hold, "INCOMPLETE"):
                        fresh.readback(receipt, pin)
                    with self.assertRaisesRegex(p.Hold, "OCCUPIED"):
                        fresh.pristine(prior)
                    self.assertEqual(len(api.calls), 1)
                    self.assertFalse(actions)
                    self.assertFalse((receipts/"reference-1.dpapi").exists())
                    return
                except BaseException:
                    to_pc.put(None)
                    result.result()
                    raise
                self.assertFalse(lose_ack)
                self.assertEqual(result.result(), ack)
            self.assertEqual(actions, ["replay", "permitted"])
            self.assertEqual(wire[-2:], ["open", "opened"])
            self.assertEqual(o.storage.baseline(api.rows, store.rid), prior)
            self.assertEqual(len(api.calls), ack["objects"]+1)
            receipt, pin = pc.load_pending(receipts, prior, expected, REPO)
            self.assertEqual(pin, ack["receipt"])
            self.assertEqual(p.encoded(receipt), (store.ctx.work/"pending.json").read_bytes())
            self.assertNotIn(receipt["snapshot"].encode(), (receipts/"pending.dpapi").read_bytes())
            self.assertNotIn(pin.encode(), (receipts/"digest.dpapi").read_bytes())
            fresh = t.store(t.fixture.session(base/"second", password), api)
            target = fresh.readback(receipt, pin)
            self.assertEqual(p.database(target/"db", target/"authority/exclusions.v1"), expected["seal"])
            with self.assertRaises(p.Hold):
                o.checked(receipt, pin, prior, expected | {"media": "a"*64}, REPO)
            with self.assertRaises(p.Hold):
                fresh.pristine(prior)
            policy, opened = w.load_reference((receipts/"reference-2.dpapi").read_bytes(), REPO)
            with w.session(keys, java, classes, policy, opened) as session:
                self.assertEqual(session.current()[0], "OPEN")
                with self.assertRaises(h.GateError):
                    session.respond("1"*64)
            corrupted = receipts/"digest.dpapi"
            corrupted.write_bytes(corrupted.read_bytes()[:-1])
            with self.assertRaises(h.GateError):
                pc.load_pending(receipts, prior, expected, REPO)
            self.assertEqual(len(api.calls), ack["objects"]+1)
            print("SYNTHETIC", ack["objects"], "initial objects", ack["cipher_bytes"],
                  "bytes, 1 history object,", len(wire), "frames")

    def test_frame_refusal(self):
        for raw in (b"", b"[]", b'["wrong",1]', b'["open", 1]', b" "*(o.CAP+1)):
            with self.assertRaises(p.Hold):
                o.read(lambda: raw, "open", 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
