"""Informational local tests only. All time, service and enrollment inputs are synthetic."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[3] / "build/WI-20261212-ATS-041"
DAILY = OUT / "b2-daily.zip"
SIGNER = OUT / "b2-witness.zip"
HOST = OUT / "evening_host_check.py"
FIXTURE = HERE.parent / "b2_cutover/test_cutover.py"
ATTACHED = HERE.parent / "test_daily_attached.py"
PINS = {
    DAILY: "4ef1e795b42f3cd3004352f4b7f3ccee143056e779c3f35e1a2cc93b55c72021",
    SIGNER: "8d8dc13a4344a523ba4e9510fc93c4b71ff36b7bba2d96c2a4c31d80bb841662",
    HOST: "5dd1d0707102417f4d81f042f2d27a8e75a9e8e07347c16afa3ccdf268ddabd3",
    FIXTURE: "1908b43a92f41cbe09e8a9235f1db7685320272bf3f8d097c5551e01e3e4add9",
    ATTACHED: "92501cafc759f66090f6652c99fc7a279284cc30c0c54990548bc9a3b6ffb1c5",
}
FIRST = "2026-12-13"
POLICY = "ats-b2e-20261213"
REF = "REQ-20261212-ATS-999/WI-20261212-ATS-999"
START = datetime.fromisoformat(FIRST + "T23:00:00+09:00").timestamp()
OPENSSL = Path(shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe")
ROOT = Path.cwd()


def verify() -> None:
    for file, pin in PINS.items():
        if sha256(file.read_bytes()).hexdigest() != pin:
            raise ValueError("EVENING_INPUT_DRIFT")


def local_fixture() -> ModuleType:
    sys.path.insert(0, str(FIXTURE.parent))
    import test_cutover
    return test_cutover


def attached() -> ModuleType:
    """Keep the historical harness and substitute only the fixture's policy namespace."""
    module = ModuleType("test_daily_attached")
    module.__file__ = str(ATTACHED)
    sys.modules[module.__name__] = module
    source = ATTACHED.read_text(encoding="utf-8")
    if source.count("ats-pilot-20261205") != 1:
        raise ValueError("TEST_DRIFT")
    exec(compile(source.replace("ats-pilot-20261205", "ats-b2e-20261205"),
                 str(ATTACHED), "exec"), module.__dict__)
    return module


def integrated() -> None:
    fixture = local_fixture()
    source = fixture.adapted_test()
    for old, new in {
        "    import test_daily_attached": "    test_daily_attached = attached()",
        "B2_SEVEN_DAILY_CAPTURES": "B2_SEVEN_EVENING_CAPTURES",
        "2026-12-19T03:30:00": "2026-12-19T23:30:00",
        "2026-12-13T03:01:00": "2026-12-13T23:01:00",
        "2026-12-19 03:00:00": "2026-12-19 23:00:00",
        '    unittest.main(defaultTest="Integrated", verbosity=2)': "",
    }.items():
        source = fixture.builder.once(source, old, new)
    harness = fixture.NATIVE / "test_b2_job.py"
    scope = fixture.__dict__
    scope.update(__name__="__main__", __file__=str(harness), attached=attached)
    with patch.object(sys, "argv", [str(harness), str(ROOT / "capsule")]):
        exec(compile(source, str(harness), "exec"), scope)
    for name in ("b2_job", "b2_receipt", "b1_cutover", "b2_checks", "b2_observe",
                 "b2_units", "online_scheduled_dispatch", "daily_receipt"):
        if Path(sys.modules[name].__file__).parent != ROOT / "capsule":
            raise ValueError("WORKER_ORIGIN")
    job = scope["job"]
    error = scope["GateError"]

    class Evening(scope["Integrated"]):
        def test_evening_only(self) -> None:
            policy = self.f.policy
            self.assertEqual(policy["policy_id"], POLICY)
            self.assertEqual(policy["start_hhmm"], "23:00")
            self.assertIn(POLICY, self.units[job.native.WORKER].decode())
            self.assertEqual(job.inputs.stamp(START), "2026-12-13T14:00:00+00:00")
            for ref in ("REQ-20261212-ATS-009/WI-20261212-ATS-999",
                        "REQ-20261212-ATS-999/WI-20261212-ATS-043"):
                with self.assertRaises(error):
                    job.checks.authorize(dict(self.authority, approval_ref=ref))
            for change in (dict(operation="B2_SEVEN_DAILY_CAPTURES"),
                           dict(expires_at="2026-12-19T03:30:00+09:00")):
                with self.assertRaises(error):
                    job.checks.authorize(dict(self.authority, **change))
            with self.assertRaises(error):
                job.schedule.make_daily_policy("ats-pilot-20261213", FIRST, self.f.config, {})
            for i in range(7):
                t = START + i * 86400
                self.assertEqual(job.schedule.window(policy, t + 59)[1:], (t, t + 1740))
                for delta in (-72000, -1, 60):
                    with self.assertRaises(error):
                        job.schedule.window(policy, t + delta)
                b = dict(completed_snapshots=["fixture"] * i)
                obs = scope["obs"]
                with patch.dict(os.environ, ATSTUDIO_BACKUP_STARTED_MONOTONIC="10"), \
                     patch.object(obs.time, "monotonic", return_value=11):
                    for offset in (0, 59):
                        self.f.now = t + offset
                        obs.storage_grace(self.f.config, b)
                    for offset in (-72000, -1, 60):
                        self.f.now = t + offset
                        with self.assertRaises(error):
                            obs.storage_grace(self.f.config, b)

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Evening)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped or result.testsRun != 29:
        raise SystemExit(1)


