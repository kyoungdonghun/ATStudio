"""Run one hash-qualified suite at a time with the sealed WI036/03 inputs."""
from pathlib import Path
import sys
import types
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import successor as s

SCRATCH = s.OUT.parent
TARGET = s.OUT / "b1-final.zip"
B2 = s.BUILD / "WI-20261213-ATS-033/b2-daily.zip"
B2_SHA = "cc63d83eb7a86b4d42e869f83500802a2d0ee67a743e9dad97c3c24672216032"
CASES = {
    "final": ("b1_final/test_final.py", "5d3d728d07429f795fde9f13f1298ec2f7ae1a091bd95451c1992fd82443cc67"),
    "inputs": ("b1_field_inputs/test_inputs.py", "baf61f56881608f250897277907faf9b0b0d7801db46a56e0c04ff8e55f09bbb"),
    "owner": ("b1_field_service/test_host.py", "4bb567726c44776797da1fea8f2fd5dfafb071cb72d775254e5cf300530a0a9b"),
    "adapter": ("b1_transition/test_adapter.py", "a7826af185ff0a492deba97991b2563af5ef938201d00ad20f4edee9e0ee7d8e"),
}


def edge_test(self: unittest.TestCase) -> None:
    """Exercise the first float before a microsecond that rounds upward."""
    import math
    import json
    from unittest.mock import patch
    job = suite.job
    f = self.entry()
    edge = math.nextafter(suite.NOW, -math.inf)
    self.assertLess(edge, suite.timestamp(suite.stamp(edge)))
    samples = iter([edge, edge, edge])
    with patch.object(job.time, "time", side_effect=lambda: next(samples, suite.NOW)):
        if original:
            with self.assertRaisesRegex(suite.GateError, "ONLINE_WINDOW"):
                job.run_once(f.pin)
            self.assertTrue(f.folder.is_dir())
            self.assertNotIn("backup", f.runner.calls)
            return
        result = job.run_once(f.pin)
    self.assertEqual(result["status"], "REVIEW_REQUIRED")
    self.assertEqual(f.runner.calls.count("backup"), 1)
    row = json.loads((f.folder / "online-approval.json").read_bytes())
    self.assertEqual(suite.timestamp(row["not_before"]), suite.NOW)
    self.assertLessEqual(suite.timestamp(row["not_after"]), suite.NOW + 1700)
    self.check_consumers(job.record(f.folder / "storage-baseline.json"),
                         job.record(f.folder / "b1-pins.json"), f.config["repository_id"])
    with self.assertRaises(FileExistsError):
        job.run_once(f.pin)
    self.assertEqual(f.runner.calls.count("backup"), 1)


def diagnostics_test(self: unittest.TestCase) -> None:
    from contextlib import redirect_stderr, redirect_stdout
    from io import StringIO
    from unittest.mock import patch
    host = suite.h
    stream = StringIO()
    context = {}
    exec(compile('def bad(*args): raise ValueError("sensitive value")',
                 "/sensitive/path/backup_runtime.py", "exec"), context)
    with redirect_stderr(stream), redirect_stdout(StringIO()):
        with patch.object(host.a, "need", context["bad"]):
            self.assertEqual(host.a.service("invalid", python_sha256="unused"), "HOLD")
        with patch.object(host.e, "need", context["bad"]):
            self.assertEqual(host.e.main(), 2)
    rows = stream.getvalue().splitlines()
    self.assertEqual(len(rows), 2)
    for row in rows:
        self.assertRegex(row, r"^B1_HOLD (?:(?:entry|adapter):[0-9]+ )?backup_runtime:1$")


def prepare(case: str) -> types.ModuleType:
    name, pin = CASES[case]
    path = s.HERE.parent / name
    data = s.pinned(path, pin)
    mod = types.ModuleType("wi036_" + case)
    mod.__file__ = str(path)
    sys.modules[mod.__name__] = mod
    if case == "inputs":
        data = s.once(data, 'OUT = BUILD / "WI-20261213-ATS-037"', "OUT = SCRATCH")
        data = s.once(data, "sys.path.insert(0, str(HERE))", "sys.path.insert(0, str(TARGET.parent))")
        data = s.once(data, 'BUILD / "WI-20261212-ATS-045" / "b1-final.zip"', "TARGET")
        data = s.once(data, s.OLD, s.RELEASE["b1-final.zip"])
    if case == "owner":
        data = s.once(data, "import pack\n", "import types\npack = types.SimpleNamespace("
                      "pack=lambda: successor.bundle()['host.py'])\n")
    if case == "adapter":
        data = s.once(data, 'OUT = BUILD / "WI-20261213-ATS-011"', "OUT = SCRATCH")
        data = s.once(data, 'BUILD / "WI-20261212-ATS-045/b1-final.zip"', "TARGET")
        data = s.once(data, "import adapter as a", "a = packed['unpack']()[1]")
    if case == "final":
        data = s.once(data, 'OUT = builder["OUTPUT"].parent', 'OUT = SCRATCH')
        if not original:
            data = s.once(data, 'CAPSULE = builder["package"]()',
                          'builder.update(package=lambda: successor.capsule()[0], OUTPUT=TARGET)\n'
                          '    CAPSULE = builder["package"]()')
        data = s.once(data, 'class FinalTests(unittest.TestCase):',
                      'CONSUMERS.append((B2, B2_SHA))\nclass FinalTests(unittest.TestCase):')
    packed = {"__name__": "offline_runner"}
    exec(compile(s.pinned(s.OUT / "host.py", s.RELEASE["host.py"]), "host.py", "exec"), packed)
    vars(mod).update(SCRATCH=SCRATCH, TARGET=TARGET, successor=s, packed=packed, B2=B2, B2_SHA=B2_SHA)
    exec(compile(data, name, "exec"), vars(mod))
    if case == "final":
        mod.FinalTests.test_rounded_up_start = edge_test
    if case == "owner":
        mod.TestOwner.test_stderr_public_locations_only = diagnostics_test
    return mod


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in (*CASES, "original"):
        raise SystemExit(2)
    s.verify()
    original = sys.argv[1] == "original"
    suite = prepare("final" if original else sys.argv[1])
    selection = ["FinalTests.test_rounded_up_start"] if original else sys.argv[2:]
    unittest.main(module=suite, argv=[sys.argv[0], *selection])
