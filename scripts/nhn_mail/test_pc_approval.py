"""Synthetic DPAPI records only. No provider or checkout invocation."""
from contextlib import closing
from dataclasses import asdict, replace
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pc_launcher as launcher
import pc_approval as approval
from package_runner import Reservations, SAMPLE


m = launcher.modules()
MERCHANT = {"ATS_PC_CLIENT_KEY": "test_ck_synthetic_pc15", "ATS_PC_SECRET_KEY": "test_sk_synthetic_pc15"}
MERCHANT.update({k.replace("_KEY", "_SHA256"): m.op.digest(v) for k, v in MERCHANT.items()})


def fixture(mod, launcher, root):
    monitor = mod.mail.monitor
    day = datetime.now(monitor.KST).date().isoformat()
    plan = replace(SAMPLE, month=day[:7])
    path = root / ("nhn-trial-" + plan.month + ".sqlite")
    book = Reservations.fixture(path, "TRIAL", plan)
    keys = dict(app_key="synthetic_approval", secret_key="offline_fixture_only",
                recipient="synthetic.pc15@gmail.com")
    monitor.seal(root / approval.CREDENTIALS, keys)
    record = dict(scope=approval.SCOPE, release=launcher.RELEASE, day=day, reviewed=launcher.fingerprint(),
                  binding=mod.op.digest("\n".join(("v1", "TRIAL", keys["app_key"], keys["secret_key"]))),
                  recipient_pin=mod.op.digest(keys["recipient"]), client_pin=MERCHANT["ATS_PC_CLIENT_SHA256"],
                  secret_pin=MERCHANT["ATS_PC_SECRET_SHA256"], incremental_krw=0, plan=asdict(plan),
                  provider_used=1, free_remaining=7, credentials_digest=launcher.digest(root / approval.CREDENTIALS),
                  ledger_id=f"{book.identity.st_dev}:{book.identity.st_ino}", ledger_digest=launcher.digest(path),
                  **dict.fromkeys(approval.FLAGS, True))
    pins = root / "routing-pins"
    pins.mkdir()
    for name, key in approval.PINS.items():
        (pins / (name + ".sha256")).write_text(record[key], encoding="ascii")
    monitor.seal(root / approval.APPROVAL, record)
    return record, launcher.digest(root / approval.APPROVAL)