def witness() -> None:
    """Create seven signed prefixes on a separate import path with an ephemeral test key."""
    directory = ROOT / "signer"
    sys.path.insert(0, str(directory))
    import b2_witness as signer
    from backup_protocol import GateError, digest, encoded

    check = unittest.TestCase()
    check.assertEqual(Path(signer.observer.__file__).parent, directory)
    base = ROOT / "independent"
    base.mkdir()
    (base / "archive").mkdir()
    (base / "out").mkdir()
    machine = base / "source"
    machine.write_bytes(b"independent")
    key = base / "ed25519.key"
    pub = base / "witness.pem"
    for args in (["genpkey", "-algorithm", "ED25519", "-out", key],
                 ["pkey", "-in", key, "-pubout", "-out", pub]):
        subprocess.run([OPENSSL, *args], capture_output=True, check=True, timeout=10)
    ledger = signer.observer.HEADER
    (base / "archive/initial.ledger").write_bytes(ledger)
    policy = dict(first_day=FIRST, policy_id=POLICY, approval_ref=REF, repository_id="1"*64,
                  machine_sha256="2"*64, initial_sha256=digest(ledger),
                  signer_openssl_sha256=signer.observer.sha(OPENSSL),
                  witness_public_key_sha256=signer.observer.sha(pub))
    path = base / "policy.json"
    with patch.multiple(signer, ROOT=base, MACHINE=machine, OPENSSL=OPENSSL), \
         patch.object(signer, "checked_path", side_effect=lambda p, **kw: p), \
         patch.object(signer.time, "time", return_value=START - 540) as clock:
        path.write_bytes(encoded(dict(policy, policy_id="ats-pilot-20261213")))
        with check.assertRaisesRegex(GateError, "WITNESS_POLICY"):
            signer.issue()
        path.write_bytes(encoded(policy))
        for delta in (-72000-540, -541, 0, 7*86400-540):
            clock.return_value = START + delta
            with check.assertRaisesRegex(GateError, "WITNESS_WINDOW"):
                signer.issue()
        for i in range(7):
            clock.return_value = START + i * 86400 - 540
            if i == 1:
                (base / "latest.ledger").write_bytes(signer.observer.HEADER)
                with check.assertRaisesRegex(GateError, "WITNESS_HISTORY"):
                    signer.issue()
            head, _ = signer.observer.ledger_head(ledger)
            event = digest(encoded(i))
            ledger += (event + " " + digest((head + ":" + event).encode()) + "\n").encode()
            (base / "latest.ledger").write_bytes(ledger)
            signer.issue()
            if i == 0:
                with check.assertRaises(FileExistsError):
                    signer.issue()
    check.assertEqual(len(list((base / "out").glob("*.sig"))), 7)
    print("EVENING_SIGNER_OK")


