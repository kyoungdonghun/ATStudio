"""Offline check of the selected Toss environment fields; never calls a provider."""

import json
import re
import sys

from validate_bundle import AuditError, TARGET, parse_env


SITE = "https://atmusic.co.kr"
CALLBACK_FIELDS = ("TOSS_BILLING_AUTH_SUCCESS_URL", "TOSS_BILLING_AUTH_FAIL_URL")
KEY_FIELDS = ("TOSS_CLIENT_KEY", "TOSS_SECRET_KEY")
ENDPOINTS = {
    "TOSS_BILLING_ISSUE_URL": "/v1/billing/authorizations/issue",
    "TOSS_BILLING_CHARGE_URL": "/v1/billing/{billingKey}",
    "TOSS_BILLING_DELETE_URL": "/v1/billing/{billingKey}",
    "TOSS_PAYMENT_LOOKUP_BY_ORDER_ID_URL": "/v1/payments/orders/{orderId}",
    "TOSS_CANCEL_URL": "/v1/payments/{paymentKey}/cancel",
}
FIELDS = {"APP_BASE_URL", *CALLBACK_FIELDS, *KEY_FIELDS, *ENDPOINTS}


def check(mode, env):
    if mode not in ("off", "test", "live"):
        return "INVALID_MODE"
    if env.keys() - FIELDS:
        return "UNEXPECTED_FIELD"
    if mode == "off":
        return "KEYS_PRESENT_WHILE_OFF" if any(env.get(k) for k in KEY_FIELDS) else "OK"
    for field, kind in zip(KEY_FIELDS, ("ck", "sk")):
        if not re.fullmatch(rf"{mode}_{kind}_[A-Za-z0-9_-]+", env.get(field, "")):
            return "KEY_ENVIRONMENT_OR_ROLE"
    if env.get("APP_BASE_URL") != SITE:
        return "SITE_ORIGIN"
    for field in CALLBACK_FIELDS:
        if env.get(field) != TARGET[field].replace("https://__APP_FQDN__", SITE):
            return "CALLBACK"
    for field, path in ENDPOINTS.items():
        if field in env and env[field] != "https://api.tosspayments.com" + path:
            return "PROVIDER_ENDPOINT"
    return "OK"


def main(args, source):
    if args and args not in (["off"], ["test"], ["live"]):
        rule = "INVALID_MODE"
    elif source.isatty():
        rule = "PIPE_REQUIRED"
    else:
        try:
            data = source.read(8193)
            rule = "INPUT_SIZE" if len(data) > 8192 else check(
                args[0] if args else "off", parse_env(data)
            )
        except (AuditError, UnicodeError, OSError):
            rule = "INPUT_INVALID"
    print(json.dumps({"input_shape": "PASS" if rule == "OK" else "HOLD", "rule": rule}))
    return 0 if rule == "OK" else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], sys.stdin))
