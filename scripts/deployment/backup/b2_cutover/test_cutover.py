"""Run the original native harness against the in-memory candidate using a real B1 fixture."""
from contextlib import ExitStack
from copy import deepcopy
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
NATIVE = HERE.parent / "b2_native"
TEST_SHA = "6d1de1f4f4f658fab4ec6076cf1645eaddbcace4eab3c6f2ea3e1c62b165f75a"
sys.path.insert(0, str(HERE))
import package as builder


def one_off() -> dict:
    """Use the unchanged one-shot B1 capture and attachment with synthetic OS and DB."""
    sys.path.insert(0, str(HERE.parent))
    import backup_runtime as runtime
    from backup_protocol import digest, encoded, timestamp
    import live_service_capture as live
    import online_capture as online
    import outer_recovery as outer
    from pilot_capture_inputs import stamp
    import test_live_service_capture as services
    import test_online_capture as synthetic
    from test_outer_recovery import RecoveryTests

    with ExitStack() as stack:
        stack.callback(sys.path.pop, 0)
        for api in ("socket.socket", "subprocess.Popen"):
            stack.enter_context(patch(api, side_effect=AssertionError("external effect")))
        f = RecoveryTests()
        stack.callback(f.doCleanups)
        f.setUp()
        config, inner, attachment, auth, proof, _ = services.fixture()
        f.config["online"].update({k: config["online"][k] for k in ("app_uid", "app_gid", "tables")})
        f.config["recovery_gate"]["source_units"] = {
            k: v["unit"] for k, v in attachment["services"].items()}
        jar = f.root / "release_root/app.jar"
        attachment.update(app_jar=str(jar), app_jar_sha256=digest(jar.read_bytes()))
        now = timestamp("2026-12-12T22:45:00+09:00")
        for row in (inner, auth):
            row.update(not_before=stamp(now - 1), not_after=stamp(now + 120))
        proof.update(observed_at=stamp(now), expires_at=stamp(now + 121))
        pins = {str(f.review): digest(f.review.read_bytes())}
        f.inner, f.attachment, f.authority, f.proof, f.pins = inner, attachment, auth, proof, pins
        services.LiveServiceTests.bind(f)
        f.approval = inner
        backend = services.Backend(attachment["services"], inner["run_id"])
        capture, peer, runner = f.capture()
        backend.capture = capture.run
        run = runner.run

        def db(argv: list, cap: int, output: Path | None = None, **kwargs: object) -> object:
            tables = f.config["online"]["tables"]
            if argv[0] == "synthetic-mysql":
                return synthetic.result("".join(t + "\tBASE TABLE\tInnoDB\n" for t in tables).encode())
            if argv[0] == "synthetic-dump":
                f.assertEqual(peer.phase, "FROZEN")
                data = "".join(f"CREATE TABLE \x60{t}\x60 (id bigint);\n" for t in tables).encode()
                runtime.create_bytes(output, data)
                return synthetic.result(data)
            return run(argv, cap, output, **kwargs)

        runner.run = db
        path = live.linux_path
        stack.enter_context(patch.object(live, "linux_path", lambda p: p if p == str(jar) else path(p)))
        stack.enter_context(patch.object(outer, "pins"))
        stack.enter_context(patch.object(online, "validate_online"))
        stack.enter_context(patch.object(online, "utc_now", return_value=stamp(now)))
        stack.enter_context(patch.object(synthetic, "SNAPSHOT", digest(b"one-off-B1")))
        result = live.attach_v2(f.config, inner, attachment, auth, proof, pins, backend, lambda: now)
        entry = f.ledger / ("attempt-" + inner["run_id"])
        claim, actual = outer.validate_complete(entry)
        f.assertEqual(result, actual)
        f.assertEqual(peer.actions, ["FREEZE", "SEAL", "RELEASE"])
        folder = peer.path / "captures" / result["capture_id"]
        state = runtime.read_json(capture.state_path)
        f.assertEqual((folder / "verified-receipt.json").read_bytes(), encoded(state["last_good"]))
        f.assertEqual(capture.state_path.read_bytes(), encoded(state))
        f.assertEqual((entry / "result.json").read_bytes(), encoded(actual))
        evidence = dict(state=state, result=result, claim=claim,
                        release=runtime.read_json(folder / "release.json"))
    f.assertFalse(f.root.exists())
    return evidence