def receive() -> None:
    """Verify every signed file using only WI041 worker code and public evidence."""
    sys.path.insert(0, str(ROOT / "capsule"))
    import b2_observe as obs
    from backup_protocol import GateError

    check = unittest.TestCase()
    base = ROOT / "worker"
    base.mkdir()
    source = ROOT / "independent"
    shutil.copyfile(source / "witness.pem", base / "witness.pem")
    shutil.copytree(source / "out", base / "witnesses")
    config = dict(repository_id="1"*64, online=dict(machine_sha256="2"*64),
                  b2_authority=dict(first_day=FIRST, approval_ref=REF,
                                    openssl_sha256=obs.sha(OPENSSL),
                                    witness_public_key_sha256=obs.sha(base / "witness.pem")))
    with patch.multiple(obs, BASE=base, COMMISSION=base, OPENSSL=OPENSSL), \
         patch.object(obs.runtime, "checked_path", side_effect=lambda p, **kw: p), \
         patch.object(obs.time, "time") as clock:
        for i in range(7):
            day = (datetime.fromisoformat(FIRST) + timedelta(days=i)).date().isoformat()
            ledger = (source / "archive" / (day + ".ledger")).read_bytes()
            head, _ = obs.ledger_head(ledger)
            for seconds in (0, 1800):
                clock.return_value = START + i * 86400 + seconds
                check.assertEqual(len(obs.witness(config, ledger, head)), 64)
            clock.return_value += 61
            with check.assertRaisesRegex(GateError, "B2_STALE_WITNESS"):
                obs.witness(config, ledger, head)
            clock.return_value -= 61
            if i == 6:
                with patch.dict(config["b2_authority"], first_day="2026-12-14"), \
                     check.assertRaises(GateError):
                    obs.witness(config, ledger, head)
                sig = base / "witnesses" / (day + ".json.sig")
                sig.write_bytes(bytes(64))
                with check.assertRaisesRegex(GateError, "DAILY_COMMAND_openssl"):
                    obs.witness(config, ledger, head)
    print("EVENING_RECEIVER_OK")


class Tests(unittest.TestCase):
    def test_separate_artifacts(self) -> None:
        fixture = local_fixture()
        with tempfile.TemporaryDirectory(dir=OUT) as temp:
            root = Path(temp)
            (root / "b1.json").write_bytes(json.dumps(fixture.one_off()).encode())
            for path, folder, count in ((DAILY, "capsule", 22), (SIGNER, "signer", 6)):
                with ZipFile(path) as archive:
                    self.assertIsNone(archive.testzip())
                    pins = json.loads(archive.read("custody.json"))
                    self.assertEqual(len(pins), count)
                    self.assertEqual(sorted([*pins, "custody.json"]), archive.namelist())
                    for name, pin in pins.items():
                        self.assertEqual(sha256(archive.read(name)).hexdigest(), pin)
                    archive.extractall(root / folder)
            self.assertFalse((root / "capsule/b2_witness.py").exists())
            self.assertFalse((root / "signer/b2_job.py").exists())
            for action in ("sign", "verify", "worker"):
                result = subprocess.run(
                    [sys.executable, "-I", "-B", "-S", str(Path(__file__).resolve()), action],
                    capture_output=True, text=True, cwd=temp, timeout=165,
                    env=dict(os.environ, TMP=temp, TEMP=temp, TMPDIR=temp))
                self.assertEqual(result.returncode, 0, result.stderr)
                print(result.stdout, result.stderr)
        self.assertFalse(root.exists())

    def test_rebuild_and_preflight(self) -> None:
        build = runpy.run_path(str(HERE / "package.py"))
        for name, raw in build["artifacts"]().items():
            self.assertEqual(raw, (OUT / name).read_bytes())
        with patch.dict(build["PINS"], {build["WORKER"]: "f"*64}), self.assertRaises(ValueError):
            build["artifacts"]()
        check = runpy.run_path(str(HOST))
        self.assertTrue(check["check_archive"](DAILY))
        self.assertFalse(check["check_archive"](build["WORKER"]))
        self.assertFalse(check["check_archive"](SIGNER))
        with tempfile.TemporaryDirectory(dir=OUT) as temp:
            path = Path(temp) / "changed"
            self.assertFalse(check["check_archive"](path))
            path.write_bytes(DAILY.read_bytes()[:-1] + b"X")
            self.assertFalse(check["check_archive"](path))
        for hhmmss, valid in (("00:24:59", True), ("00:25:00", False), ("03:59:59", False),
                              ("04:00:00", True), ("21:15:59", True), ("21:16:00", False),
                              ("22:51:00", False), ("23:00:00", False), ("23:35:00", False),
                              ("23:35:01", True)):
            t = datetime.fromisoformat(FIRST + "T" + hhmmss + "+09:00")
            self.assertEqual(check["outside_window"](t.astimezone(timezone.utc)), valid)
        self.assertFalse(check["outside_window"](datetime.fromisoformat(FIRST)))


if __name__ == "__main__":
    verify()
    if len(sys.argv) == 2 and sys.argv[1] in ("worker", "sign", "verify"):
        if ROOT.parent != OUT or not ROOT.name.startswith("tmp"):
            raise SystemExit(2)
        {"worker": integrated, "sign": witness, "verify": receive}[sys.argv[1]]()
    else:
        tempfile.tempdir = str(OUT)
        unittest.main(verbosity=2)
