"""WI066 Windows peer. No automatic key creation, network operation or usable cleartext receipts."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import point_owner as owner
import witness_windows as w

h, p = owner.h, owner.p


def _private(path):
    shell = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
    result = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-File",
                             h.BACKUP/"private-custody.ps1", "-Action", "Verify", "-Path", path],
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=25,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    p.need(result.returncode == 0 and result.stdout.strip() == b"PRIVATE_CUSTODY_OK", "OWNER_PRIVATE")


def _read(path):
    _private(path)
    w._regular(path)
    return p.bounded(path, owner.CAP + 4096)


def _new(path, ciphertext):
    h.create_bytes(path, ciphertext)
    p.need(_read(path) == ciphertext, "OWNER_FILE_READBACK")


def load_pending(receipts, prior, expected, repository):
    """Reconcile an ambiguous publication by authenticated read-only Store.readback only."""
    _private(receipts)
    anchor = p.exact(w._unprotect(_read(receipts/"digest.dpapi")).decode("ascii"))
    receipt = p.canonical(w._unprotect(_read(receipts/"pending.dpapi")))
    owner.checked(receipt, anchor, prior, expected, repository)
    return receipt, anchor


def _save_reference(receipts, policy, anchor):
    path = receipts/f"reference-{anchor[0]+1}.dpapi"
    _new(path, w.protect_reference(policy, anchor))
    p.need(w.load_reference(_read(path), policy.repository) == (policy, anchor), "OWNER_REFERENCE")


def serve(send, receive, key_root, receipts, java, classes, public_der, enrollment,
          repository, expiry, prior, expected, allow_open):
    """Existing WI062 enrollment and one fresh sibling directory. Consume once even on failure."""
    p.need(key_root.parent == receipts.parent and key_root != receipts and enrollment[0] == -1
           and callable(allow_open) and type(expiry) is int and time.time() < expiry, "OWNER_PLAN")
    anchor, receipt = owner.read(receive, "pending", 2)
    owner.checked(receipt, anchor, prior, expected, repository)
    policy = h.Policy(repository, expected["ledger"], expected["seal"], public_der, expiry)
    with w.session(key_root, java, classes, policy, enrollment) as pc:
        w._acl(receipts, create=True)
        _new(receipts/"pending.dpapi", w._protection.dpapi(p.encoded(receipt)))
        _new(receipts/"digest.dpapi", w._protection.dpapi(anchor.encode("ascii")))
        _save_reference(receipts, policy, enrollment)
        p.need(load_pending(receipts, prior, expected, repository) == (receipt, anchor), "OWNER_PENDING")
        owner.frame(send, "claimed", anchor, public_der.hex(), policy.domain())
        echoed, obj = owner.read(receive, "seal", 2)
        p.need(echoed == anchor and p.exact(obj), "OWNER_POINT")

        def compare(challenge, previous):
            p.need(previous is None, "OWNER_ALREADY_BOUND")
            owner.frame(send, "challenge", challenge)
            proof, = owner.read(receive, "proof", 1)
            p.need(proof == [challenge, "FENCED", policy.domain(), [obj],
                             policy.initial_sha256, policy.pilot_head], "OWNER_PROOF")
            return p.encoded(proof)

        fenced = pc.fence(compare)
        p.need(fenced[0] == 0, "OWNER_SEAL")
        _save_reference(receipts, policy, fenced)
        owner.frame(send, "fenced", anchor, obj)
        seen = set()
        for _ in range(4):
            echoed, nonce = owner.read(receive, "sign", 2)
            p.need(echoed == anchor and p.exact(nonce) not in seen, "OWNER_DUPLICATE_CHALLENGE")
            seen.add(nonce)
            owner.frame(send, "signed", nonce, pc.respond(nonce).hex())
        p.need(owner.read(receive, "open", 2) == [anchor, expected["db"]]
               and load_pending(receipts, prior, expected, repository) == (receipt, anchor)
               and allow_open(anchor, expected["db"]) is True, "OWNER_RELEASE_HOLD")
        opened = pc.open_before_exposure()
        _save_reference(receipts, policy, opened)
        p.need(opened[0] == 1 and pc.current()[0] == "OPEN", "OWNER_OPEN_READBACK")
        owner.frame(send, "opened", anchor, 1)
        return dict(receipt=anchor, db=expected["db"], epoch=1, objects=len(receipt["index"]),
                    cipher_bytes=receipt["bytes"], history_bytes=h.SEALED, review=receipt["review"])
