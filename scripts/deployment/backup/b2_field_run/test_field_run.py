"""WI035 offline tests. No Linux privileged operations, network or process execution."""
import os
from pathlib import Path
import signal
import stat
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import field as f

BUILD = Path(__file__).resolve().parents[4] / "build"
TEMP = BUILD / "WI-20261213-ATS-035"
PINS = dict(zip(f.TOOLS, [c * 64 for c in "abcd"]))
PILOT = ((113, "a" * 32), (114, "b" * 32))


def deny(event, _args):
    if event.startswith(("subprocess.", "socket.", "os.spawn", "os.exec")) or event in {
            "os.system", "os.kill", "os.fork", "os.chown"}:
        raise AssertionError("native call denied")


def synthetic_identity(path, folder=False):
    # Replace only Windows-specific owner and POSIX mode semantics.
    st = path.lstat()
    f.require(path.resolve(strict=True) == path)
    if folder:
        f.require(stat.S_ISDIR(st.st_mode))
        return st.st_dev, st.st_ino
    f.require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1)
    return st.st_dev, st.st_ino, st.st_size, st.st_ctime_ns, st.st_mtime_ns


class Offline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=TEMP)
        self.addCleanup(tmp.cleanup)
        temp = Path(tmp.name).resolve()
        self.enterContext(patch.multiple(f, ROOT=temp, INPUT=temp / "proof", identity=synthetic_identity))
        self.s = f.Scratch(temp / "tree", temp / "proof")

    def test_real_wi031(self):
        archive = (BUILD / "WI-20261213-ATS-031/lab.zip").read_bytes()
        phases, old = f.unpack(self.s, archive)
        self.assertEqual((len(old), f.sha(old)), (387216, f.WORKER))
        self.assertEqual(phases.o.PROBE.ARCHIVE_SHA256, f.WORKER)
        self.assertEqual(phases.o.PROBE.ARCHIVE_SIZE, len(old))
        self.assertEqual(phases.EXES, f.TOOLS)
        self.assertEqual(len(phases.e.inputs()), 4)
        self.assertTrue(callable(phases.supervise_locked))
        self.s.put(self.s.proof / "b2-daily.zip", old)
        self.assertTrue(phases.o.PROBE.check_archive(self.s.proof / "b2-daily.zip"))
        self.s.cleanup()
        self.assertEqual(list(f.ROOT.iterdir()), [])
        with self.assertRaises(ValueError):
            f.unpack(self.s, archive[:-1] + bytes([archive[-1] ^ 1]))
        self.assertEqual(list(f.ROOT.iterdir()), [])

    def test_argv(self):
        self.assertEqual(f.arguments(["-", "run", *PINS.values()]), ("run", PINS))
        for args in (["-", "force", *PINS.values()], ["-", "run"], ["-", "check", *["0" * 64] * 4],
                     ["-", "inspect", *list(PINS.values())[:3], "A" * 64]):
            with self.assertRaises(ValueError):
                f.arguments(args)

    def test_trust_failure(self):
        for mode, user, links in ((0o644, 0, 1), (0o600, 1, 1), (0o600, 0, 2)):
            entry = Mock()
            entry.resolve.return_value = entry
            entry.lstat.return_value = types.SimpleNamespace(st_uid=user, st_mode=stat.S_IFREG | mode, st_nlink=links)
            with self.assertRaises(ValueError):
                ORIGINAL_IDENTITY(entry)

    def test_tools(self):
        phases = Mock()
        phases.o.PROBE.INPUT = f.INPUT / "b2-daily.zip"
        with patch.object(Path, "lstat", return_value=types.SimpleNamespace(st_mode=stat.S_IFCHR)), \
                patch.object(Path, "resolve", return_value=Path("trusted")):
            f.tools(phases, PINS)
            phases.runtime.assert_called_once_with(PINS)
            phases.o.PROBE.trusted.return_value = False
            with self.assertRaises(ValueError):
                f.tools(phases, PINS)
            phases.runtime.assert_called_once()
            phases.o.PROBE.trusted.return_value = True
            phases.runtime.side_effect = ValueError()
            with self.assertRaises(ValueError):
                f.tools(phases, PINS)

    def test_existing_directory(self):
        self.s.tree.mkdir()
        with self.assertRaises(FileExistsError):
            self.s.put(self.s.tree / "foo", b"x")
        self.s.cleanup()
        self.assertTrue(self.s.tree.exists())

    def test_unowned_member(self):
        path = self.s.tree / "foo"
        self.s.put(path, b"x")
        (self.s.tree / "other").touch()
        with self.assertRaises(ValueError):
            self.s.cleanup()
        self.assertEqual(path.read_bytes(), b"x")

    def test_changed_member(self):
        path = self.s.tree / "foo"
        self.s.put(path, b"x")
        path.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.s.cleanup()
        self.assertTrue(path.exists())

    def simulated(self, mode="run", failure=None, *, before=None, after=None, pilot=PILOT, lab=True, count=1):
        phases = Mock()
        phases.supervise_locked.side_effect = failure
        phases.supervise_locked.return_value = count
        phases.c.identity.side_effect = [PILOT, pilot]
        probe = phases.o.PROBE
        probe.INPUT = f.INPUT / "b2-daily.zip"
        probe.assess.side_effect = [["ARCHIVE"] if before is None else before, after or []]
        probe.lab_unused.return_value = lab
        with patch.object(f, "unpack", return_value=(phases, b"worker")), patch.object(f, "tools"), \
                patch.object(f, "read", return_value=b"worker"), patch.object(f, "LAB", f.sha(b"worker")):
            status = f.attempt(mode, PINS)
        return status, phases

    def test_check(self):
        result, phases = self.simulated("check")
        phases.supervise_locked.assert_not_called()
        self.assertEqual(result["result"], "READY")
        self.assertTrue(result["cleanup"] and result["continuity"] and result["unused"])

    def test_run(self):
        result, phases = self.simulated()
        phases.supervise_locked.assert_called_once_with(PINS)
        self.assertEqual(result["result"], "VERIFIED")
        self.assertEqual(result["samples"], 1)

    def test_missing_preconditions(self):
        for change in (dict(before=[]), dict(before=["ARCHIVE", "DISK"]), dict(after=["TOOLS"])):
            result, phases = self.simulated(**change)
            phases.supervise_locked.assert_not_called()
            self.assertEqual(result["result"], "HOLD")
            self.assertTrue(result["cleanup"])

    def test_supervisor_faults(self):
        for change in (dict(failure=f.Interrupted()), dict(failure=ValueError("sensitive text")),
                       dict(count=True), dict(lab=False), dict(pilot=()), dict(count=0)):
            result, phases = self.simulated(**change)
            phases.supervise_locked.assert_called_once_with(PINS)
            self.assertEqual(result["result"], "HOLD")
            self.assertTrue(result["cleanup"])
            self.assertNotIn("sensitive text", str(result))

    def test_cleanup_error(self):
        with patch.object(f.Scratch, "cleanup", side_effect=ValueError):
            result, _ = self.simulated()
        self.assertFalse(result["cleanup"])
        self.assertEqual(result["result"], "HOLD")

    def test_watchdog(self):
        with patch.object(f.os, "kill", create=True) as kill, patch.object(f.time, "monotonic", return_value=100):
            with self.assertRaises(TimeoutError):
                f.watchdog(123, 100)
            kill.assert_called_once_with(123, signal.SIGKILL)
            with patch.object(f.os, "waitpid", return_value=(123, 0)):
                f.watchdog(123, 101)
            self.assertEqual(kill.call_count, 1)

    def test_claim(self):
        (f.ROOT / "lab.zip").write_bytes(b"lab")
        def record(name, obj):
            f.create(f.ROOT / name, f.encode(obj))
        with patch.object(f, "record", side_effect=record), patch.object(f, "LAB", f.sha(b"lab")), \
                patch.object(f, "bounded", return_value={"result": "VERIFIED"}) as bounded:
            outcome = f.dispatch("run", PINS)
            self.assertEqual(f.dispatch("inspect", PINS), outcome)
            for mode in ("run", "check"):
                with self.assertRaises(ValueError):
                    f.dispatch(mode, PINS)
            with self.assertRaises(ValueError):
                f.dispatch("inspect", {})
            bounded.assert_called_once()

    def test_uncertain_watchdog(self):
        (f.ROOT / "lab.zip").write_bytes(b"lab")
        def record(name, obj):
            f.create(f.ROOT / name, f.encode(obj))
        with patch.object(f, "record", side_effect=record), patch.object(f, "LAB", f.sha(b"lab")), \
                patch.object(f, "bounded", side_effect=TimeoutError()) as bounded:
            outcome = f.dispatch("run", PINS)
            self.assertEqual(outcome["result"], "HOLD")
            self.assertFalse(outcome["cleanup"])
            self.assertEqual(f.dispatch("inspect", PINS), outcome)
            with self.assertRaises(ValueError):
                f.dispatch("run", PINS)
            bounded.assert_called_once()

    def test_result_write_interrupted(self):
        (f.ROOT / "lab.zip").write_bytes(b"lab")
        def record(name, obj):
            if name == "result.json":
                raise f.Interrupted()
            f.create(f.ROOT / name, f.encode(obj))
        with patch.object(f, "record", side_effect=record), patch.object(f, "LAB", f.sha(b"lab")), \
                patch.object(f, "bounded", return_value={"result": "VERIFIED"}) as bounded:
            with self.assertRaises(f.Interrupted):
                f.dispatch("run", PINS)
            with self.assertRaises(FileNotFoundError):
                f.dispatch("inspect", PINS)
            with self.assertRaises(ValueError):
                f.dispatch("run", PINS)
            bounded.assert_called_once()

    def test_unknown(self):
        (f.ROOT / "lab.zip").write_bytes(b"lab")
        (f.ROOT / "claim.json").write_bytes(b"incomplete")
        with patch.object(f, "LAB", f.sha(b"lab")), patch.object(f, "bounded") as bounded:
            for mode in ("run", "inspect"):
                with self.assertRaises(ValueError):
                    f.dispatch(mode, PINS)
            bounded.assert_not_called()


ORIGINAL_IDENTITY = f.identity
if __name__ == "__main__":
    sys.addaudithook(deny)
    TEMP.mkdir(exist_ok=True)
    # Provide synthetic POSIX constants absent on Windows.
    with patch.object(signal, "SIGKILL", 9, create=True), patch.object(f.os, "WNOHANG", 1, create=True):
        unittest.main()
