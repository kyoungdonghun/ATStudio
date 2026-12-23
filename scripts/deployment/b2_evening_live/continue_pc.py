"""WI020. One additional dated authorization using the original custody and journal."""
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import types


DAY = "2026-12-23"
ORIGINAL = "744f9541f8ee5f938b66beb24468288c2e6d3a53475271dd5acdb92e3d3d5e58"


def load_monitor():
    path = Path(__file__).resolve().with_name("pc_monitor.py")
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != ORIGINAL:
        raise RuntimeError("PIN")
    monitor = types.ModuleType("dated_pc_monitor")
    monitor.__file__ = str(path)
    exec(compile(source, str(path), "exec"), vars(monitor))
    return monitor


m = load_monitor()
HISTORY = m.DAYS
# The old dates are necessary for continuity(), never pass them to offer or observe.
m.DAYS = (*HISTORY, DAY)
START = m.timestamp(DAY, 22, 51)
END = m.timestamp(DAY, 23, 0)
POLL = m.timestamp(DAY, 23, 35)
CUTOFF = m.timestamp(DAY, 23, 50)


class Channel(m.Channel):
    def __call__(self, name, *, nonce=None, body=None):
        if name in ("probe", "status", "ticket"):
            return super().__call__(name, nonce=nonce, body=body)
        m.need(name == DAY + ".json" and nonce is None and body is None, "ROUTE")
        headers = {"Authorization": self.authorization, "Cache-Control": "no-cache"}
        with m.closing(m.http.client.HTTPSConnection("atmusic.co.kr", timeout=10,
                                                     context=m.ssl.create_default_context())) as conn:
            conn.request("GET", m.PREFIX + "status?receipt=" + DAY, headers=headers)
            with conn.getresponse() as response:
                if response.status != 200:
                    return response.status, b""
                raw = response.read(4097)
                m.need(len(raw) <= 4096)
                return response.status, raw


def history(root, public, now):
    # WI016 operator observations. Reject lost journals and unresolved prior alerts.
    for day in HISTORY:
        rows = m.slots(root, public, day, now)
        failed = "2026-12-16" <= day <= "2026-12-18"
        if failed:
            m.need(len(rows) == 8 and rows[-1]["state"] == "UNKNOWN", "HISTORY")
            m.need(not os.path.lexists(root / (day + ".ticket.dpapi")), "HISTORY")
            claim = m.opened(root / (day + ".alert.dpapi"))
            m.need(claim["day"] == day and claim["policy"] == m.POLICY
                   and claim == m.opened(root / (day + ".accepted.dpapi")), "ALERT_HISTORY")
        else:
            m.need(rows and rows[-1]["state"] == "VERIFIED", "HISTORY")
            m.need(not any(os.path.lexists(root / (day + "." + suffix + ".dpapi"))
                           for suffix in ("alert", "accepted")), "ALERT_HISTORY")


def check(root, public, now):
    rows = m.slots(root, public, DAY, now)
    item = {"status": rows[-1]["state"] if rows else "WAITING", "polls": len(rows)}
    for name in ("ticket", "ack", "alert", "accepted"):
        item[name] = os.path.lexists(root / (DAY + "." + name + ".dpapi"))
    return {DAY: item}


def run(operation):
    m.need(operation in ("ready", "tick", "check"))
    root = m.custody()
    with m.locked(root):
        now = time.time()
        public = m.validate(m.opened(root / "enroll.dpapi"))
        if operation == "check":
            return check(root, public, now)
        m.need(str(datetime.fromtimestamp(now, m.KST).date()) == DAY and now < CUTOFF, "DATE")
        history(root, public, now)
        channel = Channel(public)
        if operation == "ready":
            m.need(now < START and not any(root.glob(DAY + ".*")), "WINDOW_OR_CLAIM")
            entry = m.current(public, channel, DAY, time.time)
            m.need(channel(DAY + ".json") == (204, b""), "RECEIPT_ROUTE")
            m.continuity(root, public, DAY, entry["head"])
            m.sign(root, public, m.secrets.token_bytes(32))
            for path, pin in m.ALERT_PINS.items():
                m.pinned(path, pin)
            m.need(time.time() < START, "WINDOW")
            return {"ready": DAY}
        if START <= now < END:
            return {"offer": m.offer(root, public, channel, DAY, time.time)}
        if POLL <= now < CUTOFF:
            # Keep the same exclusive lock for receipt, alert claim and submission.
            # The legacy submit child only accepts the original seven dates.
            return {DAY: m.observe(root, public, channel, DAY, now, m.alert)}
        return {DAY: "WAITING"}


if __name__ == "__main__":
    try:
        m.need(len(sys.argv) == 2)
        result = run(sys.argv[1])
        if sys.stdout is not None:
            print(json.dumps(result, sort_keys=True))
    except BaseException as error:
        if sys.stdout is not None:
            print("HOLD", error.args[0] if type(error) is m.Hold else type(error).__name__)
        sys.exit(1)
