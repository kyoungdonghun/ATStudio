"""Read a separately pinned CurrentUser approval. No enrollment or provider I/O."""
from contextlib import closing
from datetime import datetime
from hmac import compare_digest
from pathlib import Path
import re
import sqlite3

from package_runner import Plan, Reservations


APPROVAL = "nhn-pc15-approval.dpapi"
CREDENTIALS = "nhn-pc15-credentials.dpapi"
SCOPE = "PC15-NHN-v1/ONE-ADULT/INDIVIDUAL-STANDARD-MONTHLY/TEST-9900-ONCE/TRIAL-2"
FLAGS = ("sender_verified", "billing_verified", "exclusive", "history_reconciled",
         "provider_usage_verified", "disposition_approved")
PINS = {"recipient": "recipient_pin", "toss-test-client": "client_pin",
        "toss-test-secret": "secret_pin"}
# 예약 처리에 필요한 열 이름, 형식, 기본 키 순서와 숨은 열 여부를 대조한다.
LEDGER_COLUMNS = {
    "allocation": [("host", "TEXT", 0, 0), ("snapshot", "TEXT", 0, 0)],
    "usage": [("route", "TEXT", 1, 0), ("reserved", "INTEGER", 0, 0)],
    "holds": [("route", "TEXT", 0, 0), ("event", "TEXT", 1, 0), ("units", "INTEGER", 0, 0)],
}


def _check(ok):
    if not ok:
        raise RuntimeError("PC15 NHN HOLD")


def _folder(mod, path):
    _check(path.is_absolute() and path.resolve(strict=True) == path and path.is_dir())
    mod.db.regular(path)
    mod.db.owner(path)


def _bytes(mod, path, limit):
    mod.db.owner(mod.op.regular(path))
    return mod.mail.monitor.file_bytes(path, limit)


def _ledger(mod, root: Path, plan: Plan, release: str, ledger_id: str, *,
            unused_digest: str | None = None, provisioning: bool = False) -> Reservations:
    snapshot = plan.validate()
    _check(release == mod.db.RELEASE and plan.allocation[3] == 2 and plan.spent[3] == 0)
    path = root / ("nhn-trial-" + plan.month + ".sqlite")
    mod.db.owner(mod.op.regular(path))
    book = Reservations(path, "TRIAL", plan)
    info = book.identity
    _check(ledger_id == f"{info.st_dev}:{info.st_ino}" and info.st_ino
           and 0 < info.st_size <= 1024 * 1024)
    sidecars = [path.with_name(path.name + ext) for ext in ("-wal", "-shm", "-journal")]
    _check(not any(map(mod.mail.present, sidecars)))
    state = mod.op.run_state()
    status = mod.op.status(state)
    if status == "UNUSED":
        _check(unused_digest is not None and
               mod.mail.monitor.digest(mod.mail.monitor.file_bytes(path, 1024 * 1024)) == unused_digest)
        units, holds = 0, []
    else:
        # 소모 후에는 원래 2건의 예약만 확인하고 자격 정보를 다시 열지 않는다.
        _check(not provisioning and status == "CONSUMED_REVIEW_REQUIRED")
        _folder(mod, state)
        _check(_bytes(mod, state / "consumed", 1) == b"1")
        units, holds = 2, [("TRIAL", release, 2, "integer")]
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        _check(db.execute("SELECT type,name FROM sqlite_schema WHERE type!='index' ORDER BY name")
               .fetchall() == [("table", name) for name in sorted(LEDGER_COLUMNS)])
        for table, expected in LEDGER_COLUMNS.items():
            _check(db.execute('SELECT name,type,pk,hidden FROM pragma_table_xinfo(?) ORDER BY cid',
                              (table,)).fetchall() == expected)
        _check(db.execute("PRAGMA integrity_check(1)").fetchall() == [("ok",)])
        _check(db.execute("SELECT * FROM allocation").fetchall() == [("TRIAL", snapshot)]
               and db.execute("SELECT *,typeof(reserved) FROM usage").fetchall()
               == [("TRIAL", units, "integer")]
               and db.execute("SELECT *,typeof(units) FROM holds").fetchall() == holds)
    book._verify_file()
    _check(not any(map(mod.mail.present, sidecars)) and mod.op.status(state) == status)
    return book


def verify_claim(mod, book: Reservations, release: str) -> None:
    """Verify the retained two-unit claim independently of the current approval day."""
    try:
        root = mod.op.private_root()
        info = book.identity
        ledger_id = f"{info.st_dev}:{info.st_ino}"
        _check(book.host == "TRIAL" and book.path.parent == root)
        current = _ledger(mod, root, book.plan, release, ledger_id)
        _check(current.path == book.path)
    except Exception:
        raise RuntimeError("PC15 NHN HOLD") from None


