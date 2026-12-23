"""One disposable sales rehearsal. No runtime adapters, parameters or release action."""
import sqlite3
import sys
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().with_name("synthetic-full-restore")))
from sales_watch import GateError, POLICY, SLOTS, TICKS, Watch, digest, encoded, fixture, require


def trial():
    """Tiny independent fixture, not a representation of a customer's records."""
    return dict(members=[7, 41], admins=[1], plans=list(range(1, 7)), next_id=42,
                orders=[["order-7", 7, "KRW", 100, "REFUNDED"]],
                erasures=[], claims=[], inquiries=[], attachments=[],
                rights=[[1, 2, "ZZAAA2600001", digest(b"source")]])


def projected():
    return dict(members=[], admins=[1], plans=list(range(1, 7)), next_id=42, orders=[],
                erasures=[], claims=[], inquiries=[], attachments=[],
                rights=[[1, 2, "ZZAAA2600001", digest(b"source")]])


def archive(slot):
    return {"dump": encoded(trial()), "source": b"source", "stream": b"stream",
            "capture": slot.isoformat().encode("ascii")}


def artifacts(objects):
    files = {name: digest(value) for name, value in objects.items()}
    manifest = digest(encoded(files))
    return dict(dump_sha256=files["dump"], manifest_sha256=manifest,
                content_manifest_sha256=digest(encoded(["content", files])),
                snapshot_id=digest(encoded(["snapshot", manifest])))


def packet(slot):
    records = fixture(slot)
    state = records["worker"]["state"]
    binding = artifacts(archive(slot))
    state["last_good"].update(binding)
    binding["receipt_sha256"] = digest(encoded(state["last_good"]))
    state.update(binding)
    for key in ("inventory", "release", "observer"):
        records[key].update(binding)
    return encoded(records)


WEEK = tuple((tick, packet(slot)) for tick, slot in zip(TICKS, SLOTS))


def evaluate(history):
    # Same observation and event identities as sales_watch_delivery.rehearse.
    watch = Watch()
    observations = []
    for tick, raw in history:
        watch.tick(tick, raw)
        observations.append([tick.isoformat(), None if raw is None else digest(raw)])
    result = watch.finish()
    key = digest(encoded([POLICY, observations, result["alerts"]]))
    events = {day: digest(encoded([key, day, reason])) for day, reason in result["alerts"].items()}
    return result, key, events


@contextmanager
def authority(path, mode):
    try:
        with closing(sqlite3.connect(f"{path.as_uri()}?mode={mode}", uri=True, timeout=2)) as db:
            yield db
    except sqlite3.Error:
        raise GateError("AUTHORITY_UNAVAILABLE") from None


@contextmanager
def exercise():
    # Only a fresh synthetic exercise is provisioned. Neither observation nor
    # dispatch creates a missing authority or resets a consumed reservation.
    with TemporaryDirectory() as sender, TemporaryDirectory() as observer:
        external = Path(observer).resolve() / "authority.sqlite"
        with authority(external, "rwc") as db, db:
            db.execute("CREATE TABLE week(id INTEGER PRIMARY KEY CHECK(id=1), fingerprint TEXT)")
            db.execute("INSERT INTO week VALUES(1, NULL)")
            db.execute("CREATE TABLE claim(day TEXT PRIMARY KEY, event TEXT)")
            db.execute("CREATE TABLE receipt(day TEXT PRIMARY KEY, event TEXT)")
        yield Path(sender) / "sender.log", external


def dispatch(paths, history, *, fault=None):
    """Consume the entire closed week before the first simulated delivery."""
    local, external = paths
    _, key, events = evaluate(history)
    require(fault is None or (events and fault in ("first_claim", "lost_reply")), "BAD_FAULT")
    with authority(external, "rw") as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            require(db.execute("SELECT * FROM week").fetchall() == [(1, None)] and
                    not db.execute("SELECT 1 FROM claim UNION ALL SELECT 1 FROM receipt").fetchone()
                    and not local.exists(), "NO_FRESH_AUTHORITY")
            db.execute("UPDATE week SET fingerprint=?", (key,))
            db.executemany("INSERT INTO claim VALUES(?,?)", events.items())
        with local.open("xb") as journal:
            journal.write(encoded(key) + b"\n")
            if fault == "first_claim":
                return
            for day, event in events.items():
                with db:
                    db.execute("INSERT INTO receipt VALUES(?,?)", (day, event))
                if fault == "lost_reply":
                    return
                journal.write(encoded([day, event]) + b"\n")


