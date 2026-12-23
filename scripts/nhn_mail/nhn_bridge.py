"""One-shot Java 17 worker. Trusted callers authenticate, validate and claim first.

Provision Bridge with absolute trusted java/dist paths, protected app_key and
secret_key, independently approved binding (README route pin), and admin_pin
and/or trial_pin (README address digests). Never derive approvals from events.
No deployment or credential loading here. All outcomes consume the claim.
"""
from dataclasses import dataclass
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import time


_JARS = {
    "nhn-mail.jar": "6eebdc7f39654f18c85f2b50976f781ab45e07062c56b7899bd40c71621e1beb",
    "jackson-annotations-2.21.jar": "53ca085f4a150f703f49e1aabd935bd03b43e1ea3d55d135438292af22cef56b",
    "jackson-core-2.21.5.jar": "b64b5874162b503a0e58a8f7758266e8dd9f91bf49e3a59ae0b5f47589a231b7",
    "jackson-databind-2.21.5.jar": "507418c0fafd38b2b2cfb704521630da613a8e4cc8381195a6f418017883e2c0",
}
_KINDS = {"B2": {1, 3, *range(10, 25)}, "OPERATOR": {22, 26}, "PC": {22}, "TRIAL": {1, 10}}
_JVM = ("-Djdk.httpclient.disableRetryConnect=true", "-Djdk.httpclient.redirects.retrylimit=1")


