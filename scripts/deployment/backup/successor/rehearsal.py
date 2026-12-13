"""Local rehearsal adapters for the dated publisher and Windows poller. No live entry points."""
import importlib.util
import json
import secrets
import sqlite3
from contextlib import ExitStack

from plan import BACKUP, B2_MODE, JAR, LIMITS, Plan, check_release, digest, encoded, require, schedule, tables
from backup_protocol import exact_id, timestamp
from pilot_capture_inputs import stamp
from status_transfer import verify_artifact
from test_daily_attached import DailyTests


def dated_copy(module, plan):
    """Load private module instances for a rehearsal without editing the old pilot or its globals."""
    spec = importlib.util.spec_from_file_location("offline_" + module, BACKUP / (module + ".py"))
    copy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(copy)
    copy.POLICY, copy.DAYS, copy.window = plan.name, plan.days, plan.window
    return copy


class OfflineCycle:
    """Single-process synthetic backend, temporary ledgers and an independent in-memory PC."""
    def __init__(self, plan=Plan()):
        self.plan = plan
        self.secret = secrets.token_bytes(32)
        self.server = dated_copy("daily_receipt", plan)
        self.server.FIRST = plan.first
        self.pc = dated_copy("daily_windows", plan)
        self.pc.PREFIX = plan.prefix
        self.db = sqlite3.connect(":memory:")
        self.pc.schema(self.db)
        self.stack = ExitStack()
        self.stack.callback(self.db.close)
        self.spool = {}
        self.probe = (200, plan.probe)
        self.reads = []
        self.alerts = []
        self.active = True
        self.history = {digest(encoded(["prior", n])) for n in range(14)}
        self.published = {}
        self.fixture = DailyTests()

    def __enter__(self):
        # Reuse the established synthetic service backend. Its temporary directory and all
        # Linux/test doubles are owned by this context and unwound on every exit.
        f = self.fixture
        self.stack.callback(f.doCleanups)
        try:
            f.setUp()
            f.config["successor_fixture"] = self.plan.binding()
            f.config["synthetic_services_sha256"] = digest(encoded(f.attach["services"]))
            f.config["online"]["tables"] = tables()
            f.config["limits"].update(LIMITS)
            f.attach["app_jar_sha256"] = JAR
            f.policy = self.plan.policy(f.config, f.pins)
            self.identity = {"policy_sha256": digest(encoded(f.policy))}
            return self
        except BaseException:
            self.stack.close()
            raise

    def __exit__(self, *exc):
        self.stack.close()

    def proof(self, day):
        f = self.fixture
        return dict(mode=dict(B2_MODE), release=self.plan.binding(), b2_marker=True, toss_mode="TEST",
                    capture_quiescent=True, independent_history=True, exclusive_writer=True,
                    services_sha256=digest(encoded(f.attach["services"])),
                    run=self.server.run_id(day), observed_at=self.plan.window(day)[0] + 1,
                    policy_sha256=self.identity["policy_sha256"],
                    snapshots=[*self.history, *self.published.values()], files=300, bytes=11_040_000_000)

    def dispatch(self, day):
        f = self.fixture
        require(day not in self.published, "DUPLICATE_ATTEMPT")
        require(self.plan.policy(f.config, f.pins) == f.policy and
                f.attach["app_jar_sha256"] == JAR, "POLICY_DRIFT")
        f.setup_day(self.plan.days.index(day))
        self.plan.preflight(f.config, f.pins, f.policy, day, f.now, self.proof(day),
                            self.history, self.published)
        return f.run_daily()

    def publish(self, day, exported_at):
        """Sign only a matching pair of claims and a bound release or explicit HOLD."""
        f = self.fixture
        run = self.server.run_id(day)
        start, deadline = self.plan.window(day)
        require(start <= timestamp(exported_at) <= deadline, "PUBLICATION_WINDOW")
        entry = "attempt-" + run
        sched, outer = f.ledger_dir / entry, f.ledger / entry

        def read(path):
            return json.loads(path.read_bytes()) if path.exists() else None

        claim, attachment = read(sched / "claim.json"), read(outer / "claim.json")
        require(isinstance(claim, dict) and isinstance(attachment, dict)
                and read(f.ledger_dir / "identity.json") == self.identity and
                claim["identity"] == self.identity and claim["run_id"] == run == attachment["run_id"]
                and attachment["version"] == 2 and
                attachment["online_config_sha256"] == claim["config_sha256"] == digest(encoded(f.config))
                and attachment["online_approval_sha256"] == exact_id(claim["approval_sha256"])
                and attachment["pins_sha256"] == f.policy["pins_sha256"], "CLAIM_BINDING")
        result, hold = read(sched / "result.json"), read(outer / "hold.json")
        # A first attempt can fail before the service creates any online state.
        # HOLD is a negative claim only. Never construct a substitute success state.
        raw, state = None, None
        if hold is None:
            raw = (f.ledger_dir.parent / "online-state.json").read_bytes()
            state = json.loads(raw)
            schedule.validate_previous(sched, claim, result, self.identity)
            prior = self.history | {s for d, s in self.published.items() if d != day}
            snapshot = check_release(state, f.config["repository_id"], start, exported_at, prior)
        else:
            require(hold.get("online_outcome") == "RECONCILE_SEPARATELY"
                    and hold.get("restore_verified") is False, "UNCERTAIN_HOLD")
        packet = self.server.daily_packet(day, state, raw, claim, result, read(outer / "result.json"),
                                          attachment, hold, self.secret, exported_at)
        name = self.plan.prefix + str(day) + ".json"
        require(self.spool.setdefault(name, (200, packet)) == (200, packet), "IMMUTABLE_RECEIPT")
        if hold is None:
            self.published[day] = snapshot
        return packet

    def get(self, name):
        """In-memory authenticated-route stand-in. A stale pilot probe is a transport failure."""
        require(name in self.plan.names, "UNKNOWN_PATH")
        path = self.pc.PREFIX + name
        self.reads.append(path)
        if name == "probe":
            # The original poller expects ATSMON1 only after a successful probe.
            return (200, b"ATSMON1\n") if self.probe == (200, self.plan.probe) else (0, b"")
        code, packet = self.spool.get(path, (404, b""))
        if code == 200:
            payload = verify_artifact(packet, self.secret, self.plan.name, self.pc.TARGET, self.now)
            day = self.plan.days[self.plan.names.index(name) - 1]
            require(timestamp(payload["exported_at"]) <= self.plan.window(day)[1], "STALE_RECEIPT")
            good = payload["state"].get("last_good")
            if good:
                snapshot = good["snapshot_id"]
                require(timestamp(good["captured_at"]) < self.plan.window(day)[0] + 1740,
                        "CAPTURE_DEADLINE")
                require(snapshot not in self.history, "HISTORICAL_SNAPSHOT")
                if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='receipts'").fetchone():
                    for (raw,) in self.db.execute("SELECT record FROM receipts"):
                        old = verify_artifact(raw, self.secret, self.plan.name, self.pc.TARGET, self.now)
                        require(raw == packet or old["state"].get("last_good", {}).get("snapshot_id")
                                != snapshot, "DUPLICATE_SNAPSHOT")
        return code, packet

    def poll(self, now, *, uncertain=False):
        """Only the local stub can receive a submission. No enrollment or provider adapter."""
        if not self.active:
            return []
        self.now = now

        def send(db, day, reason, test):
            def submit():
                self.alerts.append((day, reason))
                if uncertain:
                    raise TimeoutError("SIMULATED_TIMEOUT")

            # deliver records its historical acceptance label in the disposable test DB only.
            class NoFiles:
                def cleanup(self):
                    pass
            self.pc.deliver(db, day, reason, test, prepare=lambda *_: (NoFiles(), submit))

        results = self.pc.poll(self.db, self, self.secret, now, send)
        self.active = not self.pc.finished(self.db)
        return results
