"""Boundary checks for the local WI022 rehearsal. No running database needed."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b2_ledger_roundtrip as trial
import b2_populated_roundtrip as populated
from backup_protocol import GateError


class LedgerRoundtripTest(unittest.TestCase):
    def test_authority_is_bound_to_latest_source_and_member(self):
        prior = b"a" * 64
        initial = b"ATSTUDIO-B2-EXCLUSIONS-V1\nPILOT:" + b"b" * 64 + b" " + prior + b"\n"
        member = "c" * 64
        latest = trial.digest(prior + b":" + member.encode())
        current = initial + f"{member} {latest}\n".encode()
        trial.verify_authority(current, initial, member, latest)
        for invalid in (b"", initial, current[:-1], current + b"damage\n", current.replace(b"c", b"d")):
            with self.assertRaisesRegex(RuntimeError, "^untrusted ledger$"):
                trial.verify_authority(invalid, initial, member, latest)
        with self.assertRaisesRegex(RuntimeError, "^untrusted ledger$"):
            trial.verify_authority(current, initial, member, prior.decode())

    def test_extra_missing_and_modified_media_are_rejected(self):
        trial.BASE.mkdir(exist_ok=True)
        self.assertEqual(trial.BASE, trial.BASE.resolve())
        with tempfile.TemporaryDirectory(dir=trial.BASE) as folder:
            root = Path(folder).resolve()
            self.assertEqual(root.parent, trial.BASE)
            for name in ("public", "private"):
                media = root / name
                media.mkdir()
                path = media / "item"
                path.write_bytes(b"item")
                expected = trial.manifest(root)
                trial.sandbox.verify_tree(root, expected)
                path.write_bytes(b"drift")
                with self.assertRaisesRegex(RuntimeError, "restored manifest mismatch"):
                    trial.sandbox.verify_tree(root, expected)
                path.unlink()
                with self.assertRaisesRegex(RuntimeError, "restored manifest mismatch"):
                    trial.sandbox.verify_tree(root, expected)
                path.write_bytes(b"item")
                (root / trial.LEDGER).write_bytes(b"unexpected")
                with self.assertRaisesRegex(RuntimeError, "restored manifest mismatch"):
                    trial.sandbox.verify_tree(root, expected)
                (root / trial.LEDGER).unlink()

    def test_sql_rejects_changed_table_definition_count_or_row(self):
        table = b"CREATE TABLE `t` (n int);"
        row = b"INSERT INTO `t` VALUES (1);"
        original = table + row
        for bad in (original.replace(b"int", b"bigint"), table, original + row,
                    original.replace(b"(1)", b"(2)"), original.replace(b"`t`", b"`x`")):
            with self.assertRaises(GateError):
                trial.compare_sql(original, bad, "db", ["t"])
        self.assertNotEqual(trial.table_hashes(original, "db", ["t"]),
                            trial.table_hashes(original + row, "db", ["t"]))

    def test_populated_audit_stops_on_orphan_or_missing_queue(self):
        # Unit-test the decisions only. The separate populated run executes real joins.
        tables = ["billing_agreements", "users"]
        link = ["billing_agreements\tuser_id\tusers\tid"]
        for count, queue, error in ((["1"], [populated.PENDING], "orphaned references"),
                                    (["0"], [], "pending cleanup")):
            replies = iter([tables, ["1"], link, count, queue])
            with self.assertRaisesRegex(RuntimeError, error):
                populated.audit(lambda query: next(replies), tables)


if __name__ == "__main__":
    unittest.main()