def review(paths, history):
    local, external = paths
    result, key, events = evaluate(history)
    with authority(external, "ro") as db:
        db.execute("BEGIN")
        require(db.execute("SELECT * FROM week").fetchall() == [(1, key)], "WEEK_CHANGED")
        require(db.execute("SELECT * FROM claim ORDER BY day").fetchall() == sorted(events.items()),
                "CLAIM_CHANGED")
        rows = db.execute("SELECT * FROM receipt").fetchall()
        require(len(rows) == len(dict(rows)) and set(rows) <= set(events.items()), "RECEIPT_CHANGED")
    expected = encoded(key) + b"\n" + b"".join(encoded(row) + b"\n" for row in events.items())
    try:
        with local.open("rb") as journal:
            intact = journal.read(len(expected) + 1) == expected
    except OSError:
        intact = False
    complete = intact and len(rows) == len(events)
    result.update(claimed=len(events), received=len(rows), replies="COMPLETE" if complete else "UNKNOWN")
    result["hold"] |= not complete
    return result


def evidence(phase):
    after = phase == "before_rollback"
    source = trial()
    if after:
        source.update(members=[], orders=[], erasures=[7, 41])
    return dict(week=WEEK, snapshots=[archive(slot) for slot in SLOTS],
                source=source, provider=[["order-7", 7, "KRW", 100, "REFUNDED"]],
                independent_log=[7, 41] if after else [], target=projected() if after else {},
                media={"source": b"source", "stream": b"stream"},
                target_media={"source": b"source", "stream": b"stream"} if after else {})


def matches_media(actual, expected):
    return (type(actual) is dict and all(type(value) is bytes for value in actual.values())
            and actual == expected)


def check(paths, proof, phase):
    """Compare fresh views against the same fixed baseline on every decision."""
    require(phase in ("before_close", "before_rollback"), "BAD_PHASE")
    require(type(proof) is dict and proof.keys() == {
        "week", "snapshots", "source", "provider", "independent_log", "target", "media", "target_media"
    }, "INCOMPLETE_EVIDENCE")
    require(proof["week"] == WEEK, "WEEK_UNRESOLVED")
    require(not review(paths, proof["week"])["hold"], "WEEK_UNRESOLVED")
    require(type(proof["snapshots"]) is list and len(proof["snapshots"]) == len(SLOTS), "INCOMPLETE_WEEK")
    for slot, objects in zip(SLOTS, proof["snapshots"]):
        require(type(objects) is dict and objects.keys() == archive(slot).keys()
                and all(type(value) is bytes for value in objects.values())
                and artifacts(objects) == artifacts(archive(slot)),
                "DAMAGED_SNAPSHOT")
    latest = proof["snapshots"][-1]
    # Never offer an unsuppressed pre-close backup as the rollback candidate.
    expected = trial()
    require(encoded(proof["provider"]) == encoded(expected["orders"]), "PROVIDER_DRIFT")
    after = phase == "before_rollback"
    if after:
        expected = dict(projected(), erasures=[7, 41])
    require(encoded(proof["independent_log"]) == encoded(expected["erasures"]), "ERASURE_DRIFT")
    require(encoded(proof["source"]) == encoded(expected), "SOURCE_DRIFT")
    retained = {key: latest[key] for key in ("source", "stream")}
    require(matches_media(proof["media"], retained), "MEDIA_DRIFT")
    require(matches_media(proof["target_media"], retained if after else {}), "TARGET_MEDIA_DRIFT")
    require(encoded(proof["target"]) == encoded(projected() if after else {}), "TARGET_DRIFT")
    return "SYNTHETIC_COMPARISON_ONLY"


if __name__ == "__main__":
    require(len(sys.argv) == 1, "NO_ARGUMENTS")
    with exercise() as paths:
        dispatch(paths, WEEK)
        print("SIMULATED_WEEK", review(paths, WEEK))
        for phase in ("before_close", "before_rollback"):
            print(phase, check(paths, evidence(phase), phase))
    print("PRODUCTION_HOLD")
