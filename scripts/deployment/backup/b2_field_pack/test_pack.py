"""Local only, no mutations of fixtures or filesystem."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pack


class Tests(unittest.TestCase):
    def setUp(self):
        self.names = sorted(pack.PINS)

    def test_allowlist(self):
        pack.inventory(self.names)

    def test_missing(self):
        with self.assertRaises(ValueError):
            pack.inventory(self.names[1:])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            pack.inventory([self.names[1]] + self.names[1:])

    def test_extra(self):
        with self.assertRaises(ValueError):
            pack.inventory(sorted(self.names + ["local.cfg"]))

    def test_traversal(self):
        with self.assertRaises(ValueError):
            pack.inventory(["../other"] + self.names[1:])

    def test_byte_drift(self):
        for name in self.names:
            with self.subTest(name=name), self.assertRaises(ValueError):
                pack.check(name, b"altered")

    def test_superseded(self):
        self.assertEqual(pack.PINS[pack.HOST + "phases.py"],
                         "e328b95114fd37f1b7d5a8e34aa185ef989401f1ccf6150a5642f0a065b8ef18")
        self.assertEqual(pack.PINS[pack.BASE + "b2_field_db/db_smoke.py"],
                         "674b94fd7d839feeb859bd115f66158d6e3b8390ad529ce4c6ca479e61be8c8b")


if __name__ == "__main__":
    unittest.main()
