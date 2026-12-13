"""Local only. No production owner, filesystem mount, unit manager, or network."""
import datetime as dt
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import control as c
import envelope as e
import workspace as w
import wait_work

TRIAL = "b"*32
CHAIN = c.chain_for(TRIAL)


class Owner:
    def __init__(self):
        self.stack = []
        self.calls = []
        self.lock = True
        self.states = iter(("running", "exited"))

    def same_lock(self): return self.lock
    def receipt(self): return tuple(self.stack)
    def owned(self, prefix): return prefix == self.receipt()
    def empty(self): return not self.stack
    def state(self): return next(self.states)
    def effective(self, trial): return trial == TRIAL
    def result(self): return 0, b"SYNTHETIC_FILES_VERIFIED_9\n"
    def reserve_and_stage(self, trial):
        self.stack.extend(CHAIN)
        return True

    def start_once(self, trial):
        self.calls.append("start")
        return True

    def stop_and_verify_empty(self, name):
        self.calls.append("stop")
        return name == self.stack[-1][1]

    def release(self, kind, name):
        self.calls.append(kind)
        return self.stack.pop() == (kind, name)

    def gone(self, kind, name): return (kind, name) not in self.stack


class Field(unittest.TestCase):
    def setUp(self):
        self.owner = Owner()
        self.probe = e.module(e.PROBE)
        self.values = {"memory.high": "1887436800", "memory.max": str(2*c.GIB),
                       "memory.current": "2000", "memory.swap.current": "0", "memory.swap.max": "0",
                       "pids.current": "3", "pids.max": "256", "cpu.max": "100000 100000",
                       "io.weight": "default 20", "memory.events": "oom 0\noom_kill 0\nmax 0\n"}
        self.probe.read = lambda path: self.values[path.split("/")[-1]]

    def test_manifest_and_units(self):
        dirs, files, links, units = w.layout(TRIAL)
        base, group, worker = e.names(TRIAL)
        self.assertEqual(set(units), {group, worker})
        service = units[worker].decode()
        self.assertEqual(dirs["work"], 0o700)
        self.assertEqual(links["rootfs/usr/bin/python3"], "python3.12")
        for path in ("synthetic.zip", "seal.py", "roundtrip.py", "wait_work.py"):
            self.assertIn(base + "/" + path + ":", service)
            self.assertTrue(files[path])
        for line in ("PrivateNetwork=yes", "NoNewPrivileges=yes", "CapabilityBoundingSet=",
                     "IPAddressDeny=any", "RestrictAddressFamilies=AF_UNIX", "RuntimeMaxSec=420"):
            self.assertIn(line, service.splitlines())
        for forbidden in ("atsrestore", "IPAddressAllow=", "mysql", "/srv/", "20261123", "JoinsNamespaceOf"):
            self.assertNotIn(forbidden, service)

    def test_missing_and_corrupt(self):
        with self.assertRaises(FileNotFoundError):
            e.checked(e.HERE / "missing", (2, "0"*64))
        with self.assertRaises(ValueError):
            e.checked(e.PLAN, (e.PINS[e.PLAN][0], "0"*64))
        with self.assertRaises(ValueError):
            e.definitions(TRIAL + "/bad")

    def test_clock(self):
        for hour in ("00:25", "03:59", "21:16", "23:35", "21:00", "00:10"):
            with self.assertRaises(ValueError):
                e.interval(self.probe, dt.datetime.fromisoformat("2026-12-13T" + hour + "+09:00"))
        for hour in ("04:00", "20:57", "23:36"):
            e.interval(self.probe, dt.datetime.fromisoformat("2026-12-13T" + hour + "+09:00"))

    def test_group(self):
        c.group_sample(TRIAL, self.probe.read)
        for name, value in (("memory.events", "oom 1"), ("cpu.max", "max 100000"),
                            ("memory.swap.current", "1"), ("pids.max", "257"), ("io.weight", "default 21")):
            with patch.dict(self.values, {name: value}), self.assertRaises(ValueError):
                c.group_sample(TRIAL, self.probe.read)

    def test_mount(self):
        base = e.names(TRIAL)[0]
        row = f"1 2 7:1 / {base} rw,nodev,nosuid,noexec - ext4 /dev/loop1 rw\n"
        root = Mock()
        root.__str__ = Mock(return_value=base)
        root.lstat.return_value = SimpleNamespace(st_mode=0o40700, st_uid=0, st_dev=1)
        with patch.object(c.os, "statvfs", create=True, return_value=SimpleNamespace(f_blocks=2, f_frsize=c.GIB)), \
             patch.object(c.os, "major", create=True, return_value=7), patch.object(c.os, "minor", create=True, return_value=1):
            c.validate_mount(root, TRIAL, "/dev/loop1", row, base + ".ext4")
            for bad in (row+row, row.replace("noexec", "exec"), row.replace("loop1", "loop2")):
                with self.assertRaises(ValueError):
                    c.validate_mount(root, TRIAL, "/dev/loop1", bad, base + ".ext4")

    def test_prestart(self):
        with patch.object(wait_work.os, "getuid", create=True, return_value=61190), \
             patch.object(wait_work.os, "lstat", return_value=SimpleNamespace(st_mode=0o40700, st_uid=61190)):
            self.assertTrue(wait_work.ready())
            wait_work.os.lstat.return_value.st_uid = 61191
            self.assertFalse(wait_work.ready())

    def test_b1(self):
        self.probe.manager = Mock(side_effect=[
            f"MainPID={pid}\nInvocationID={str(pid)*16}\nActiveState=active\nSubState=running\nControlPID=0"
            for pid in (11, 12)]*2)
        self.probe.backup_idle = Mock(side_effect=[True, False])
        self.assertEqual(c.identity(self.probe)[0][0], 11)
        with self.assertRaises(ValueError):
            c.identity(self.probe)

    def test_admission(self):
        fs = SimpleNamespace(f_blocks=50, f_bavail=14, f_frsize=c.GIB, f_files=100000, f_favail=10000)
        now = dt.datetime.fromisoformat("2026-12-13T12:00+09:00")
        self.probe.read = Mock(return_value="MemAvailable: 5242880 kB")
        facts = dict.fromkeys(self.probe.REQUIRED, True)
        self.probe.collect = Mock(return_value=facts)
        with patch.object(c, "identity", return_value="stable"), patch.object(c.os, "statvfs", create=True, return_value=fs):
            c.host_sample(self.probe, "stable", now, initial=True)
            with self.assertRaises(ValueError):
                c.host_sample(self.probe, "changed", now)
            facts["archive"] = False
            with self.assertRaises(ValueError):
                c.host_sample(self.probe, "stable", now, initial=True)
            fs.f_bavail = 11
            with self.assertRaises(ValueError):
                c.host_sample(self.probe, "stable", now)

    def test_failed_result(self):
        self.owner.result = Mock(return_value=(0, b"HOLD\n"))
        with self.assertRaises(ValueError):
            self.run_sim()
        self.assertTrue(self.owner.empty())

    def run_sim(self):
        with patch.object(c, "module", return_value=self.probe), patch.object(c, "identity"), \
             patch.object(c, "host_sample"), patch.object(c.time, "sleep"):
            return c.supervise(TRIAL, self.owner)

    def test_completed(self):
        self.assertEqual(self.run_sim(), 1)
        self.assertEqual(self.owner.calls, ["start", "stop", "worker", "stop", "slice",
                                           "mount", "loop", "image", "mountpoint"])

    def test_interrupted(self):
        self.owner.state = Mock(side_effect=KeyboardInterrupt)
        with self.assertRaises(KeyboardInterrupt):
            self.run_sim()
        self.assertTrue(self.owner.empty())

    def test_failed(self):
        self.values["memory.swap.current"] = "1"
        with self.assertRaises(ValueError):
            self.run_sim()
        self.assertTrue(self.owner.empty())

    def test_no_sample(self):
        self.owner.states = iter(["exited"])
        with self.assertRaises(ValueError):
            self.run_sim()
        self.assertTrue(self.owner.empty())

    def test_partial(self):
        for n in range(7):
            self.owner.stack = list(CHAIN[:n])
            c.recover(TRIAL, self.owner)
            self.assertTrue(self.owner.empty())

    def test_conflict(self):
        self.owner.stack = list(CHAIN)
        self.owner.lock = False
        with self.assertRaises(ValueError):
            c.recover(TRIAL, self.owner)
        self.owner.lock = True
        self.owner.stack[-1] = ("worker", "other.service")
        with self.assertRaises(ValueError):
            c.recover(TRIAL, self.owner)
        self.assertFalse(self.owner.calls)

    def test_uncertain_stop(self):
        self.owner.stop_and_verify_empty = Mock(return_value=False)
        with self.assertRaises(ValueError):
            self.run_sim()
        self.assertEqual(self.owner.receipt(), CHAIN)
        self.owner.stop_and_verify_empty.assert_called_once()


if __name__ == "__main__":
    unittest.main()
