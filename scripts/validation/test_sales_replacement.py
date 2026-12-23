"""WI025 offline refusal cases. The two integration scripts run separately."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import uuid

import sales_replacement as drill
import sales_replacement_archive as archive


class Admission(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="ats11b-")
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.active = self.base/"activation"
        self.active.mkdir()
        self.new, self.old = str(uuid.uuid4()), str(uuid.uuid4())
        self.port, self.prior = "34567", "a"*64
        self.validate = Mock()
        self.sql = Mock(side_effect=self.response)
        self.enterContext(patch.object(drill.p, "RELEASE", drill.RELEASE))

    def response(self, statement):
        if statement.startswith("SELECT @@server_uuid,"):
            return f"{self.new}\t{self.base/'data'}\t{self.port}\t127.0.0.1\tOFF"
        if "UPDATE launch" in statement:
            # A later file substitution must not also change our simulated database row.
            self.committed = (self.active/"reserved").read_text()
            self.assertIn(f"digest='{self.committed}'", statement)
            self.assertIn(f"AND BINARY server_uuid='{self.old}' AND BINARY @@server_uuid='{self.new}'", statement)
            self.assertIn(f"AND BINARY digest='{self.prior}'", statement)
            self.assertIn("INSERT INTO checks VALUES(ROW_COUNT()=1)", statement)
            self.assertFalse((self.active/"receipt").exists())
            return ""
        if "server_uuid,@@server_uuid" in statement:
            return f"1\t{drill.RELEASE}\t{self.committed}\t{self.new}\t{self.new}"
        if "BINARY server_uuid=BINARY @@server_uuid" in statement:
            return f"1\t{drill.RELEASE}\t{self.committed}\t1"
        raise AssertionError("unexpected query")

    def issue(self):
        return drill.issue(self.sql, self.active, self.port, self.old, self.new, self.prior,
                           {Path("fixture"): "b"*64}, self.validate)

    def test_new_pair_after_transaction_and_validation_no_replay(self):
        fresh = self.issue()
        self.assertNotEqual(fresh, self.prior)
        self.assertEqual(self.validate.call_count, 2)
        self.validate.assert_called_with(rebound=True)
        self.assertTrue(all(drill.p.matches(self.active/name, fresh) for name in ("reserved", "receipt")))
        with self.assertRaisesRegex(ValueError, "stale receipt"):
            self.issue()
        self.assertEqual(sum("UPDATE launch" in call.args[0] for call in self.sql.call_args_list), 1)

    def test_same_server_or_release_mismatch_before_claim(self):
        with patch.object(drill.p, "RELEASE", "other"), self.assertRaisesRegex(ValueError, "identity"):
            self.issue()
        self.old = self.new
        with self.assertRaisesRegex(ValueError, "identity"):
            self.issue()
        self.sql.assert_not_called()
        self.assertFalse(list(self.active.iterdir()))

    def test_instance_must_be_this_disposable_loopback(self):
        valid = self.response("SELECT @@server_uuid,").split("\t")
        for i, value in [(1, str(self.base)), (2, "3306"), (3, "0.0.0.0"), (4, "ON")]:
            fields = valid.copy()
            fields[i] = value
            self.sql = Mock(return_value="\t".join(fields))
            with self.assertRaisesRegex(ValueError, "fixture identity"):
                self.issue()
            self.sql.assert_called_once()
        self.assertFalse(list(self.active.iterdir()))

    def test_preflight_drift_prevents_reservation(self):
        self.validate.side_effect = ValueError("source drift")
        with self.assertRaisesRegex(ValueError, "source drift"):
            self.issue()
        self.sql.assert_called_once()
        self.assertFalse(list(self.active.iterdir()))

    def test_uncertain_commit_keeps_reservation_no_receipt_no_replay(self):
        self.sql.side_effect = [self.response("SELECT @@server_uuid,"), RuntimeError("uncertain")]
        with self.assertRaisesRegex(RuntimeError, "uncertain"):
            self.issue()
        self.assertTrue((self.active/"reserved").is_file())
        self.assertFalse((self.active/"receipt").exists())
        self.sql.side_effect = self.response
        with self.assertRaises(FileExistsError):
            self.issue()
        self.assertEqual(sum("UPDATE launch" in call.args[0] for call in self.sql.call_args_list), 1)

    def test_post_commit_drift_holds_receipt(self):
        self.validate.side_effect = [None, ValueError("post-commit data mismatch")]
        with self.assertRaisesRegex(ValueError, "post-commit"):
            self.issue()
        self.assertTrue((self.active/"reserved").is_file())
        self.assertFalse((self.active/"receipt").exists())

    def test_wrong_control_readback_holds_receipt(self):
        self.sql.side_effect = [self.response("SELECT @@server_uuid,"), "", "stale"]
        with self.assertRaisesRegex(ValueError, "control readback"):
            self.issue()
        self.assertTrue((self.active/"reserved").is_file())
        self.assertFalse((self.active/"receipt").exists())

    def test_post_commit_reservation_replacement_holds_receipt(self):
        def tamper(*, rebound=False):
            if rebound:
                (self.active/"reserved").write_bytes(b"x"*64)
        self.validate.side_effect = tamper
        with self.assertRaisesRegex(ValueError, "reservation changed"):
            self.issue()
        self.assertFalse((self.active/"receipt").exists())

    def test_failed_gate_never_starts_application(self):
        with patch.object(drill.app, "launch") as launch:
            for steps in [[ValueError("hold")], [None, ValueError("hold")]]:
                sql = Mock(return_value="Y")
                with self.assertRaisesRegex(ValueError, "hold"):
                    with drill.boot(sql, self.active, self.port, "test", 10, Mock(side_effect=steps)):
                        self.fail("app started")
                if len(steps) == 1:
                    sql.assert_not_called()
                else:
                    self.assert_locked(sql)
            launch.assert_not_called()

    def assert_locked(self, sql):
        statements = [c.args[0] for c in sql.call_args_list]
        self.assertEqual(sum("ACCOUNT LOCK" in s for s in statements), 1)
        self.assertIn("account_locked", statements[-1])

    def test_lock_after_startup_or_request_failure(self):
        for stage in ("startup", "request"):
            with self.subTest(stage=stage), patch.object(drill.app, "launch") as launch:
                sql = Mock(return_value="Y")
                if stage == "startup":
                    launch.side_effect = RuntimeError(stage)
                with self.assertRaisesRegex(RuntimeError, stage):
                    with drill.boot(sql, self.active, self.port, "test", 10, Mock(), sessions=True):
                        raise RuntimeError("request")
                self.assert_locked(sql)

    def test_partial_grant_is_locked_and_failed_lock_readback_holds_return(self):
        with patch.object(drill.app, "launch") as launch:
            sql = Mock(side_effect=["", RuntimeError("grant"), "", "Y"])
            with self.assertRaisesRegex(RuntimeError, "grant"):
                with drill.boot(sql, self.active, self.port, "test", 10, Mock()):
                    self.fail("app started")
            launch.assert_not_called()
            self.assert_locked(sql)
            sql = Mock(return_value="N")
            with self.assertRaisesRegex(ValueError, "account lock"):
                with drill.boot(sql, self.active, self.port, "test", 10, Mock()):
                    pass
            self.assert_locked(sql)

    def test_return_requires_intact_reservation_and_exact_receipt_transition(self):
        fresh = self.issue()
        drill.return_proof(self.active, fresh, withdrawn=False)
        with self.assertRaisesRegex(ValueError, "proof drift"):
            drill.return_proof(self.active, fresh, withdrawn=True)
        (self.active/"receipt").rename(self.active/"held")
        drill.return_proof(self.active, fresh, withdrawn=True)
        with self.assertRaisesRegex(ValueError, "proof drift"):
            drill.return_proof(self.active, fresh, withdrawn=False)
        for name in ("reserved", "held", "receipt"):
            path = self.active/name
            path.write_bytes(b"x"*64)
            with self.assertRaisesRegex(ValueError, "proof drift"):
                drill.return_proof(self.active, fresh, withdrawn=True)
            if name != "receipt":
                path.write_text(fresh, encoding="ascii")


class Reversal(unittest.TestCase):
    def test_session_projection_retains_refresh_rights_and_other_timestamps(self):
        sql = Mock(side_effect=["users\nsales_entitlement",
                                "users\tupdated_at\nusers\trefresh_token\nusers\trole\n"
                                "sales_entitlement\trevoked\nsales_entitlement\tupdated_at", "rows"])
        drill.after_sessions(sql)
        users, entitlement = sql.call_args.args[0].splitlines()
        self.assertNotIn("`updated_at`", users)
        self.assertIn("`refresh_token`", users)
        self.assertIn("`role`", users)
        self.assertIn("`revoked`", entitlement)
        self.assertIn("`updated_at`", entitlement)

    def test_new_data_schema_generator_or_file_holds_reversal(self):
        expected = [(["users"], "ddl", "full", "seq"), (["launch"], "control", "row", "")], "media"
        with patch.object(drill.p, "only_tables"), \
                patch.object(drill.p, "inventory", side_effect=lambda _, db:
                             ["users"] if db == drill.p.TARGET else ["launch"]), \
                patch.object(drill.capture, "definitions") as definitions, \
                patch.object(drill, "after_sessions") as records, \
                patch.object(drill.p, "generators") as generators, \
                patch.object(drill.p, "manifest") as files:
            def compare():
                definitions.side_effect = ["ddl", "control"]
                drill.compare_target(None, None, expected, baseline="rows")
            records.return_value, generators.return_value, files.return_value = "rows", "seq", "media"
            compare()
            for check in (records, generators, files):
                with patch.object(check, "return_value", "changed"), self.assertRaisesRegex(ValueError, "post-cutover"):
                    compare()
            definitions.side_effect = ["different"]
            with self.assertRaisesRegex(ValueError, "schema drift"):
                drill.compare_target(None, None, expected, baseline="rows")

    def test_wrong_owner_or_rights_held(self):
        dates = ["2026-12-01", "2027-01-01"]
        period = dict(orderId="fixture-initial-order", planName="STANDARD", userType="INDIVIDUAL",
                      rightsScope="Personal", rightsVersion="fixture-rights", termsVersion="fixture-terms",
                      startsOn=dates[0], endsOn=dates[1], validUntil=dates[1], title="Demo",
                      audioGeneration=2, audioSha256=drill.app.j.SHA, isrc="ZZAAA2600001", revoked=False)
        row = dict(id=1, user={"id": 2}, track={"id": 1}, licenseCode="code", periods=[period])
        drill.check_license({"data": row}, "code", dates)
        for change in ({"rightsScope": "other"}, {"audioSha256": "wrong"}, {"validUntil": dates[0]},
                       {"revoked": True}, {"revoked": 0}, {"isrc": "other"}, {"audioGeneration": 2.0}):
            with self.assertRaisesRegex(ValueError, "license"):
                drill.check_license({"data": dict(row, periods=[dict(period, **change)])}, "code", dates)
        for change in ({"user": {"id": 3}}, {"track": {"id": True}}, {"licenseCode": "other"}):
            with self.assertRaisesRegex(ValueError, "license"):
                drill.check_license({"data": dict(row, **change)}, "code", dates)

    def test_old_archive_requires_both_pins(self):
        for pair in [(drill.PIN, archive.ARCHIVE_PIN), (drill.PIN, drill.PIN),
                     (archive.ARCHIVE_PIN, archive.ARCHIVE_PIN)]:
            with patch.object(drill.app, "digest", side_effect=pair), \
                    self.assertRaisesRegex(ValueError, "package mismatch"):
                archive.packages()

    def test_archive_rejects_writable_or_login_enabled_fixture(self):
        valid = ["1", "1", "OFF", "3", "3"]
        archive.sealed(Mock(return_value="\t".join(valid)))
        for i, invalid in enumerate(["0", "0", "ON", "2", "4"]):
            fields = valid.copy()
            fields[i] = invalid
            with self.assertRaisesRegex(ValueError, "not sealed"):
                archive.sealed(Mock(return_value="\t".join(fields)))


if __name__ == "__main__":
    unittest.main()
