"""Synthetic host observations only. The WI031 ZIP is a local immutable input."""
from contextlib import ExitStack, redirect_stdout
import datetime as dt
from io import StringIO
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import host_check as probe
sys.path.pop(0)

ARCHIVE = HERE.parents[3] / "build/WI-20261212-ATS-031/b2-daily.zip"
GIB = probe.GIB


class SyntheticLinux(unittest.TestCase):
    def setUp(self) -> None:
        stack = self.enterContext(ExitStack())
        stack.enter_context(patch("socket.socket", side_effect=AssertionError("network")))
        stack.enter_context(patch("subprocess.Popen", side_effect=AssertionError("process")))
        self.sources = {
            "/proc/1/comm": "systemd\n",
            "/proc/meminfo": "MemAvailable:    5242880 kB\n",
            probe.CGROUP + "cgroup.controllers": "io memory pids cpu\n",
        }
        self.disk = SimpleNamespace(f_blocks=50, f_frsize=GIB, f_bavail=14,
                                    f_files=80000, f_favail=8000)
        self.observations = stack.enter_context(patch.object(probe, "read", side_effect=self.sources.__getitem__))
        self.manager = stack.enter_context(patch.object(probe, "manager", side_effect=self.reply))
        self.files = stack.enter_context(patch.object(probe.os, "statvfs", create=True, return_value=self.disk))
        self.origin = stack.enter_context(patch.object(
            probe.importlib.util, "find_spec",
            side_effect=lambda name: SimpleNamespace(origin=f"/usr/lib/{name}/__init__.py"),
        ))
        stack.enter_context(patch.object(Path, "samefile", return_value=True))
        stack.enter_context(patch.object(sys, "prefix", sys.base_prefix))
        stack.enter_context(patch.object(Path, "resolve", autospec=True, side_effect=lambda p, **_: p))
        stack.enter_context(patch.object(Path, "lstat", return_value=SimpleNamespace(st_mode=stat.S_IFREG)))
        self.custody = stack.enter_context(patch.object(probe, "trusted", return_value=True))
        self.absent = stack.enter_context(patch.object(probe, "absent", side_effect=lambda p: p.as_posix() in probe.LAB))
        stack.enter_context(patch.object(probe, "check_archive", side_effect=lambda p: str(p) == str(Path(probe.INPUT))))
        self.clock = stack.enter_context(patch.object(probe, "outside_window", return_value=True))

    @staticmethod
    def reply(*args: str) -> str:
        if args[0] == "list-unit-files":
            if args != ("list-unit-files", "--", "atsb2rehearsal*", "basic.target"):
                raise AssertionError("unanchored or missing rehearsal pattern")
            return "basic.target static -"
        if args[0] == "list-units":
            return ""
        if args == ("show", "--property=Version", "--value"):
            return "255.4-1ubuntu8"
        if args[-1] in ("atstudio.service", "atstudio-db.service"):
            if args[2] != "--property=ActiveState,SubState,MainPID,ControlPID":
                raise AssertionError("unexpected service observation")
            pid = 12 if args[-1] == "atstudio.service" else 13
            return f"ActiveState=active\nSubState=running\nMainPID={pid}\nControlPID=0"
        if args[-1] == "atstudio-daily-backup.timer":
            return f"Id={args[-1]}\nLoadState=loaded\nNextElapseUSecRealtime="
        if args[-1] not in ("atstudio-daily-cache.service", "atstudio-daily-backup.service"):
            raise AssertionError("unexpected unit")
        return f"Id={args[-1]}\nMainPID=0\nLoadState=loaded\nControlPID=0\nActiveState=inactive\nJob="

    def test_synthetic_positive_and_schema(self) -> None:
        facts = probe.collect()
        self.assertEqual(probe.assess(facts), [])
        self.files.assert_called_once_with("/var/lib")
        self.assertEqual({call.args[0] for call in self.observations.call_args_list}, set(self.sources))
        for key in probe.REQUIRED:
            self.assertEqual(probe.assess({**facts, key: 1}), [key.upper()])
            self.assertEqual(probe.assess({k: v for k, v in facts.items() if k != key}),
                             ["INCOMPLETE_EVIDENCE"])
        self.assertEqual(probe.assess({**facts, "private": True}), ["INCOMPLETE_EVIDENCE"])

    def test_manager_controller_and_resource_gaps(self) -> None:
        self.sources[probe.CGROUP + "cgroup.controllers"] = "cpu memory pids"
        self.sources["/proc/meminfo"] = "MemAvailable: 5242879 kB\n"
        self.disk.f_favail -= 1
        self.disk.f_bavail -= 1
        self.clock.return_value = False
        self.manager.side_effect = lambda *args: "254" if "--value" in args else self.reply(*args)
        self.assertEqual(probe.assess(probe.collect()),
                         ["SYSTEMD", "CONTROLLERS", "MEMORY", "DISK", "INODES", "QUIET_WINDOW"])

    def test_missing_or_unsafe_sdk_and_tools(self) -> None:
        self.origin.side_effect = None
        self.origin.return_value = None
        self.assertEqual(probe.assess(probe.collect()), ["DEPENDENCIES"])
        self.origin.side_effect = lambda name: SimpleNamespace(origin=f"/usr/lib/{name}/__init__.py")
        self.custody.side_effect = lambda path, **_: path.name not in {"exceptions.py", "openssl"}
        self.assertEqual(probe.assess(probe.collect()), ["DEPENDENCIES", "TOOLS"])

    def test_busy_missing_and_queued_backups(self) -> None:
        for old, new in (("inactive", "active"), ("loaded", "not-found"), ("MainPID=0", "MainPID=1"),
                         ("NextElapseUSecRealtime=", "NextElapseUSecRealtime=unexpected"),
                         ("ControlPID=0", "ControlPID=3"), ("Job=", "Job=7"), ("Job=", "Id=")):
            self.manager.side_effect = lambda *a: (
                self.reply(*a).replace(old, new) if a[-1].startswith("atstudio-daily-")
                else self.reply(*a)
            )
            self.assertEqual(probe.assess(probe.collect()), ["BACKUP_IDLE"])
        self.manager.side_effect = lambda *a: "busy" if a[-1].startswith("atstudio-b2-") else self.reply(*a)
        self.assertEqual(probe.assess(probe.collect()), ["BACKUP_IDLE"])

    def test_unstable_pilot(self) -> None:
        for unit in ("atstudio.service", "atstudio-db.service"):
            for old, new in (("active", "inactive"), ("running", "dead"),
                             ("ControlPID=0", "ControlPID=17"), ("MainPID=", "Missing=")):
                self.manager.side_effect = lambda *a: (
                    self.reply(*a).replace(old, new) if a[-1] == unit else self.reply(*a)
                )
                self.assertEqual(probe.assess(probe.collect()), ["PILOT_RUNNING"])
        self.manager.side_effect = lambda *a: self.reply(*a).replace("MainPID=13", "MainPID=12")
        self.assertEqual(probe.assess(probe.collect()), ["PILOT_RUNNING"])

    def test_collision_or_unknown_state(self) -> None:
        for cmd in ("list-units", "list-unit-files"):
            self.manager.side_effect = lambda *a: (
                "busy" if a[0] == cmd and probe.UNITS in a else self.reply(*a)
            )
            self.assertEqual(probe.assess(probe.collect()), ["LAB_UNUSED"])
        self.manager.side_effect = self.reply
        self.absent.side_effect = None
        self.absent.return_value = False
        self.assertEqual(probe.assess(probe.collect()), ["LAB_UNUSED"])
        self.manager.side_effect = subprocess.TimeoutExpired("private", 3)
        self.files.side_effect = PermissionError("private")
        self.assertEqual(probe.assess(probe.collect()),
                         ["SYSTEMD", "DISK", "INODES", "LAB_UNUSED", "PILOT_RUNNING", "BACKUP_IDLE"])

    def test_static_anchor_and_no_other_unit_files(self) -> None:
        anchor = "basic.target static -"
        collision = "atsb2rehearsal035.service static -"
        for text in ("basic.target\tstatic", "basic.target    static   -"):
            self.manager.side_effect = lambda *a: text if a[0] == "list-unit-files" else self.reply(*a)
            self.assertTrue(probe.lab_unused())
        for text in ("", "basic.target", "basic.target masked -", "basic.target static enabled",
                     "basicXtarget static -", f"{anchor}\n{anchor}", f"{collision}\n{anchor}",
                     f"{anchor}\n{collision}", f"{anchor}\nother"):
            with self.subTest(text=text):
                self.manager.side_effect = lambda *a: (
                    text if a[0] == "list-unit-files" else self.reply(*a)
                )
                self.assertEqual(probe.assess(probe.collect()), ["LAB_UNUSED"])

    def test_unit_file_query_must_succeed(self) -> None:
        for failure in (subprocess.CalledProcessError(1, "list-unit-files"),
                        subprocess.TimeoutExpired("list-unit-files", 3)):
            def fail(*args: str) -> str:
                if args[0] == "list-unit-files":
                    raise failure
                return self.reply(*args)

            self.manager.side_effect = fail
            self.assertEqual(probe.assess(probe.collect()), ["LAB_UNUSED"])

    def test_reclaim_and_metrics(self) -> None:
        with patch.object(Path, "lstat", side_effect=FileNotFoundError):
            self.assertEqual(probe.assess(probe.collect()), ["CONTROLLERS"])


