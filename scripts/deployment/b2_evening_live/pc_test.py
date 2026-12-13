"""Synthetic local checks. No installed task, real key, remote endpoint or mail."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import json

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pc_monitor as m


class SimulatedServer:
    def __init__(self, keys):
        self.keys = keys
        self.requests = []
        self.packets = {}
        self.head = "1" * 64
        self.mode = "OK"
        self.date(m.DAYS[0])

    def date(self, day):
        self.now = m.timestamp(day, 22, 53)
        self.day = day

    def wrap(self, data):
        return m.canonical(dict(data=data, mac=m.mac(data, self.keys)))

    def __call__(self, name, nonce=None, body=None):
        self.requests.append(name)
        if self.mode == "DOWN":
            return 500, b""
        if name == "probe":
            return 200, m.PROBE
        if name == "status":
            entry = dict(kind="status", policy=m.POLICY, day=self.day, at=self.now,
                         nonce=nonce, head=self.head)
            if self.mode == "BAD_NONCE":
                entry["nonce"] = "1" * 64
            if self.mode == "OLD":
                entry["at"] -= 31
            return 200, self.wrap(entry)
        if name == "ticket":
            payload = m.decode(body)
            assert payload["data"]["day"] == self.day
            assert self.day not in self.packets
            assert len(bytes.fromhex(payload["signature"])) == 64
            self.packets[self.day] = body
            if self.mode == "LOST":
                raise TimeoutError
            return 201, body
        assert name.endswith(".json")
        day = name[:-5]
        if self.mode == "MISSING":
            return 404, b""
        if self.mode == "FAIL":
            return 200, self.wrap(dict(day=day, policy=m.POLICY, head=m.ZERO, at=m.timestamp(day, 23, 2),
                                      kind="receipt", ticket=m.ZERO, outcome="FAIL", point=m.ZERO, bytes=0))
        entry = dict(kind="receipt", policy=m.POLICY, day=day, at=m.timestamp(day, 23, 27),
                     head=m.decode(self.packets[day])["data"]["head"], outcome="OK",
                     ticket=m.digest(self.packets[day]), point=m.digest(day.encode()), bytes=10500000000)
        if self.mode == "WRONG_HEAD":
            entry["head"] = "f" * 64
        if self.mode == "WRONG_DAY":
            entry["day"] = m.DAYS[-1]
        if self.mode == "WRONG_TICKET":
            entry["ticket"] = "f" * 64
        if self.mode == "LATE":
            entry["at"] = m.timestamp(day, 23, 31)
        if self.mode == "OVER":
            entry["bytes"] = m.MAX + 1
        raw = self.wrap(entry)
        if self.mode == "TAMPER":
            raw = raw.replace(b"10500", b"10400")
        return 200, raw


def fake_sign(root, public, msg):
    return b"\x01" * 64


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.origin = os.environ["LOCALAPPDATA"]
        os.environ["LOCALAPPDATA"] = cls.temp.name
        (Path(cls.temp.name) / "ATStudio/Private").mkdir(parents=True)
        cls.keys = m.provision()
        assert cls.keys == m.credentials()

    @classmethod
    def tearDownClass(cls):
        os.environ["LOCALAPPDATA"] = cls.origin
        cls.temp.cleanup()

    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=self.temp.name)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.first = m.DAYS[0]
        self.api = SimulatedServer(self.keys)
        self.alerts = []
        m.seal(self.root / "baseline.dpapi", dict(policy=m.POLICY, head=self.api.head,
                                                   owner=m.digest(m.canonical(self.keys))))

    def offer(self):
        return m.offer(self.root, self.keys, self.api, self.api.day, lambda: self.api.now, fake_sign)

    def poll(self, day=None, offset=0):
        d = day or self.first

        def alert(label):
            self.alerts.append(label)
            m.seal(self.root / (label + ".alert.dpapi"), dict(day=label))

        return m.observe(self.root, self.keys, self.api, d, m.timestamp(d, 23, 35) + offset, alert)

    def test_signer_and_pins(self):
        for p, pin in {**m.PINS, **m.ALERT_PINS}.items():
            m.pinned(p, pin)
        key = m.folder()
        self.assertEqual(len(m.sign(key, self.keys, b"fixture")), 64)
        self.assertNotIn(self.keys["password"].encode(), (key / "enroll.dpapi").read_bytes())
        with self.assertRaises(m.Hold):
            m.provision()

    def test_interop(self):
        """Native Windows Ed25519 on synthetic data to OpenSSL and the field HTTP parser."""
        import io
        import subprocess
        import route_handler as server
        root = m.folder()
        keys = server.auth(m.canonical(self.keys))
        self.assertEqual(server.credential(keys), m.Channel(keys).authorization)
        def get(name, nonce=None, body=None):
            headers = ["Host: atmusic.co.kr", "Connection: close", "Authorization: " + server.credential(keys)]
            if nonce:
                headers.append("X-AT-Nonce: " + nonce)
            front = "GET " + m.PREFIX + name + " HTTP/1.0"
            line = ("\r\n".join([front, *headers, "", ""])).encode()
            return server.handle(io.BytesIO(line), keys, lambda:self.api.now)
        with patch.object(server, "head", lambda:self.api.head):
            data = m.current(keys, get, self.first, lambda:self.api.now)
        packet = m.canonical(dict(data, kind="ticket"))
        sig = m.sign(root, keys, packet)
        exe = Path(r"C:\Program Files\Git\usr\bin\openssl.exe")
        self.assertEqual(m.digest(exe.read_bytes()),"21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b")
        for name, body in (("public.der",bytes.fromhex(keys["ticket"])),("sig",sig),("msg",packet)):
            m.fresh(self.root / name, body)
        result = subprocess.run([exe,"pkeyutl","-verify","-pubin","-keyform","DER","-inkey","public.der",
                                "-rawin","-in","msg","-sigfile","sig"],cwd=self.root,capture_output=True,
                                creationflags=m.NO_WINDOW, timeout=5)
        self.assertEqual(result.returncode,0)

    def test_baseline(self):
        with patch.object(m, "Channel", lambda public: self.api), patch.object(m, "custody", lambda **kw: m.folder()):
            with patch.object(m, "datetime", wraps=m.datetime) as current, patch.object(m.time, "time", lambda:self.api.now):
                current.now.return_value = m.datetime.fromtimestamp(self.api.now, m.KST)
                with self.assertRaises(m.Hold):
                    m.bind_initial("2" * 64)
                self.assertTrue(m.bind_initial(self.api.head))
                with self.assertRaises(FileExistsError):
                    m.bind_initial(self.api.head)

    def test_seven(self):
        for day in m.DAYS:
            self.api.date(day)
            self.assertEqual(self.offer(), "DELIVERED")
            self.assertEqual(self.offer(), "CLAIMED")
            self.assertEqual(self.poll(day, -1), "WAITING")
            self.assertEqual(self.poll(day), "VERIFIED")
            self.assertEqual(self.poll(day, 7200), "VERIFIED")
        self.assertEqual(self.alerts, [])
        self.assertEqual(self.api.requests.count("ticket"), 7)
        self.assertEqual(sum(n.endswith(".json") for n in self.api.requests), 7)

    def test_receipt_rejections(self):
        self.offer()
        for mode in ("WRONG_HEAD", "WRONG_DAY", "WRONG_TICKET", "LATE", "OVER", "TAMPER"):
            self.api.mode = mode
            self.assertEqual(m.inspect_receipt(self.root, self.keys, self.first, self.api,
                                               m.timestamp(self.first, 23, 35))[0], "INVALID", mode)

    def test_lost_ack(self):
        self.api.mode = "LOST"
        with self.assertRaises(TimeoutError):
            self.offer()
        self.assertEqual(self.offer(), "CLAIMED")
        self.assertEqual(self.poll(), "VERIFIED")
        self.assertEqual(self.api.requests.count("ticket"), 1)

    def test_poll_recovery(self):
        self.offer()
        self.api.mode = "DOWN"
        self.assertEqual(self.poll(), "UNKNOWN")
        self.api.mode = "OK"
        self.assertEqual(self.poll(offset=3599), "UNKNOWN")
        self.assertEqual(self.poll(offset=3600), "VERIFIED")
        self.assertEqual(self.alerts, [self.first])

    def test_missing(self):
        self.api.mode = "MISSING"
        for n in range(12):
            self.assertEqual(self.poll(offset=3600*n), "MISSING")
        self.assertEqual(self.api.requests.count("probe"), 8)
        self.assertEqual(self.alerts, [self.first])

    def test_failure(self):
        self.api.mode = "FAIL"
        self.assertEqual(self.poll(), "FAILED")
        self.assertEqual(self.poll(offset=5000), "FAILED")
        self.assertEqual(self.alerts, [self.first])

    def test_status(self):
        for mode in ("BAD_NONCE", "OLD", "DOWN"):
            self.api.mode = mode
            with self.assertRaises(m.Hold):
                self.offer()
        self.assertNotIn("ticket", self.api.requests)

    def test_bounds(self):
        for n in (m.timestamp(self.first, 22, 51)-1, m.timestamp(self.first, 23, 0)):
            self.api.now = n
            with self.assertRaises(m.Hold):
                self.offer()
        with self.assertRaises(m.Hold):
            m.timestamp("2026-12-20", 22, 53)

    def test_prior(self):
        self.offer()
        self.api.date(m.DAYS[1])
        self.api.head = "3" * 64
        self.offer()
        self.api.date(m.DAYS[2])
        self.api.head = "1" * 64
        with self.assertRaises(m.Hold):
            self.offer()
        self.assertEqual(self.api.requests.count("ticket"), 2)

    def test_tamper(self):
        self.offer()
        self.poll()
        path = self.root / (self.first + ".poll-0.dpapi")
        raw = path.read_bytes()
        path.write_bytes(raw[:-1] + bytes([raw[-1]^1]))
        with self.assertRaises(Exception):
            self.poll()


if __name__ == "__main__":
    unittest.main()