def adapted_test() -> str:
    """Vary only the inputs and synthetic provider in the pinned WI031 integration tests."""
    source = (NATIVE / "test_b2_job.py").read_bytes()
    if builder.sha(source) != TEST_SHA:
        raise ValueError("TEST_FIXTURE_DRIFT")
    code = source.decode().replace("\r\n", "\n")
    code = builder.once(code, "class Integrated(unittest.TestCase):",
                        "class Integrated(CutoverCases, unittest.TestCase):")
    code = builder.once(code,
                        '            write("storage-baseline.json", dict(original_snapshots=ids, prior_snapshot_id=ids[-1]))',
                        '''            b1 = json.loads((capsule.parent / "b1.json").read_bytes())
            tip = b1["state"]["snapshot_id"]
            write("storage-baseline.json", dict(original_snapshots=ids + [tip], prior_snapshot_id=tip, b1=b1))''')
    code = builder.replace_block(
        code, '            identity = dict(version=1, snapshot_id=ids[-1]', "            self.authority =",
        '            predecessor = write("../state/online-state.json", b1["state"])\n')
    code = builder.once(code, 'issued_at="2026-12-12T21:00:00+09:00"',
                        '''issued_at="2026-12-12T23:00:00+09:00",
                        historical_sha256=digest(encoded(sorted(ids))),
                        historical_observed_at="2026-12-12T22:00:00+09:00",
                        b1_result_sha256=digest(encoded(b1["result"]))''')
    code = builder.replace_block(
        code, '                return {}, dict(observed_at=inputs.stamp(f.now)',
        '                    repository_id=c["repository_id"]',
        '''                listing = dict(snapshots=sorted(ids), bytes=12345, objects=99, listing_sha256="a"*64)
                storage = obs.retain(folder, "internal-storage", listing)
                acl = obs.retain(folder, "private-acl", dict(inventory=storage,
                    route=c["b2_cost"]["route_evidence_sha256"], bucket_policy_absent=True,
                    object_samples=2, anonymous_denied=2))
                read = obs.retain(folder, "prior-read", dict(repository=c["repository_id"],
                    snapshot=prior, bytes=2, member_sha256="e"*64))
                return listing, dict(observed_at=inputs.stamp(f.now), evidence=dict(
                    target="1"*64, cost="1"*64, runtime="1"*64, repository_acl=acl, recovery_access=read),
''')
    return code


