"""WI059. Called by a fenced operator, never by the application or the daily worker."""
from dataclasses import dataclass
import os
import json
from pathlib import Path
import re
import secrets
import struct
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
BACKUP = HERE.parent / "backup"
sys.path[:0] = [str(BACKUP), str(BACKUP / "b2_native")]
import b2_observe as observer
from backup_protocol import GateError, digest, encoded, exact_id, require
from backup_runtime import checked_path, create_bytes
from scheduled_dispatch import sync_dir

PREFIX = "b2-history-v1/"
LIMIT = 4096
SEALED = 172
HEADER = observer.HEADER


@dataclass(frozen=True)
class Policy:
    repository: str
    initial_sha256: str
    pilot_head: str
    signer_der: bytes
    retain_through: int

    def domain(self):
        require(re.fullmatch(r"s3:https://kridc\.object\.iwinv\.kr/[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]",
                             self.repository) and type(self.retain_through) is int
                and len(self.signer_der) == 44, "HISTORY_POLICY")
        return digest(encoded([PREFIX, self.repository, exact_id(self.initial_sha256),
                               exact_id(self.pilot_head), digest(self.signer_der), self.retain_through]))


@dataclass(frozen=True)
class Checkpoint:
    objects: tuple[str, ...]
    ledger_sha256: str
    head: str

    def check(self):
        require(type(self.objects) is tuple and 1 <= len(self.objects) <= LIMIT
                and len(set(self.objects)) == len(self.objects), "HISTORY_COUNT")
        for value in (*self.objects, self.ledger_sha256, self.head):
            exact_id(value)


def parse(policy, raw):
    require(type(raw) is bytes and len(raw) <= len(HEADER) + LIMIT * 144
            and raw.startswith(HEADER + b"PILOT:") and raw.endswith(b"\n"), "HISTORY_FORMAT")
    rows = raw[len(HEADER):].split(b"\n")[:-1]
    require(len(rows) <= LIMIT, "HISTORY_LIMIT_HOLD")
    initial = HEADER + rows[0] + b"\n"
    require(digest(initial) == policy.initial_sha256 and
            observer.ledger_head(initial)[0] == policy.pilot_head, "HISTORY_PILOT")
    # The existing evening worker intentionally accepts only an open trial.
    close = rows[-1].startswith(b"CLOSE ")
    head, _ = observer.ledger_head(raw[:-(len(rows[-1])+1)] if close else raw)
    if close:
        head = digest((head + ":CLOSE").encode())
        require(rows[-1] == b"CLOSE " + head.encode(), "HISTORY_CLOSE")
    return rows, head


def jce(java, classes, mode, data):
    # The operator pins the JVM and private, isolated class directory before entry.
    require(java.is_absolute() and classes.is_absolute(), "HISTORY_JAVA")
    env = {k: os.environ[k] for k in ("SystemRoot",) if k in os.environ}
    result = subprocess.run([java, "-XX:-UsePerfData", "-cp", classes, "HistoryCrypto", mode],
                            input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                            timeout=20, env=env)
    require(result.returncode == 0, "HISTORY_CRYPTO")
    return result.stdout


