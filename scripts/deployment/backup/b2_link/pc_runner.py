"""One-shot B2 PC operations. The launcher supplies protected inputs, never a shell."""
from contextlib import closing
from dataclasses import asdict
from datetime import date, datetime
from hashlib import sha256
import hmac
import http.client
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from threading import Event, Thread
import time
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BACKUP = HERE.parent
PC = BACKUP.parents[2] / "build/WI-20261212-ATS-046/b2-evening-pc.zip"
PC_PIN = "2253473e9fbfc42e5c489957ab6950a1e3e8a4e3ccdd882779fed68c29f3e734"
OPENSSL = Path(r"C:\Program Files\Git\usr\bin\openssl.exe")
OPENSSL_PIN = "21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
LINK_PIN = "e678c2c681f9f91c15e490f2c1b8e424f4d3f362a3040cdc8fe7c329b31d44a4"
SIGNER_TIMEOUT = 30


def pinned(path, pin):
    if path.resolve(strict=True) != path or not path.is_file() or path.is_symlink():
        raise ValueError("B2E_PATH")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError("B2E_PIN")
    return raw


def bootstrap():
    with ZipFile(BytesIO(pinned(PC, PC_PIN))) as archive:
        manifest = json.loads(archive.read("custody.json"))
        for name, pin in manifest["sources"].items():
            pinned(BACKUP / name, pin)
    sys.path[:0] = [str(PC), str(BACKUP), str(HERE)]
    for name, folder in [(n, PC) for n in manifest["members"]] + [
            (n, BACKUP) for n in manifest["sources"]]:
        module = sys.modules.get(name[:-3].replace("/", "."))
        if module and Path(module.__file__) != folder / name:
            raise ValueError("B2E_MODULE")


bootstrap()
from backup_protocol import GateError, encoded, require
from daily_receipt import KST
from evening_monitor import Enrollment, Monitor
from evening_transfer import Handoff, Policy
from evening_transport import AlertRoute, ReceiptReader


def issue(day: date, command: tuple[str, ...], exe_pin: str, command_pin: str) -> tuple[bytes, bytes]:
    """Use a trusted fixed argv. Read one frame and one excess byte at most."""
    try:
        require(type(command) is tuple and all(type(a) is str for a in command) and
                sha256(encoded(command)).hexdigest() == command_pin, "COMMAND")
        exe = Path(command[0])
        require(exe.is_absolute() and exe.suffix.lower() == ".exe", "COMMAND")
        pinned(exe, exe_pin)
        with subprocess.Popen(command, shell=False, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, creationflags=NO_WINDOW, bufsize=0) as proc:
            frame = bytearray()
            quiet = Event()

            def check_stderr():
                try:
                    if proc.stderr.read(1) == b"":
                        quiet.set()
                    elif proc.poll() is None:
                        proc.kill()
                except Exception:
                    pass

            def read_frame():
                try:
                    while len(frame) < 4162:
                        chunk = proc.stdout.read(4162 - len(frame))
                        if not chunk:
                            return
                        frame.extend(chunk)
                except Exception:
                    frame.clear()

            reader = Thread(target=read_frame, daemon=True)
            errors = Thread(target=check_stderr, daemon=True)
            try:
                proc.stdin.write((day.isoformat() + "\n").encode("ascii"))
                proc.stdin.close()
                errors.start()
                reader.start()
                deadline = time.monotonic() + SIGNER_TIMEOUT
                reader.join(SIGNER_TIMEOUT)
                require(not reader.is_alive() and len(frame) <= 4161, "COMMAND")
                errors.join(max(0, deadline - time.monotonic()))
                require(quiet.is_set() and
                        proc.wait(timeout=max(0, deadline - time.monotonic())) == 0, "COMMAND")
            finally:
                if proc.poll() is None:
                    proc.kill()
        message, sep, signature = bytes(frame).partition(b"\n")
        require(sep and 0 < len(message) <= 4096 and len(signature) == 64, "FRAME")
        return message, signature
    except Exception:
        raise GateError("B2E_SIGNER_HOLD") from None


def verifier(public: Path, scratch: Path):
    """Verify the exact pinned PEM bytes in a private temporary directory."""
    def verify(pin, message, signature):
        try:
            pinned(OPENSSL, OPENSSL_PIN)
            key = pinned(public, pin)
            with tempfile.TemporaryDirectory(dir=scratch) as tmp:
                root = Path(tmp)
                for name, data in (("pub", key), ("msg", message), ("sig", signature)):
                    with (root / name).open("xb") as stream:
                        stream.write(data)
                result = subprocess.run(
                    [OPENSSL, "pkeyutl", "-verify", "-pubin", "-inkey", root / "pub",
                     "-rawin", "-in", root / "msg", "-sigfile", root / "sig"],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    timeout=10, creationflags=NO_WINDOW, shell=False)
                return result.returncode == 0
        except Exception:
            return False
    return verify


