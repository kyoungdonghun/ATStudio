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
import pc_once
from package_runner import Reservations, SAMPLE
from scripts.validation.sales_pc import pc_database as db, pc_operator as op

MOD = SimpleNamespace(op=op, db=db, mail=mail, approval=approval_module, once=pc_once)


def confirm():
    return "DISPOSE PC15 MATCHED"


class DispositionFixture(TestCase):
    once = False

    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(op, "private_root", return_value=root))
        self.state = state = op.run_state()
        self.database = database = state / "database"
        self.enterContext(patch.object(db, "location", return_value=database))
        self.enterContext(patch.object(db, "owner"))
        state.mkdir()
        self.setup_claim(root)
        self.setup_records(state, database)

    def setup_claim(self, root):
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
        self.scope = dict(ledger_id=f"{self.book.identity.st_dev}:{self.book.identity.st_ino}",
                          approval_digest=mail.monitor.digest(self.approval.read_bytes()),
                          credentials_digest=mail.monitor.digest(self.credentials.read_bytes()))

    def setup_records(self, state, database):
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
                                          recipient_pin=bridge.trial_pin, **self.scope)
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
            disposition.dispose(MOD, callback, once=self.once)
        self.assertEqual(op.status(self.state), "CONSUMED_REVIEW_REQUIRED")
        self.assertTrue(self.database.is_dir())
        self.assertTrue(self.client.file(1, "attempt").is_file())
        self.assertFalse((self.state / "summary").exists())

    def held_after_database_removal(self, changed):
        self.record()
        cleanup = db.cleanup_database

        def change(database):
            cleanup(database)
            changed.write_bytes(b"changed")

        with patch.object(db, "cleanup_database", side_effect=change), \
                self.assertRaises((RuntimeError, OSError, mail.monitor.Hold)):
            disposition.dispose(MOD, confirm, once=self.once)
        self.assertFalse(self.database.exists())
        self.assertEqual(changed.read_bytes(), b"changed")
        self.assertEqual({p.name for p in self.client.root.iterdir()}, disposition.MARKERS | disposition.RECORDS)
        for name in ("consumed", "disposing", "matched", disposition.PROOF):
            self.assertTrue((self.state / name).is_file())
        self.assertFalse((self.state / "summary").exists() or (self.state / "complete").exists())
        self.assertEqual(op.status(self.state), "CONSUMED_REVIEW_REQUIRED")
        if self.once:
            self.assertEqual(self.book.path.read_bytes(), self.claim)
        else:
            self.assertEqual(self.quota.read_bytes(), self.consumed)
            self.assertTrue(self.approval.exists() and self.credentials.exists())