class Mirror:
    def __init__(self, policy, key, crypto, store):
        self.domain = policy.domain()
        require(type(key) is bytes and len(key) == 32 and len(set(key)) > 1, "HISTORY_KEY")
        require(store.repository == policy.repository, "HISTORY_REPOSITORY")
        self.policy, self.key, self.crypto, self.store = policy, key, crypto, store

    def crypt(self, mode, first, blocks):
        data = bytearray(self.key + struct.pack(">I", len(blocks)))
        for index, block in enumerate(blocks, first):
            data.extend(bytes.fromhex(digest(encoded([self.domain, index]))))
            data.extend(block)
        result = self.crypto(mode, data)
        size = SEALED if mode == "seal" else 144
        require(len(result) == len(blocks) * size, "HISTORY_CRYPTO_SIZE")
        return [result[i:i+size] for i in range(0, len(result), size)]

    def extension(self, raw, previous):
        """Accept exactly one extension of an independently held checkpoint."""
        rows, head = parse(self.policy, raw)
        prior = ()
        if previous is not None:
            previous.check()
            prefix = HEADER + b"\n".join(rows[:-1]) + b"\n"
            require(digest(prefix) == previous.ledger_sha256 and
                    parse(self.policy, prefix)[1] == previous.head, "HISTORY_PREVIOUS")
            prior = previous.objects
        require(len(prior) + 1 == len(rows), "HISTORY_GAP")
        return prior, rows[-1].ljust(144, b"\0"), head

    def publish(self, read_fenced, previous, journal):
        """An exclusive local claim survives an unknown PUT. Reconcile only by readback."""
        raw = read_fenced()
        prior, row, _ = self.extension(raw, previous)
        require(time.time() < self.policy.retain_through, "HISTORY_RETENTION_HOLD")
        block = self.crypt("seal", len(prior)+1, [row])[0]
        if previous:
            self.fetch(previous.objects[-1])
        path = journal / f"{self.domain}-{len(prior)+1:04}.pending"
        if sys.platform == "linux":
            checked_path(journal, private=True)
        create_bytes(path, block)
        sync_dir(journal)
        key = PREFIX + digest(block)
        require(self.store.get(key) is None, "HISTORY_EXISTS")
        try:
            self.store.put(key, block)
        except Exception:
            raise GateError("HISTORY_PUT_UNKNOWN_HOLD") from None
        return self.reconcile(read_fenced, previous, block)

    def fetch(self, object_id):
        block = self.store.get(PREFIX + exact_id(object_id))
        require(type(block) is bytes and len(block) == SEALED and digest(block) == object_id,
                "HISTORY_READBACK")
        return block

    def reconcile(self, read_fenced, previous, pending):
        """Read-only resolution using the exact 172-byte protected claim."""
        require(type(pending) is bytes and len(pending) == SEALED, "HISTORY_CLAIM")
        raw = read_fenced()
        prior, row, head = self.extension(raw, previous)
        obj = digest(pending)
        block = self.fetch(obj)
        require(self.crypt("open", len(prior)+1, [block])[0] == row
                and raw == read_fenced(), "HISTORY_LOCAL_DRIFT")
        point = Checkpoint(prior + (obj,), digest(raw), head)
        point.check()
        return point

    def authenticate(self, point, witness, required_until):
        """Only a separately trusted, current witness may assert coverage of all writes."""
        require(type(required_until) is int and time.time() < required_until <= self.policy.retain_through,
                "HISTORY_RETENTION_HOLD")
        challenge = secrets.token_hex(32)
        start = time.monotonic()
        signed = witness(challenge)
        require(type(signed) is bytes and len(signed) == 64, "HISTORY_NO_CURRENT_WITNESS")
        message = commitment(self.policy, point, challenge)
        require(self.crypto("verify", self.policy.signer_der + signed + message) == b"\1"
                and time.monotonic() - start <= 30 and time.time() < required_until, "HISTORY_FRESHNESS")

    def _audit(self, point):
        point.check()
        blocks = [self.fetch(obj) for obj in point.objects]
        rows = self.crypt("open", 1, blocks)
        raw = HEADER + b"".join(row.rstrip(b"\0") + b"\n" for row in rows)
        parsed, head = parse(self.policy, raw)
        require(len(parsed) == len(rows) and digest(raw) == point.ledger_sha256 and head == point.head,
                "HISTORY_HEAD")
        return raw, head

    def recover(self, point, witness, required_until, read_fenced=None):
        point.check()
        self.authenticate(point, witness, required_until)
        raw, head = self._audit(point)
        if read_fenced is not None:
            require(raw == read_fenced(), "HISTORY_STALE")
        self.authenticate(point, witness, required_until)
        if read_fenced is not None:
            require(raw == read_fenced(), "HISTORY_STALE")
        return raw, head


