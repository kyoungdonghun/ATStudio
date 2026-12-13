"""WI039. Deliver only synthetic WI036 spool bytes to an isolated WI038 poller."""
from contextlib import ExitStack
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import hmac
from io import BytesIO
import json
from pathlib import Path
import runpy
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

SCRIPT = Path(__file__).resolve()
BACKUP = SCRIPT.parents[1]
BUILD = BACKUP.parents[2] / "build"
WORK = BUILD / "WI-20261212-ATS-039"
OLD = BUILD / "WI-20261212-ATS-031/b2-daily.zip"
ZIP = BUILD / "WI-20261212-ATS-036/b2-daily.zip"
HOST = BUILD / "WI-20261212-ATS-037/host_check.py"
BASE = BACKUP / "b2_rehearsal/host_check.py"
PC = BACKUP / "b2_pc/adapter.py"
PINS = {
    OLD: "4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b",
    ZIP: "4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4",
    BASE: "e3b5ab55978a539dbd0edce137b4a8912a88fc93e16d0fe0fada8b9c62748634",
    HOST: "37f60abf7d6ceb877441816737280d3cc36a9b627abdab355855fe720edb963d",
    PC: "211dbea2b37f4adce3c8eebc0e6594e9f43f7f21a65a4aaa2851f1ad0bfa8804",
    BACKUP / "b2_cutover/test_cutover.py": "1908b43a92f41cbe09e8a9235f1db7685320272bf3f8d097c5551e01e3e4add9",
    BACKUP / "b2_preflight/render.py": "393b6b4319f0b2b91548a509132dd1db29c5875ee4ada780ba8361dbffe8e816",
    BACKUP / "daily_windows.py": "8aa6ac67cc03b1cb2912fc15c602b8ef99e944fc2dac1879c8667d9878784181",
}
FIRST = date(2026, 12, 13)
DAYS = [FIRST + timedelta(days=i) for i in range(7)]
POLICY = "ats-pilot-20261213"
PREFIX = "/.well-known/atstudio-backup-pilot/" + POLICY + "/"
DUE = datetime(2026, 12, 13, 3, 35, tzinfo=timezone(timedelta(hours=9))).timestamp()
TEST_KEY = bytes(range(32))


def verify_pins():
    for path, expected in PINS.items():
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("ARTIFACT_DRIFT " + path.name)


def conflict(raw, encoded, exported="2026-12-13T03:00:03+09:00"):
    payload = dict(json.loads(raw)["payload"], exported_at=exported)
    mac = hmac.digest(TEST_KEY, encoded(payload), "sha256").hex()
    return encoded(dict(payload=payload, mac=mac))