def _pin(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _environment():
    return {"SystemRoot": os.environ["SystemRoot"]} if os.name == "nt" else {}


def _check_launcher(java, *, compiler=False):
    """Reject Windows wrappers that leave a JVM holding the worker pipes after timeout."""
    if os.name != "nt":
        return
    try:
        folder = java.parent
        release = folder.parent / "release"
        if (not java.is_absolute() or java.name.lower() != "java.exe" or folder.name.lower() != "bin"
                or not (folder / "server/jvm.dll").is_file() or not (folder / "jli.dll").is_file()
                or not re.search(r'^JAVA_VERSION="17(?:[.+-][^"\n]+)?"$', release.read_text("utf-8"), re.M)):
            raise ValueError("direct JDK 17 required")
        # Standard Windows JDK 17 executables call the in-process Java Launcher Interface.
        # This compatibility check does not authenticate an untrusted installation.
        for exe in ([java, folder / "javac.exe"] if compiler else [java]):
            if exe.is_symlink() or not exe.is_file():
                raise ValueError("direct JDK launcher required")
            with exe.open("rb") as stream:
                image = stream.read(2_000_000)
            if not image.startswith(b"MZ") or b"JLI_Launch\0" not in image or b"jli.dll\0" not in image.lower():
                raise ValueError("direct JDK launcher required")
    except OSError as error:
        raise ValueError("direct JDK 17 unavailable") from error


def _snapshot(dist, work):
    # Load only the exact bytes that were verified, even if dist is replaced.
    paths = []
    for name, digest in _JARS.items():
        source = dist / name
        if not source.is_file() or source.is_symlink():
            raise ValueError()
        with source.open("rb") as stream:
            data = stream.read(2_000_001)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError()
        (work / name).write_bytes(data)
        paths.append(name)
    return os.pathsep.join(paths)


def _exchange(command, work, env, raw, deadline):
    out = bytearray()
    sent = threading.Event()
    ended = threading.Event()
    if time.monotonic() >= deadline:
        return b""
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, cwd=work, env=env,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as proc:
        def write():
            try:
                with proc.stdin:
                    proc.stdin.write(raw)
                sent.set()
            except OSError:
                pass

        def read():
            try:
                out.extend(proc.stdout.read(2049))
                if len(out) > 2048:
                    proc.kill()
                ended.set()
            except OSError:
                pass

        threads = [threading.Thread(target=fn, daemon=True) for fn in (read, write)]
        try:
            for thread in threads:
                thread.start()
            code = proc.wait(timeout=max(0, deadline - time.monotonic()))
            for thread in threads:
                thread.join(max(0, deadline - time.monotonic()))
            if not code and sent.is_set() and ended.is_set() and len(out) <= 2048 and time.monotonic() <= deadline:
                return bytes(out)
        except subprocess.TimeoutExpired:
            return b""
        finally:
            if proc.poll() is None:
                proc.kill()
    return b""


def _unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError()
    return dict(pairs)


def _result(raw, frame):
    unknown = {"status": "UNKNOWN"}
    row = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    if type(row) is not dict or type(row.get("v")) is not int or row.pop("v") != 1:
        return unknown
    attempt = row.pop("attemptId", None)
    submit = frame["action"] == "SUBMIT"
    if submit and attempt == "" and row == {"status": "REFUSED"}:
        return row
    if attempt != frame["attemptId"]:
        return unknown
    rid, seq = row.get("requestId"), row.get("mailSeq")
    if "requestId" in row and (type(rid) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", rid)):
        return unknown
    if "mailSeq" in row and (type(seq) is not int or not 0 <= seq < 2**63):
        return unknown
    status = row.get("status")
    if submit:
        if row == {"status": "REJECTED"} or (status == "UNKNOWN" and set(row) <= {"status", "requestId"}):
            return row
        if rid and set(row) <= {"status", "resultCode", "requestId", "mailSeq"}:
            code = row.get("resultCode")
            if status == "ACCEPTED" and type(code) is int and code == 0:
                return row
    elif (status == "MATCHED" and rid and seq is not None
          and rid == frame.get("requestId", rid) and seq == frame.get("mailSeq", seq)
          and set(row) <= {"status", "requestId", "mailSeq", "mailStatusCode", "isReceived"}
          and row.get("mailStatusCode") in ("SST0", "SST1", "SST2", "SST3", "SST7")
          and type(row.get("isReceived", False)) is bool):
        return row
    return unknown


@dataclass(frozen=True, repr=False, kw_only=True)
class Bridge:
    dist: Path
    java: Path
    route: str
    binding: str
    app_key: str
    secret_key: str
    admin_pin: str = ""
    trial_pin: str = ""

    def __post_init__(self):
        _check_launcher(self.java)
        expected = _pin("\n".join(("v1", self.route, self.app_key, self.secret_key)))
        if (self.route not in _KINDS or not self.java.is_absolute() or not self.dist.is_absolute()
                or not re.fullmatch("[A-Za-z0-9_-]{8,128}", self.app_key)
                or not re.fullmatch("[!-~]{16,256}", self.secret_key)
                or not hmac.compare_digest(expected, self.binding)
                or not re.fullmatch("[a-f0-9]{64}", self.trial_pin if self.route == "TRIAL" else self.admin_pin)):
            raise ValueError("invalid worker provisioning")

    def _command(self, work, cp):
        if self.app_key.startswith("synthetic_") or self.secret_key == "offline_fixture_only":
            raise ValueError("test provisioning")
        return [str(self.java), *_JVM, "-cp", cp, "Main"]

    def submit(self, kind, recipient, title, body, attempt, grouping):
        return self._call("SUBMIT", kind, recipient, attempt, grouping, title=title, body=body)

    def lookup(self, kind, recipient, attempt, grouping, start, end, request_id=None, mail_seq=None):
        options = {}
        if request_id is not None:
            options["requestId"] = request_id
        if mail_seq is not None:
            options["mailSeq"] = mail_seq
        return self._call("LOOKUP", kind, recipient, attempt, grouping,
                          startRequestDate=start, endRequestDate=end, **options)

    def _call(self, action, kind, recipient, attempt, grouping, **options):
        deadline = time.monotonic() + 20
        failure = {"status": "REFUSED" if action == "SUBMIT" else "UNKNOWN"}
        try:
            if (type(kind) is not int or kind not in _KINDS[self.route] or attempt == grouping
                    or type(recipient) is not str or len(recipient) > 100
                    or not all(re.fullmatch("[0-9a-f]{32}", x) for x in (attempt, grouping))
                    or (kind in (17, 21, 22, 26) and _pin(recipient) != self.admin_pin)
                    or (self.route == "TRIAL" and _pin(recipient) != self.trial_pin)):
                return failure
            frame = dict(v=1, action=action, route=self.route, kind=kind, recipient=recipient,
                         senderAddress="noreply@atmusic.co.kr", senderName="AT.M",
                         appKey=self.app_key, secretKey=self.secret_key,
                         attemptId=attempt, senderGroupingKey=grouping, **options)
            raw = json.dumps(frame, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
            if len(raw) > 65536:
                return failure
            env = dict(_environment(), NHN_FRAME_SHA256=hashlib.sha256(raw).hexdigest(),
                       NHN_ROUTE_SHA256=self.binding, NHN_ADMIN_SHA256=self.admin_pin,
                       NHN_TRIAL_SHA256=self.trial_pin)
            with tempfile.TemporaryDirectory() as folder:
                work = Path(folder)
                _check_launcher(self.java)
                command = self._command(work, _snapshot(self.dist, work))
                failure = {"status": "UNKNOWN"}
                return _result(_exchange(command, work, env, raw, deadline), frame)
        except (OSError, subprocess.SubprocessError, RuntimeError, TypeError, ValueError):
            return failure
