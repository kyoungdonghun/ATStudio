"""WI004 offline controls. The two-server drill is sales_control_restore.py."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sales_control_restore as drill


class ControlRestore(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.launch = "a"*64
        for name in ("reserved", "receipt"):
            drill.p.write_once(self.root/name, self.launch)
        for db in drill.SCHEMAS:
            (self.root/(db+".sql")).write_bytes(b"SELECT 1;")
        self.pinned = drill.disk(self.root)

    def restore(self, sql):
        drill.restore(sql, self.root, "original", self.launch, "baseline", self.pinned)

    def test_definition_preserves_quoted_text_and_generator(self):
        clause = "COLLATE utf8mb4_unicode_ci"
        explicit = "CHARACTER SET utf8mb4 " + clause

        def definition(charset=clause, note=clause, value=42):
            ddl = (f"t\tCREATE TABLE `t` (`id` int PRIMARY KEY AUTO_INCREMENT,"
                   f" `label` text {charset} COMMENT 'note {note}') ENGINE=InnoDB AUTO_INCREMENT={value}")
            sql = Mock(side_effect=["t\tlabel\tutf8mb4\tutf8mb4_unicode_ci", ddl])
            return drill.definitions(sql, drill.p.TARGET, ["t"])

        self.assertEqual(definition(), definition(charset=explicit))
        self.assertNotEqual(definition(), definition(note=explicit))
        self.assertNotEqual(definition(note="AUTO_INCREMENT=21"), definition(note="AUTO_INCREMENT=42"))
        self.assertNotEqual(definition(), definition(value=21))

    def test_identity_checked_before_any_import(self):
        for instance in ("", "original"):
            sql = Mock(return_value=instance)
            with self.assertRaisesRegex(ValueError, "instance isolation"):
                self.restore(sql)
            sql.assert_called_once_with("SELECT @@server_uuid")

    def test_changed_dump_rejected_before_any_import(self):
        (self.root/(drill.p.TARGET+".sql")).write_bytes(b"SELECT 2;")
        sql = Mock(return_value="different")
        with self.assertRaisesRegex(ValueError, "damaged copy"):
            self.restore(sql)
        sql.assert_called_once_with("SELECT @@server_uuid")

    def test_rebound_control_record_rejected_even_if_files_match(self):
        sql = Mock(return_value=f"1\t{drill.p.RELEASE}\t{self.launch}\tdifferent")
        with self.assertRaisesRegex(ValueError, "original proof mismatch"):
            drill.snapshot(sql, self.root, self.launch, "original")

    def test_proof_probes_preserve_valid_pair(self):
        sql = Mock(return_value=f"1\t{drill.p.RELEASE}\t{self.launch}\t1")
        drill.probe_proof(sql, self.root, self.launch)
        drill.p.verify_launch(sql, self.root, self.launch)

    def test_rejection_cannot_hide_drift_or_accidental_admission(self):
        def sql(statement):
            return "different" if statement == "SELECT @@server_uuid" else ""

        with patch.object(drill, "snapshot", return_value="changed"), \
                self.assertRaisesRegex(ValueError, "restore mismatch"):
            self.restore(sql)
        with patch.object(drill, "snapshot", side_effect=["baseline", "changed"]), \
                self.assertRaisesRegex(ValueError, "recovery changed"):
            self.restore(sql)
        with patch.object(drill, "snapshot", return_value="baseline"), \
                patch.object(drill.p, "verify_launch", return_value=None), \
                self.assertRaisesRegex(AssertionError, "receipt disagreement"):
            self.restore(sql)


if __name__ == "__main__":
    unittest.main()
