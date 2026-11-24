"""Local settings gate for the Gradle sales-candidate packaging task."""

import json
import sys
from pathlib import Path

import toss_sales_preflight
from validate_bundle import AuditError, parse_env, validate


def check_candidate(root, mode, source):
    if source.isatty():
        return "PIPE_REQUIRED"
    try:
        raw = source.read(8193)
        if len(raw) > 8192:
            return "INPUT_SIZE"
        settings = parse_env(raw)
    except (AuditError, UnicodeError, OSError):
        return "INPUT_INVALID"
    if settings.pop("APP_CONSENT_POLICY_BIND_AT_SIGNUP", None) != "true":
        return "SIGNUP_CONSENT_BINDING_REQUIRED"
    rule = toss_sales_preflight.check(mode, settings)
    if rule != "OK":
        return rule
    if validate(root)["template_status"] != "PASS":
        return "PUBLIC_TEMPLATE_AUDIT_FAILED"
    return "OK"


def main(args, root, source):
    rule = check_candidate(root, args[0], source) if len(args) == 1 else "INVALID_MODE"
    print(json.dumps({"candidate_inputs": "PASS" if rule == "OK" else "HOLD",
                      "rule": rule, "production_status": "HOLD"}))
    return 0 if rule == "OK" else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], Path(__file__).resolve().parents[2], sys.stdin))
