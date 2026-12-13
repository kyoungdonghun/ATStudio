"""WI048 closed synthetic stages. Never run any live command or operational entry."""

from datetime import date, datetime, timedelta
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time
import traceback
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

SCRIPT = Path(__file__).resolve()
BACKUP = SCRIPT.parents[1]
BUILD = BACKUP.parents[2] / "build"
OUT = BUILD / "WI-20261212-ATS-048"
B1 = BUILD / "WI-20261212-ATS-045/b1-final.zip"
PC = BUILD / "WI-20261212-ATS-046/b2-evening-pc.zip"
REVIEW = BUILD / "WI-20261212-ATS-047/03"
B2 = REVIEW / "b2-daily.zip"
SIGNER = REVIEW / "b2-witness.zip"
CHECK = REVIEW / "evening_host_check.py"
OPENSSL = Path(r"C:\Program Files\Git\usr\bin\openssl.exe")
HARNESS = BACKUP / "b2_evening/test_evening.py"
PINS = {
    B1: "c27c4d2a90c55b4618f60484d16116e59db8569020cedbdc4fae6276e09d428d",
    PC: "2253473e9fbfc42e5c489957ab6950a1e3e8a4e3ccdd882779fed68c29f3e734",
    B2: "a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a",
    SIGNER: "8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb",
    CHECK: "cf9a5ddd9fd49136ba574e9fd984797e3101e2135974d19977fe5da2cb123459",
    OPENSSL: "21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b",
    HARNESS: "9f0e4939c95303148857ac70a11b16c66e3bfdc04cd7629b488537e81e1ee3d1",
    BACKUP / "b2_cutover/test_cutover.py":
        "1908b43a92f41cbe09e8a9235f1db7685320272bf3f8d097c5551e01e3e4add9",
    BACKUP / "b2_cutover/package.py":
        "ab4c09d6be3c6eff7a5157c13a1c584731ae1b1c6fd272116961409f3e7ec63b",
    BACKUP / "b2_native/test_b2_receipt.py":
        "5da94601d1a78c16c8cb92117a7b7512994163a7e49fd98612c6115e585a26b1",
    BACKUP / "test_daily_attached.py":
        "92501cafc759f66090f6652c99fc7a279284cc30c0c54990548bc9a3b6ffb1c5",
}
FIRST = date(2026, 12, 13)
DAYS = [FIRST + timedelta(days=i) for i in range(7)]
START = datetime.fromisoformat("2026-12-13T23:00:00+09:00").timestamp()
NAME = "ats-b2e-20261213"
REF = "REQ-20261213-ATS-999/WI-20261213-ATS-999"
KEY = bytes(range(32, 64))
LEDGER = b"ATSTUDIO-B2-EXCLUSIONS-V1\n"
POPEN = subprocess.Popen


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def guard(event, args):
    if event.startswith(("socket.", "os.system")):
        raise ValueError("NETWORK_OR_SHELL")
    if event == "subprocess.Popen":
        prefixes = [subprocess.list2cmdline([str(OPENSSL)]) + " ",
                    subprocess.list2cmdline([sys.executable, "-I", "-S", "-B", str(SCRIPT)]) + " "]
        check(isinstance(args[1], str) and args[1].startswith(tuple(prefixes)), "PROCESS_SCOPE")


def sha(raw):
    return sha256(raw).hexdigest()


def verify():
    for path, pin in PINS.items():
        check(not path.is_symlink() and sha(path.read_bytes()) == pin, "WI048_DRIFT")
    for bundle, count in ((B1, 21), (PC, 4), (B2, 22), (SIGNER, 6)):
        with ZipFile(BytesIO(bundle.read_bytes())) as z:
            table = json.loads(z.read("custody.json"))
            if bundle == PC:
                for name, expected in table["sources"].items():
                    check(sha((BACKUP / name).read_bytes()) == expected, "PC_DEPENDENCY")
                table = table["members"]
            check(len(table) == count and sorted([*table, "custody.json"]) == z.namelist()
                  and all(sha(z.read(name)) == pin for name, pin in table.items()), "WI048_MEMBERS")


def openssl(*args):
    subprocess.run([OPENSSL, *args], stdin=subprocess.DEVNULL, capture_output=True,
                   timeout=10, check=True, creationflags=subprocess.CREATE_NO_WINDOW)


