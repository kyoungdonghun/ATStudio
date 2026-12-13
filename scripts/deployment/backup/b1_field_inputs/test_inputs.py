"""Isolated fixtures for the WI037 operator module, using the original WI045 policy."""
from contextlib import nullcontext
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
OUT = BUILD / "WI-20261213-ATS-037"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE))
import inputs as m
from inputs import sha, encoded, Hold

TEMP = tempfile.TemporaryDirectory(dir=OUT)
unittest.addModuleCleanup(TEMP.cleanup)
ARCHIVE = BUILD / "WI-20261212-ATS-045" / "b1-final.zip"
if sha(ARCHIVE.read_bytes()) != "c27c4d2a90c55b4618f60484d16116e59db8569020cedbdc4fae6276e09d428d":
    raise ValueError("ZIP_DRIFT")
with ZipFile(ARCHIVE) as z:
    z.extractall(TEMP.name)
sys.path.insert(0, TEMP.name)
import final_job as job
from backup_protocol import GateError

NOW = job.timestamp("2026-12-15T10:00:00+09:00")
IDS = sorted(sha(encoded(i)) for i in range(14))
REPO = sha(b"fictional")


def stamp(delta: int) -> str:
    return datetime.fromtimestamp(NOW + delta, timezone.utc).isoformat()


def released(run: str, snapshot: str, pin: str, delta: int) -> dict:
    state = dict(version=1, run_id=run, capture_id=str(uuid.UUID(run)), snapshot_id=snapshot,
                 manifest_sha256="a"*64, dump_sha256="b"*64, captured_at=stamp(delta))
    good = dict(state, protocol="ats-online-v1", status="VERIFIED", restore_verified=False,
                helpers_ended=True, inventory_verified=True, content_verified=True,
                verified_at=stamp(delta + 1), repository_id=REPO, content_manifest_sha256="c"*64)
    return dict(state, stage="COMPLETE", updated_at=stamp(delta + 2), config_sha256=pin,
                last_good=good, receipt_sha256=sha(encoded(good)))


