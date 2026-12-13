"""Explicit TLS and alert adapters. No ambient credentials, sender or active schedule."""

import base64
from contextlib import closing
from datetime import date, datetime, timedelta
import http.client
import re
import ssl
from typing import Callable

from backup_protocol import digest, encoded, require
from daily_receipt import KST
from daily_windows import ERROR_CODES, HOST
from status_transfer import MAX_BYTES


def _routes(first: date) -> tuple[str, set[str]]:
    require(type(first) is date and date(2026, 12, 13) <= first <= date.max - timedelta(days=6),
            "B2E_FIRST")
    return f"ats-b2e-{first:%Y%m%d}", {str(first + timedelta(days=i)) for i in range(7)}


class ReceiptReader:
    """Fixed-origin, no-redirect HTTPS request with the evening policy as username."""

    def __init__(self, first: date, username: str, password: str, *,
                 connect: Callable[..., http.client.HTTPSConnection]) -> None:
        policy, days = _routes(first)
        require(username == policy and type(password) is str and
                re.fullmatch(r"[A-Za-z0-9_-]{43}", password), "B2E_HTTP_CREDENTIAL")
        prefix = f"/.well-known/atstudio-backup-pilot/{policy}/"
        self._allowed = {prefix + "probe", *(prefix + d + ".json" for d in days)}
        self._connect = connect
        self._auth = "Basic " + base64.b64encode(f"{username}:{password}".encode()).decode()

    def __call__(self, path: str) -> tuple[int, bytes]:
        require(path in self._allowed, "B2E_ROUTE")
        try:
            context = ssl.create_default_context()
            require(context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED, "B2E_TLS")
            with closing(self._connect(HOST, timeout=10, context=context)) as conn:
                conn.request("GET", path, headers={"Authorization": self._auth,
                                                   "Cache-Control": "no-cache"})
                with conn.getresponse() as response:
                    if response.status != 200:
                        return response.status, b""
                    return 200, response.read(MAX_BYTES + 1)
        except Exception:
            return 0, b""


class AlertRoute:
    """Use only as the monitor's claimed submit callback. No previous mail approval."""

    def __init__(self, first: date, *, clock: Callable[[], float],
                 authorized: Callable[[str, str], bool],
                 send: Callable[[str, str, str, str], bool]) -> None:
        self.policy, self.days = _routes(first)
        self.clock, self.authorized, self.send = clock, authorized, send

    def __call__(self, policy: str, label: str, reason: str) -> bool:
        require(policy == self.policy and label in self.days and reason in ERROR_CODES,
                "B2E_ALERT")
        month = datetime.fromtimestamp(self.clock(), KST).strftime("%Y-%m")
        require(self.authorized(policy, month) is True, "B2E_ALERT_AUTHORITY")
        claim = digest(encoded([policy, label, "B2_EVENING_BACKUP_ALERT"]))
        require(datetime.fromtimestamp(self.clock(), KST).strftime("%Y-%m") == month,
                "B2E_ALERT_MONTH_CHANGED")
        return self.send(policy, label, ERROR_CODES[reason], claim) is True
