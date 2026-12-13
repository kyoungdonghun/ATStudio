"""WI062. Run on the fenced VPS only. Never send secret material to the witness."""
import hmac
import sys

import history as h


def derive_key(secret, domain):
    """HKDF-SHA256, one 32-byte output. Requires an independently generated high-entropy input."""
    h.require(type(secret) is bytes and 32 <= len(secret) <= 4096 and len(set(secret)) >= 8
              and secret.strip() == secret and not any(c in secret for c in (b"\n", b"\r", b"\0")),
              "HISTORY_SECRET_FORMAT")
    prk = hmac.digest(b"atstudio/b2-history-v1/extract/1", secret, "sha256")
    info = b"atstudio/b2-history-v1/aes-256-gcm/1\0" + bytes.fromhex(h.exact_id(domain))
    return hmac.digest(prk, info + b"\1", "sha256")


def ledger_key(config, policy):
    h.require(sys.platform == "linux" and config["repository"] == policy.repository,
              "HISTORY_KEY_SOURCE")
    path = h.checked_path(config["password_file"], private=True)
    raw = h.observer.restore.bounded_read(path, 4098)
    return derive_key(raw.removesuffix(b"\n").removesuffix(b"\r"), policy.domain())


def fence_proof(nonce, mirror, point, live_read, confirm_fence, prior):
    """Return only checksums over an authenticated operator connection with a fresh challenge."""
    h.exact_id(nonce)
    state, domain, checked = h.finalize(mirror, point, live_read, confirm_fence, prior)
    return h.encoded([nonce, state, domain, list(checked.objects), checked.ledger_sha256, checked.head])
