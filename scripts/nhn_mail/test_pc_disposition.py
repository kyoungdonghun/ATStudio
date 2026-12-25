"""Synthetic PC15 records and disposable Windows trees only."""
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import pc_candidate as mail
import pc_approval as approval_module
import pc_disposition as disposition
from package_runner import Reservations, SAMPLE
from scripts.validation.sales_pc import pc_database as db, pc_operator as op

MOD = SimpleNamespace(op=op, db=db, mail=mail, approval=approval_module)


def confirm():
    return "DISPOSE PC15 MATCHED"


class DispositionTest(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(op, "private_root", return_value=root))
        self.state = state = op.run_state()
        self.database = database = state / "database"
        self.enterContext(patch.object(db, "location", return_value=database))
        self.enterContext(patch.object(db, "owner"))
        self.quota = root / f"nhn-trial-{SAMPLE.month}.sqlite"
        self.book = Reservations.fixture(self.quota, "TRIAL", SAMPLE)
        self.pristine = self.quota.read_bytes()
        self.assertEqual(self.book.take("TRIAL", db.RELEASE, "2026-12-25"), 2)
        self.consumed = self.quota.read_bytes()
        self.pin = root / "routing-pins/recipient.sha256"
        self.pin.parent.mkdir()
        db.write(self.pin, b"shared")
        self.approval = root / approval_module.APPROVAL
        self.credentials = root / approval_module.CREDENTIALS
        for copy in (self.approval, self.credentials):
            mail.monitor.seal(copy, {"synthetic": copy.name})
        state.mkdir()
        db.write(state / "consumed", b"1")
        db.write(state / "exclusive.lock", b"0")
        db.write(state / "matched", db.MATCH)
        (database / "fixture").mkdir(parents=True)
        db.write(database / "identity", db.RELEASE.encode())
        db.write(database / "review.dpapi", b"synthetic")
        for name in ("receipt", "reserved"):
            db.write(database / "fixture" / name, b"a"*64)
        db.write(database / "closed", db.snapshot(database))
        folder = state / "mail"
        folder.mkdir()
        for name in disposition.MARKERS:
            db.write(folder / name, b"1")
        address = "synthetic.pc15@gmail.com"
        bridge = SimpleNamespace(route="TRIAL", binding="c"*64, trial_pin=op.digest(address))
        approval = mail.Approval("TRIAL", bridge.binding, bridge.trial_pin, "2026-12-25", 2,
                                 db.RELEASE, True, db.RELEASE)
        self.enrollment = SimpleNamespace(day=approval.usage_day, binding=bridge.binding,
                                          recipient_pin=bridge.trial_pin,
                                          ledger_id=f"{self.book.identity.st_dev}:{self.book.identity.st_ino}",
                                          approval_digest=mail.monitor.digest(self.approval.read_bytes()),
                                          credentials_digest=mail.monitor.digest(self.credentials.read_bytes()))
        self.client = client = mail.PcMail(folder, bridge, approval, address, clock=Mock(side_effect=AssertionError))
        self.rows = []
        for kind, x, y in ((1, "a", "b"), (10, "c", "d")):
            entry = dict(**client.identity(), kind=kind, at="2026-12-25 10:20:30", attempt=x*32, grouping=y*32)
            result = dict(status="ACCEPTED", requestId="synthetic", mailSeq=kind, resultCode=0)
            mail.monitor.seal(client.file(kind, "attempt"), entry)
            mail.monitor.seal(client.file(kind, "result"), dict(attempt=entry["attempt"], **result))
            self.rows.append((entry, result))

    def record(self):
        with mail.monitor.locked(self.state):
            disposition.record_match(MOD, self.client, self.rows, self.enrollment, self.book)

    def held(self, callback=confirm):
        with self.assertRaises((RuntimeError, OSError, ValueError, mail.monitor.Hold)):
            disposition.dispose(MOD, callback)
        self.assertEqual(op.status(self.state), "CONSUMED_REVIEW_REQUIRED")
        self.assertTrue(self.database.is_dir())
        self.assertTrue(self.client.file(1, "attempt").is_file())
        self.assertFalse((self.state / "summary").exists())

    def test_explicit_disposition_retains_consumption_only_once(self):
        self.record()
        self.held(lambda: True)
        self.held(lambda: "MATCHED 2")
        with patch.object(approval_module, "datetime", Mock(now=Mock(side_effect=AssertionError))), \
                patch.object(approval_module, "review", side_effect=AssertionError), \
                patch.object(Reservations, "take", side_effect=AssertionError):
            disposition.dispose(MOD, confirm)
        self.assertEqual(op.status(self.state), "MATCHED_LOCAL_CLEANUP_COMPLETE")
        self.assertEqual({p.name for p in self.state.iterdir()}, {"exclusive.lock", "consumed", "summary", "complete"})
        self.assertEqual((self.state / "summary").read_bytes(),
                         b"PC15 NHN TEST STANDARD MONTHLY KRW 9900 x1 MATCHED INBOX x2 LOCAL DISPOSITION")
        self.assertEqual((self.state / "consumed").read_bytes(), b"1")
        self.assertEqual((self.state / "exclusive.lock").read_bytes(), b"0")
        self.assertEqual((self.state / "complete").read_bytes(), b"1")
        self.assertEqual(self.quota.read_bytes(), self.consumed)
        self.assertEqual(self.pin.read_bytes(), b"shared")
        self.assertFalse(self.approval.exists() or self.credentials.exists())
        with self.assertRaises(RuntimeError):
            self.book.take("TRIAL", db.RELEASE, self.enrollment.day)
        with self.assertRaises(RuntimeError):
            op.reserve(self.state, db)
        with self.assertRaises(RuntimeError):
            disposition.dispose(MOD, confirm)

    def test_no_match_without_original_two_unit_claim(self):
        for statement in ("UPDATE allocation SET snapshot='different'",
                          "UPDATE usage SET reserved=0", "UPDATE holds SET event='other'"):
            with self.subTest(statement=statement):
                with closing(sqlite3.connect(self.quota)) as connection, connection:
                    connection.execute(statement)
                with self.assertRaises(RuntimeError):
                    self.record()
                self.assertFalse((self.state / disposition.PROOF).exists())
                self.quota.write_bytes(self.consumed)
        self.quota.unlink()
        with self.assertRaises((OSError, RuntimeError)):
            self.record()
        self.assertFalse(self.quota.exists() or (self.state / disposition.PROOF).exists())

    def test_missing_or_restored_ledger_blocks_confirmation(self):
        self.record()
        self.quota.write_bytes(self.pristine)
        self.held(Mock(side_effect=AssertionError))
        self.quota.unlink()
        self.held(Mock(side_effect=AssertionError))
        self.assertFalse(self.quota.exists() or (self.state / "disposing").exists())

    def test_previous_seal_without_ledger_is_held(self):
        self.record()
        path = self.state / disposition.PROOF
        old = mail.monitor.opened(path)
        old["version"] = "pc15-nhn-v1"
        del old["quota"]
        path.unlink()
        mail.monitor.seal(path, old)
        self.held(Mock(side_effect=AssertionError))
        self.assertEqual(self.quota.read_bytes(), self.consumed)

    def test_identical_ledger_replacement_is_not_original(self):
        self.record()
        self.quota.rename(self.quota.with_suffix(".moved"))
        db.write(self.quota, self.consumed)
        self.held(Mock(side_effect=AssertionError))
        self.assertFalse((self.state / "disposing").exists())

    def test_ledger_change_during_confirmation_keeps_review_evidence(self):
        self.record()

        def change():
            # 같은 파일과 행을 유지하고 실제 장부 바이트만 변경한다.
            with closing(sqlite3.connect(self.quota)) as connection, connection:
                connection.execute("PRAGMA user_version=1")
            return confirm()

        self.held(change)
        self.assertTrue(self.approval.exists() and self.credentials.exists())
        self.assertTrue((self.state / disposition.PROOF).is_file())
        self.assertFalse((self.state / "disposing").exists())

    def test_missing_ledger_during_confirmation_is_not_recreated(self):
        self.record()

        def lose_ledger():
            self.quota.unlink()
            return confirm()

        self.held(lose_ledger)
        self.assertFalse(self.quota.exists() or (self.state / "disposing").exists())

    def test_ledger_loss_during_cleanup_prevents_completion(self):
        self.record()
        cleanup = db.cleanup_database

        def change(database):
            cleanup(database)
            self.quota.unlink()

        with patch.object(db, "cleanup_database", side_effect=change), self.assertRaises((OSError, RuntimeError)):
            disposition.dispose(MOD, confirm)
        self.assertEqual(op.status(self.state), "CONSUMED_REVIEW_REQUIRED")
        for name in ("consumed", "disposing", disposition.PROOF):
            self.assertTrue((self.state / name).is_file())
        self.assertTrue(self.approval.exists() and self.credentials.exists())
        self.assertTrue(self.client.file(1, "attempt").is_file())
        self.assertFalse((self.state / "complete").exists() or (self.state / "summary").exists())

    def test_no_match_for_different_enrollment(self):
        for key in ("day", "binding", "recipient_pin", "ledger_id"):
            with self.subTest(key=key), patch.object(self.enrollment, key, "different"):
                with self.assertRaises(RuntimeError):
                    self.record()
                self.assertFalse((self.state / disposition.PROOF).exists())

    def test_no_match_without_consistent_shutdown(self):
        closed = self.database / "closed"
        original = closed.read_bytes()
        closed.unlink()
        with self.assertRaises(OSError):
            self.record()
        self.assertFalse((self.state / disposition.PROOF).exists())
        db.write(closed, original)
        (self.database / "review.dpapi").write_bytes(b"changed")
        with self.assertRaises(RuntimeError):
            self.record()
        self.assertFalse((self.state / disposition.PROOF).exists())

    def test_unsealed_and_disagreement(self):
        self.held()
        self.rows[1][1]["requestId"] = "other"
        with self.assertRaises(RuntimeError):
            self.record()
        self.assertFalse((self.state / disposition.PROOF).exists())

    def test_unexpected_content(self):
        self.record()
        for path in (self.state / "extra", self.client.root / "receipt.nhn.lookup-1.dpapi",
                     self.database / "fixture/extra"):
            db.write(path, b"unresolved")
            self.held(Mock(side_effect=AssertionError))
            path.unlink()
        (self.quota.parent / "foreign").hardlink_to(self.client.file(1, "attempt"))
        self.held(Mock(side_effect=AssertionError))

    def test_copies_required_before_match_and_after_confirmation(self):
        original = self.approval.read_bytes()
        self.approval.write_bytes(b"replacement")
        with self.assertRaises(RuntimeError):
            self.record()
        self.approval.write_bytes(original)
        self.record()
        self.approval.unlink()
        self.held(Mock(side_effect=AssertionError))
        db.write(self.approval, original)
        def change():
            self.credentials.write_bytes(b"unreviewed")
            return confirm()
        self.held(change)
        self.assertEqual(self.credentials.read_bytes(), b"unreviewed")
        self.assertEqual(self.approval.read_bytes(), original)

    def test_mutation_during_review(self):
        self.record()
        def change():
            self.client.file(10, "result").write_bytes(b"unresolved")
            return confirm()
        self.held(change)

    def test_replaced_snapshot_even_with_new_close_marker(self):
        self.record()
        (self.database / "review.dpapi").write_bytes(b"replacement")
        (self.database / "closed").write_bytes(db.snapshot(self.database))
        self.held(Mock(side_effect=AssertionError))

    def test_missing_or_changed_markers(self):
        self.record()
        for path in (self.state / "matched", self.state / "consumed", self.client.root / "receipt.accepted",
                     self.database / "closed", self.state / disposition.PROOF):
            saved = path.read_bytes()
            path.unlink()
            self.held(Mock(side_effect=AssertionError))
            db.write(path, saved)

    def test_interrupted_cleanup_never_retries(self):
        self.record()
        with patch.object(db, "cleanup_database", side_effect=OSError):
            self.held()
        self.held(Mock(side_effect=AssertionError))
        self.assertTrue((self.state / "disposing").exists())


if __name__ == "__main__":
    main()