def commitment(policy, point, challenge):
    point.check()
    return bytes.fromhex(digest(encoded(["B2-FENCED-LATEST-V1", policy.domain(), exact_id(challenge),
                                         point.objects, point.ledger_sha256, point.head])))


def finalize(mirror, point, live_read, confirm_fence, previous):
    """Operator-side comparison under an independently enforced continuous fence."""
    require(confirm_fence() is True, "HISTORY_NO_FENCE")
    raw = live_read()
    recovered, _ = mirror._audit(point)
    if previous is not None:
        previous.check()
        require(point.objects[:len(previous.objects)] == previous.objects, "HISTORY_ROLLBACK")
    else:
        require(len(point.objects) == 1, "HISTORY_INITIAL_ONLY")
    require(recovered == raw == live_read() and confirm_fence() is True, "HISTORY_FINAL_DRIFT")
    return ("FENCED", mirror.domain, point)


def respond(policy, read_independent_state, sign, challenge):
    """Run only on the independent authority under its exclusive state lock."""
    state = read_independent_state()
    require(type(state) is tuple and len(state) == 3 and state[:2] == ("FENCED", policy.domain()),
            "HISTORY_OPEN_OR_UNKNOWN")
    signed = sign(commitment(policy, state[2], challenge))
    require(read_independent_state() == state, "HISTORY_REOPENED")
    return signed


class IndependentJournal:
    """Protected independent operator disk, serialized by the caller across the entire operation.

    Requires an independent monotonic record of the epoch. Never infer it from a directory listing.
    """
    def __init__(self, policy, directory):
        self.domain = policy.domain()
        self.root = directory
        if sys.platform == "linux":
            checked_path(directory, private=True)

    def path(self, epoch):
        require(type(epoch) is int and 0 <= epoch < 1000000, "HISTORY_EPOCH")
        return self.root / f"{self.domain}-{epoch:06}.json"

    def read(self, epoch):
        # An interrupted next transition also denies use of a prior checkpoint.
        try:
            self.path(epoch+1).lstat()
        except FileNotFoundError:
            pass
        else:
            raise GateError("HISTORY_STALE_EPOCH")
        path = self.path(epoch)
        if sys.platform == "linux":
            checked_path(path, private=True)
        require(path.is_file() and not path.is_symlink() and path.stat().st_nlink == 1,
                "HISTORY_STATE_FILE")
        raw = observer.restore.bounded_read(path, 300000)
        status, domain, number, objects, ledger_sha, head = json.loads(raw)
        point = Checkpoint(tuple(objects), ledger_sha, head)
        point.check()
        require(domain == self.domain and status == ("OPEN" if epoch % 2 else "FENCED")
                and number == epoch and raw == self.record(epoch, status, point), "HISTORY_STATE")
        return status, domain, point

    def record(self, epoch, status, point):
        return encoded([status, self.domain, epoch, point.objects, point.ledger_sha256, point.head])

    def _append(self, epoch, status, point):
        create_bytes(self.path(epoch), self.record(epoch, status, point))
        sync_dir(self.root)
        current = self.read(epoch)
        require(current == (status, self.domain, point), "HISTORY_STATE_READBACK")
        return current

    def open_before_exposure(self, epoch):
        status, _, point = self.read(epoch)
        require(status == "FENCED", "HISTORY_ALREADY_OPEN")
        return self._append(epoch+1, "OPEN", point)

    def fence(self, epoch, mirror, point, live_read, confirm_fence):
        require(self.domain == mirror.domain and epoch % 2 == 0, "HISTORY_FENCE_EPOCH")
        previous = self.read(epoch-1)[2] if epoch else None
        state = finalize(mirror, point, live_read, confirm_fence, previous)
        return self._append(epoch, state[0], point)
