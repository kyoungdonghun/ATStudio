"""Run the pinned WI041 test suite plus WI047 regression cases in isolation."""

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BUILD_REVIEW = runpy.run_path(str(HERE / "review.py"))
OUTPUT = BUILD_REVIEW["OUT"]
OPENSSL_PIN = "21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b"
TOOL = Path(r"C:\Program Files\Git\usr\bin\openssl.exe")
REF_NEW = "REQ-20261213-ATS-999/WI-20261213-ATS-999"
REF_OLD = "REQ-20261212-ATS-999/WI-20261212-ATS-999"
REJECT = (
    "REQ-20261212-ATS-010/WI-20261212-ATS-047",
    "REQ-20261212-ATS-011/WI-20261213-ATS-999",
    REF_OLD,
    "REQ-20261213-ATS-001/WI-20261212-ATS-999",
    "REQ-20261213-ATS-000/WI-20261213-ATS-999",
    "REQ-20261213-ATS-999/WI-20261213-ATS-000",
    "REQ-20261214-ATS-001/WI-20261213-ATS-001",
    "REQ-20261213-ATS-001/WI-20261214-ATS-001",
    "REQ-20261213-ATS-001/WI-20261232-ATS-001",
    "REQ-20261213-ATS-001/WI-20261213-ATS-００１",
    "unreviewed",
)
REVISION = {
    "b2-daily.zip": "a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a",
    "b2-witness.zip": "8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb",
    "evening_host_check.py": "cf9a5ddd9fd49136ba574e9fd984797e3101e2135974d19977fe5da2cb123459",
}


class ReviewCases:
    """Run inside the extracted worker fixture with synthetic services and real ledgers."""

    def test_reference_and_first_day(self) -> None:
        job = sys.modules["b2_job"]
        error = sys.modules["backup_protocol"].GateError
        self.assertEqual(str(job.checks.authorize(self.authority)), "2026-12-13")
        for ref in REJECT:
            with self.subTest(ref=ref), self.assertRaisesRegex(error, "B2_NEW_DATED_APPROVAL"):
                job.checks.authorize(dict(self.authority, approval_ref=ref))
        with self.assertRaisesRegex(error, "B2_NEW_DATED_APPROVAL"):
            job.checks.authorize(dict(self.authority, issued_at="2026-12-12T23:59:59+09:00"))

    def delayed(self, phase: str, seconds: float, wall: bool = False) -> None:
        job = sys.modules["b2_job"]
        error = sys.modules["backup_protocol"].GateError
        start = 100.0
        elapsed = 0.0
        clock = SimpleNamespace(time=lambda: self.f.now, monotonic=lambda: start + elapsed)
        module, name = {
            "witness": (job.checks, "check_witness"),
            "observe": (self.f.backend, "observe"),
            "claim": (job.outer, "call_capture"),
            "after": (self.f.backend, "capture"),
        }[phase]
        original = getattr(module, name)

        def wait_once(*args: object) -> object:
            nonlocal elapsed
            result = original(*args)
            elapsed = seconds
            if wall:
                self.f.now += seconds
            return result

        with patch.object(job, "time", clock), patch.object(module, name, wait_once):
            if phase == "after" or 0 <= seconds < 60 and not wall:
                job.execute(*job.commissioned(), "a"*32, start)
                self.assertIn("capture", self.f.backend.calls)
                return
            with self.assertRaisesRegex(error, "B2_GRACE|NO_CATCHUP_WINDOW"):
                job.execute(*job.commissioned(), "a"*32, start)
        self.assertNotIn("capture", self.f.backend.calls)
        self.assertTrue((self.base / "inputs/2026-12-13.json").is_file())
        if phase == "witness":
            self.assertEqual(list(self.spool.glob("*.json")), [])
        else:
            self.assertTrue((self.f.ledger_dir / "dispatch.lock").is_dir())
            packet, = self.spool.glob("*.json")
            self.assertIn(b"DISPATCH_FAILED", packet.read_bytes())
        with self.assertRaises((error, FileExistsError)):
            self.run_day(0)
        self.assertNotIn("capture", self.f.backend.calls)

    def test_expired_after_witness(self) -> None:
        self.delayed("witness", 60)

    def test_negative_elapsed(self) -> None:
        self.delayed("witness", -1)

    def test_stalled_wall_after_observation(self) -> None:
        self.delayed("observe", 61)

    def test_slow_admission_record(self) -> None:
        self.delayed("claim", 60)

    def test_wall_after_admission_record(self) -> None:
        self.delayed("claim", 58, wall=True)

    def test_entry_just_before_deadline(self) -> None:
        self.delayed("claim", 59.99)

    def test_capture_may_finish_after_entry_deadline(self) -> None:
        self.delayed("after", 61, wall=True)

    def lock_case(self, fault: str) -> None:
        job = sys.modules["b2_job"]
        error = sys.modules["backup_protocol"].GateError
        acquire = job.outer.operations_lock
        actual = Path(self.f.config["lock_file"])
        guard = self.f.ledger / "operation.guard"
        taken = []
        visited = []

        @contextmanager
        def count(path: Path):
            taken.append(path)
            with acquire(path) as identity:
                yield identity

        def check(stage: str) -> None:
            visited.append(stage)
            self.assertEqual(self.f.locks, {actual, guard})
            with self.assertRaisesRegex(error, "OPERATIONS_BUSY"), acquire(actual):
                self.fail("nested acquisition")
            if fault == stage:
                old = actual.stat()
                actual.rename(actual.with_suffix(".preserved"))
                actual.write_bytes(b"")
                self.assertNotEqual(old.st_ino, actual.stat().st_ino)

        observe, assemble = job.observe, job.inputs.assemble
        publish = job.receipt._publish

        def sample(*args: object) -> tuple:
            self.assertEqual(args[-1], (actual.stat().st_dev, actual.stat().st_ino))
            result = observe(*args)
            check("observe")
            return result

        def bind(*args: object, **kwargs: object) -> dict:
            result = assemble(*args, **kwargs)
            check("assemble")
            if fault == "drift":
                result["online-v2.json"]["target_host"] = "unexpected"
            return result

        def send(path: Path, *args: object) -> None:
            if path.parent == self.spool:
                check("publish")
            publish(path, *args)

        with patch.object(job.outer, "operations_lock", count), patch.object(job, "observe", sample), \
                patch.object(job.inputs, "assemble", bind), patch.object(job.receipt, "_publish", send):
            if fault:
                code = "B2_CONFIG_DRIFT" if fault == "drift" else "OPERATIONS_LOCK_REPLACED"
                with self.assertRaisesRegex(error, code):
                    self.run_day(0)
                self.assertEqual(list(self.spool.glob("*.json")), [])
                self.assertEqual("capture" in self.f.backend.calls, fault == "publish")
            else:
                self.run_day(0)
                self.assertEqual(visited, ["observe", "assemble", "publish"])
                self.assertTrue((self.spool / "2026-12-13.json").is_file())
        self.assertEqual(taken, [guard, actual])
        self.assertFalse(self.f.locks)
        self.assertFalse(job.outer._owners)
        if fault:
            with self.assertRaises((error, FileExistsError)):
                self.run_day(0)
            self.assertNotIn("capture", self.f.backend.calls)

    def test_single_owner(self) -> None:
        self.lock_case("")

    def test_replaced_during_observation(self) -> None:
        self.lock_case("observe")

    def test_replaced_during_assembly(self) -> None:
        self.lock_case("assemble")

    def test_replaced_before_publication(self) -> None:
        self.lock_case("publish")

    def test_only_proofs_may_change(self) -> None:
        self.lock_case("drift")


