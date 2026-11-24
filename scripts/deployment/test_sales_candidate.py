import contextlib
import io
import json
import unittest
from pathlib import Path

import check_sales_candidate as candidate
from test_toss_sales_preflight import candidate as toss_fields


ROOT = Path(__file__).resolve().parents[2]
BIND = "APP_CONSENT_POLICY_BIND_AT_SIGNUP=true\n"


class SalesCandidateTest(unittest.TestCase):
    def run_case(self, mode, data, expected, root=ROOT):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = candidate.main([mode], root, io.StringIO(data))
        result = json.loads(output.getvalue())
        self.assertEqual(result["rule"], expected)
        self.assertEqual(result["production_status"], "HOLD")
        self.assertEqual(status, 0 if expected == "OK" else 2)
        self.assertNotIn("private_fixture", output.getvalue())

    def test_off_and_environment_pairs(self):
        self.run_case("off", BIND, "OK")
        for mode in ("test", "live"):
            body = BIND + "".join(f"{k}={v}\n" for k, v in toss_fields(mode).items())
            self.run_case(mode, body, "OK")
            self.run_case("off", body, "KEYS_PRESENT_WHILE_OFF")

    def test_consent_binding_required_before_packaging(self):
        for body in ("", BIND.replace("true", "false"), BIND.replace("true", "")):
            self.run_case("off", body, "SIGNUP_CONSENT_BINDING_REQUIRED")

    def test_sales_input_does_not_override_existing_template_audit(self):
        self.run_case("off", BIND, "PUBLIC_TEMPLATE_AUDIT_FAILED", ROOT / "no-such-bundle")

    def test_private_input_is_bounded_and_sanitized(self):
        self.run_case("test", BIND + "PRIVATE_TOKEN=private_fixture", "UNEXPECTED_FIELD")
        self.run_case("test", BIND + "bad private_fixture", "INPUT_INVALID")
        self.run_case("off", BIND + "x" * 8193, "INPUT_SIZE")


if __name__ == "__main__":
    unittest.main()