class OnceDispositionTest(DispositionFixture):
    once = True

    def setup_claim(self, root):
        self.scope = dict(once=True, reviewed="e"*64, client_pin="a"*64, secret_pin="b"*64)

    def setUp(self):
        super().setUp()
        self.book = pc_once.Claim(MOD, SimpleNamespace(**vars(self.enrollment)))
        with patch.object(pc_once, "today", return_value=self.enrollment.day):
            self.assertEqual(self.book.take("TRIAL", db.RELEASE, self.enrollment.day), 2)
        self.claim = self.book.path.read_bytes()

    def test_explicit_once_disposition_preserves_original_claim(self):
        self.record()
        with self.assertRaises(RuntimeError):
            disposition.dispose(MOD, Mock(side_effect=AssertionError))
        self.held(lambda: "MATCHED 2")
        with patch.object(pc_once, "today", side_effect=AssertionError), \
                patch.object(disposition, "retained_book", side_effect=AssertionError):
            disposition.dispose(MOD, confirm, once=True)
        self.assertEqual(op.status(self.state), "MATCHED_LOCAL_CLEANUP_COMPLETE")
        self.assertEqual({p.name for p in self.state.iterdir()},
                         {"exclusive.lock", "consumed", "summary", "complete", pc_once.FILE})
        self.assertEqual(self.book.path.read_bytes(), self.claim)
        self.assertEqual(self.book.snapshot()["units"], 2)
        self.assertEqual(mail.monitor.opened(self.book.path),
                         dict(day=self.enrollment.day, release=db.RELEASE, units=2,
                              reviewed=self.enrollment.reviewed))
        self.assertEqual(list(self.state.parent.iterdir()), [self.state])
        with self.assertRaises(RuntimeError):
            disposition.dispose(MOD, confirm, once=True)

    def test_wrong_enrollment_or_replaced_original_before_seal(self):
        for key in pc_once.PINS:
            with self.subTest(key=key), patch.object(self.enrollment, key, "0"*64):
                with self.assertRaises(RuntimeError):
                    self.record()
        self.book.path.rename(self.state.parent / "saved")
        db.write(self.book.path, self.claim)
        with self.assertRaises(RuntimeError):
            self.record()
        self.assertFalse((self.state / disposition.PROOF).exists())

    def test_mixed_legacy_records_hold_before_confirmation(self):
        self.record()
        for name in (approval_module.APPROVAL, approval_module.CREDENTIALS, "nhn-trial-2026-12.sqlite"):
            path = self.state.parent / name
            db.write(path, b"unrelated")
            self.held(Mock(side_effect=AssertionError))
            self.assertEqual(path.read_bytes(), b"unrelated")
            path.unlink()

    def test_wrong_units_or_missing_claim_never_recreated(self):
        self.record()
        data = mail.monitor.opened(self.book.path)
        self.book.path.unlink()
        self.held(Mock(side_effect=AssertionError))
        self.assertFalse(self.book.path.exists())
        mail.monitor.seal(self.book.path, dict(data, units=1))
        self.held(Mock(side_effect=AssertionError))

    def test_replacement_during_confirmation_keeps_evidence(self):
        self.record()

        def replace():
            self.book.path.rename(self.state.parent / "saved")
            db.write(self.book.path, self.claim)
            return confirm()

        self.held(replace)
        self.assertFalse((self.state / "disposing").exists())

    def test_resealed_comparison_during_confirmation_keeps_database(self):
        self.record()
        path = self.state / disposition.PROOF
        original = path.read_bytes()

        def reseal():
            data = mail.monitor.opened(path)
            path.unlink()
            mail.monitor.seal(path, data)
            self.assertNotEqual(path.read_bytes(), original)
            return confirm()

        self.held(reseal)
        self.assertFalse((self.state / "disposing").exists())
        self.assertEqual(self.book.path.read_bytes(), self.claim)

    def test_unknown_receipt_is_never_sealed_or_disposed(self):
        entry, result = self.rows[1]
        result.clear()
        result["status"] = "UNKNOWN"
        path = self.client.file(10, "result")
        path.unlink()
        mail.monitor.seal(path, dict(attempt=entry["attempt"], **result))
        with self.assertRaises(RuntimeError):
            self.record()
        self.assertFalse((self.state / disposition.PROOF).exists())
        self.held(Mock(side_effect=AssertionError))
        self.assertEqual(mail.monitor.opened(path)["status"], "UNKNOWN")
        self.assertEqual(self.book.path.read_bytes(), self.claim)

    def test_partial_cleanup_holds_without_retry(self):
        self.record()
        with patch.object(db, "cleanup_database", side_effect=OSError):
            self.held()
        self.held(Mock(side_effect=AssertionError))
        self.assertEqual(self.book.path.read_bytes(), self.claim)

    def test_changed_comparison_after_database_removal_preserves_mail(self):
        self.held_after_database_removal(self.state / disposition.PROOF)

    def test_changed_match_after_database_removal_preserves_mail(self):
        self.held_after_database_removal(self.state / "matched")

    def test_changed_progress_after_database_removal_preserves_mail(self):
        self.held_after_database_removal(self.state / "disposing")

    def test_mail_disagreement_after_database_removal_preserves_all_records(self):
        self.held_after_database_removal(self.client.file(1, "result"))

    def test_changed_comparison_during_mail_removal_stays_on_hold(self):
        self.record()
        remove = Path.rmdir

        def change(path):
            remove(path)
            if path == self.client.root:
                (self.state / "matched").write_bytes(b"changed")

        with patch.object(Path, "rmdir", change), self.assertRaises(RuntimeError):
            disposition.dispose(MOD, confirm, once=True)
        self.assertFalse(self.database.exists() or self.client.root.exists())
        self.assertEqual((self.state / "matched").read_bytes(), b"changed")
        self.assertTrue((self.state / disposition.PROOF).exists())
        self.assertTrue((self.state / "disposing").exists())
        self.assertEqual(self.book.path.read_bytes(), self.claim)
        self.assertFalse((self.state / "summary").exists() or (self.state / "complete").exists())

    def test_interruption_at_summary_never_promotes_changed_progress(self):
        self.record()
        write = db.write

        def change(path, raw):
            write(path, raw)
            if path == self.state / "summary":
                (self.state / "disposing").write_bytes(b"0")

        with patch.object(db, "write", side_effect=change), self.assertRaises(RuntimeError):
            disposition.dispose(MOD, confirm, once=True)
        self.assertEqual(op.status(self.state), "CONSUMED_REVIEW_REQUIRED")
        self.assertEqual((self.state / "disposing").read_bytes(), b"0")
        self.assertEqual((self.state / "summary").read_bytes(), disposition.SUMMARY)
        self.assertFalse((self.state / "complete").exists())
        self.assertEqual(self.book.path.read_bytes(), self.claim)
        with self.assertRaises(RuntimeError):
            disposition.dispose(MOD, Mock(side_effect=AssertionError), once=True)

    def test_claim_lost_during_cleanup_prevents_completion(self):
        self.record()
        cleanup = db.cleanup_database

        def change(database):
            cleanup(database)
            self.book.path.unlink()

        with patch.object(db, "cleanup_database", side_effect=change), self.assertRaises((OSError, RuntimeError)):
            disposition.dispose(MOD, confirm, once=True)
        for name in ("consumed", "disposing", disposition.PROOF):
            self.assertTrue((self.state / name).is_file())
        self.assertTrue(self.client.file(1, "attempt").is_file())
        self.assertFalse((self.state / "complete").exists() or (self.state / "summary").exists())


class DispositionTest(DispositionFixture):
    def test_mail_disagreement_after_database_removal_preserves_both_copies(self):
        self.held_after_database_removal(self.client.file(1, "result"))

    def test_changed_second_copy_after_database_removal_preserves_first_copy(self):
        self.held_after_database_removal(self.credentials)

    def test_v2_rejects_once_mode_even_with_missing_ledger(self):
        self.record()
        self.quota.unlink()
        with self.assertRaises(RuntimeError):
            disposition.dispose(MOD, Mock(side_effect=AssertionError), once=True)
        self.assertTrue(self.approval.exists() and self.credentials.exists())
        self.assertFalse(self.quota.exists() or (self.state / "disposing").exists())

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
