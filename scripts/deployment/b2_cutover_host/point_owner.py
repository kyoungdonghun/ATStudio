"""WI066. One initial publication under an uninterrupted external fence. No SSH or CLI."""
from functools import partial
from pathlib import Path
import sys
import time

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/"b2_initial"), str(BASE/"b2_history")]
import store_058 as storage
import history as h
import derive
import iwinv

p = storage.p
CAP = 1024 * 1024


def frame(send, *fields):
    raw = p.encoded(fields)
    p.need(len(raw) <= CAP, "FRAME_LIMIT")
    send(raw)


def read(receive, tag, count):
    raw = receive()
    p.need(type(raw) is bytes and 0 < len(raw) <= CAP, "FRAME_SIZE")
    fields = p.canonical(raw)
    p.need(type(fields) is list and len(fields) == count+1 and fields[0] == tag, "FRAME_ORDER")
    return fields[1:]


def checked(receipt, anchor, prior, expected, repository):
    """Constrain both sides of the wire to restic object IDs, public counts and checksums."""
    storage.verify(receipt, anchor)
    p.need(receipt["proof"] == expected and receipt["prior"] == prior and
           set(expected) == {"db", "inventory", "media", "seal", "ledger", "plain_bytes"}
           and type(expected["plain_bytes"]) is int and 0 < expected["plain_bytes"] <= p.MAX
           and set(prior) == {"listing", "snapshots", "repository"}
           and type(prior["snapshots"]) is list and len(prior["snapshots"]) == 15
           and sorted(set(prior["snapshots"])) == prior["snapshots"], "OWNER_PINS")
    for pin in [prior["listing"], prior["repository"], *prior["snapshots"],
                *(expected[k] for k in expected if k != "plain_bytes")]:
        p.exact(pin)
    bucket = repository.rsplit("/", 1)[1]
    p.need(receipt["bucket"] == p.digest(bucket.encode()) and type(receipt["bytes"]) is int
           and len(receipt["created"]) == len(receipt["review"]) == 10, "OWNER_RECEIPT")


def native_mirror(config, java, classes, policy):
    """Linux only, in the isolated site-enabled worker. The PC never sees these inputs."""
    return h.Mirror(policy, derive.ledger_key(config, policy), partial(h.jce, java, classes),
                    iwinv.connect(policy, config))


def run(send, receive, store, roots, expected, prior, repository, expiry, required_until,
        build_mirror, claims, live_read, fence, replay):
    """Block until authenticated PC OPEN. Caller owns transport, trusted plan, time and writer exclusion."""
    def guard():
        store.ctx.tick()
        p.need(fence() is True and time.time() < required_until <= expiry, "OWNER_FENCE")
        return True

    def live():
        guard()
        raw = live_read()
        p.need(type(raw) is bytes and len(raw) <= 256 and p.digest(raw) == expected["ledger"]
               and h.observer.ledger_head(raw)[0] == expected["seal"], "OWNER_LEDGER")
        return raw

    def inventory():
        rows = store.rows()
        p.need(storage.baseline(rows, store.rid) == prior, "OWNER_B1")
        return rows

    p.need(repository == "s3:"+storage.ENDPOINT+"/"+store.bucket and
           store.rid == prior["repository"] and type(expiry) is int and type(required_until) is int,
           "OWNER_TARGET")
    raw = live()
    p.need(p.bounded(roots["authority"]/"exclusions.v1", 256) == raw, "OWNER_ORIGINAL")
    p.need(not any(key.startswith(storage.HISTORY) or key == storage.HISTORY[:-1]
                   for key in inventory()), "OWNER_HISTORY_OCCUPIED")
    anchor = mirror = None

    def claim(pin):
        nonlocal anchor, mirror
        p.need(anchor is None and live() == raw, "OWNER_RETRY")
        pending = p.canonical(p.bounded(store.ctx.work/"pending.json", CAP))
        checked(pending, pin, prior, expected, repository)
        frame(send, "pending", pin, pending)
        confirm, public, domain = read(receive, "claimed", 3)
        p.need(confirm == pin and type(public) is str and len(public) == 88, "OWNER_CLAIM")
        policy = h.Policy(repository, expected["ledger"], expected["seal"], bytes.fromhex(public), expiry)
        p.need(policy.domain() == domain, "OWNER_DOMAIN")
        mirror = build_mirror(policy)
        p.need(mirror.policy == policy and mirror.domain == domain and live() == raw, "OWNER_MIRROR")
        anchor = pin
        return True

    receipt, target = store.publish(roots, expected, prior, claim)
    checked(receipt, anchor, prior, expected, repository)
    p.need(p.bounded(target/"authority/exclusions.v1", 256) == raw == live()
           and p.digest(p.bounded(target/"db/bindings.json", 4096)) == expected["db"], "OWNER_READBACK")
    before = inventory()
    p.need(not any(key.startswith(storage.HISTORY) for key in before), "OWNER_RACE")
    point = mirror.publish(live, None, claims)
    p.need(point.head == expected["seal"] and point.ledger_sha256 == expected["ledger"]
           and len(point.objects) == 1, "OWNER_CHECKPOINT")
    obj = point.objects[0]
    history_key = storage.HISTORY + obj
    after = inventory()
    p.need(set(after) == set(before) | {history_key} and after[history_key][0] == h.SEALED
           and all(after[k] == v for k, v in before.items()), "OWNER_HISTORY_DRIFT")
    store.object_acl(history_key, True)
    frame(send, "seal", anchor, obj)
    nonce, = read(receive, "challenge", 1)
    proof = derive.fence_proof(nonce, mirror, point, live, guard, None)
    frame(send, "proof", p.canonical(proof))
    p.need(read(receive, "fenced", 2) == [anchor, obj], "OWNER_FENCED")

    def witness(challenge):
        guard()
        frame(send, "sign", anchor, challenge)
        echoed, signature = read(receive, "signed", 2)
        p.need(echoed == challenge and type(signature) is str and len(signature) == 128, "OWNER_NONCE")
        return bytes.fromhex(signature)

    def recover():
        latest = mirror.recover(point, witness, required_until, live)
        p.need(latest == (raw, expected["seal"]), "OWNER_LATEST")
        return latest

    verified = recover()

    def latest():
        p.need(live() == verified[0], "OWNER_REPLAY_DRIFT")
        return verified

    p.need(replay(target/"db", expected["db"], latest) is True, "OWNER_REPLAY")
    p.need(recover() == verified and inventory() == after, "OWNER_FINAL")
    store.protect(after)
    store.object_acl(history_key, True)
    p.need(live() == raw, "OWNER_PRE_OPEN")
    frame(send, "open", anchor, expected["db"])
    p.need(read(receive, "opened", 2) == [anchor, 1] and live() == raw, "OWNER_OPEN")
    return dict(receipt=anchor, db=expected["db"], epoch=1, objects=len(receipt["index"]),
                cipher_bytes=receipt["bytes"], history_bytes=h.SEALED, review=receipt["review"])