def harness(cases: type = ReviewCases) -> dict:
    """Keep the WI041 test and its child processes on the WI047 paths and release pins."""
    source = (HERE / "test_evening.py").read_bytes()
    if sha256(source).hexdigest() != "9f0e4939c95303148857ac70a11b16c66e3bfdc04cd7629b488537e81e1ee3d1":
        raise ValueError("HARNESS_DRIFT")
    base = BUILD_REVIEW["original"]()
    count = len(unittest.defaultTestLoader.getTestCaseNames(cases))
    changes = {pin: REVISION[p.name] for p, pin in BUILD_REVIEW["PINS"].items()
               if p.name in REVISION}
    changes.update({
        ' / "build/WI-20261212-ATS-041"': ' / "build/WI-20261212-ATS-047/03"',
        'runpy.run_path(str(HERE / "package.py"))': 'runpy.run_path(str(HERE / "review.py"))',
        'OPENSSL = Path(shutil.which("openssl") or r"C:\\Program Files\\Git\\usr\\bin\\openssl.exe")':
        "OPENSSL = tool",
        'REF = "' + REF_OLD + '"': 'REF = "' + REF_NEW + '"',
        'source = fixture.adapted_test()': 'source = update_fixture(fixture.adapted_test())',
        'class Evening(scope["Integrated"]):': 'class Evening(cases, scope["Integrated"]):',
        'result.testsRun != 29': f'result.testsRun != {29 + count}',
    })

    def update_fixture(body: str) -> str:
        return base.once(body, {REF_OLD: REF_NEW, "2026-12-12T23:00:00": "2026-12-13T01:00:00"})

    code = base.once(source.decode(), changes)
    scope = dict(__name__="wi047", __file__=__file__, tool=TOOL,
                 update_fixture=update_fixture, cases=cases)
    exec(compile(code, __file__, "exec"), scope)
    scope["verify"]()
    return scope


