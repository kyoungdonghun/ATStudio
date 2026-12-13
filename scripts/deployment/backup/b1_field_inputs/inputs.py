"""Host-private WI045 input and receipt checks. The operator authenticates every call."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time
import types

PILOT = "ats-pilot-20261205"
LIB = Path("/usr/local/lib/atstudio-backup")
BASE = Path("/var/lib/atstudio-backup") / PILOT
SPOOL = Path("/var/lib/atstudio-daily-receipts") / PILOT
OLD = BASE.parent / "wi009-pilot-20261203"
RUN = "d00f37964a464153aa98007f067dc009"
GEN = "be9994bc8b230c445bdb5472ec7420ef30180267a051bbcaf762e3ff85e47703"
DAILY = "b59e571059a4034c91aad77118a8a1a8962d37d8e698e1716de5cdb006ef09b3"
ENTRY = "50ef8c30a913953920f0b2fe2b88f83cf65c50c7dd1bde41d2f7d5512fae40d6"
ADAPTER = "585b5c2d774a6ffd38ce3fae4a2e75a68fe98cb244034f804c366d5a3a3a56f4"
CUSTODY = "56f66dd84d148f8aae80d782de270110c650f382637ca588b6738bfcc5345c10"
JAR = Path("/opt/atstudio/releases/20261123-b1-library/app.jar")
JAR_SHA = "d467986d176b78d8eec14994dac578ef93b07bce4cb3b9c59c9a9336c6998bb3"
REF = BASE / "release-bindings" / GEN / "source-baseline.json"
BOX = Path("/var/lib/atstudio-online-trial/aed2373137714335a41a3be0d6c607c7/mailbox")
STATE = BOX.parent / "state_dir"
LOCK = Path("/run/atstudio-operations/operations.lock")
SCOPE = "REQ-20261213-ATS-005/WI-20261213-ATS-038"
RECEIPTS = (
    "d290e6db382ac7f805771246601f5eef90ac17bde6182054d09dae9d5c4bb3c2",
    "82f23e29e95e87cf70902ecbb3b426a2040ebac037c69c4c932d41ae3a93ce4b",
    "d766f412f045a989b1b6fe25150ce94a0b6648fe0ab1bb15d8d591a5560d54ab",
    "cc67c3882c8777759f235f985db72eff7435ca477966b6f28bb9b21f21012624",
    "5a75be232ac1e98e6d504e69f026dfd204d92ab304cbd15459c69f62f33c07ee",
    "d07a595699e54bf25998d9ad87bb973e6496e21136b67f616fe1240fa85bda7d",
    "b19639c276687c8957393e2740e51669b99b1f3ee50aae284f7ce067d4228784",
)


class Hold(Exception):
    """Only fixed codes may leave the host."""


def need(ok: object, reason: str) -> None:
    if not ok:
        raise Hold(reason)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def encoded(data: object) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def trusted(path: Path) -> Path:
    for p in (*reversed(path.parents), path):
        info = p.lstat()
        need(info.st_uid == 0 and not info.st_mode & 0o022
             and not stat.S_ISLNK(info.st_mode), "CUSTODY")
    return path


def read(path: Path, cap: int = 1024**2) -> bytes:
    first = trusted(path).lstat()
    need(stat.S_ISREG(first.st_mode) and first.st_nlink == 1 and first.st_size <= cap, "FILE")
    with path.open("rb") as stream:
        need(os.path.samestat(first, os.fstat(stream.fileno())), "OPEN")
        raw = stream.read(cap + 1)
    after = path.lstat()
    need(len(raw) == first.st_size and os.path.samestat(first, after)
         and first.st_ctime_ns == after.st_ctime_ns and after.st_nlink == 1, "DRIFT")
    return raw


def pilot() -> tuple:
    """Admit only the installed December 6 source tree for the pre-stage read."""
    code = LIB / PILOT / GEN
    raw = read(code / "custody.json")
    need(sha(raw) == DAILY, "DAILY")
    pins = json.loads(raw)
    need({p.name for p in code.iterdir()} == set(pins) | {"custody.json"}, "DAILY_TREE")
    for name, pin in pins.items():
        need(sha(read(code / name)) == pin, "DAILY_FILE")
    need(not {k[:-3] for k in pins if k.endswith(".py")}.intersection(sys.modules), "IMPORT")
    sys.path.insert(0, str(code))
    import live_service_capture as live
    import outer_recovery as outer
    import online_monitor_evidence as monitor
    marker = json.loads(read(OLD / "capture.entered"))
    matches = [p for p in OLD.glob("inputs-*/online-v2.json")
               if sha(read(p)) == marker["config_sha256"]]
    need(marker["run"] == RUN and len(matches) == 1, "PILOT")
    config = json.loads(read(matches[0]))
    need(sha(encoded(config)) == marker["config_sha256"], "PILOT_CONFIG")
    return types.SimpleNamespace(live=live, outer=outer, policy=monitor), config


def worker() -> types.ModuleType:
    """Use the same frozen import boundary as the isolated service."""
    root = LIB / "b1-owner" / ENTRY
    source = read(root / "adapter.py", 65536)
    need(sha(source) == ADAPTER and sha(read(root / "entry.py")) == ENTRY, "OWNER")
    adapter = types.ModuleType("wi037_adapter")
    exec(compile(source, str(root / "adapter.py"), "exec"), vars(adapter))
    job = adapter.load(adapter.ROOT, adapter.WORKER)
    job.custody(CUSTODY)
    return job


def history() -> tuple[list, str]:
    """Reproduce WI001 membership using its seven signed receipt digests."""
    old = json.loads(read(BASE / "storage-baseline.json"))["original_snapshots"]
    need(type(old) is list and len(old) == 7, "OLD")
    ids = list(old)
    for day, expected in enumerate(RECEIPTS, 5):
        raw = read(SPOOL / f"2026-12-{day:02}.json")
        need(sha(raw) == expected, "RECEIPT")
        ids.append(json.loads(raw)["payload"]["state"]["last_good"]["snapshot_id"])
    need(len(set(ids)) == 14 and all(re.fullmatch("[0-9a-f]{64}", i) for i in ids), "HISTORY")
    return sorted(ids), ids[-1]


def idle(config: dict) -> None:
    """Check existing lock files without creating or acquiring a lock."""
    locks = Path("/proc/locks").read_text().splitlines()
    for path in (LOCK, STATE / "live-service-ledger" / "operation.guard"):
        info = trusted(path).stat()
        token = f"{os.major(info.st_dev):02x}:{os.minor(info.st_dev):02x}:{info.st_ino}"
        need(stat.S_ISREG(info.st_mode) and not info.st_mode & 0o077 and info.st_nlink == 1
             and not any(token in line.split() for line in locks), "BUSY")
    need(Path(config["lock_file"]) == LOCK and Path(config["state_dir"]) == STATE
         and Path(config["online"]["bridge_dir"]) == BOX, "SOURCE_PATHS")
    need(BOX.resolve(strict=True) == BOX, "BOX")
    folders = ("requests", "claims", "responses", "captures")
    for p in (BOX, *(BOX / k for k in folders)):
        st = p.lstat()
        need(stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o700
             and (st.st_uid, st.st_gid) == (config["online"]["app_uid"],
                                            config["online"]["app_gid"]), "BOX")
    slots = [{p.name for p in (BOX / k).glob("*.json")} for k in folders[:3]]
    need(slots[0] == slots[1] == slots[2], "PENDING")
    for state in (BOX / "captures").glob("*/state.json"):
        need(not state.parent.is_symlink() and not state.is_symlink() and state.stat().st_size <= 65536
             and json.loads(state.read_bytes())["status"] in {"RELEASED", "ABORTED", "ABANDONED"},
             "HELD_CAPTURE")
    header = b"ATS-CONTINUITY-1\n-\nEMPTY\n"
    marker = BOX.parent / "continuity/capture.state"
    need(marker.resolve(strict=True) == marker and marker.read_bytes()
         == header + b"SHA256:" + sha(header).encode() + b"\nEND\n", "HELD")


def db_probe(config: dict) -> None:
    """Do not print rows or errors. Use the original backup account and rollback."""
    online = config["online"]
    need(online["schema"] == "atstudio_prod" and len(online["tables"]) == 43, "SCHEMA")
    defaults = "--defaults-extra-file=" + config["mysql_defaults_file"]
    for name in ("mysql", "mysqldump"):
        binary = Path(online[name + "_binary"])
        need(sha(read(binary, 128 * 1024**2)) == online[name + "_sha256"], "DB_TOOL")

    def invoke(argv: list, reason: str) -> bytes:
        proc = subprocess.run(argv, capture_output=True, timeout=8, stdin=subprocess.DEVNULL)
        need(proc.returncode == 0, reason)
        return proc.stdout

    def query(sql: str, reason: str) -> str:
        statement = "SET SESSION TRANSACTION READ ONLY; START TRANSACTION READ ONLY; "
        return invoke([online["mysql_binary"], defaults, "--batch", "--skip-column-names",
                       "--execute=" + statement + sql + "; ROLLBACK"], reason).decode().strip()

    tables = query("SELECT TABLE_NAME,TABLE_TYPE,COALESCE(ENGINE,'') FROM information_schema.TABLES "
                   "WHERE TABLE_SCHEMA='atstudio_prod' ORDER BY TABLE_NAME", "TABLE_ACCESS")
    need(tables.splitlines() == [k + "\tBASE TABLE\tInnoDB" for k in online["tables"]], "TABLES")
    need(query("SELECT COUNT(*) FROM atstudio_prod.tracks WHERE audio_processing_state IN "
               "('PENDING','PROCESSING') OR pending_audio_file IS NOT NULL OR claimed_audio_file "
               "IS NOT NULL OR audio_claim_token IS NOT NULL", "TRACK_ACCESS") == "0", "MEDIA_BUSY")
    need(query("SELECT COUNT(*) FROM atstudio_prod.storage_mutations WHERE state IS NULL OR "
               "state <> 'DONE'", "JOURNAL_ACCESS") == "0", "JOURNAL_BUSY")
    invoke([online["mysqldump_binary"], defaults, "--no-data", "--single-transaction",
            "--routines", "--events", "--triggers", "--no-tablespaces", "atstudio_prod"],
           "DUMP_ACCESS")


def services(job: object, config: dict, baseline: str) -> None:
    source = dict(config, daily_source_baseline=dict(path=str(REF), sha256=baseline),
                  cost_model=job.live.online.DAILY_COST_MODEL)
    need(Path(config["release_root"]) == JAR.parent
         and Path(config["release_link"]).resolve(strict=True) == JAR.parent, "RELEASE")
    with trusted(JAR).open("rb") as stream:
        need(hashlib.file_digest(stream, "sha256").hexdigest() == JAR_SHA, "JAR")
    job.live.daily_services(source, str(JAR))


def source_bounds(config: dict) -> dict:
    need(config["public_root"] == "/srv/atstudio/public"
         and config["private_root"] == "/srv/atstudio/private"
         and config["settings"] == ["/var/lib/atstudio/tmp"], "ROOTS")
    count = size = entries = 0
    for root in (config["public_root"], config["private_root"], config["release_root"],
                 config["settings"][0]):
        need(Path(root).resolve(strict=True) == Path(root), "SOURCE")
        for path in Path(root).rglob("*"):
            info = path.lstat()
            entries += 1
            need(entries <= 12000 and (stat.S_ISDIR(info.st_mode)
                 or (stat.S_ISREG(info.st_mode) and root != config["settings"][0])), "SOURCE")
            if stat.S_ISREG(info.st_mode):
                count += 1
                size += info.st_size
    estimate = math.ceil((count + 3) * .865 + 2 * size / (32768 * 1024) + 360)
    need(size < 11_800_000_000 and estimate <= 1650, "SOURCE_LIMIT")
    return dict(source_bytes=size, files=count, estimated_seconds=estimate)


def pins(job: object, config: dict, ids: list, last: str, staged: bool) -> dict:
    """Observe the released state and its predecessor record without claiming any lock."""
    idle(config)
    baseline = sha(read(REF))
    services(job, config, baseline)
    before = job.outer.raw_state(config)
    state = json.loads(before)
    job.policy.released_capture(state)
    need(state["snapshot_id"] == last and state["last_good"]["repository_id"]
         == config["repository_id"] and encoded(state) == before, "PRIOR_STATE")
    entry = job.outer.ledger(config) / ("attempt-" + state["run_id"])
    _, result = job.outer.validate_complete(entry)
    need(result["state_sha256"] == sha(before) and result["service_identity_unchanged"] is True
         and read(entry / "result.json") == encoded(result), "PRIOR_RESULT")
    job.outer.attempt_custody(json.loads(read(entry / "config.json")), state["run_id"])
    data = dict(config_sha256=sha(encoded(config)), baseline_sha256=baseline,
                historical_sha256=sha(encoded(ids)), prior_state_sha256=sha(before),
                prior_result_sha256=sha(encoded(result)), custody_sha256=CUSTODY,
                repository_sha256=sha(config["repository_id"].encode()))
    for key in ("machine_sha256", "boot_sha256"):
        data[key] = config["online"][key]
    if staged:
        need(not os.path.lexists(job.EXTERNAL) and not os.path.lexists(job.BASE / "attempt"),
             "ALREADY_USED")
        units = Path("/etc/systemd/system")
        data.update(unit_sha256=sha(read(units / job.policy.WORKER)),
                    cache_unit_sha256=sha(read(units / "atstudio-b1-final-cache.service")))
    need(job.outer.raw_state(config) == before, "STATE_CHANGED")
    idle(config)
    return data


def authority(job: object, payload: dict, observed: dict, repository: str, now: float) -> tuple:
    """Only substitute the measured private ID for its public commitment."""
    a = payload["authority"].copy()
    terms = payload["terms"].encode()
    need(0 < len(terms) <= 32768 and sha(terms) == a["terms_sha256"], "TERMS")
    need(set(observed) == job.policy.PINS - {"terms_sha256", "repository_id"}
         | {"repository_sha256"} and "repository_id" not in a
         and all(a.get(k) == v for k, v in observed.items()), "PIN_DRIFT")
    need(a.pop("repository_sha256") == sha(repository.encode()), "REPOSITORY")
    a["repository_id"] = repository
    job.policy.authorize(a, now)
    need(a["approval_ref"] == SCOPE and job.timestamp(a["not_after"]) - now >= 1710, "WINDOW")
    return a, terms, sha(encoded(a))


def store(job: object, a: dict, terms: bytes, ids: list, pin: str) -> None:
    """Retain any partial installation. Re-entry is never an overwrite."""
    root = job.EXTERNAL
    trusted(root.parent)
    root.mkdir(mode=0o700)
    job.sync_dir(root.parent)
    job.rt.create_bytes(root / "terms.md", terms)
    job.rt.create_bytes(root / "historical.json", encoded(ids))
    job.rt.create_bytes(root / "authority.json", encoded(a))
    job.sync_dir(root)
    need(job.record(root / "authority.json", pin) == a and read(root / "terms.md") == terms
         and job.record(root / "historical.json", a["historical_sha256"]) == ids, "READBACK")


def control(job: object, mode: str, payload: dict, observed: dict, config: dict, ids: list) -> dict:
    writing = mode == "prepare"
    need(mode in {"review", "prepare"} and set(payload) ==
         ({"authority", "terms"} | ({"authority_sha256"} if writing else set())), "REQUEST")
    a, terms, pin = authority(job, payload, observed, config["repository_id"], time.time())
    if writing:
        need(pin == payload["authority_sha256"], "AUTHORITY_DRIFT")
    cfg = job.prepare_config(a, ids)
    before = json.loads(job.outer.raw_state(cfg))
    need(not os.path.lexists(job.outer.ledger(cfg) / ("attempt-" + a["run_id"])), "CLAIM")
    if writing:
        with job.outer.gate(cfg) as owner:
            job.policy.predecessor(a, ids, before, job.tip(cfg, owner))
            job.policy.authorize(a, time.time())
            need(job.timestamp(a["not_after"]) - time.time() >= 1710, "WINDOW")
            store(job, a, terms, ids, pin)
    else:
        job.policy.predecessor(a, ids, before, dict(record_sha256=a["prior_result_sha256"],
                                                   state_sha256=a["prior_state_sha256"]))
    return dict(status="PREPARED" if writing else "REVIEW_ONLY", authority_sha256=pin)


def release(job: object, state: dict, marker: dict) -> None:
    """Bind the Java release, original request, claim and reply to the verified receipt."""
    folder = BOX / "captures" / state["capture_id"]
    need(job.read(folder / "verified-receipt.json", 65536) == encoded(state["last_good"])
         and json.loads(job.read(folder / "release.json", 65536)) == marker, "RELEASE_BYTES")
    matches = 0
    for path in (BOX / "requests").glob("*.json"):
        raw = job.read(path, 65536)
        req = json.loads(raw)
        if req.get("action") != "RELEASE" or req.get("capture_id") != state["capture_id"]:
            continue
        matches += 1
        response = json.loads(job.read(BOX / "responses" / path.name, 65536))
        need(job.read(BOX / "claims" / path.name, 65536) == raw
             and path.name == req["request_id"] + ".json"
             and req["version"] == response["version"] == 1
             and req["protocol"] == response["protocol"] == "ats-online-v1"
             and all(req[k] == state[k] for k in ("manifest_sha256", "dump_sha256",
                                                   "receipt_sha256", "capture_id"))
             and all(response[k] == req[k] for k in ("capture_id", "receipt_sha256", "request_id"))
             and response["request_sha256"] == sha(raw) and response["status"] == "RELEASED",
             "RELEASE_REPLY")
    need(matches == 1, "RELEASE_COUNT")


def listings(job: object, folder: Path, ids: list, expected: list, pin: str) -> None:
    reports = {}
    for path in folder.glob("internal-storage-*.json"):
        digest = path.name[len("internal-storage-"):-5]
        value = job.record(path, digest)
        count = len(value["snapshots"])
        need(count not in reports and count in {14, 15}, "LIST_COUNT")
        job.policy.inventory(ids if count == 14 else expected, value["snapshots"])
        reports[count] = digest
    need(set(reports) == {14, 15} and reports[14] == pin, "LIST_EVIDENCE")


def verify(job: object, payload: dict, config: dict, ids: list) -> dict:
    """Reconcile retained evidence independently. Do not call storage, capture or restore."""
    need(set(payload) == {"authority_sha256"}, "REQUEST")
    a = job.record(job.EXTERNAL / "authority.json", job.exact_id(payload["authority_sha256"]))
    need(a["approval_ref"] == SCOPE and sha(read(job.EXTERNAL / "terms.md")) == a["terms_sha256"]
         and job.record(job.EXTERNAL / "historical.json", a["historical_sha256"]) == ids
         and sha(encoded(config)) == a["config_sha256"] and sha(read(REF)) == a["baseline_sha256"]
         and config["repository_id"] == a["repository_id"], "BINDING")
    idle(config)
    services(job, config, a["baseline_sha256"])
    folder = job.BASE / "attempt"
    base = job.record(folder / "storage-baseline.json")
    handoff = job.record(folder / "b1-pins.json")
    expected = job.policy.b1_cutover.original(base)
    evidence = base["b1"]
    state = evidence["state"]
    job.policy.authorize(a, job.timestamp(handoff["historical_observed_at"]))
    need(expected[:-1] == ids and state["run_id"] == a["run_id"]
         and state["last_good"]["repository_id"] == a["repository_id"]
         and job.timestamp(handoff["historical_observed_at"]) <= job.timestamp(state["captured_at"])
         and job.timestamp(state["updated_at"]) < job.timestamp(a["not_after"])
         and handoff == dict(historical_observed_at=handoff["historical_observed_at"],
                             historical_sha256=a["historical_sha256"],
                             predecessor_sha256=sha(encoded(state)),
                             b1_result_sha256=sha(encoded(evidence["result"])))
         and evidence["claim"]["predecessor"] == dict(record_sha256=a["prior_result_sha256"],
                                                      state_sha256=a["prior_state_sha256"]),
         "SEQUENCE")
    cfg = job.record(folder / "online-v2.json", state["config_sha256"])
    need(cfg["final_authority"] == a and cfg["final_ids"] == ids
         and cfg["state_dir"] == config["state_dir"] and cfg["lock_file"] == config["lock_file"]
         and cfg["online"]["bridge_dir"] == str(BOX), "FINAL_CONFIG")
    original = job.outer.ledger(cfg) / ("attempt-" + state["run_id"])
    job.outer.attempt_custody(cfg, state["run_id"])
    claim, result = job.outer.validate_complete(original)
    need(claim == evidence["claim"] and result == evidence["result"]
         and job.outer.raw_state(cfg) == encoded(state), "LEDGER")
    release(job, state, evidence["release"])
    listings(job, folder, ids, expected, cfg["final_listing_sha256"])
    idle(config)
    need(job.outer.raw_state(cfg) == encoded(state), "POST_STATE")
    return dict(status="RELEASE_VERIFIED", historical=14, additional=1,
                baseline_sha256=sha(encoded(base)), handoff_sha256=sha(encoded(handoff)),
                restore_verified=False)


def dispatch(mode: str, payload: dict) -> dict:
    need(mode in {"preview", "inspect", "review", "prepare", "verify"}
         and type(payload) is dict and len(encoded(payload)) <= 65536, "REQUEST")
    if mode == "preview":
        job, config = pilot()
    else:
        job = worker()
        config, _ = job.observe.previous_config()
    ids, last = history()
    if mode == "verify":
        return verify(job, payload, config, ids)
    observed = pins(job, config, ids, last, mode != "preview")
    if mode in {"preview", "inspect"}:
        need(not payload, "REQUEST")
        bounds = source_bounds(config)
        db_probe(config)
        idle(config)
        return dict(status="PREVIEW" if mode == "preview" else "INSPECTED",
                    pins=observed, history_count=14, db_read=True, **bounds)
    return control(job, mode, payload, observed, config, ids)


def main(mode: str, payload: dict) -> dict:
    """One short-lived process per operator call. Never expose arbitrary exception text."""
    try:
        need(sys.platform == "linux" and os.geteuid() == 0 and sys.version_info[:2] == (3, 12)
             and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
             and not sys.flags.optimize and sys.pycache_prefix is None, "NATIVE")
        sys.path[:] = ["/usr/lib/python3.12", "/usr/lib/python3.12/lib-dynload"]
        os.umask(0o077)
        signal.alarm(45)
        try:
            return dispatch(mode, payload)
        finally:
            signal.alarm(0)
    except Hold as exc:
        return dict(status="HOLD", reason=str(exc))
    except (Exception, SystemExit) as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        return dict(status="HOLD", reason="INPUT_CHECK", line=tb.tb_lineno)