class Checks(unittest.TestCase):
    def setUp(self) -> None:
        self.enterContext(patch("socket.socket", side_effect=AssertionError("network")))
        self.enterContext(patch("subprocess.Popen", side_effect=AssertionError("process")))
        self.enterContext(patch.object(m.time, "time", return_value=NOW))
        self.enterContext(patch.object(m, "trusted", side_effect=lambda path: path))
        self.enterContext(patch.object(job.rt, "checked_path", side_effect=lambda path, **kw: path))
        self.enterContext(patch.object(job, "sync_dir"))
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=OUT)))
        for module, name, folder in ((job, "EXTERNAL", "external"), (job, "BASE", "final"),
                                     (m, "BASE", "history"), (m, "SPOOL", "spool"),
                                     (m, "BOX", "box"), (m, "REF", "ref")):
            self.enterContext(patch.object(module, name, self.root / folder))
        m.REF.write_bytes(b"baseline")
        self.config = dict(repository_id=REPO, state_dir=str(self.root / "state"),
                           lock_file="lock", online=dict(bridge_dir=str(m.BOX)))
        self.old = released("2"*32, IDS[-1], "a"*64, -1200)
        self.pins = {k: sha(k.encode()) for k in job.policy.PINS - {"repository_id", "terms_sha256"}}
        self.pins.update(repository_sha256=sha(REPO.encode()), config_sha256=sha(encoded(self.config)),
                         baseline_sha256=sha(m.REF.read_bytes()), historical_sha256=sha(encoded(IDS)),
                         prior_state_sha256=sha(encoded(self.old)))
        self.a = dict(self.pins, **dict.fromkeys(job.policy.ASSENTS, True),
                      approval_ref=m.SCOPE, issued_at=stamp(-30), not_before=stamp(-10),
                      not_after=stamp(1790), operation="B1_FINAL_ONCE", run_id="1"*32,
                      attempts=1, estimate_krw=1, terms_sha256=sha(b"fictional"))
        self.payload = dict(authority=self.a, terms="fictional")
        self.enterContext(patch.object(job, "prepare_config", return_value=self.config))
        self.raw = self.enterContext(patch.object(job.outer, "raw_state",
                                                  return_value=encoded(self.old)))
        self.enterContext(patch.object(job.outer, "gate", return_value=nullcontext(object())))
        self.tip = self.enterContext(patch.object(job, "tip", return_value=dict(
            record_sha256=self.pins["prior_result_sha256"],
            state_sha256=self.pins["prior_state_sha256"])))

    def run_step(self, mode: str) -> dict:
        return m.control(job, mode, self.payload, self.pins, self.config, IDS)

    def test_preconditions(self) -> None:
        for override in (dict(freeze_accepted=False), dict(estimate_krw=0), dict(attempts=2),
                         dict(approval_ref=m.SCOPE[:-1] + "7"), dict(not_after=stamp(1709)),
                         dict(repository_sha256="3"*64), dict(boot_sha256="4"*64),
                         dict(terms_sha256="5"*64), dict(repository_id=REPO)):
            with self.subTest(keys=list(override)), patch.dict(self.a, override):
                with self.assertRaises((GateError, Hold)):
                    self.run_step("review")
        self.assertFalse(job.EXTERNAL.exists())

    def test_review_no_effect_exact_digest_and_no_overwrite(self) -> None:
        reply = self.run_step("review")
        self.assertFalse(job.EXTERNAL.exists())
        self.assertNotIn(REPO, str(reply))
        self.payload.update(authority_sha256="0"*64)
        with self.assertRaises(Hold):
            self.run_step("prepare")
        self.payload.update(authority_sha256=reply["authority_sha256"])
        self.assertEqual(self.run_step("prepare")["status"], "PREPARED")
        with self.assertRaises(FileExistsError):
            self.run_step("prepare")

    def test_partial_not_replayed(self) -> None:
        self.payload.update(authority_sha256=self.run_step("review")["authority_sha256"])
        create = job.rt.create_bytes

        def fail(path: Path, raw: bytes) -> None:
            if path.name == "historical.json":
                raise OSError("interrupted")
            create(path, raw)

        with patch.object(job.rt, "create_bytes", side_effect=fail), self.assertRaises(OSError):
            self.run_step("prepare")
        self.assertEqual([p.name for p in job.EXTERNAL.iterdir()], ["terms.md"])
        with self.assertRaises(FileExistsError):
            self.run_step("prepare")

    def test_tip_conflict(self) -> None:
        self.payload.update(authority_sha256=self.run_step("review")["authority_sha256"])
        self.tip.return_value["state_sha256"] = "6"*64
        with self.assertRaises(GateError):
            self.run_step("prepare")
        self.assertFalse(job.EXTERNAL.exists())

    def test_history_digest_and_uniqueness(self) -> None:
        m.BASE.mkdir()
        m.SPOOL.mkdir()
        path = m.BASE / "storage-baseline.json"
        path.write_bytes(encoded(dict(original_snapshots=IDS[:7])))
        pins = []
        for day, sid in enumerate(IDS[7:], 5):
            raw = encoded(dict(payload=dict(state=dict(last_good=dict(snapshot_id=sid)))))
            (m.SPOOL / f"2026-12-{day:02}.json").write_bytes(raw)
            pins.append(sha(raw))
        with patch.object(m, "RECEIPTS", pins):
            self.assertEqual(m.history(), (IDS, IDS[-1]))
            path.write_bytes(encoded(dict(original_snapshots=IDS[1:8])))
            with self.assertRaisesRegex(Hold, "HISTORY"):
                m.history()
            pins[0] = "f"*64
            with self.assertRaisesRegex(Hold, "RECEIPT"):
                m.history()

    def test_probe_privacy_and_grant(self) -> None:
        tables = [f"t{i}" for i in range(43)]
        online = dict(schema="atstudio_prod", tables=tables, mysql_binary=str(m.REF),
                      mysqldump_binary=str(m.REF), mysql_sha256=self.pins["baseline_sha256"],
                      mysqldump_sha256=self.pins["baseline_sha256"])
        rows = "".join(k + "\tBASE TABLE\tInnoDB\n" for k in tables).encode()
        results = [SimpleNamespace(returncode=0, stdout=v) for v in (rows, b"0", b"0", b"")]
        cfg = dict(online=online, mysql_defaults_file="fiction")
        with patch.object(m.subprocess, "run", side_effect=results) as run:
            m.db_probe(cfg)
            for call in run.call_args_list[:3]:
                self.assertIn("START TRANSACTION READ ONLY", call.args[0][-1])
                self.assertTrue(call.args[0][-1].endswith("ROLLBACK"))
            self.assertIn("--no-data", run.call_args.args[0])
        results[2] = SimpleNamespace(returncode=1, stdout=b"private")
        with patch.object(m.subprocess, "run", side_effect=results) as run:
            with self.assertRaisesRegex(Hold, "^JOURNAL_ACCESS$"):
                m.db_probe(cfg)
            self.assertEqual(run.call_count, 3)

    def result(self) -> dict:
        pin = self.run_step("review")["authority_sha256"]
        self.payload.update(authority_sha256=pin)
        self.run_step("prepare")
        a = job.record(job.EXTERNAL / "authority.json")
        self.enterContext(patch.object(m, "idle"))
        self.enterContext(patch.object(m, "services"))
        self.enterContext(patch.object(job.outer, "attempt_custody"))
        self.folder = job.BASE / "attempt"
        self.folder.mkdir(parents=True)
        after = IDS + [sha(b"new")]
        for snapshots in (after, IDS):
            raw = encoded(dict(snapshots=snapshots))
            digest = sha(raw)
            (self.folder / f"internal-storage-{digest}.json").write_bytes(raw)
        cfg = dict(self.config, final_authority=a, final_ids=IDS, final_listing_sha256=digest)
        (self.folder / "online-v2.json").write_bytes(encoded(cfg))
        state = released(a["run_id"], after[-1], sha(encoded(cfg)), 60)
        self.raw.return_value = encoded(state)
        keys = ("owner_sha256", "online_approval_sha256", "attachment_sha256",
                "authority_sha256", "proof_sha256", "pins_sha256")
        identity = dict(device=1, inode=1, mode=0, uid=0, gid=0)
        claim = dict.fromkeys(keys, "a"*64)
        claim.update(version=2, run_id=state["run_id"], predecessor=self.tip.return_value,
                     ledger_identity=identity, guard_identity=identity, lock_identity=identity,
                     online_config_sha256=sha(encoded(cfg)))
        marker = dict(capture_id=state["capture_id"], receipt_sha256=state["receipt_sha256"])
        result = dict(status="COMPLETE", run_id=state["run_id"], capture_id=state["capture_id"],
                      claim_sha256=sha(encoded(claim)), state_sha256=sha(encoded(state)),
                      restore_verified=False, service_identity_unchanged=True)
        ledger = job.outer.ledger(cfg) / ("attempt-" + state["run_id"])
        ledger.mkdir(parents=True)
        (ledger / "claim.json").write_bytes(encoded(claim))
        (ledger / "result.json").write_bytes(encoded(result))
        evidence = dict(state=state, result=result, claim=claim, release=marker)
        baseline, pins = job.policy.bridge(a, IDS, stamp(1), self.old, evidence, after, NOW + 90)
        (self.folder / "storage-baseline.json").write_bytes(encoded(baseline))
        (self.folder / "b1-pins.json").write_bytes(encoded(pins))
        capture = m.BOX / "captures" / state["capture_id"]
        capture.mkdir(parents=True)
        (capture / "verified-receipt.json").write_bytes(encoded(state["last_good"]))
        (capture / "release.json").write_bytes(encoded(marker))
        req = dict(marker, action="RELEASE", version=1, protocol="ats-online-v1",
                   manifest_sha256=state["manifest_sha256"], dump_sha256=state["dump_sha256"],
                   request_id=str(uuid.UUID("3"*32)))
        reply = dict(req, status="RELEASED", request_sha256=sha(encoded(req)))
        for kind in ("claims", "requests", "responses"):
            (m.BOX / kind).mkdir()
            file = m.BOX / kind / (req["request_id"] + ".json")
            file.write_bytes(encoded(reply if kind == "responses" else req))
        self.response = file
        return dict(authority_sha256=pin)

    def test_full_result(self) -> None:
        proof = self.result()
        status = m.verify(job, proof, self.config, IDS)
        self.assertEqual(status["status"], "RELEASE_VERIFIED")
        self.assertFalse(status["restore_verified"])
        self.assertNotIn(REPO, str(status))
        self.response.write_bytes(encoded(dict(json.loads(self.response.read_bytes()),
                                               request_sha256="b"*64)))
        with self.assertRaisesRegex(Hold, "RELEASE_REPLY"):
            m.verify(job, proof, self.config, IDS)

    def test_inventory_substitution(self) -> None:
        proof = self.result()
        extra = encoded(dict(snapshots=IDS[1:] + [sha(b"not-in-original"), sha(b"new")]))
        for path in self.folder.glob("internal-storage-*.json"):
            if len(job.record(path)["snapshots"]) == 15:
                path.unlink()
        (self.folder / f"internal-storage-{sha(extra)}.json").write_bytes(extra)
        with self.assertRaisesRegex(GateError, "FINAL_INVENTORY"):
            m.verify(job, proof, self.config, IDS)

    def test_native_only(self) -> None:
        with patch.object(sys, "platform", "win32"):
            self.assertEqual(m.main("prepare", {}), dict(status="HOLD", reason="NATIVE"))
        with self.assertRaises(Hold):
            m.dispatch("capture", {})

    def test_preview_observes_result_and_rejects_state_drift(self) -> None:
        cfg = dict(self.config, online=dict(self.config["online"], machine_sha256="b"*64,
                                            boot_sha256="c"*64))
        folder = job.outer.ledger(cfg) / ("attempt-" + self.old["run_id"])
        folder.mkdir(parents=True)
        claim = dict(run_id=self.old["run_id"])
        result = dict(status="COMPLETE", run_id=self.old["run_id"],
                      capture_id=self.old["capture_id"], claim_sha256=sha(encoded(claim)),
                      state_sha256=sha(encoded(self.old)), restore_verified=False,
                      service_identity_unchanged=True)
        for name, value in (("result", result), ("claim", claim), ("config", cfg)):
            (folder / (name + ".json")).write_bytes(encoded(value))
        self.enterContext(patch.object(job.outer, "attempt_custody"))
        self.enterContext(patch.object(m, "idle"))
        self.enterContext(patch.object(m, "services"))
        self.enterContext(patch.object(m, "db_probe"))
        self.enterContext(patch.object(m, "source_bounds", return_value={}))
        self.enterContext(patch.object(m, "pilot", return_value=(job, cfg)))
        self.enterContext(patch.object(m, "history", return_value=(IDS, IDS[-1])))
        reply = m.dispatch("preview", {})
        self.assertEqual(reply["pins"]["prior_result_sha256"], sha(encoded(result)))
        self.assertNotIn(REPO, str(reply))
        self.assertFalse(any(sid in str(reply) for sid in IDS))
        self.raw.side_effect = [encoded(self.old), b"{}"]
        with self.assertRaisesRegex(Hold, "STATE_CHANGED"):
            m.dispatch("preview", {})

    def test_idle_does_not_create_missing_lock(self) -> None:
        missing = self.root / "never-created"
        with patch.object(m, "LOCK", missing), patch.object(Path, "read_text", return_value=""):
            with self.assertRaises(FileNotFoundError):
                m.idle(self.config)
        self.assertFalse(missing.exists())

    def test_preparation_time_expires_while_locked(self) -> None:
        self.payload.update(authority_sha256=self.run_step("review")["authority_sha256"])
        with patch.object(m.time, "time", side_effect=[NOW, NOW + 81, NOW + 82]):
            with self.assertRaisesRegex(Hold, "WINDOW"):
                self.run_step("prepare")
        self.assertFalse(job.EXTERNAL.exists())


if __name__ == "__main__":
    unittest.main()