def b1_stage(root):
    """Reuse only the WI045 entry fixture. Bind it directly to the verified extracted ZIP."""
    path = BACKUP / "b1_final/test_final.py"
    raw = path.read_text("utf8")
    source = (raw[:raw.index("builder = runpy")] +
              raw[raw.index("import final_job as job"):raw.index("WI041 = ")] +
              raw[raw.index("def authority("):raw.index("    def test_entry_continuous_gate")])
    check(sha(source.encode()) == "5148966ad48d92852fe4a9ee696fb9df92b281387e1bd847ff68de4404092259",
          "B1_FIXTURE_DRIFT")
    source = source.replace("2026-12-15T12", "2026-12-13T12").replace(
        "REQ-20261214-ATS-999/WI-20261214-ATS-999", "REQ-20261213-ATS-998/WI-20261213-ATS-998")
    sys.path[:0] = [str(root / "b1"), str(BACKUP)]
    scope = dict(__name__="wi048_final", __file__=str(path), OUT=root)
    exec(compile(source, str(path), "exec"), scope)
    job = scope["job"]
    check(Path(job.__file__).parent == root / "b1", "B1_ORIGIN")
    case = scope["FinalTests"]()
    try:
        case.setUp()
        f = case.entry()
        result = job.run_once(f.pin)
        case.assertEqual(result, dict(status="REVIEW_REQUIRED", original=14,
                                      added=1, restore_verified=False))
        with case.assertRaises(FileExistsError):
            job.run_once(f.pin)
        case.assertEqual(f.runner.calls.count("backup"), 1)
        for name in ("storage-baseline.json", "b1-pins.json"):
            with (root / name).open("xb") as stream:
                stream.write((f.folder / name).read_bytes())
    finally:
        check(case.doCleanups(), "B1_CLEANUP")


def signer_stage(root, index):
    sys.path.insert(0, str(SIGNER))
    import b2_witness as signer

    check(Path(signer.__file__).parent == SIGNER and Path(signer.observer.__file__).parent == SIGNER,
          "SIGNER_ORIGIN")
    base = root / "independent"
    with patch.multiple(signer, ROOT=base, MACHINE=base / "source", OPENSSL=OPENSSL), \
            patch.object(signer, "checked_path", lambda p, **kw: p), \
            patch.object(signer.time, "time", return_value=START + index * 86400 - 540):
        signer.issue()


def worker_fixture(root):
    """Adapt WI036/WI041 test inputs only. No archive source is rewritten."""
    prior = runpy.run_path(str(HARNESS))
    fixture = prior["local_fixture"]()
    source = fixture.adapted_test()
    baseline = json.loads((root / "storage-baseline.json").read_bytes())
    pins = json.loads((root / "b1-pins.json").read_bytes())
    source = fixture.builder.replace_block(
        source, '            b1 = json.loads((capsule.parent / "b1.json")', "            config = fixture()[0]",
        '''            b1 = b1_baseline["b1"]
            self.assertEqual(set(ids), set(b1_baseline["original_snapshots"][:-1]))
            self.assertEqual(write("storage-baseline.json", b1_baseline),
                             sha((root / "storage-baseline.json").read_bytes()))
''')
    for old, new in {
        "    import test_daily_attached": "    test_daily_attached = attached()",
        "B2_SEVEN_DAILY_CAPTURES": "B2_SEVEN_EVENING_CAPTURES",
        "2026-12-19T03:30:00": "2026-12-19T23:30:00",
        "2026-12-13T03:01:00": "2026-12-13T23:01:00",
        "2026-12-19 03:00:00": "2026-12-19 23:00:00",
        "REQ-20261212-ATS-999/WI-20261212-ATS-999": REF,
        "2026-12-12T23:00:00": "2026-12-13T20:00:00",
        '"2026-12-12T22:00:00+09:00"': 'b1_pins["historical_observed_at"]',
        'witness = write("witness.pem", {"synthetic": True})':
            '''(com / "witness.pem").write_bytes((source_root / "witness.pem").read_bytes())
            witness = digest((com / "witness.pem").read_bytes())''',
        'openssl_sha256="3"*64': 'openssl_sha256=openssl_pin',
        'mock(obs, "verify_erasure", lambda c: "4" * 64)':
            '''mock(obs, "BASE", source_root)
            mock(obs, "OPENSSL", openssl_exe)
            mock(obs, "subprocess", crypto_only)
            mock(obs, "database_reader", lambda c: lambda sql: "1\\t" + obs.ledger_head(obs.HEADER)[0] + "\\t1\\t0\\t0")''',
        'erasure_sha256="4"*64': 'erasure_sha256=obs.verify_erasure(c)',
        '    unittest.main(defaultTest="Integrated", verbosity=2)': "",
    }.items():
        source = fixture.builder.once(source, old, new)
    counts = []

    def crypto(argv, **kw):
        check(argv[:3] == [str(OPENSSL), "pkeyutl", "-verify"], "VERIFY_ONLY")
        with patch.object(subprocess, "Popen", POPEN):
            reply = subprocess.run(argv, **kw, creationflags=subprocess.CREATE_NO_WINDOW)
        counts.append(reply.returncode)
        return reply

    harness = fixture.NATIVE / "test_b2_job.py"
    scope = fixture.__dict__
    scope.update(__name__="__main__", __file__=str(harness), attached=prior["attached"],
                 b1_baseline=baseline, b1_pins=pins, root=root, sha=sha, source_root=root / "source",
                 openssl_pin=PINS[OPENSSL], openssl_exe=OPENSSL,
                 crypto_only=SimpleNamespace(run=crypto, DEVNULL=subprocess.DEVNULL))
    with patch.object(sys, "argv", [str(harness), str(root / "capsule")]):
        exec(compile(source, str(harness), "exec"), scope)
    for name in ("b2_job", "b2_checks", "b2_receipt", "b1_cutover", "b2_observe", "backup_protocol",
                 "online_scheduled_dispatch", "live_service_capture", "online_monitor_evidence"):
        check(Path(sys.modules[name].__file__).parent == root / "capsule", "WORKER_ORIGIN")
    return scope["Integrated"](), scope["job"], scope["GateError"], counts, pins


