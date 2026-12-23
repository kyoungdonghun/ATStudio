"""In-memory comparisons for both variants of the two-copy rehearsal."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rehearse_b2_erasure import verify_closed_files, verify_closed_record


class ClosedCopyTest(unittest.TestCase):
    def setUp(self):
        self.files = {"public/one": b"a", "public/two": b"b", "public/three": b"c"}
        self.head = b"f" * 64
        self.record = b"sample\nCLOSE " + self.head + b"\n"

    def test_equal_copies_accept_different_listing_order(self):
        verify_closed_files(self.files, dict(reversed(self.files.items())))
        verify_closed_record(self.record, self.record, self.head, self.head)

    def test_extra_missing_modified_and_renamed_files_are_rejected(self):
        missing = self.files.copy()
        del missing["public/one"]
        for actual in (self.files | {"private/extra": b"x"}, missing,
                       self.files | {"public/one": b"x"}, missing | {"public/renamed": b"a"}):
            with self.subTest(actual=actual), self.assertRaisesRegex(RuntimeError, "closed file manifest drift"):
                verify_closed_files(self.files, actual)

    def test_matching_extra_files_do_not_define_a_valid_baseline(self):
        extra = self.files | {"private/extra": b"x"}
        with self.assertRaisesRegex(RuntimeError, "closed file manifest drift"):
            verify_closed_files(extra, extra)

    def test_same_head_cannot_hide_changed_record(self):
        for actual in (b"", self.record[:-1], self.record + b"extra\n",
                       self.record.replace(b"sample", b"changed")):
            with self.subTest(actual=actual), self.assertRaisesRegex(RuntimeError, "closing record drift"):
                verify_closed_record(self.record, actual, self.head, self.head)

    def test_frozen_record_must_end_with_the_expected_close(self):
        for record in (b"", self.record.replace(b"CLOSE", b"OTHER"), self.record + b"extra\n",
                       self.record.replace(self.head, b"e" * 64)):
            with self.subTest(record=record), self.assertRaisesRegex(RuntimeError, "invalid closing record"):
                verify_closed_record(record, record, self.head, self.head)

    def test_missing_or_different_final_head_is_rejected(self):
        for head in (b"", b"e" * 64):
            with self.subTest(head=head), self.assertRaisesRegex(RuntimeError, "closed head drift"):
                verify_closed_record(self.record, self.record, self.head, head)


if __name__ == "__main__":
    unittest.main()