def worker(scenario):
    """Child only. Load the extracted worker first, never the PC's shared modules."""
    root = Path.cwd()
    if root.parent != WORK or not root.name.startswith("tmp"):
        raise ValueError("ISOLATION")
    verify_pins()
    tempfile.tempdir = str(root)
    sys.path.insert(0, str(BACKUP / "b2_cutover"))
    import test_cutover as fixture

    capsule = root / "capsule"
    harness = fixture.NATIVE / "test_b2_job.py"
    scope = dict(__file__=str(harness), __name__="__main__", CutoverCases=fixture.CutoverCases)
    source = fixture.builder.once(fixture.adapted_test(),
                                  '    unittest.main(defaultTest="Integrated", verbosity=2)', "")
    with patch.object(sys, "argv", [str(harness), str(capsule)]):
        exec(compile(source, str(harness), "exec"), scope)
    job, error = scope["job"], scope["GateError"]
    case = scope["Integrated"]()
    for name in ("b2_job", "b2_receipt", "b1_cutover", "b2_observe", "backup_protocol",
                 "status_transfer", "online_capture", "online_monitor_evidence"):
        case.assertEqual(Path(sys.modules[name].__file__).parent, capsule)
    with ExitStack() as cleanup:
        cleanup.callback(case.doCleanups)
        case.setUp()
        job.receipt._custody.return_value = (case.spool, TEST_KEY)
        ids = list(case.f.config["b2_baseline"]["original_snapshots"])
        case.assertEqual(len(set(ids)), 15)
        case.assertEqual(ids[-1], case.f.config["b2_baseline"]["b1"]["state"]["snapshot_id"])
        first = case.spool / (str(FIRST) + ".json")
        if scenario == "seven":
            for i, day in enumerate(DAYS):
                case.run_day(i)
                config = case.f.config
                state = json.loads(job.outer.state_path(config).read_bytes())
                raw = (case.spool / (str(day) + ".json")).read_bytes()
                payload = json.loads(raw)["payload"]
                case.assertEqual(payload["sequence"], i + 1)
                case.assertEqual(payload["state"], job.receipt.released_capture(state))
                case.assertFalse(state["last_good"]["restore_verified"])
                case.assertEqual(job.checks.target(config)["prior_snapshots"], ids)
                case.assertNotIn(state["snapshot_id"], ids)
                case.assertNotIn(config["repository_id"].encode(), raw)
                ids.append(state["snapshot_id"])
            case.assertEqual(len(set(ids)), 22)
            with case.assertRaises(error):
                case.run_day(7)
        elif scenario == "changed":
            case.run_day(0)
            original = first.read_bytes()
            observe = job.observe

            def substituted(*args):
                listing, result = observe(*args)
                listing["snapshots"].remove(ids[0])
                listing["snapshots"].append("f" * 64)
                return listing, result

            with patch.object(job, "observe", substituted), case.assertRaisesRegex(error, "B2_SNAPSHOTS"):
                case.run_day(1)
            case.assertEqual(case.f.backend.calls, [])
            case.assertEqual(first.read_bytes(), original)
            with case.assertRaises(FileExistsError):
                case.run_day(1)
        elif scenario == "conflict":
            case.run_day(0)
            first.write_bytes(conflict(first.read_bytes(), scope["encoded"]))
            with case.assertRaisesRegex(error, "PRIVATE_RECEIPT_CONFLICT"):
                case.run_day(1)
            case.assertEqual(case.f.backend.calls, [])
        elif scenario == "pending":
            case.release_mismatch("pending")
            with case.assertRaises(error):
                case.run_day(1)
        elif scenario == "witness":
            case.test_witness_drift_before_transfer()
            with case.assertRaises(error):
                case.run_day(1)
        elif scenario in ("deadline", "expired"):
            export = job.receipt.export
            stamp = "2026-12-13T03:30:0" + ("0" if scenario == "deadline" else "1") + "+09:00"

            def delayed(*args):
                with patch.object(job.receipt, "utc_now", return_value=stamp):
                    export(*args)

            with patch.object(job.receipt, "export", delayed):
                if scenario == "deadline":
                    case.run_day(0)
                else:
                    with case.assertRaisesRegex(error, "PUBLICATION_WINDOW"):
                        case.run_day(0)
                    case.assertFalse(first.exists())
            if scenario == "expired":
                with case.assertRaises(error):
                    case.run_day(1)
        else:
            raise ValueError("UNKNOWN_FIXTURE")
        # Only public synthetic bytes cross this pipe. No keys, claims or private state.
        packets = {p.name: p.read_bytes().hex() for p in case.spool.iterdir()}
    print(json.dumps(packets))


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        verify_pins()
        sys.path.insert(0, str(BACKUP))
        from b2_cutover import test_cutover as fixture
        from b2_pc import adapter
        from backup_protocol import GateError, encoded
        cls.pc, cls.error, cls.encode = adapter, GateError, staticmethod(encoded)
        cls.cache = {}
        WORK.mkdir(exist_ok=True)
        fixture.builder.checked(WORK, directory=True)
        temp = tempfile.TemporaryDirectory(dir=WORK)
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        with patch.object(tempfile, "tempdir", str(cls.root)):
            (cls.root / "b1.json").write_bytes(json.dumps(fixture.one_off()).encode())
        blob = ZIP.read_bytes()
        if fixture.builder.package() != blob:
            raise ValueError("WI036_REBUILD")
        with ZipFile(BytesIO(blob)) as archive:
            archive.extractall(cls.root / "capsule")

    def setUp(self):
        for api in ("socket.socket", "daily_windows.enrollment", "daily_windows.prepare_message"):
            guard = self.enterContext(patch(api, side_effect=AssertionError("EXTERNAL_EFFECT")))
            self.addCleanup(guard.assert_not_called)
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.files, self.calls = {}, []
        self.monitor = self.reopen()

    def reopen(self):
        def read(path):
            self.calls.append(path)
            if path not in self.files:
                return 404, b""
            return 200, self.files[path]

        return self.pc.Monitor(FIRST, self.pc.Enrollment(POLICY, TEST_KEY), self.db, read)

    def receive(self, scenario="seven"):
        if scenario not in self.cache:
            result = subprocess.run([sys.executable, "-I", "-B", "-S", str(SCRIPT), "--worker", scenario],
                                    cwd=self.root, capture_output=True, timeout=75, stdin=subprocess.DEVNULL)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
            self.cache[scenario] = {PREFIX + k: bytes.fromhex(v)
                                    for k, v in json.loads(result.stdout).items()}
        self.files.update(self.cache[scenario])
        self.assertEqual(self.files[PREFIX + "probe"], b"ATSMON2 ats-pilot-20261213\n")

    def test_source_archive_and_preflight(self):
        self.assertEqual(Path(self.pc.__file__), PC)
        for name in ("daily_windows", "daily_receipt", "backup_protocol", "status_transfer",
                     "online_monitor_evidence"):
            self.assertEqual(Path(sys.modules[name].__file__).parent, BACKUP)
        self.assertNotIn("b2_job", sys.modules)
        self.assertNotIn("b2_receipt", sys.modules)
        self.assertEqual(ZIP.stat().st_size, 385271)
        with ZipFile(ZIP) as archive:
            self.assertIsNone(archive.testzip())
            files = json.loads(archive.read("custody.json"))
            self.assertEqual(len(files), 22)
            self.assertEqual(archive.namelist(), sorted([*files, "custody.json"]))
            self.assertEqual(files, {p: sha256(archive.read(p)).hexdigest() for p in files})
        with patch("subprocess.Popen", side_effect=AssertionError("LIVE_PROBE")):
            before, after = runpy.run_path(str(BASE)), runpy.run_path(str(HOST))
            render = runpy.run_path(str(BACKUP / "b2_preflight/render.py"))
            self.assertEqual(render["render"](), HOST.read_bytes())
            self.assertEqual(after["REQUIRED"], before["REQUIRED"])
            for probe, good, wrong in ((before, OLD, ZIP), (after, ZIP, OLD)):
                self.assertTrue(probe["check_archive"](good))
                self.assertFalse(probe["check_archive"](wrong))
                self.assertFalse(probe["check_archive"](self.root / "absent.zip"))
            mutated = self.root / "altered.zip"
            mutated.write_bytes(b"!" + ZIP.read_bytes()[1:])
            self.assertFalse(after["check_archive"](mutated))

    def test_seven_emitted_packets_to_pc(self):
        self.receive()
        self.assertEqual(len(self.files), 8)
        for i, day in enumerate(DAYS):
            due = DUE + 86400 * i
            self.assertEqual(self.monitor.poll(due - 1), [])
            self.assertEqual(self.monitor.poll(due), [(str(day), "VERIFIED")])
            path = PREFIX + str(day) + ".json"
            self.assertEqual(self.calls[-2:], [PREFIX + "probe", path])
            self.assertEqual(self.reopen().verify_received(day, self.files[path]), "VERIFIED")
            self.assertEqual(self.monitor.finished(), i == 6)
        self.assertEqual(self.monitor.poll(DUE + 7 * 86400), [])
        self.assertEqual(len(self.calls), 14)
        self.assertFalse(self.monitor.summary()["hold"])

    def test_offline_backlog_and_reconnect(self):
        self.receive()
        due = DUE + 6 * 86400
        self.assertEqual(self.reopen().poll(due), [(str(day), "VERIFIED") for day in DAYS])
        self.assertEqual(len(self.calls), 8)
        self.assertEqual(self.reopen().summary()["verified"], 7)

    def test_file_journal_reopen(self):
        self.receive()
        folder = self.root / "daily-monitor-20261213"
        folder.mkdir()
        path = folder / "monitor.sqlite"
        self.db.close()
        self.db = sqlite3.connect(path)
        self.addCleanup(self.db.close)
        self.assertEqual(self.reopen().poll(DUE), [(str(FIRST), "VERIFIED")])
        self.db.close()
        self.db = sqlite3.connect(path)
        self.addCleanup(self.db.close)
        restarted = self.reopen()
        self.assertEqual(restarted.verify_received(FIRST, self.files[PREFIX + str(FIRST) + ".json"]),
                         "VERIFIED")
        self.assertEqual(restarted.poll(DUE + 6 * 86400),
                         [(str(day), "VERIFIED") for day in DAYS[1:]])
        self.assertFalse(restarted.summary()["hold"])

    def test_invalid_signature_preserves_unclaimed_slot(self):
        self.receive()
        path = PREFIX + str(FIRST) + ".json"
        raw = self.files[path]
        self.files[path] = self.encode(dict(json.loads(raw), mac="0" * 64))
        self.assertEqual(self.monitor.poll(DUE), [(str(FIRST), "INVALID_RECEIPT")])
        self.assertEqual(self.db.execute("SELECT count(*) FROM receipts").fetchone(), (0,))
        self.files[path] = raw
        self.assertEqual(self.reopen().poll(DUE + 3599), [])
        self.assertEqual(self.reopen().poll(DUE + 3600), [(str(FIRST), "VERIFIED")])
        self.assertEqual(self.monitor.summary()["alerts"],
                         [(str(FIRST), "LOCAL_ONLY", "INVALID_RECEIPT")])

    def test_missing_day_exhausts_without_implicit_success(self):
        self.receive()
        self.files.pop(PREFIX + str(DAYS[2]) + ".json")
        due = DUE + 6 * 86400
        self.assertEqual(self.monitor.poll(due)[2], (str(DAYS[2]), "MISSING_RECEIPT"))
        for n in range(1, 8):
            self.assertEqual(self.reopen().poll(due + n * 3600), [(str(DAYS[2]), "MISSING_RECEIPT")])
        self.assertEqual(self.reopen().poll(due + 8 * 3600), [])
        report = self.monitor.summary()
        self.assertEqual((report["verified"], report["finished"], report["hold"]), (6, True, True))
        self.assertEqual(report["alerts"], [(str(DAYS[2]), "LOCAL_ONLY", "MISSING_RECEIPT")])

    def test_private_seal_and_pc_reject_same_signed_conflict(self):
        self.receive()
        self.assertEqual(self.monitor.poll(DUE), [(str(FIRST), "VERIFIED")])
        path = PREFIX + str(FIRST) + ".json"
        original = self.files[path]
        self.files.clear()
        self.receive("conflict")
        self.assertEqual(self.files[path], conflict(original, self.encode))
        with self.assertRaisesRegex(self.error, "B2_RECEIPT_CONFLICT"):
            self.reopen().verify_received(FIRST, self.files[path])
        self.assertEqual(self.reopen().verify_received(FIRST, original), "VERIFIED")

    def test_changed_history_consumes_day_without_publication(self):
        self.receive("changed")
        self.assertEqual(self.monitor.poll(DUE + 86400),
                         [(str(FIRST), "VERIFIED"), (str(DAYS[1]), "MISSING_RECEIPT")])
        self.assertTrue(self.monitor.summary()["hold"])

    def test_unreleased_continuity_is_signed_failure(self):
        self.receive("pending")
        self.assertEqual(self.monitor.poll(DUE), [(str(FIRST), "BACKUP_FAILED")])
        self.assertEqual(self.reopen().poll(DUE + 3600), [])
        self.assertTrue(self.monitor.summary()["hold"])

    def test_witness_drift_blocks_transfer(self):
        self.receive("witness")
        self.assertEqual(self.monitor.poll(DUE), [(str(FIRST), "BACKUP_FAILED")])
        self.assertEqual(self.monitor.summary()["verified"], 0)

    def test_publish_at_deadline(self):
        self.receive("deadline")
        self.assertEqual(self.monitor.poll(DUE), [(str(FIRST), "VERIFIED")])

    def test_publish_one_second_late(self):
        self.receive("expired")
        self.assertEqual(self.monitor.poll(DUE), [(str(FIRST), "MISSING_RECEIPT")])
        self.receive("deadline")
        path = PREFIX + str(FIRST) + ".json"
        self.files[path] = conflict(self.files[path], self.encode, "2026-12-13T03:30:01+09:00")
        self.assertEqual(self.reopen().poll(DUE + 3600), [(str(FIRST), "INVALID_RECEIPT")])
        self.assertTrue(self.monitor.summary()["hold"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"] and len(sys.argv) == 3:
        worker(sys.argv[2])
    else:
        unittest.main(verbosity=2)
