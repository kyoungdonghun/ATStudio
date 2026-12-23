"""Closed-week rehearsal only. No scheduler, external adapter or operational inputs."""
import sqlite3
from contextlib import closing
from pathlib import Path

from sales_watch import POLICY, Watch, digest, encoded, require


def rehearse(directory, history, *, interrupt=None, day=None):
    """Replay synthetic ticks into one disposable SQLite file. Reopen it on each call.

    A committed claim consumes the sole attempt, even if the receiver never writes.
    The observer transaction is separate from both the claim and the reply.
    """
    watch = Watch()
    observations = []
    for tick, packet in history:
        watch.tick(tick, packet)
        observations.append([tick.isoformat(), None if packet is None else digest(packet)])
    result = watch.finish()
    alerts = result["alerts"]
    require((interrupt is None and day is None) or
            (interrupt in ("after_claim", "lost_reply") and day in alerts), "INVALID_FAULT")
    fingerprint = digest(encoded([POLICY, observations, alerts]))
    events = {date: digest(encoded([fingerprint, date, reason])) for date, reason in alerts.items()}
    path = (Path(directory) / "synthetic.sqlite").absolute()
    # Only the exclusive creator may claim. An empty or damaged file is never a fresh week.
    try:
        path.touch(exist_ok=False)
        first = True
    except FileExistsError:
        first = False
    mode = "rw" if first else "ro"
    with closing(sqlite3.connect(f"{path.as_uri()}?mode={mode}", uri=True)) as db:
        if first:
            with db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE week (id INTEGER PRIMARY KEY, fingerprint TEXT)")
                db.execute("CREATE TABLE claim (day TEXT PRIMARY KEY, event TEXT, ack INTEGER)")
                db.execute("CREATE TABLE observer (day TEXT PRIMARY KEY, event TEXT, status TEXT)")
                db.execute("INSERT INTO week VALUES (1, ?)", (fingerprint,))
                db.executemany("INSERT INTO claim VALUES (?, ?, 0)", events.items())
        # All seven dates are closed. Reopening is observation-only, even after state damage.
        for date, event in events.items():
            if not first or (date == day and interrupt == "after_claim"):
                continue
            with db:
                db.execute("INSERT INTO observer VALUES (?, ?, 'RECEIVED')", (date, event))
            if date == day and interrupt == "lost_reply":
                continue
            with db:
                db.execute("UPDATE claim SET ack=1 WHERE day=?", (date,))

        # Compare one snapshot even if a concurrent first delivery is still in progress.
        db.execute("BEGIN")
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        require(tables == {"week", "claim", "observer"}, "INVALID_JOURNAL")
        require(db.execute("SELECT id, fingerprint FROM week").fetchall() == [(1, fingerprint)],
                "CHANGED_WEEK")
        claim_rows = db.execute("SELECT day, event, ack FROM claim").fetchall()
        observer_rows = db.execute("SELECT day, event, status FROM observer").fetchall()
        claims = {date: (event, ack) for date, event, ack in claim_rows}
        receipts = {date: (event, status) for date, event, status in observer_rows}
        require(len(claims) == len(claim_rows) and len(receipts) == len(observer_rows), "DUPLICATE_EVENT")
        require(receipts.keys() <= claims.keys() == events.keys(), "UNEXPECTED_EVENT")
        for date, event in events.items():
            require(claims[date] in ((event, 0), (event, 1)), "INVALID_CLAIM")
        result["reply"] = {date: "ACK" if ack else "UNKNOWN" for date, (_, ack) in claims.items()}
        result["received"] = {date: receipts.get(date) == (event, "RECEIVED")
                              for date, event in events.items()}
    return result
