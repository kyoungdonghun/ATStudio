"""Synthetic WI041 child. Run one isolated signer or worker with a pinned OpenSSL."""

from datetime import datetime, timedelta, timezone
from functools import partial
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

BACKUP = Path(__file__).resolve().parents[1]
BUILD = BACKUP.parents[2] / "build"
OUT = BUILD / "WI-20261212-ATS-046"
SIGNER = BUILD / "WI-20261212-ATS-041/b2-witness.zip"
WORKER = BUILD / "WI-20261212-ATS-041/b2-daily.zip"
OPENSSL = Path(r"C:\Program Files\Git\usr\bin\openssl.exe")
PINS = {
    SIGNER: "8d8dc13a4344a523ba4e9510fc93c4b71ff36b7bba2d96c2a4c31d80bb841662",
    WORKER: "4ef1e795b42f3cd3004352f4b7f3ccee143056e779c3f35e1a2cc93b55c72021",
    OPENSSL: "21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b",
    BACKUP / "b2_pc/test_adapter.py":
        "d5262bd753900497f59ba019e5d11d2f6c7e52b363b5319d6671ab1d7ebeb357",
}
FIRST = datetime(2026, 12, 29, 23, tzinfo=timezone(timedelta(hours=9)))
NAME = "ats-b2e-20261229"
APPROVAL = "REQ-20261213-ATS-999/WI-20261213-ATS-999"
KEY = bytes(range(32, 64))


def pins() -> None:
    for path, pin in PINS.items():
        if path.is_symlink() or sha256(path.read_bytes()).hexdigest() != pin:
            raise ValueError("FIXTURE_DRIFT")


def audit(event: str, args: tuple) -> None:
    if event.startswith(("socket.", "os.system")):
        raise ValueError("NETWORK_OR_SHELL")
    if event == "subprocess.Popen":
        allowed = subprocess.list2cmdline([str(OPENSSL)]) + " "
        if args[0] is not None and Path(args[0]) != OPENSSL or not args[1].startswith(allowed):
            raise ValueError("CHILD_NOT_OPENSSL")


def run(mode: str, index: int) -> None:
    root = Path.cwd().resolve()
    if root.parent != OUT or not root.name.startswith("tmp") or not 0 <= index < 7:
        raise ValueError("TEMP_SCOPE")
    sys.addaudithook(audit)
    pins()
    when = FIRST + timedelta(days=index)
    if mode == "issue":
        sys.path.insert(0, str(SIGNER))
        import b2_witness as signer

        if Path(signer.observer.__file__).parent != SIGNER:
            raise ValueError("SIGNER_ORIGIN")
        private = root / "independent"
        with patch.multiple(signer, ROOT=private, MACHINE=private / "id", OPENSSL=OPENSSL), \
                patch.object(signer, "checked_path", lambda p, **kw: p), \
                patch.object(signer.time, "time", return_value=when.timestamp() - 540):
            signer.issue()
        return

    sys.path.insert(0, str(WORKER))
    import b2_observe as observer
    import b2_receipt as publisher

    if any(Path(module.__file__).parent != WORKER for module in (publisher, observer)):
        raise ValueError("WORKER_ORIGIN")
    host = root / "receiver"
    auth = dict(approval_ref=APPROVAL, openssl_sha256=PINS[OPENSSL], first_day=str(FIRST.date()),
                witness_public_key_sha256=observer.sha(host / "witness.pem"))
    config = dict(b2_authority=auth, repository_id="a" * 64, online=dict(machine_sha256="c" * 64))
    raw = (host / "synthetic-source.ledger").read_bytes()
    head, _ = observer.ledger_head(raw)
    with patch.multiple(observer, BASE=host, COMMISSION=host, OPENSSL=OPENSSL), \
            patch.object(observer.runtime, "checked_path", lambda p, **kw: p), \
            patch.object(observer.time, "time", return_value=when.timestamp()) as clock:
        witness = observer.witness(config, raw, head)
        clock.return_value += 1800
        if observer.witness(config, raw, head) != witness:
            raise ValueError("WITNESS_DRIFT")
        if mode == "stale":
            clock.return_value += 61
            observer.witness(config, raw, head)
            return
    sys.path.append(str(BACKUP))
    from b2_pc import test_adapter as fixture

    if fixture.publisher is not publisher:
        raise ValueError("WRONG_PUBLISHER")
    fixture.POLICY, fixture.KEY, fixture.START = NAME, KEY, FIRST.timestamp()
    fixture.sign = partial(fixture.sign, key=KEY)
    packet = fixture.packet(index, failed=mode == "failure")
    with (host / f"{when.date()}.packet").open("xb") as stream:
        stream.write(packet)


if __name__ == "__main__":
    try:
        run(sys.argv[1], int(sys.argv[2]))
    except Exception as exc:
        import traceback
        trace = " ".join(f"{f.name}:{f.lineno}" for f in traceback.extract_tb(exc.__traceback__))
        code = str(exc)
        if not (code.isidentifier() and code.isupper()):
            code = type(exc).__name__
        raise SystemExit("SYNTHETIC_HOLD " + code + " " + trace) from None
    print("SYNTHETIC_OK")
