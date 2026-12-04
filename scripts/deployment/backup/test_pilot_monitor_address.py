import importlib.util
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch


def installer():
    location = Path(__file__).parent / "daily_native/install.py"
    spec = importlib.util.spec_from_file_location("pilot_install_address", location)
    module = importlib.util.module_from_spec(spec)
    # The Linux group module is unused by the portable address admission tests.
    if sys.platform == "win32":
        with patch.dict(sys.modules, {"grp": ModuleType("grp")}):
            spec.loader.exec_module(module)
    else:
        spec.loader.exec_module(module)
    return module


class PilotMonitorAddressTests(unittest.TestCase):
    def test_requires_one_global_canonical_ipv4(self):
        module = installer()
        self.assertEqual(module.approved_address("8.8.8.8"), "8.8.8.8")
        for value in ("", "0.0.0.0", "0.0.0.0/0", "8.8.8.8/32", "::1", "localhost",
                      "127.0.0.1", "10.0.0.1", "224.0.0.1", "8.8.8.8; deny all"):
            with self.subTest(value=value), self.assertRaises((ValueError, RuntimeError)):
                module.approved_address(value)

    def test_unapproved_peer_stops_before_any_write(self):
        module = installer()
        with patch.object(module.os, "umask"), patch.object(Path, "exists", return_value=False), \
                patch.object(module, "directory") as create:
            with self.assertRaisesRegex(RuntimeError, "PC_IP_CHANGED"):
                module.stage(b"", {}, "1.1.1.1", "8.8.8.8")
            create.assert_not_called()