class ProtectedApproval(TestCase):
    def setUp(self):
        temp = Path(self.enterContext(TemporaryDirectory(prefix="ats-approval-"))).resolve()
        self.enterContext(patch.object(m.op, "private_root", return_value=temp))
        self.root = m.op.run_state()
        m.op.reserve(self.root, m.db)  # Private ACL inherited by the disposable records.
        self.enterContext(patch.object(m.op, "private_root", return_value=self.root))
        self.enterContext(patch.object(launcher, "fingerprint", return_value="a"*64))
        self.record, self.pin = fixture(m, launcher, self.root)
        self.path = self.root / approval.APPROVAL
        self.ledger = self.root / ("nhn-trial-" + self.record["day"][:7] + ".sqlite")

    def review(self):
        return approval.review(m, launcher, self.pin)

    def reseal(self, **changes):
        self.path.unlink()
        m.mail.monitor.seal(self.path, self.record | changes)
        self.pin = launcher.digest(self.path)

    def change_ledger(self, statement: str, params: tuple = ()) -> None:
        with closing(sqlite3.connect(self.ledger)) as db, db:
            db.execute(statement, params)

    def test_recheck_after_claim_and_no_reprovision(self):
        enrolled, provision = self.review()
        bridge, recipient, book = provision()
        self.assertEqual(bridge.trial_pin, m.op.digest(recipient))
        self.assertEqual(enrolled.ledger_id, self.record["ledger_id"])
        self.assertEqual(book.path, self.ledger)
        self.assertEqual(launcher.digest(self.ledger), self.record["ledger_digest"])
        state = m.op.run_state()
        m.op.reserve(state, m.db)
        with self.assertRaises(RuntimeError):
            self.review()
        self.assertEqual(book.take("TRIAL", launcher.RELEASE, enrolled.day), 2)
        self.assertEqual(self.review()[0], enrolled)
        with self.assertRaises(RuntimeError):
            provision()
        with self.assertRaises(RuntimeError):
            book.take("TRIAL", launcher.RELEASE, enrolled.day)

    def test_missing_trust_and_changed_ciphertext(self):
        with patch.object(m.op, "private_root") as root, self.assertRaises(RuntimeError):
            approval.review(m, launcher, None)
        root.assert_not_called()
        with patch.object(m.db, "owner"), patch.object(m.mail.monitor, "dpapi") as decrypt:
            self.pin = "b"*64
            with self.assertRaises(RuntimeError):
                self.review()
            decrypt.assert_not_called()

    def test_strict_review(self):
        with patch.object(m.db, "owner"):
            for changes in [dict.fromkeys([key], 1) for key in approval.FLAGS] + [
                    dict(scope="TEST"), dict(day="2000-01-01"), dict(release="other"),
                    dict(reviewed="c"*64), dict(extra=True), dict(incremental_krw=False),
                    dict(incremental_krw=1), dict(provider_used=True), dict(provider_used=0),
                    dict(free_remaining=2), dict(free_remaining=7.0), dict(free_remaining=6),
                    dict(ledger_id="wrong"), dict(client_pin="f"*64), dict(secret_pin="f"*64),
                    dict(recipient_pin="f"*64), dict(credentials_digest="f"*64),
                    dict(plan=self.record["plan"] | {"reconciled": False}),
                    dict(plan=self.record["plan"] | {"allocation": [2, 1, 2, 1]})]:
                with self.subTest(field=next(iter(changes))), self.assertRaisesRegex(RuntimeError, "^PC15 NHN HOLD$"):
                    self.reseal(**changes)
                    self.review()

    def test_prior_usage_and_free_capacity_cover_all_routes(self):
        plan = replace(SAMPLE, month=self.record["day"][:7], spent=(2, 1, 2, 0))
        self.change_ledger("UPDATE allocation SET snapshot=?", (plan.validate(),))
        data = dict(plan=asdict(plan), ledger_digest=launcher.digest(self.ledger))
        with patch.object(m.db, "owner"):
            self.reseal(**data, provider_used=6, free_remaining=2)
            _, provision = self.review()
            self.assertEqual(provision()[2].plan, plan)
            for used, remaining in ((6, 1), (5, 3), (7, 2)):
                self.reseal(**data, provider_used=used, free_remaining=remaining)
                with self.subTest(used=used, remaining=remaining), self.assertRaises(RuntimeError):
                    self.review()

    def test_expiry_during_acl_review_or_provisioning(self):
        monitor = m.mail.monitor
        today = datetime.fromisoformat(self.record["day"]).replace(tzinfo=monitor.KST)
        tomorrow = today + timedelta(days=1)
        with patch.object(m.db, "owner"):
            _, provision = self.review()
            for callback, dates, decryptions in (
                    (self.review, [today, tomorrow], 1),
                    (provision, [today, tomorrow], 1),
                    (provision, [today, today, tomorrow], 2)):
                with self.subTest(phase=callback.__name__, decryptions=decryptions), \
                        patch.object(approval, "datetime") as clock, \
                        patch.object(monitor, "dpapi", wraps=monitor.dpapi) as decrypt:
                    clock.now.side_effect = dates
                    with self.assertRaisesRegex(RuntimeError, "^PC15 NHN HOLD$"):
                        callback()
                    self.assertEqual(decrypt.call_count, decryptions)
            self.assertFalse(m.op.run_state().exists())

    def test_incompatible_ledger_held_before_reservation(self):
        self.change_ledger("ALTER TABLE holds RENAME COLUMN event TO other")
        self.reseal(ledger_digest=launcher.digest(self.ledger))
        with patch.object(m.db, "owner"), self.assertRaises(RuntimeError):
            self.review()
        self.assertFalse(m.op.run_state().exists())

    def test_claim_must_be_present_and_match_release(self):
        with patch.object(m.db, "owner"):
            enrolled, provision = self.review()
            _, _, book = provision()
            with self.assertRaises(RuntimeError):
                approval.verify_claim(m, book, launcher.RELEASE)
            state = m.op.run_state()
            state.mkdir()
            (state / "consumed").write_bytes(b"1")
            book.take("TRIAL", launcher.RELEASE, enrolled.day)
            digest = launcher.digest(self.ledger)
            with patch.object(m.mail.monitor, "dpapi", side_effect=AssertionError()):
                approval.verify_claim(m, book, launcher.RELEASE)
            self.assertEqual(launcher.digest(self.ledger), digest)
            self.change_ledger("UPDATE holds SET event='other'")
            with self.assertRaises(RuntimeError):
                approval.verify_claim(m, book, launcher.RELEASE)
            with self.assertRaises(RuntimeError):
                self.review()

    def test_sidecars_and_identical_replacement_are_held(self):
        with patch.object(m.db, "owner"):
            _, provision = self.review()
            for suffix in ("-wal", "-shm", "-journal"):
                path = self.ledger.with_name(self.ledger.name + suffix)
                path.write_bytes(b"synthetic")
                with self.subTest(suffix=suffix), self.assertRaises(RuntimeError):
                    provision()
                path.unlink()
            original = self.ledger.rename(self.root / "original.sqlite")
            self.ledger.write_bytes(original.read_bytes())
            self.assertEqual(launcher.digest(self.ledger), self.record["ledger_digest"])
            with self.assertRaises(RuntimeError):
                provision()

    def test_revalidate_before_provision(self):
        with patch.object(m.db, "owner"):
            _, provision = self.review()
            with patch.object(launcher, "fingerprint", return_value="b"*64), self.assertRaises(RuntimeError):
                provision()
            with patch.object(m.db, "owner", side_effect=PermissionError), self.assertRaises(RuntimeError):
                provision()
            self.ledger.unlink()
            with self.assertRaises(RuntimeError):
                provision()
            self.assertFalse(self.ledger.exists())

    def test_binding_and_pin_drift(self):
        with patch.object(m.db, "owner"):
            self.reseal(binding="f"*64)
            _, provision = self.review()
            with self.assertRaises(RuntimeError):
                provision()
            self.reseal()
            _, provision = self.review()
            (self.root / "routing-pins/toss-test-client.sha256").write_text("c"*64, encoding="ascii")
            with self.assertRaises(RuntimeError):
                provision()


if __name__ == "__main__":
    main()