class CutoverCases:
    """Extra cases are injected into the pinned harness after isolated capsule import."""

    def test_unverified_list_and_unreviewed_ids(self) -> None:
        config = self.f.config
        baseline = config["b2_baseline"]
        ids = baseline["original_snapshots"]
        for invalid in (dict(original_snapshots=ids, prior_snapshot_id=ids[-1]),
                        dict(baseline, completed_snapshots=[]),
                        dict(baseline, prior_snapshot_id=ids[0]),
                        dict(baseline, original_snapshots=ids[:-1]),
                        dict(baseline, original_snapshots=["1"*64] + ids),
                        dict(baseline, original_snapshots=["1"*64] + ids[1:]),
                        dict(baseline, original_snapshots=ids[1:] + [ids[-1]]),
                        dict(baseline, original_snapshots=["aa"] + ids[1:])):
            with self.assertRaises(GateError):
                job.cutover.approved(invalid, self.authority, config["repository_id"])
        (job.COMMISSION / "storage-baseline.json").write_bytes(
            encoded(dict(original_snapshots=ids, prior_snapshot_id=ids[-1])))
        with self.assertRaisesRegex(GateError, "B1_BASELINE"):
            job.material()

    def test_b1_custody_even_if_rehashed(self) -> None:
        config = self.f.config
        for row, change in (("state", dict(stage="HOLD")), ("claim", dict(version=1)),
                            ("claim", dict(online_config_sha256="a"*64)),
                            ("state", dict(version=True)), ("claim", dict(secret="excluded")),
                            ("result", dict(service_identity_unchanged=False)),
                            ("result", dict(restore_verified=0)), ("result", dict(status="HOLD")),
                            ("release", dict(receipt_sha256="b"*64)),
                            ("state", dict(captured_at="2026-12-12T21:00:00+09:00"))):
            with self.subTest(row=row, field=next(iter(change))), self.assertRaises(GateError):
                baseline = deepcopy(config["b2_baseline"])
                b1 = baseline["b1"]
                b1[row].update(change)
                result = b1["result"]
                result.update(claim_sha256=digest(encoded(b1["claim"])),
                              state_sha256=digest(encoded(b1["state"])))
                authority = dict(self.authority, predecessor_sha256=result["state_sha256"],
                                 b1_result_sha256=digest(encoded(result)))
                job.cutover.approved(baseline, authority, config["repository_id"])

    def test_independent_history_and_custody_pins(self) -> None:
        config = self.f.config
        baseline = config["b2_baseline"]
        for override in (dict(predecessor_sha256="1"*64), dict(historical_sha256="1"*64),
                         dict(b1_result_sha256="2"*64), dict(issued_at="2026-12-12T22:30:00+09:00"),
                         dict(historical_observed_at="2026-12-12T22:50:00+09:00")):
            with self.assertRaisesRegex(GateError, "B1_AUTHORITY"):
                job.cutover.approved(baseline, dict(self.authority, **override), config["repository_id"])
        with self.assertRaisesRegex(GateError, "B1_AUTHORITY"):
            job.cutover.approved(baseline, self.authority, "1"*64)

    def test_complete_inventory_at_every_window(self) -> None:
        config = self.f.config
        pinned = config["b2_baseline"]
        old = pinned["original_snapshots"]
        completed = []
        for i in range(7):
            ids = old + completed
            baseline = dict(pinned, completed_snapshots=completed)
            self.assertEqual(obs.inventory(pinned, baseline, sorted(ids)), ids[-1])
            for snaps in (ids[:-1], ids + ["1"*64], ids[1:] + ["1"*64], ids[1:] + [ids[-1]]):
                with self.assertRaises(GateError):
                    obs.inventory(pinned, baseline, snaps)
            self.run_day(i)
            state = json.loads(outer.state_path(config).read_bytes())
            public = sorted(self.spool.glob("*.json"))[-1].read_bytes()
            secret = job.receipt._custody.return_value[1]
            payload = job.receipt.verify_artifact(public, secret, self.f.policy["policy_id"],
                                                  job.receipt.TARGET, self.f.now)
            self.assertEqual(payload["state"], job.receipt.released_capture(state))
            self.assertEqual(payload["sequence"], i + 1)
            self.assertNotIn(config["repository_id"].encode(), public)
            self.assertNotIn(old[-1].encode(), public)
            target = checks.target(self.f.config)
            self.assertEqual(target["prior_snapshots"], ids)
            with self.assertRaises(GateError):
                checks.check_new_snapshot(self.f.config, old[-1])
            for invalid in (ids[:-1], ids + ["a"*64], ids[:-1] + ["2"*64]):
                with self.assertRaises(GateError):
                    job.cutover.check_attempt(config, dict(target, prior_snapshots=invalid), "1"*64)
            completed.append(state["snapshot_id"])
        self.assertEqual(len(set(old + completed)), 22)
        with self.assertRaises(GateError):
            obs.inventory(pinned, dict(pinned, completed_snapshots=completed), old + completed)

    def test_seed_and_observation_race(self) -> None:
        path = outer.state_path(self.f.config)
        raw = path.read_bytes()
        path.write_bytes(raw + b"\n")
        with self.assertRaisesRegex(GateError, "TIP_CHANGED"):
            self.run_day(0)
        self.assertEqual(list((self.base / "inputs").iterdir()), [])
        path.write_bytes(raw)
        observe = job.observe

        def changed(*args: object) -> tuple:
            value = observe(*args)
            path.write_bytes(raw + b"\n")
            return value

        with patch.object(job, "observe", changed), self.assertRaisesRegex(GateError, "TIP_CHANGED"):
            self.run_day(0)
        self.assertEqual(self.f.backend.calls, [])
        self.assertEqual(len(list((self.base / "inputs").glob("*.json"))), 1)

    def test_storage_evidence_replay(self) -> None:
        self.run_day(0)
        directory = self.base / "inputs" / ("%032x" % 1)
        state = outer.state_path(self.f.config)
        public, = self.spool.glob("*.json")
        seal, = state.parent.glob("*.seal")
        for path in (public, seal, state, seal.with_suffix(".json")):
            raw = path.read_bytes()
            path.write_bytes(b"{}")
            with self.assertRaises(GateError):
                self.run_day(1)
            path.write_bytes(raw)
        for label in ("private-acl", "prior-read", "internal-storage"):
            path, = directory.glob(label + "-*.json")
            raw = path.read_bytes()
            path.write_bytes(b"{}")
            with self.assertRaisesRegex(GateError, "B2_STORAGE_EVIDENCE"):
                self.run_day(1)
            path.write_bytes(raw)
        self.run_day(1)
        self.assertEqual(len(list(self.spool.glob("*.json"))), 2)

    def test_new_approval_required(self) -> None:
        for ref in ("REQ-20261212-ATS-008/WI-20261212-ATS-999",
                    "REQ-20261212-ATS-999/WI-20261212-ATS-036"):
            with self.assertRaisesRegex(GateError, "B2_NEW_DATED_APPROVAL"):
                checks.authorize(dict(self.authority, approval_ref=ref))

    def test_failed_first_capture_has_no_new_good_point(self) -> None:
        path = outer.state_path(self.f.config)
        prior = path.read_bytes()
        original = self.f.setup_day

        def failed(index: int) -> None:
            original(index)
            self.f.backend.observe_error_at = 1

        with patch.object(self.f, "setup_day", failed), self.assertRaises(OSError):
            self.run_day(0)
        self.assertEqual(path.read_bytes(), prior)
        packet, = self.spool.glob("*.json")
        payload = job.receipt.verify_artifact(
            packet.read_bytes(), job.receipt._custody.return_value[1], self.f.policy["policy_id"],
            job.receipt.TARGET, self.f.now)
        self.assertEqual(payload["dispatch_code"], "DISPATCH_FAILED")
        self.assertNotIn("last_good", payload["state"])
        with self.assertRaises(GateError):
            self.run_day(1)