def worker_stage(root, action):
    case, job, error, counts, pins = worker_fixture(root)
    try:
        case.setUp()
        cfg = case.f.config
        case.assertEqual(cfg["b2_baseline"], json.loads((root / "storage-baseline.json").read_bytes()))
        case.assertEqual({k: case.authority[k] for k in pins}, pins)
        ids = list(job.cutover.approved(cfg["b2_baseline"], case.authority, cfg["repository_id"]))
        case.assertEqual(len(set(ids)), 15)
        with case.assertRaises(error):
            job.cutover.approved(cfg["b2_baseline"], dict(case.authority, b1_result_sha256="f"*64),
                                 cfg["repository_id"])
        job.receipt._custody.return_value = (case.spool, KEY)
        if action == "seven":
            for i, day in enumerate(DAYS):
                before = len(counts)
                case.run_day(i)
                case.assertGreater(len(counts) - before, 2)
                case.assertEqual(set(counts), {0})
                state = json.loads(job.outer.state_path(case.f.config).read_bytes())
                packet = json.loads((case.spool / f"{day}.json").read_bytes())["payload"]
                case.assertEqual(packet["sequence"], i + 1)
                case.assertEqual(packet["state"], job.receipt.released_capture(state))
                case.assertFalse(state["last_good"]["restore_verified"])
                case.assertEqual(job.checks.target(case.f.config)["prior_snapshots"], ids)
                ids.append(state["snapshot_id"])
            case.assertEqual(len(set(ids)), 22)
            with case.assertRaises(error):
                case.run_day(7)
        elif action == "reuse":
            case.assertEqual(sys.modules["test_online_capture"].SNAPSHOT, ids[-1])
            peer = case.capture(b"")
            with case.assertRaisesRegex(error, "B2_REUSED_SNAPSHOT"):
                job.execute(*job.commissioned(), "e"*32, time.monotonic())
            case.assertNotIn("RELEASE", peer.actions)
        elif action == "failure":
            with patch.object(sys.modules["test_online_capture"], "SNAPSHOT", sha(b"wi048-new")):
                case.release_mismatch("pending")
            with case.assertRaises(error):
                case.run_day(1)
        elif action == "corrupt":
            with case.assertRaisesRegex(error, "DAILY_COMMAND_openssl"):
                case.run_day(0)
            case.assertEqual(case.f.backend.calls, [])
            case.assertEqual(len(list(case.spool.glob("*.json"))), 0)
        else:
            raise ValueError("SCENARIO")
        destination = root / action
        destination.mkdir()
        for item in case.spool.iterdir():
            check(item.name in {"probe", *(f"{d}.json" for d in DAYS)}, "SPOOL_NAME")
            with (destination / item.name).open("xb") as stream:
                stream.write(item.read_bytes())
        print("VERIFIER_CALLS", len(counts))
    finally:
        check(case.doCleanups(), "WORKER_CLEANUP")


if __name__ == "__main__":
    try:
        root = Path.cwd().resolve()
        check(root.parent == OUT and root.name.startswith("tmp"), "TEMP_SCOPE")
        sys.addaudithook(guard)
        tempfile.tempdir = str(root)
        verify()
        action = sys.argv[1]
        if action == "b1":
            b1_stage(root)
        elif action == "issue":
            index = int(sys.argv[2])
            check(0 <= index < 7, "SIGNER_DATE")
            signer_stage(root, index)
        else:
            worker_stage(root, action)
    except Exception as exc:
        code = str(exc)
        if isinstance(exc, AssertionError) and exc.__context__ is not None:
            code = str(exc.__context__)
        if not code.isidentifier() or not code.isupper():
            code = type(exc).__name__
        trace = " ".join(f"{f.name}:{f.lineno}" for f in traceback.extract_tb(exc.__traceback__))
        raise SystemExit("SYNTHETIC_HOLD " + code + " " + trace) from None
    print("SYNTHETIC_OK")