class _BoundMonitor(Monitor):
    """Bind the pinned WI046 journal to all approved inputs, independently of handoff."""

    def __init__(self, policy, *args, **kwargs):
        self._identity = encoded(dict(asdict(policy), first=str(policy.first)))
        super().__init__(policy.first, *args, **kwargs)

    def _tag(self):
        return hmac.digest(self._key, b"ATS-B2E-RUNNER-V1\0" + self._identity + super()._tag(),
                           "sha256")


class Runner:
    """A protected caller invokes one method per trigger. No mail or scheduler."""

    def __init__(self, policy: Policy, folder: Path, key: bytes, password: str, *,
                 clock=time.time, connect=http.client.HTTPSConnection, submit: AlertRoute | None = None):
        self.policy, self.folder, self.clock = policy, folder, clock
        self._last_time = 0
        self.enrollment = Enrollment(policy.name, key)
        self.reader = ReceiptReader(policy.first, policy.name, password, connect=connect)
        require(submit is None or (type(submit) is AlertRoute and submit.policy == policy.name),
                "B2E_ALERT_ROUTE")
        self.submit = None
        if submit is not None:
            route_clock = submit.clock

            def checked_clock():
                stamp = route_clock()
                now = self._now()
                require(type(stamp) in (int, float) and datetime.fromtimestamp(stamp, KST).date()
                        == datetime.fromtimestamp(now, KST).date(), "B2E_ALERT_CLOCK")
                return now

            self.submit = AlertRoute(policy.first, clock=checked_clock, authorized=submit.authorized,
                                     send=submit.send)

    def _now(self):
        now = self.clock()
        require(type(now) in (int, float) and self._last_time <= now < 253402300800, "B2E_CLOCK")
        self._last_time = now
        return now

    def _folder(self):
        p = self.folder
        require(p.is_absolute() and p.resolve(strict=True) == p and p.is_dir() and
                p.name == f"b2-evening-monitor-{self.policy.first:%Y%m%d}" and
                not any(x.is_symlink() or x.is_junction() for x in (p, *p.parents)), "B2E_FOLDER")
        return p

    def _open(self, name):
        path = self._folder() / name
        require(path.is_file() and path.resolve(strict=True) == path and
                path.stat().st_nlink == 1, "B2E_DB")
        return closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=2))

    def _monitor(self, db, initialize=False):
        monitor = _BoundMonitor(self.policy, self.enrollment, db, self.reader,
                                submit=self.submit, initialize=initialize)
        if not initialize:
            monitor._review(self._now())
        return monitor

    def enroll(self):
        """Only a separately approved enrollment may use an empty private folder."""
        try:
            folder = self._folder()
            require(not any(folder.iterdir()), "B2E_ENROLLMENT")
            for name in ("monitor.sqlite", "handoff.sqlite"):
                (folder / name).touch(exist_ok=False)
            with self._open("monitor.sqlite") as monitor, self._open("handoff.sqlite") as handoff:
                self._monitor(monitor, True)
                Handoff(self.policy, handoff, clock=self.clock, issue=None, verify=None,
                        deposit=None, readback=None, initialize=True)
        except Exception:
            raise GateError("B2E_ENROLLMENT_HOLD") from None

    def _handoff(self, day, context, *, send=None):
        pinned(HERE / "secure_link.py", LINK_PIN)
        import secure_link
        require(Path(secure_link.__file__) == HERE / "secure_link.py", "B2E_LINK")
        client = secure_link.Client(self.policy.first, context)
        with self._open("handoff.sqlite") as db:
            handoff = Handoff(self.policy, db, clock=self._now, readback=client.readback,
                              deposit=client.deposit, issue=send and send[0], verify=send and send[1])
            if send is None:
                return handoff.compare(day)
            with self._open("monitor.sqlite") as monitor:
                self._monitor(monitor)
            return handoff.deliver(day)

    def deliver(self, day, context, *, command, exe_pin, command_pin, public):
        try:
            return self._handoff(day, context, send=(
                lambda d: issue(d, command, exe_pin, command_pin), verifier(public, self.folder)))
        except Exception:
            raise GateError("B2E_DELIVERY_HOLD") from None

    def compare(self, day, context):
        try:
            return self._handoff(day, context)
        except Exception:
            raise GateError("B2E_COMPARISON_HOLD") from None

    def poll(self):
        """Observe even if the signer or its channel is unavailable."""
        try:
            with self._open("monitor.sqlite") as db:
                monitor = self._monitor(db)
                return monitor.poll(self._now()), monitor.summary()
        except Exception:
            raise GateError("B2E_POLL_HOLD") from None

    def verify_received(self, day, original):
        try:
            with self._open("monitor.sqlite") as db:
                return self._monitor(db).verify_received(day, original)
        except Exception:
            raise GateError("B2E_RECEIPT_HOLD") from None
