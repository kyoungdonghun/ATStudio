"""WI071. WI070 publication callback and strict bidirectional WI066 pipe. No CLI."""
from contextlib import contextmanager
import importlib
import importlib.machinery
import os
from pathlib import Path
import stat
import sys
import time

if __package__:
    from . import point_owner as owner
else:
    import point_owner as owner

p, h = owner.p, owner.h
LIMIT = 12_000_000_000
BASE = Path("/var/lib/atstudio-b2-cutover")
DIST = Path("/usr/lib/python3/dist-packages")
ROOTS = {"db": BASE/"db", "ddl": BASE/"ddl", "authority": Path("/var/lib/atstudio-b2-authority"),
         "media/public": Path("/srv/atstudio-b2/public"), "media/private": Path("/srv/atstudio-b2/private"),
         "release": Path("/opt/atstudio/releases/20261212-b2-test")}


def _mode(info, directory):
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    p.need(kind(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022, "LINK_TRUST")


def _trusted(path, directory=False):
    p.need(path.is_absolute() and path.resolve(strict=True) == path, "LINK_PATH")
    for parent in path.parents:
        _mode(parent.lstat(), True)
    _mode(path.lstat(), directory)


def _platform():
    p.need(sys.platform == "linux" and sys.flags.isolated and sys.flags.no_site
           and sys.flags.dont_write_bytecode and not sys.flags.optimize
           and os.getuid() == os.geteuid() == 0, "LINK_HOST")
    import resource
    p.need(resource.getrlimit(resource.RLIMIT_CORE) == (0, 0), "LINK_CORE")


@contextmanager
def _packages():
    """One exact Debian package directory. Do not process .pth, user, or site initialization."""
    _platform()
    _trusted(DIST, True)
    original = sys.path.copy()
    p.need(str(DIST) not in original, "LINK_SITE_PRESENT")
    for name in ("boto3", "botocore"):
        spec = importlib.machinery.PathFinder.find_spec(name, [str(DIST)])
        expected = DIST/name/"__init__.py"
        p.need(spec is not None and spec.origin == str(expected), "LINK_PACKAGE")
        _trusted(expected)
    sys.path.append(str(DIST))
    try:
        for name in ("boto3", "botocore"):
            module = importlib.import_module(name)
            p.need(Path(module.__file__) == DIST/name/"__init__.py", "LINK_IMPORT")
        p.need(sys.path == original + [str(DIST)], "LINK_PATH_DRIFT")
        yield
    finally:
        sys.path[:] = original


def preflight(java, classes, class_sha256):
    """Read-only local package and crypto checks. No credentials or provider calls."""
    _platform()
    jvm = java.resolve(strict=True)
    p.need(java.is_absolute(), "LINK_JAVA")
    _trusted(jvm)
    target = classes/"HistoryCrypto.class"
    _trusted(target)
    p.need(set(classes.iterdir()) == {target} and os.access(jvm, os.X_OK)
           and p.digest(p.bounded(target, 131072)) == p.exact(class_sha256), "LINK_CLASS")
    with _packages():
        from botocore.config import Config
        from botocore.exceptions import ClientError
        p.need(callable(Config) and issubclass(ClientError, Exception), "LINK_SDK")
    return True


def _payload(raw):
    p.need(type(raw) is bytes and 0 < len(raw) <= owner.CAP and b"\n" not in raw and b"\r" not in raw,
           "LINK_FRAME")
    obj = p.canonical(raw)
    p.need(type(obj) is list and obj and type(obj[0]) is str, "LINK_MESSAGE")
    if obj[0] == "pending":
        p.need(len(obj) == 3 and type(obj[2]["bytes"]) is int
               and 0 < obj[2]["bytes"] <= LIMIT-h.SEALED, "LINK_BYTES")
    return raw


def channel(reader, writer):
    """The owner enforces an outer deadline and terminates both peers on ambiguous I/O."""
    def send(raw):
        data = _payload(raw) + b"\n"
        offset = 0
        while offset < len(data):
            size = writer.write(data[offset:])
            p.need(type(size) is int and 0 < size <= len(data)-offset, "LINK_WRITE")
            offset += size
        writer.flush()

    def receive():
        line = reader.readline(owner.CAP+2)
        p.need(type(line) is bytes and line.endswith(b"\n"), "LINK_EOF")
        return _payload(line[:-1])
    return send, receive


def plan(repository, prior, expiry, required_until):
    p.need(type(expiry) is int and type(required_until) is int
           and time.time() < required_until <= expiry, "LINK_COVERAGE")
    return p.digest(p.encoded(["WI071/1", p.digest(repository.encode()), prior, expiry,
                               required_until, LIMIT]))


def valid_proof(proof):
    p.need(type(proof) is dict and set(proof) == {"inventory", "plain_bytes", "db", "media", "seal", "ledger"}
           and type(proof["plain_bytes"]) is int and 0 < proof["plain_bytes"] <= LIMIT, "LINK_PROOF")
    for key in ("inventory", "db", "media", "seal", "ledger"):
        p.exact(proof[key])
    return proof


def _media(rows, members, marker):
    """Compare every approved B1 public file and the exact new B2 private marker, by name and bytes."""
    prefix = "/srv/atstudio/public/"
    wanted = {}
    for name, item in members.items():
        p.need(name.startswith(prefix) and item["type"] == "file" and type(item["size"]) is int
               and 0 < item["size"] <= LIMIT, "LINK_SOURCE_MEDIA")
        path = "media/public/" + name[len(prefix):]
        p.safe(path)
        wanted[path] = [item["size"], p.exact(item["sha256"])]
    p.need(wanted and type(marker) is bytes and 0 < len(marker) <= 2048, "LINK_MARKER")
    wanted["media/private/.continuity-owner"] = [len(marker), p.digest(marker)]
    actual = {k: v for k, v in rows.items() if k.startswith("media/") and v is not None}
    p.need(actual == wanted, "LINK_MEDIA_DRIFT")


def _exchange(*, reader, writer, prior, repository, expiry, required_until, roots, db_digest, seal,
              live_read, fence, replay, store, build_mirror, claims, members, marker):
    send, receive = channel(reader, writer)
    nonce, approval, public = owner.read(receive, "WI071/1", 3)
    p.need(p.exact(nonce) and approval == plan(repository, prior, expiry, required_until)
           and type(public) is str and len(public) == 88, "LINK_PLAN")
    raw = live_read()
    p.need(fence() is True and type(raw) is bytes and len(raw) <= 256, "LINK_FENCE")
    rows, _, proof = p.catalog(roots, store.ctx.tick)
    valid_proof(proof)
    _media(rows, members, marker)
    p.need(proof["db"] == p.exact(db_digest) and proof["seal"] == p.exact(seal)
           and proof["ledger"] == p.digest(raw) and raw == live_read() and fence() is True,
           "LINK_CAPTURE")
    policy = h.Policy(repository, proof["ledger"], seal, bytes.fromhex(public), expiry)
    domain = policy.domain()
    owner.frame(send, "point", nonce, approval, proof, domain)
    p.need(owner.read(receive, "accepted", 2) == [nonce, domain] and fence() is True, "LINK_ACCEPT")

    def build(confirmed):
        p.need(confirmed == policy, "LINK_SIGNER_CHANGED")
        return build_mirror(confirmed)

    result = owner.run(send, receive, store, roots, proof, prior, repository, expiry, required_until,
                       build, claims, live_read, fence, replay)
    p.need(result["db"] == db_digest and result["epoch"] == 1 and result["cipher_bytes"] +
           result["history_bytes"] <= LIMIT and fence() is True, "LINK_RESULT")
    return result


def publisher(*, config, prior, members, marker, java, classes, class_sha256, expiry, required_until,
              reader, writer, seconds=3600):
    """Create once before the outage. WI070 supplies six bound roots and the live replay callback."""
    preflight(java, classes, class_sha256)
    repository = config["repository"]
    plan(repository, prior, expiry, required_until)
    _, rid = owner.storage.route(config)
    p.need(prior["repository"] == rid and type(seconds) is int and 1 <= seconds <= 7200, "LINK_TARGET")
    work, claims = BASE/"point-work", BASE/"history-claims"
    used = False

    def publish(*, roots, db_digest, seal, live_read, fence, replay):
        nonlocal used
        p.need(not used and roots == ROOTS and fence() is True, "LINK_ONCE")
        used = True
        _trusted(BASE, True)
        for folder in (work, claims):
            folder.mkdir(mode=0o700)
            h.checked_path(folder, private=True)
        h.sync_dir(BASE)
        preflight(java, classes, class_sha256)
        with _packages():
            store = owner.storage.native(config, work, fence, h.observer.runtime, h.observer.restore,
                                         seconds=seconds)

            def build(policy):
                return owner.native_mirror(config, java.resolve(strict=True), classes, policy)

            def isolated_replay(db, trusted, latest):
                p.need(sys.path[-1] == str(DIST) and sys.flags.no_site, "LINK_SITE_DRIFT")
                sys.path.pop()
                try:
                    p.need(str(DIST) not in sys.path and fence() is True, "LINK_REPLAY_SITE")
                    return replay(db, trusted, latest)
                finally:
                    sys.path.append(str(DIST))

            return _exchange(reader=reader, writer=writer, prior=prior, repository=repository, expiry=expiry,
                             required_until=required_until, roots=roots, db_digest=db_digest, seal=seal,
                             live_read=live_read, fence=fence, replay=isolated_replay, store=store,
                             build_mirror=build, claims=claims, members=members, marker=marker)
    return publish
