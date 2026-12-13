"""WI071. Local OS pipe integration with disposable Windows custody and simulated storage."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from functools import partial
from io import BytesIO
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import point_link as link
import point_link_pc as pc
import point_owner_test as lab

o, p, h = link.owner, link.p, link.h


class Tests(unittest.TestCase):
    def test_frames(self):
        frame = b'["x",1]'
        for value in [frame+b"\r\n", frame, b"\n", b'["x", 1]\n', b"{}\n",
                      b"x"*(o.CAP+1)+b"\n", b""]:
            with self.assertRaises(p.Hold):
                link.channel(BytesIO(value), None)[1]()

        class Partial(BytesIO):
            def write(self, value):
                return super().write(value[:2])
        writer = Partial()
        link.channel(None, writer)[0](frame)
        self.assertEqual(writer.getvalue(), frame+b"\n")
        for size in (1, link.LIMIT-h.SEALED):
            link._payload(p.encoded(["pending", "a"*64, {"bytes": size}]))
        for size in (0, True, link.LIMIT-h.SEALED+1, link.LIMIT):
            with self.assertRaises(p.Hold):
                link._payload(p.encoded(["pending", "a"*64, {"bytes": size}]))

    def test_permissions(self):
        for isdir, kind in [(True, stat.S_IFDIR), (False, stat.S_IFREG)]:
            for mode in (0o400, 0o600, 0o700, 0o755):
                link._mode(SimpleNamespace(st_uid=0, st_mode=kind|mode), isdir)
            for uid, mode in [(1, 0o700), (0, 0o777), (0, 0o775), (0, 0o702)]:
                with self.assertRaises(p.Hold):
                    link._mode(SimpleNamespace(st_uid=uid, st_mode=kind|mode), isdir)
            with self.assertRaises(p.Hold):
                link._mode(SimpleNamespace(st_uid=0, st_mode=stat.S_IFLNK|0o700), isdir)
        with self.assertRaisesRegex(p.Hold, "LINK_HOST"):
            link.preflight(None, None, None)

    def test_media(self):
        for count in (1, 3, 423):
            members = {f"/srv/atstudio/public/{n}": dict(type="file", size=1, sha256=f"{n:064x}")
                       for n in range(count)}
            rows = {f"media/public/{n}": [1, f"{n:064x}"] for n in range(count)}
            rows["media/private/.continuity-owner"] = [1, p.digest(b"m")]
            link._media(rows, members, b"m")
            for override in [{"media/public/0": None}, {"media/private/unapproved": [1, "a"*64]},
                             {"media/public/0": [1, "f"*64]}]:
                with self.assertRaises(p.Hold):
                    link._media(rows | override, members, b"m")
            with self.assertRaises(p.Hold):
                link._media(rows, members, b"x")

    def test_pipes(self):
        with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
            base = Path(temporary).resolve()
            roots, password = lab.t.fixture.inputs(base)
            original = roots["media/private"]/".continuity-owner"
            marker = original.read_bytes()
            roots["media/private"] = base/"marker-only"
            roots["media/private"].mkdir()
            (roots["media/private"]/original.name).write_bytes(marker)
            members = {"/srv/atstudio/public/"+file.name:
                       dict(type="file", size=file.stat().st_size, sha256=p.digest(file.read_bytes()))
                       for file in roots["media/public"].iterdir()}
            api = lab.Service()
            api.claimed = False
            store = lab.t.store(lab.t.fixture.session(base, password), api)
            prior = o.storage.baseline(api.rows, store.rid)
            expiry = int(time.time()) + 3600
            common = dict(repository=lab.REPO, prior=prior, required_until=expiry-60, expiry=expiry)
            roots_raw = (roots["authority"]/"exclusions.v1").read_bytes()
            proof = p.catalog(roots, store.ctx.tick)[2]
            secret = password.read_bytes()
            claims = base/"history"
            claims.mkdir()
            java = Path(shutil.which("java")).resolve()
            classes = base/"classes"
            classes.mkdir()
            subprocess.run(["javac", "--release", "17", "-d", classes, h.HERE/"HistoryCrypto.java",
                            h.HERE/"WitnessKey.java"], check=True, timeout=25)
            key = base/"key"
            receipts = base/"receipts"
            public, seed = lab.w.initialize(key, java, classes)
            wire, actions = [], []

            def build(policy):
                return h.Mirror(policy, o.derive.derive_key(secret, policy.domain()),
                                partial(h.jce, java, classes), o.iwinv.Objects(lab.REPO, api, lab.Missing))

            def replay(db, pin, latest):
                self.assertEqual(p.digest((db/"bindings.json").read_bytes()), pin)
                self.assertEqual(latest(), (roots_raw, proof["seal"]))
                self.assertEqual(p.database(db, db.parent/"authority/exclusions.v1"), proof["seal"])
                actions.append("verified")
                return True

            def authorize(pin, digest):
                self.assertEqual(actions, ["verified"])
                self.assertEqual(digest, proof["db"])
                self.assertEqual(wire.count("signed"), 4)
                actions.append("allowed")
                return True

            def pipe():
                read, write = os.pipe()
                reader = stack.enter_context(os.fdopen(read, "rb"))
                sink = stack.enter_context(os.fdopen(write, "wb"))

                def record(line):
                    for denied in (secret, roots_raw, marker, lab.REPO.encode(), b"INSERT INTO", b".mp3"):
                        self.assertNotIn(denied, line)
                    name = p.canonical(line[:-1])[0]
                    if name == "claimed":
                        self.assertFalse(api.calls)
                        self.assertTrue((receipts/"pending.dpapi").exists())
                        api.claimed = True
                    wire.append(name)
                    return sink.write(line)
                return reader, SimpleNamespace(write=record, flush=sink.flush, close=sink.close)

            def operate(reader, writer):
                return link._exchange(**common, reader=reader, writer=writer, roots=roots,
                                      db_digest=proof["db"], seal=proof["seal"], live_read=lambda: roots_raw,
                                      fence=lambda: True, replay=replay, store=store, build_mirror=build,
                                      claims=claims, members=members, marker=marker)

            invalid = p.encoded(["WI071/1", "1"*64, "2"*64, public.hex()]) + b"\n"
            with self.assertRaisesRegex(p.Hold, "LINK_PLAN"):
                operate(BytesIO(invalid), BytesIO())
            self.assertFalse(api.calls)
            host_read, pc_send = pipe()
            pc_read, host_send = pipe()

            def peer():
                try:
                    return pc.serve(**common, reader=pc_read, writer=pc_send, key_root=key,
                                    receipts=receipts, java=java, classes=classes,
                                    public_der=public, enrollment=seed, allow_open=authorize)
                finally:
                    pc_send.close()

            with ThreadPoolExecutor(1) as pool:
                future = pool.submit(peer)
                try:
                    host_result = operate(host_read, host_send)
                finally:
                    host_send.close()
                self.assertEqual(future.result(), host_result)
            self.assertEqual(len(wire), 19)
            self.assertEqual(wire[:3], ["WI071/1", "point", "accepted"])
            self.assertEqual(wire[-2:], ["open", "opened"])
            self.assertEqual(host_result["epoch"], 1)
            self.assertEqual(actions, ["verified", "allowed"])
            self.assertEqual(len(api.calls), host_result["objects"]+1)
            self.assertEqual(o.storage.baseline(api.rows, store.rid), prior)
            print("WI071 SYNTHETIC", len(wire), "frames", host_result["objects"], "initial",
                  host_result["cipher_bytes"], "bytes plus", host_result["history_bytes"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