class HostContract(unittest.TestCase):
    def test_custody_and_absence(self) -> None:
        file = Path(__file__).resolve()
        directory = SimpleNamespace(st_uid=0, st_mode=stat.S_IFDIR | 0o755)
        leaf = SimpleNamespace(st_uid=0, st_mode=stat.S_IFREG | 0o644)
        with patch.object(Path, "lstat", autospec=True,
                          side_effect=lambda p: leaf if p == file else directory):
            self.assertTrue(probe.trusted(file))
            self.assertFalse(probe.absent(file))
            directory.st_mode |= 0o002
            self.assertFalse(probe.trusted(file))
            directory.st_mode = stat.S_IFDIR | 0o755
            leaf.st_uid = 1
            self.assertFalse(probe.trusted(file))
            leaf.st_uid = 0
            leaf.st_mode = stat.S_IFLNK | 0o644
            self.assertFalse(probe.trusted(file))
        with patch.object(Path, "lstat", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                probe.absent(file)

    def test_systemctl_call_envelope(self) -> None:
        with (patch.object(probe, "trusted", return_value=True),
              patch.object(subprocess, "run", return_value=SimpleNamespace(stdout=b"255\n")) as run):
            with self.assertRaises(ValueError):
                probe.manager("start")
            run.assert_not_called()
            self.assertEqual(probe.manager("show", "--property=Version", "--value"), "255")
            self.assertEqual(run.call_args.args[0][0], "/usr/bin/systemctl")
            self.assertTrue(run.call_args.kwargs["check"])
            self.assertEqual(run.call_args.kwargs["timeout"], 3)
            self.assertEqual(run.call_args.kwargs["env"]["LC_ALL"], "C")
            self.assertEqual(set(run.call_args.kwargs["env"]), {"PATH", "LC_ALL", "SYSTEMD_COLORS"})
            run.return_value.stdout = b"x" * 8193
            with self.assertRaises(ValueError):
                probe.manager("show", "--property=Version", "--value")

    def test_real_archive_and_negative_copies(self) -> None:
        self.assertTrue(probe.check_archive(ARCHIVE))
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "b2-daily.zip"
            self.assertFalse(probe.check_archive(sample))
            data = ARCHIVE.read_bytes()
            for bad in (data[:-1], data + b"x", bytes([data[0] ^ 1]) + data[1:]):
                sample.write_bytes(bad)
                self.assertFalse(probe.check_archive(sample))
        self.assertFalse(Path(tmp).exists())
        self.assertTrue(probe.check_archive(ARCHIVE))

    def test_space_and_inode_floors(self) -> None:
        self.assertEqual(probe.capacity(100 * GIB, 24 * GIB, 100000, 10000), (True, True))
        self.assertEqual(probe.capacity(100 * GIB, 24 * GIB - 1, 100000, 9999), (False, False))
        self.assertEqual(probe.capacity(20 * GIB, 14 * GIB - 1, 9000, 7999), (False, False))
        self.assertEqual(probe.capacity(20 * GIB, 21 * GIB, 9000, 9001), (False, False))

    def test_protected_window_and_utc(self) -> None:
        day = dt.datetime(2026, 12, 13, tzinfo=probe.KST)
        self.assertFalse(probe.outside_window(day.replace(tzinfo=None)))
        for time, expected in [((0, 24, 59), True), ((0, 25, 0), False), ((3, 59, 59), False),
                               ((4, 0, 0), True), ((23, 59, 59), True)]:
            instant = day + dt.timedelta(hours=time[0], minutes=time[1], seconds=time[2])
            self.assertEqual(probe.outside_window(instant.astimezone(dt.timezone.utc)), expected)

    def test_wrong_path_and_native_error_are_redacted(self) -> None:
        for args, code in [(["--archive", "private"], "INVOCATION"),
                           (["--archive", probe.INPUT], "OBSERVATION_FAILED")]:
            with (patch.object(sys, "platform", "linux"), patch.object(sys, "argv", ["probe", *args]),
                  patch.object(probe, "collect", side_effect=ValueError("private")) as collect,
                  redirect_stdout(StringIO()) as out):
                self.assertEqual(probe.main(), 2)
                self.assertEqual(json.loads(out.getvalue()), {
                    "kind": "B2_HOST_PREREQUISITES", "ready": False, "blockers": [code],
                })
                self.assertEqual(collect.call_count, int(code == "OBSERVATION_FAILED"))


if __name__ == "__main__":
    unittest.main()
