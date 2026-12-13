"""WI062. Private Windows operator API. No connection, default vault path or CLI."""
from contextlib import contextmanager
import importlib.util
import json
import msvcrt
import os
from pathlib import Path
import secrets
import stat
import subprocess
import time

import history as h

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    "wi062_dpapi", HERE.parents[1] / "validation/vps-selling-web/operator.py")
_protection = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_protection)
MAX_EPOCH = 62  # Reserve the last slot for a clean fence, never an unsealable OPEN.


def _acl(root, create=False):
    h.require(root.is_absolute() and ".." not in root.parts and root.drive.endswith(":"),
              "WITNESS_LOCAL_DIRECTORY")
    script = h.BACKUP/"private-custody.ps1" if create else HERE/"witness_acl.ps1"
    program = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    args = [program, "-NoProfile", "-NonInteractive", "-File", script, "-Path", root]
    if create:
        args += ["-Action", "Create"]
    result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=25,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    h.require(result.returncode == 0 and result.stdout.strip() == b"PRIVATE_CUSTODY_OK",
              "WITNESS_WINDOWS_ACL")


def _regular(path):
    info = path.lstat()
    h.require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
              and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
              "WITNESS_FILE_TYPE")


def _read(path):
    _regular(path)
    return h.observer.restore.bounded_read(path, 300000)


def _unprotect(block):
    try:
        return _protection.dpapi(block, decrypt=True)
    except _protection.Hold:
        raise h.GateError("WITNESS_DPAPI") from None


def _protect_new(path, value):
    block = _protection.dpapi(value)
    h.create_bytes(path, block)
    h.require(_read(path) == block and _unprotect(block) == value, "WITNESS_WRITE")
    return h.digest(block)


def initialize(root, java, classes):
    """One new directory per admission. An interrupted enrollment is never overwritten."""
    h.require(java.is_absolute() and classes.is_absolute(), "WITNESS_JAVA")
    _acl(root, create=True)
    h.create_bytes(root/"exclusive.lock", b"\0")
    keys = subprocess.run([java, "-XX:-UsePerfData", "-cp", classes, "WitnessKey"],
                          env={"SystemRoot": os.environ["SystemRoot"]}, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=20, creationflags=subprocess.CREATE_NO_WINDOW)
    h.require(keys.returncode == 0 and len(keys.stdout) == 92, "WITNESS_KEYPAIR")
    public, private = keys.stdout[:44], keys.stdout[44:]
    _check(java, classes, public, private)
    anchor = (-1, _protect_new(root/"key.dpapi", keys.stdout))
    _acl(root)
    return public, anchor


def _check(java, classes, public, private):
    message = secrets.token_bytes(32)
    signed = h.jce(java, classes, "sign", private+message)
    h.require(h.jce(java, classes, "verify", public+signed+message) == b"\1", "WITNESS_PAIR")


def protect_reference(policy, anchor):
    """Encrypted recovery checksums for separate current-user custody, without the repository URI."""
    epoch, fingerprint = anchor
    h.require(type(epoch) is int and -1 <= epoch <= MAX_EPOCH, "WITNESS_EPOCH")
    value = h.encoded(["WI062-REFERENCE-1", policy.domain(), policy.initial_sha256, policy.pilot_head,
                       policy.signer_der.hex(), policy.retain_through, epoch, h.exact_id(fingerprint)])
    return _protection.dpapi(value)


def load_reference(block, repository):
    """Caller has already established which independent reference is current."""
    h.require(type(block) is bytes and 0 < len(block) <= 4096, "WITNESS_REFERENCE_SIZE")
    raw = _unprotect(block)
    version, domain, initial, head, public, expiry, epoch, fingerprint = json.loads(raw)
    policy = h.Policy(repository, initial, head, bytes.fromhex(public), expiry)
    h.require(version == "WI062-REFERENCE-1" and policy.domain() == domain
              and type(epoch) is int and -1 <= epoch <= MAX_EPOCH, "WITNESS_REFERENCE")
    return policy, (epoch, h.exact_id(fingerprint))


