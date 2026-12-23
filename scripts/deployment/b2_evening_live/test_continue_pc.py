"""Local synthetic journal, clock, signer, TLS and mail. No enrollment or task registration."""
from contextlib import nullcontext
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import continue_pc as pc
import pc_test

m = pc.m


class Tests(unittest.TestCase):
    def replace(self, obj, name, value):
        change = patch.object(obj, name, value)
        change.start()
        self.addCleanup(change.stop)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.replace(pc_test, "m", m)
        self.replace(m, "custody", lambda: self.root)
        self.replace(m, "locked", lambda root: nullcontext())
        self.replace(m, "dpapi", lambda raw, decrypt=False: raw)
        self.replace(m, "java_run", lambda mode, raw: b"x" * 64)
        self.replace(m, "alert", self.alert)
        self.alerts = []
        self.public = dict(policy=m.POLICY, ticket="302a300506032b6570032100" + "a"*64,
                           status="1"*64, receipt="2"*64, password="x"*43)
        self.api = pc_test.SimulatedServer(self.public)
        self.replace(pc.time, "time", lambda: self.api.now)
        self.transport = pc.Channel
        self.replace(pc, "Channel", lambda public: self.api)
        m.seal(self.root / "enroll.dpapi", self.public)
        m.seal(self.root / "sign.dpapi", dict(policy=m.POLICY, public=self.public["ticket"], key="0"*96))
        m.seal(self.root / "baseline.dpapi", dict(policy=m.POLICY, head=self.api.head,
                                                   owner=m.digest(m.canonical(self.public))))
        for day in pc.HISTORY:
            self.api.date(day)
            failed = day[-2:] in ("16", "17", "18")
            self.api.mode = "DOWN" if failed else "OK"
            if not failed:
                m.offer(self.root, self.public, self.api, day, pc.time.time)
            for slot in range(8 if failed else 1):
                m.observe(self.root, self.public, self.api, day, m.timestamp(day, 23, 35) + 3600*slot,
                          self.alert)
        self.api.date(pc.DAY)
        self.api.requests.clear()
        self.alerts.clear()

    def alert(self, day):
        self.alerts.append(day)
        for suffix in ("alert", "accepted"):
            m.seal(self.root / (day + "." + suffix + ".dpapi"), dict(policy=m.POLICY, day=day))

    def snapshot(self):
        return {file.name: file.read_bytes() for file in self.root.iterdir()}

    def test_continuation(self):
        before = self.snapshot()
        self.api.now = pc.START - 1
        def ready_channel(name, **kwargs):
            return (204, b"") if name == pc.DAY + ".json" else self.api(name, **kwargs)
        with patch.object(pc, "Channel", lambda public: ready_channel):
            self.assertEqual(pc.run("ready"), {"ready": pc.DAY})
        self.assertEqual(before, self.snapshot())
        self.api.mode = "OK"
        self.api.now = pc.START
        self.assertEqual(pc.run("tick"), {"offer": "DELIVERED"})
        self.api.now = pc.END - 1
        self.assertEqual(pc.run("tick"), {"offer": "CLAIMED"})
        self.api.now = pc.POLL
        self.assertEqual(pc.run("tick"), {pc.DAY: "VERIFIED"})
        self.assertEqual(pc.run("check")[pc.DAY]["status"], "VERIFIED")
        self.assertEqual(self.api.requests.count("ticket"), 1)
        self.assertEqual(self.alerts, [])
        self.assertEqual(before, {k: v for k, v in self.snapshot().items() if k in before})

    def test_limits(self):
        for now in (pc.START - 86400, pc.CUTOFF, pc.START + 86400):
            self.api.now = now
            with self.assertRaises(m.Hold):
                pc.run("tick")
        for now in (pc.START-1, pc.END, pc.POLL-1):
            self.api.now = now
            self.assertEqual(pc.run("tick"), {pc.DAY: "WAITING"})
        self.assertEqual(self.api.requests, [])

    def test_uncertain_write_never_repeated(self):
        self.api.mode = "LOST"
        with self.assertRaises(TimeoutError):
            pc.run("tick")
        self.assertEqual(pc.run("tick"), {"offer": "CLAIMED"})
        self.assertEqual(self.api.requests.count("ticket"), 1)
        self.api.mode = "OK"
        self.api.now = pc.POLL
        self.assertEqual(pc.run("tick"), {pc.DAY: "VERIFIED"})

    def test_over_budget(self):
        pc.run("tick")
        self.api.mode = "OVER"
        self.api.now = pc.POLL
        self.assertEqual(pc.run("tick"), {pc.DAY: "INVALID"})
        self.api.now = pc.CUTOFF - 1
        self.assertEqual(pc.run("tick"), {pc.DAY: "INVALID"})
        self.assertEqual(self.alerts, [pc.DAY])
        self.assertEqual(self.api.requests.count(pc.DAY + ".json"), 1)

    def test_history_required(self):
        (self.root / "2026-12-18.accepted.dpapi").unlink()
        with self.assertRaises(FileNotFoundError):
            pc.run("tick")
        self.assertEqual(self.api.requests, [])

    def test_missing_history_receipt(self):
        (self.root / "2026-12-19.poll-0.dpapi").unlink()
        with self.assertRaises(m.Hold):
            pc.run("tick")
        self.assertEqual(self.api.requests, [])

    def test_failed_readiness(self):
        with self.assertRaises(m.Hold):
            pc.run("ready")
        self.api.now = pc.START - 1
        self.api.mode = "FAIL"
        with self.assertRaises(m.Hold):
            pc.run("ready")
        self.assertNotIn("ticket", self.api.requests)

    def test_fixed_query(self):
        channel = self.transport(self.public)
        conn = MagicMock()
        response = conn.getresponse.return_value.__enter__.return_value
        response.status, response.read.return_value = 200, b"receipt"
        with patch.object(m.http.client, "HTTPSConnection", return_value=conn):
            for name in ("status?receipt=2026-12-24", "2026-12-19.json", "2026-12-23.json?x=y"):
                with self.assertRaises(m.Hold):
                    channel(name)
            self.assertEqual(channel(pc.DAY + ".json"), (200, b"receipt"))
        conn.request.assert_called_once_with("GET", m.PREFIX + "status?receipt=2026-12-23",
            headers={"Authorization": channel.authorization, "Cache-Control": "no-cache"})


if __name__ == "__main__":
    unittest.main()
