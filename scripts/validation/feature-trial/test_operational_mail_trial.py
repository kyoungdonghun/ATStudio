import sqlite3
from contextlib import closing
import json
import smtplib
import threading
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import operational_mail_trial as trial


class OperationalGuards(unittest.TestCase):
    def test_private_routing_requires_independently_enrolled_digests(self):
        to, service, contact = "member@example.invalid", "synthetic-service", "operator@example.invalid"
        with tempfile.TemporaryDirectory() as tmp, patch.dict(trial.os.environ, {"LOCALAPPDATA": tmp}):
            directory = Path(tmp) / "ATStudio/Private"
            directory.mkdir(parents=True)
            config = {"TrialRecipient": to, "ServiceId": service, "OperatorMailbox": contact,
                      "MaximumIncrementalCostKrw": 0}
            (directory / "billing-mail-wi009-routing.json").write_text(json.dumps(config), encoding="utf-8")
            approved = dict(RECIPIENT=trial.shared.digest(to), SERVICE=trial.shared.digest(service),
                            CONTACT=trial.shared.digest(contact))
            with patch.multiple(trial.shared, **approved):
                self.assertEqual(trial.routing(), (to, service, contact))
                for name in approved:
                    for value in ("", trial.shared.digest("unapproved")):
                        with self.subTest(name=name, missing=not value), patch.object(trial.shared, name, value):
                            with self.assertRaisesRegex(trial.shared.Hold, "Designated routing mismatch"):
                                trial.routing()

    def test_release_reopen_requires_exact_binding_before_reusing_receipts(self):
        to = "fixture@example.invalid"
        jar, runner = "a" * 64, "b" * 64
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            trial.bind_campaign(state, jar, runner, to)
            trial.shared.record(state / "15.claim", trial.fingerprint(15))
            trial.bind_campaign(state, jar, runner, to)
            for changed in ((jar, "c" * 64, to), ("c" * 64, runner, to), (jar, runner, "other@example.invalid")):
                with self.assertRaisesRegex(trial.shared.Hold, "identity mismatch"):
                    trial.bind_campaign(state, *changed)
            (state / "campaign.json").unlink()
            with self.assertRaisesRegex(trial.shared.Hold, "unbound campaign"):
                trial.bind_campaign(state, jar, runner, to)
            self.assertFalse((state / "campaign.json").exists())

    def test_independent_backup_client_reaches_authenticated_relay_as_operator(self):
        to = "admin@example.invalid"
        policy = dict(activation="SALES_MAIL_APPROVED", recipientPolicy="application", recipientHashes=[],
                      monthlyLimit=10, recipientDailyLimit=5, minimumIntervalSeconds=1, billingNotices=True,
                      operationalNotices=True, operatorRecipientHash=trial.shared.digest(to))
        config = dict(transport="sens-relay", host="127.0.0.1", port=19125, sender=trial.relay.SENDER,
                      recipient=to, credential_ref="test", test_id="local")
        worker = Mock()
        with tempfile.TemporaryDirectory() as tmp, trial.TrialServer(("127.0.0.1", 0), trial.relay.SMTP) as server:
            server.password = b"synthetic-test-password"
            server.relay = trial.relay.SalesRelay(Path(tmp)/"mail.sqlite", policy, worker)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def smtp_fixture(host, port, **options):
                    self.assertEqual((host, port), ("127.0.0.1", 19125))
                    return smtplib.SMTP(*server.server_address, **options)

                with patch.object(trial.alert_delivery, "reserve", return_value=True):
                    result = trial.alert_delivery.deliver({"alerts": ["CAPTURE_MISSED"]}, "fixed-window", tmp,
                                  config, lambda ref: ("atstudio-app", server.password.decode()),
                                  smtp_factory=smtp_fixture)
            finally:
                server.shutdown()
                thread.join()
        self.assertEqual(result["delivery"], "SMTP_ACCEPTED")
        worker.submit.assert_called_once_with(22, [to, "[AT.M] 백업 점검 요청",
                                             trial.alert_delivery.sens_alert_body(["CAPTURE_MISSED"], True),
                                             trial.shared.digest("backup|fixed-window")])

    def test_dated_free_capacity_bounds_are_checked_before_submit(self):
        verified_at = trial.dt.datetime(2026, 12, 3, tzinfo=trial.shared.KST)
        with patch.object(trial.dt, "datetime", wraps=trial.dt.datetime) as clock:
            clock.now.return_value = verified_at
            for count in (17, 990):
                trial.budget("2026-12-03", count)
            for date, count in (("2026-12-02", 17), ("2026-12-03", 16), ("2026-12-03", 991)):
                with self.assertRaises(trial.shared.Hold):
                    trial.budget(date, count)

    def test_operational_release_manifest_binds_native_worker_and_jar(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            (base / "classes").mkdir()
            names = ("app.jar", "classes/SalesMailSubmit.class", "classes/SensTrialSubmit.class")
            for name in names:
                (base/name).write_bytes(name.encode())
            entries = {name: trial.hashlib.sha256((base/name).read_bytes()).hexdigest() for name in names}
            manifest = base/"manifest"
            manifest.write_text(json.dumps(entries), encoding="ascii")
            manifest.chmod(0o400)
            try:
                trial.relay.verify_operational_artifacts(base, manifest)
                (base/names[1]).write_bytes(b"wrong")
                with self.assertRaisesRegex(trial.relay.Refusal, "ARTIFACT_MISMATCH"):
                    trial.relay.verify_operational_artifacts(base, manifest)
            finally:
                manifest.chmod(0o600)

    def test_operator_roles_are_not_routed_to_regular_member(self):
        from email.message import EmailMessage
        from unittest.mock import Mock
        member = "fixture@example.invalid"
        operator = "operator@example.invalid"
        worker = Mock()
        policy = dict(activation="SALES_MAIL_APPROVED", recipientPolicy="application", recipientHashes=[],
                      monthlyLimit=50, recipientDailyLimit=10, minimumIntervalSeconds=1, billingNotices=True,
                      operationalNotices=True, operatorRecipientHash=trial.shared.digest(operator))
        with tempfile.TemporaryDirectory() as t:
            sender = trial.relay.SalesRelay(Path(t) / "ledger", policy, worker)
            for subject, n in trial.relay.BILLING_TYPES.items():
                if n not in (17, 21, 22):
                    continue
                msg = EmailMessage()
                msg["From"], msg["To"], msg["Subject"] = trial.relay.SENDER, member, subject
                msg["X-ATStudio-Billing-Event"] = "a"*64
                msg.set_content("fixture", subtype="html")
                with self.assertRaisesRegex(trial.relay.Refusal, "OPERATOR_RECIPIENT_REFUSED"):
                    sender.deliver(msg.as_bytes(), member)
            worker.submit.assert_not_called()
            self.assertTrue(sender.accepts(member))
            sandbox = dict(policy, recipientPolicy="allowlist", recipientHashes=[trial.shared.digest(operator)])
            self.assertFalse(trial.relay.SalesRelay(Path(t) / "trial-ledger", sandbox, worker).accepts(member))

    def test_fixed_ten_no_previously_accepted_types(self):
        self.assertEqual(len(set(trial.STAGES)), 10)
        self.assertFalse(set(trial.STAGES).intersection({10,11,12,13,14,16}))
        all_keys = {trial.fingerprint(n) for n in trial.STAGES}
        self.assertEqual(len(all_keys), 10)

    def test_interrupted_slots_never_repeat(self):
        to = "fixture@example.invalid"
        fp = trial.fingerprint(22)
        with tempfile.TemporaryDirectory() as t:
            state = Path(t)
            ledger = state / "mail.sqlite"
            policy = dict(activation="SALES_MAIL_APPROVED", recipientPolicy="allowlist",
                          recipientHashes=[trial.shared.digest(to)], monthlyLimit=10, recipientDailyLimit=10,
                          minimumIntervalSeconds=1, billingNotices=True, operationalNotices=True,
                          operatorRecipientHash=trial.shared.digest(to))
            trial.relay.SalesRelay(ledger, policy, None)
            self.assertFalse(trial.sent(state, ledger, 22, to))
            trial.shared.record(state / "22.claim", fp)
            with self.assertRaises(trial.shared.Hold):
                trial.sent(state, ledger, 22, to)
            trial.shared.record(state / "22.accepted", fp)
            with closing(sqlite3.connect(ledger)) as db, db:
                db.execute("insert into requests values (?,?,22,'accepted',0,'test','test')",
                           (trial.relay.sha("billing|" + fp), trial.shared.digest(to)))
            self.assertTrue(trial.sent(state, ledger, 22, to))
            with self.assertRaises(trial.shared.Hold):
                trial.sent(state, ledger, 22, "foreign@example.invalid")

    def test_worker_rejects_foreign_body_kind_recipient_or_header(self):
        fields = ["fixture@example.invalid","subject","html",trial.fingerprint(25)]
        worker = trial.BoundedWorker([], None, {25: fields[1:3]}, fields[0], [], True, None)
        worker.check(25,fields)
        with patch.object(trial, "native") as native:
            for name in range(4):
                changed = fields.copy()
                changed[name] = "other"
                with self.assertRaises(trial.relay.Refusal):
                    worker.validate(25, changed)
            with self.assertRaises(trial.relay.Refusal):
                worker.validate(10, fields)
            native.assert_not_called()

    def test_unknown_marketing_recipient_kind_is_refused_on_legacy_activation(self):
        from email.message import EmailMessage
        from unittest.mock import Mock
        to = "fixture@example.invalid"
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = trial.relay.SENDER, to, "(광고) [AT.M] 이벤트 안내"
        msg["X-ATStudio-Billing-Event"] = "a"*64
        msg.set_content("fixture", subtype="html")
        policy = dict(activation="SALES_MAIL_APPROVED", recipientPolicy="allowlist", recipientHashes=[trial.shared.digest(to)],
                      monthlyLimit=30, recipientDailyLimit=10, minimumIntervalSeconds=1, billingNotices=True)
        with tempfile.TemporaryDirectory() as t:
            worker = Mock()
            with self.assertRaisesRegex(trial.relay.Refusal,"TYPE_REFUSED"):
                trial.relay.SalesRelay(Path(t)/"ledger",policy,worker).deliver(msg.as_bytes(),to)
            worker.submit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