def signing_edges(old: bool) -> None:
    """Exercise actual final signature verification with a disposable synthetic key."""
    archive = BUILD_REVIEW["SIGNER"] if old else OUTPUT / "b2-witness.zip"
    if old:
        BUILD_REVIEW["pinned"](archive)
    sys.path.insert(0, str(archive))
    import b2_witness as signer
    from backup_protocol import GateError, digest, encoded

    test = unittest.TestCase()
    test.assertEqual(Path(signer.observer.__file__).parent, archive)
    start = suite["START"]
    root = Path.cwd()
    key, pub = root / "ed25519.key", root / "witness.pem"
    for args in (["genpkey", "-algorithm", "ED25519", "-out", key],
                 ["pkey", "-in", key, "-pubout", "-out", pub]):
        subprocess.run([TOOL, *args], check=True, capture_output=True, timeout=10)
    (root / "source").write_bytes(b"synthetic")
    raw = signer.observer.HEADER
    (root / "latest.ledger").write_bytes(raw)
    policy = dict(first_day=suite["FIRST"], policy_id=suite["POLICY"], approval_ref=REF_NEW,
                  repository_id="1"*64, machine_sha256="2"*64, initial_sha256=digest(raw),
                  signer_openssl_sha256=OPENSSL_PIN, witness_public_key_sha256=digest(pub.read_bytes()))
    path = root / "policy.json"
    openssl = signer.openssl
    for fault in (["legacy"] if old else ["approval", "late", "rollback", "policy", "valid"]):
        out = root / "out"
        saved = root / "archive"
        out.mkdir()
        saved.mkdir()
        (saved / "initial.ledger").write_bytes(raw)
        now = start - 1

        def final_verify(*args: object) -> bytes:
            nonlocal now
            value = openssl(*args)
            if "-verify" in args:
                if fault in ("legacy", "late"):
                    now = start
                elif fault == "rollback":
                    now -= 1
                elif fault == "policy":
                    path.write_bytes(b"{}")
            return value

        with patch.multiple(signer, ROOT=root, MACHINE=root / "source", OPENSSL=TOOL,
                            checked_path=lambda p, **kw: p, openssl=final_verify,
                            time=SimpleNamespace(time=lambda: now)):
            path.write_bytes(encoded(dict(policy, approval_ref=REJECT[0] if old else REF_NEW)))
            if fault == "approval":
                for ref in REJECT:
                    path.write_bytes(encoded(dict(policy, approval_ref=ref)))
                    with test.assertRaisesRegex(GateError, "B2_NEW_DATED_APPROVAL"):
                        signer.issue()
                test.assertFalse(list(out.iterdir()))
                test.assertEqual(len(list(saved.iterdir())), 1)
            else:
                if fault in ("legacy", "valid"):
                    signer.issue()
                else:
                    code = {"late": "B2_WITNESS_WINDOW", "rollback": "WITNESS_CLOCK",
                            "policy": "WITNESS_CHANGED"}[fault]
                    with test.assertRaisesRegex(GateError, code):
                        signer.issue()
                    now = start - 1
                    path.write_bytes(encoded(policy))
                    with test.assertRaises(FileExistsError):
                        signer.issue()
                test.assertEqual(len(list(out.glob("*.sig"))), 1)
                test.assertEqual(len(list(saved.glob("*.ledger"))), 2)
        out.rename(root / (fault + "-out"))
        saved.rename(root / (fault + "-archive"))
    print("WI041_PLANNING_AND_LATE_ACCEPTED" if old else "WI047_CLOCK_AND_APPROVAL_CHECKED")


class Review(unittest.TestCase):
    def test_signer_edges(self) -> None:
        for action in ("prior", "edges"):
            with tempfile.TemporaryDirectory(dir=OUTPUT) as folder:
                reply = subprocess.run([sys.executable, "-I", "-S", "-B",
                                        str(Path(__file__).resolve()), action],
                                       cwd=folder, timeout=45, capture_output=True, text=True)
                self.assertEqual(reply.returncode, 0, reply.stderr)
                print(reply.stdout.strip())
            self.assertFalse(Path(folder).exists())

    def test_preserve_history(self) -> None:
        for number, directory in ((1, OUTPUT.parent), (2, OUTPUT.parent / "02")):
            files = BUILD_REVIEW["artifacts"](revision=number)
            for name, raw in files.items():
                if (directory / name).exists():
                    self.assertEqual(raw, (directory / name).read_bytes())
            self.assertNotEqual(files["b2-daily.zip"], suite["DAILY"].read_bytes())
        self.assertEqual(BUILD_REVIEW["original"]().artifacts(),
                         {p.name: BUILD_REVIEW["pinned"](p) for p in BUILD_REVIEW["PINS"]
                          if p.name in REVISION})


if __name__ == "__main__":
    if sha256(TOOL.read_bytes()).hexdigest() != OPENSSL_PIN:
        raise SystemExit("OPENSSL_DRIFT")
    suite = harness()
    Tests = suite["Tests"]
    if len(sys.argv) == 2 and sys.argv[1] in ("worker", "sign", "verify", "prior", "edges"):
        if Path.cwd().parent != OUTPUT or not Path.cwd().name.startswith("tmp"):
            raise SystemExit(2)
        if sys.argv[1] in ("prior", "edges"):
            signing_edges(sys.argv[1] == "prior")
        else:
            suite[{"worker": "integrated", "sign": "witness", "verify": "receive"}[sys.argv[1]]]()
    else:
        tempfile.tempdir = str(OUTPUT)
        unittest.main(verbosity=2)
