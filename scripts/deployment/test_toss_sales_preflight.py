import io
import json
import unittest
from contextlib import redirect_stdout

import toss_sales_preflight as gate


def candidate(mode="test"):
    return {
        "APP_BASE_URL": gate.SITE,
        "TOSS_CLIENT_KEY": mode + "_ck_synthetic",
        "TOSS_SECRET_KEY": mode + "_sk_synthetic",
        "TOSS_BILLING_AUTH_SUCCESS_URL": gate.SITE + "/subscriptions/checkout/success",
        "TOSS_BILLING_AUTH_FAIL_URL": gate.SITE + "/subscriptions/checkout/fail",
    }


class TossCandidateTest(unittest.TestCase):
    def test_explicit_environment(self):
        for mode in ("test", "live"):
            self.assertEqual(gate.check(mode, candidate(mode)), "OK")

    def test_missing_swapped_or_mixed_keys(self):
        for field in gate.KEY_FIELDS:
            for invalid in ("", " ", "live_" + "sk_synthetic", "test_ck_", "test_sk_bad\tkey"):
                with self.subTest(field=field, invalid=invalid):
                    self.assertNotEqual(gate.check("test", candidate() | {field: invalid}), "OK")
        data = candidate()
        self.assertNotEqual(gate.check("test", data | {"TOSS_SECRET_KEY": data["TOSS_CLIENT_KEY"]}), "OK")

    def test_off_has_no_provider_keys(self):
        self.assertEqual(gate.check("off", {}), "OK")
        for field in gate.KEY_FIELDS:
            self.assertNotEqual(gate.check("off", {field: "synthetic"}), "OK")

    def test_authorized_origin_and_exact_callbacks(self):
        for field in ("APP_BASE_URL", *gate.CALLBACK_FIELDS):
            for invalid in ("https://elsewhere.invalid", "http://atmusic.co.kr",
                            candidate()[field] + "?return=1", candidate()[field] + "/"):
                self.assertNotEqual(gate.check("test", candidate() | {field: invalid}), "OK")
        data = candidate()
        data[gate.CALLBACK_FIELDS[0]] = data[gate.CALLBACK_FIELDS[1]]
        self.assertNotEqual(gate.check("test", data), "OK")

    def test_no_external_override(self):
        for field, path in gate.ENDPOINTS.items():
            self.assertEqual(gate.check("test", candidate() | {field: "https://api.tosspayments.com" + path}), "OK")
            self.assertNotEqual(gate.check("test", candidate() | {field: "https://elsewhere.invalid" + path}), "OK")

    def test_cli_defaults_off_and_never_echoes_input(self):
        for args, body, expected in [
            ([], "", "OK"),
            ([], "TOSS_SECRET_KEY=PRIVATE_SENTINEL", "KEYS_PRESENT_WHILE_OFF"),
            (["PRIVATE_SENTINEL"], "", "INVALID_MODE"),
            (["test"], "PRIVATE_SENTINEL=x", "UNEXPECTED_FIELD"),
            (["test"], "TOSS_CLIENT_KEY=x\nTOSS_CLIENT_KEY=PRIVATE_SENTINEL", "INPUT_INVALID"),
            (["test"], "x" * 8193, "INPUT_SIZE"),
        ]:
            output = io.StringIO()
            with redirect_stdout(output):
                exit_code = gate.main(args, io.StringIO(body))
            self.assertEqual(exit_code, 0 if expected == "OK" else 2)
            self.assertEqual(json.loads(output.getvalue())["rule"], expected)
            self.assertNotIn("PRIVATE_SENTINEL", output.getvalue())
