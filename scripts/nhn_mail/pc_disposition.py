"""Private PC15 comparison seal and explicit local disposition. No entry point."""
from hashlib import sha256
import json
from pathlib import Path
import re

from package_runner import Plan, Reservations

PROOF = "comparison.dpapi"
VERSION = "pc15-nhn-v2"
SUMMARY = b"PC15 NHN TEST STANDARD MONTHLY KRW 9900 x1 MATCHED INBOX x2 LOCAL DISPOSITION"
MARKERS = {"started", "verification.claim", "verification.accepted", "receipt.claim", "receipt.accepted"}
RECORDS = {f"{kind}.nhn.{stage}.dpapi" for kind in ("verification", "receipt")
           for stage in ("attempt", "result")}
BASE = {"consumed", "exclusive.lock", "matched", "mail", "database"}


def require(ok):
    if not ok:
        raise RuntimeError("PC15 disposition held")


def exact(directory, names):
    require({child.name for child in directory.iterdir()} == names)


def check_root(mod, state):
    require(state == mod.op.run_state())
    mod.approval._folder(mod, state.parent)
    mod.db.validate(state / "database")
    require(mod.op.status(state) == "CONSUMED_REVIEW_REQUIRED")


def copies(mod):
    return (mod.approval.APPROVAL, mod.approval.CREDENTIALS)


def copy_digest(mod, state, name):
    require(name in copies(mod))
    return sha256(mod.approval._bytes(mod, state.parent / name, 32768)).hexdigest()


def claim_snapshot(mod, book: Reservations) -> dict[str, str]:
    """Bind the original consumed allocation without provisioning again."""
    mod.approval.verify_claim(mod, book, mod.db.RELEASE)
    digest = sha256(mod.mail.monitor.file_bytes(book.path, 1024 * 1024)).hexdigest()
    book._verify_file()
    return dict(plan=book.plan.validate(), identity=f"{book.identity.st_dev}:{book.identity.st_ino}",
                digest=digest)


def retained_book(state: Path, proof: dict) -> Reservations:
    # 정리일이 달라져도 봉인된 배분 월만 사용한다. 경로는 외부 입력으로 받지 않는다.
    require(proof.get("version") == VERSION and type(proof.get("quota")) is dict)
    snapshot = proof["quota"].get("plan")
    require(type(snapshot) is str)
    try:
        data = json.loads(snapshot)
        for key in ("allocation", "spent"):
            data[key] = tuple(data[key])
        plan = Plan(**data)
    except (ValueError, KeyError, TypeError):
        raise RuntimeError("PC15 disposition held") from None
    require(plan.validate() == snapshot)
    return Reservations(state.parent / f"nhn-trial-{plan.month}.sqlite", "TRIAL", plan)


def evidence(mod, state, sealed, book: Reservations):
    db, read = mod.db, mod.mail.monitor.file_bytes
    exact(state, BASE | ({PROOF} if sealed else set()))
    database, mail = state / "database", state / "mail"
    for root in (database, mail):
        db.regular(root)
        require(root.is_dir() and root.resolve(strict=True) == root)
        db.owner(root)
    require(read(state / "consumed", 1) == b"1" and read(state / "matched", 64) == db.MATCH)
    exact(mail, MARKERS | RECORDS)
    require(all(read(mail / name, 1) == b"1" for name in MARKERS))
    records = {name: sha256(read(mail / name, 32768)).hexdigest() for name in sorted(RECORDS)}
    require(read(database / "identity", 64) == db.RELEASE.encode())
    fixture = database / "fixture"
    db.regular(fixture)
    receipt = read(fixture / "receipt", 64)
    require(re.fullmatch(rb"[0-9a-f]{64}", receipt) and receipt == read(fixture / "reserved", 64))
    read(database / "review.dpapi", 32768)
    closed = read(database / "closed", 64)
    require(closed == db.snapshot(database))
    return dict(version=VERSION, release=db.RELEASE, database=closed.decode("ascii"), mail=records,
                quota=claim_snapshot(mod, book),
                copies={name: copy_digest(mod, state, name) for name in copies(mod)})


def record_match(mod, client, accepted, enrollment, book: Reservations):
    """Called under the original session lock only after reconciliation and shutdown."""
    state = mod.op.run_state()
    check_root(mod, state)
    approval = client.approval
    require(client.root == state / "mail" and approval.route == "TRIAL"
            and approval.usage_day == enrollment.day and book.plan.month == enrollment.day[:7]
            and approval.binding == enrollment.binding and approval.target_hash == enrollment.recipient_pin
            and type(approval.remaining) is int and approval.remaining == 2)
    proof = evidence(mod, state, False, book)
    require(proof["quota"]["identity"] == enrollment.ledger_id)
    require(proof["copies"] == {mod.approval.APPROVAL: enrollment.approval_digest,
                                mod.approval.CREDENTIALS: enrollment.credentials_digest})
    rows = []
    for kind in (1, 10):
        entry = client._attempt(kind)
        result = client._result(kind, entry["attempt"])
        require(result["status"] == "ACCEPTED" and entry["at"][:10] == client.approval.usage_day)
        rows.append((entry, result))
    require(rows == accepted and len({e[k] for e, _ in rows for k in ("attempt", "grouping")}) == 4)
    first, second = (result for _, result in rows)
    if first["requestId"] == second["requestId"]:
        require("mailSeq" in first and "mailSeq" in second and first["mailSeq"] != second["mailSeq"])
    mod.mail.monitor.seal(state / PROOF, proof)


def dispose(mod, confirm):
    """Separate review, even on a later date. Never take or release a reservation."""
    state = mod.op.run_state()
    check_root(mod, state)
    monitor = mod.mail.monitor
    with monitor.locked(state):
        proof = monitor.opened(state / PROOF)
        book = retained_book(state, proof)
        require(evidence(mod, state, True, book) == proof)
        answer = confirm()
        require(type(answer) is str and answer == "DISPOSE PC15 MATCHED")
        check_root(mod, state)
        require(monitor.opened(state / PROOF) == proof == evidence(mod, state, True, book))
        # 중단 시 남은 증거를 보존하고 정리를 자동으로 재개하지 않는다.
        mod.db.write(state / "disposing", b"1")
        mod.db.cleanup_database(state / "database")
        require(claim_snapshot(mod, book) == proof["quota"])
        mail = state / "mail"
        exact(mail, MARKERS | RECORDS)
        for name in copies(mod):
            require(copy_digest(mod, state, name) == proof["copies"][name])
            (state.parent / name).unlink()
        for name in sorted(RECORDS | MARKERS):
            raw = monitor.file_bytes(mail / name, 32768)
            require(raw == b"1" if name in MARKERS else sha256(raw).hexdigest() == proof["mail"][name])
            (mail / name).unlink()
        mail.rmdir()
        require(claim_snapshot(mod, book) == proof["quota"])
        (state / PROOF).unlink()
        (state / "matched").unlink()
        exact(state, {"consumed", "exclusive.lock", "disposing"})
        require(all(not mod.mail.present(state.parent / name) for name in copies(mod)))
        require(monitor.file_bytes(state / "consumed", 1) == b"1")
        mod.db.write(state / "summary", SUMMARY)
        require(monitor.file_bytes(state / "summary", len(SUMMARY)) == SUMMARY)
        (state / "disposing").rename(state / "complete")