class PackageTests(unittest.TestCase):
    def test_candidate(self) -> None:
        raw = builder.package()
        self.assertEqual(builder.package(), raw)
        if builder.OUTPUT.exists():
            self.assertEqual(builder.OUTPUT.read_bytes(), raw)
        with tempfile.TemporaryDirectory(dir=builder.OUTPUT.parent) as temp:
            root = Path(temp)
            (root / "b1.json").write_bytes(json.dumps(one_off()).encode())
            capsule = root / "capsule"
            with ZipFile(BytesIO(raw)) as archive, ZipFile(builder.SOURCE) as old:
                self.assertIsNone(archive.testzip())
                self.assertEqual({name for name in archive.namelist()
                                  if name not in old.namelist() or old.read(name) != archive.read(name)},
                                 {"b1_cutover.py", "b2_job.py", "b2_observe.py", "b2_receipt.py",
                                  "b2_checks.py", "custody.json"})
                self.assertEqual(len(archive.namelist()), 23)
                archive.extractall(capsule)
            pins = json.loads((capsule / "custody.json").read_bytes())
            self.assertEqual(pins, {p.name: builder.sha(p.read_bytes()) for p in capsule.glob("*.py")})
            env = dict(os.environ, TMP=temp, TEMP=temp, TMPDIR=temp)
            for name in pins:
                child = subprocess.run([sys.executable, "-I", "-B", "-S", str(capsule / name), "--execute"],
                                       cwd=temp, env=env, capture_output=True, timeout=10)
                self.assertEqual((child.returncode, child.stderr), (2, b""))
            child = subprocess.run([sys.executable, "-I", "-B", "-S", str(Path(__file__).resolve()),
                                    str(capsule)], cwd=temp, env=env, timeout=100,
                                   capture_output=True, text=True)
            self.assertEqual(child.returncode, 0, child.stderr)
            self.assertIn("Ran 28 tests", child.stderr)
            self.assertNotIn("skipped", child.stderr)
            print(child.stderr)
            self.assertEqual({p.name for p in root.iterdir()}, {"b1.json", "capsule"})
        self.assertFalse(root.exists())

    def test_collision_and_wrong_pin(self) -> None:
        with patch.object(builder, "ORIGINAL", "f"*64), self.assertRaisesRegex(ValueError, "WI031_ARCHIVE"):
            builder.package()
        with patch.object(builder, "ORIGINAL_CUSTODY", "e"*64), self.assertRaisesRegex(ValueError, "WI031_CUSTODY"):
            builder.package()
        with tempfile.TemporaryDirectory(dir=builder.OUTPUT.parent) as temp:
            other = Path(temp) / "test.zip"
            other.write_bytes(b"preserve")
            with patch.object(builder, "OUTPUT", other), self.assertRaisesRegex(ValueError, "OUTPUT_COLLISION"):
                builder.main()
            self.assertEqual(other.read_bytes(), b"preserve")


if __name__ == "__main__":
    if len(sys.argv) == 2 and Path(sys.argv[1]).name == "capsule":
        harness = NATIVE / "test_b2_job.py"
        __file__ = str(harness)
        exec(compile(adapted_test(), str(harness), "exec"))
    else:
        builder.OUTPUT.parent.mkdir(exist_ok=True)
        builder.checked(builder.OUTPUT.parent, directory=True)
        tempfile.tempdir = str(builder.OUTPUT.parent)
        unittest.main(verbosity=2)