@contextmanager
def session(root, java, classes, policy, anchor):
    """Use one exclusive session through the final decision. Anchor comes from trusted custody."""
    _acl(root)
    _regular(root/"exclusive.lock")
    with (root/"exclusive.lock").open("r+b") as lock:
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise h.GateError("WITNESS_BUSY") from None
        try:
            ciphertext = _read(root/"key.dpapi")
            keys = _unprotect(ciphertext)
            h.require(len(keys) == 92 and keys[:44] == policy.signer_der, "WITNESS_IDENTITY")
            _check(java, classes, keys[:44], keys[44:])
            active = _Session(root, policy, anchor, h.digest(ciphertext),
                              lambda message: h.jce(java, classes, "sign", keys[44:]+message))
            active.current()
            try:
                yield active
            finally:
                active._sign = None
        finally:
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


class _Session:
    def __init__(self, root, policy, anchor, key_sha, sign):
        self.root, self.policy, self.anchor = root, policy, anchor
        self._key_sha, self._sign = key_sha, sign
        self.domain = policy.domain()

    def current(self):
        h.require(self._sign is not None and time.time() < self.policy.retain_through, "WITNESS_CLOSED")
        epoch, expected = self.anchor
        h.require(type(epoch) is int and -1 <= epoch <= MAX_EPOCH, "WITNESS_EPOCH")
        h.exact_id(expected)
        names = {"key.dpapi", "exclusive.lock"} | {f"epoch-{n:02}.dpapi" for n in range(epoch+1)}
        h.require({name.name for name in self.root.iterdir()} == names, "WITNESS_DIRECTORY_DRIFT")
        last = h.digest(_read(self.root/"key.dpapi"))
        h.require(last == self._key_sha, "WITNESS_KEY_CHANGED")
        prior = None
        for n in range(epoch+1):
            block = _read(self.root/f"epoch-{n:02}.dpapi")
            raw = _unprotect(block)
            _, _, _, _, objects, ledger_sha, head = json.loads(raw)
            point = h.Checkpoint(tuple(objects), ledger_sha, head)
            point.check()
            h.require(raw == self._record(n, last, point), "WITNESS_CHAIN")
            self._extension(n, prior, point)
            last, prior = h.digest(block), point
        h.require(last == expected, "WITNESS_ANCHOR")
        status = "UNBOUND" if epoch == -1 else ("OPEN" if epoch % 2 else "FENCED")
        return status, self.domain, prior

    def _record(self, epoch, previous, point):
        return h.encoded([self.domain, epoch, "OPEN" if epoch % 2 else "FENCED", previous,
                          point.objects, point.ledger_sha256, point.head])

    def _extension(self, epoch, prior, point):
        if epoch == 0:
            h.require(len(point.objects) == 1 and point.head == self.policy.pilot_head
                      and point.ledger_sha256 == self.policy.initial_sha256, "WITNESS_ADMISSION")
        elif epoch % 2 or len(point.objects) == len(prior.objects):
            h.require(point == prior, "WITNESS_FORK")
        else:
            h.require(point.objects[:len(prior.objects)] == prior.objects, "WITNESS_PREFIX")

    def _append(self, point):
        _, _, prior = self.current()
        epoch, previous = self.anchor
        n = epoch+1
        h.require(n <= MAX_EPOCH, "WITNESS_LIMIT")
        self._extension(n, prior, point)
        new = _protect_new(self.root/f"epoch-{n:02}.dpapi", self._record(n, previous, point))
        self.anchor = (n, new)
        _acl(self.root)
        self.current()
        return self.anchor

    def fence(self, authenticated_vps):
        """The callback must perform a fresh, authenticated live comparison on the original VPS."""
        status, domain, previous = self.current()
        h.require(status in ("UNBOUND", "OPEN"), "WITNESS_ALREADY_FENCED")
        challenge = secrets.token_hex(32)
        raw = authenticated_vps(challenge, previous)
        h.require(type(raw) is bytes and len(raw) <= 300000, "WITNESS_REPLY_SIZE")
        _, _, _, objects, ledger_sha, head = json.loads(raw)
        point = h.Checkpoint(tuple(objects), ledger_sha, head)
        point.check()
        h.require(raw == h.encoded([challenge, "FENCED", domain, point.objects, ledger_sha, head]),
                  "WITNESS_FENCE_REPLY")
        return self._append(point)

    def open_before_exposure(self):
        status, _, point = self.current()
        h.require(status == "FENCED", "WITNESS_NOT_FENCED")
        return self._append(point)

    def respond(self, challenge):
        return h.respond(self.policy, self.current, self._sign, challenge)