def _read(mod, launcher, trusted_digest, provisioning):
    monitor = mod.mail.monitor
    _check(monitor.exact(trusted_digest))
    root = mod.op.private_root()
    _folder(mod, root)
    sealed = _bytes(mod, root / APPROVAL, 32768)
    _check(compare_digest(monitor.digest(sealed), trusted_digest))
    data = monitor.decode(monitor.dpapi(sealed, decrypt=True))
    _check(data.keys() == {*FLAGS, *PINS.values(), "scope", "release", "day", "reviewed",
                           "binding", "incremental_krw", "plan", "free_remaining", "provider_used",
                           "credentials_digest", "ledger_id", "ledger_digest"})
    day = datetime.now(monitor.KST).date().isoformat()
    _check(data["scope"] == SCOPE and data["release"] == launcher.RELEASE and data["day"] == day
           and all(data[key] is True for key in FLAGS)
           and all(monitor.exact(data[key]) for key in
                   (*PINS.values(), "reviewed", "binding", "credentials_digest", "ledger_digest"))
           and len({data[key] for key in PINS.values()}) == 3
           and data["client_pin"] != mod.edge.OFFLINE and data["recipient_pin"] != mod.edge.OFFLINE_USER
           and type(data["incremental_krw"]) is int and data["incremental_krw"] == 0
           and data["reviewed"] == launcher.fingerprint())
    raw = data["plan"]
    for key in ("allocation", "spent"):
        _check(type(raw[key]) is list)
        raw[key] = tuple(raw[key])
    plan = Plan(**raw)
    plan.validate()
    # The signed-off provider snapshot must cover every remaining share, not just this trial.
    _check(plan.month == day[:7] and plan.allocation[3] == 2 and plan.spent[3] == 0
           and type(data["provider_used"]) is int and type(data["free_remaining"]) is int
           and data["provider_used"] == plan.other + sum(plan.spent)
           and data["free_remaining"] >= plan.total - data["provider_used"])
    pins = root / "routing-pins"
    _folder(mod, pins)
    for name, key in PINS.items():
        raw_pin = _bytes(mod, pins / (name + ".sha256"), 128)
        _check(compare_digest(raw_pin.strip().lower(), data[key].encode("ascii")))
    sealed_keys = _bytes(mod, root / CREDENTIALS, 32768)
    _check(compare_digest(monitor.digest(sealed_keys), data["credentials_digest"]))
    book = _ledger(mod, root, plan, data["release"], data["ledger_id"],
                   unused_digest=data["ledger_digest"], provisioning=provisioning)
    # 파일 측정과 Windows 권한 확인 도중 한국 시간 자정이 지났을 수 있다.
    _check(datetime.now(monitor.KST).date().isoformat() == day)
    enrollment = launcher.Enrollment(data["reviewed"], day, data["recipient_pin"], data["binding"],
                                     True, True, 0, client_pin=data["client_pin"],
                                     secret_pin=data["secret_pin"], approval_digest=trusted_digest,
                                     credentials_digest=data["credentials_digest"], ledger_id=data["ledger_id"])
    if not provisioning:
        return enrollment
    keys = monitor.decode(monitor.dpapi(sealed_keys, decrypt=True))
    _check(keys.keys() == {"app_key", "secret_key", "recipient"})
    recipient = keys["recipient"]
    _check(re.fullmatch(r"[a-z0-9._%+-]{1,64}@gmail\.com", recipient)
           and not recipient.startswith(".") and ".." not in recipient and ".@" not in recipient
           and mod.op.digest(recipient) == enrollment.recipient_pin)
    bridge = mod.nhn.Bridge(dist=launcher.DIST, java=launcher.JAVA, route="TRIAL",
                            binding=enrollment.binding, trial_pin=enrollment.recipient_pin,
                            app_key=keys["app_key"], secret_key=keys["secret_key"])
    _check(datetime.now(monitor.KST).date().isoformat() == day)
    return bridge, recipient, book


def review(mod, launcher, trusted_digest):
    """Only the caller supplies the independently trusted approval ciphertext digest."""
    def checked(provisioning=False):
        try:
            return _read(mod, launcher, trusted_digest, provisioning)
        except Exception:
            raise RuntimeError("PC15 NHN HOLD") from None

    def provision():
        return checked(True)

    return checked(), provision
