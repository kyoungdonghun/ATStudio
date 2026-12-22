"""Exercise the original backup producer and real SMTP dialogue entirely in memory."""
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from io import BytesIO
import os
from pathlib import Path
from queue import Empty, Queue
import smtplib
import sys
from threading import Thread
from time import monotonic
from types import SimpleNamespace

from vps import B2_OVERLAY, Relay, wire
from vps_smtp import SENDER, SMTP, require, sha


BACKUP = Path(__file__).resolve().parents[1] / "deployment" / "backup"
sys.path.insert(0, str(BACKUP))
try:
    import alert_delivery
    import backup_protocol
finally:
    sys.path.remove(str(BACKUP))
for module in (backup_protocol, alert_delivery):
    require(Path(module.__file__).resolve() == BACKUP / (module.__name__ + ".py"), "PRODUCER")

Reserve = Callable[[str, str], bool]
Factory = Callable[..., AbstractContextManager[smtplib.SMTP]]


def backup_smtp_factory(client: Factory, *, timeout_ms: int) -> Factory:
    """Wrap the SMTP factory injected into status_transfer.monitor or alert_delivery.notify."""
    require(callable(client), "CLIENT_REQUIRED")
    require(type(timeout_ms) is int and str(timeout_ms) == B2_OVERLAY["MAIL_SMTP_TIMEOUT"],
            "CLIENT_TIMEOUT")

    def factory(host: str, port: int, *, timeout: int) -> AbstractContextManager[smtplib.SMTP]:
        require(host == "127.0.0.1" and type(port) is int and port == 19125
                and type(timeout) is int and timeout == 20, "PRODUCER")
        return client(host, port, timeout=timeout_ms / 1000)

    return factory


def backup_reserver(root: Path) -> Reserve:
    """Use the original claim names in a disposable private fixture directory."""
    require(root.is_dir() and not root.is_symlink(), "FIXTURE_ROOT")

    def reserve(directory: str, event: str) -> bool:
        require(directory == "offline", "FIXTURE_ROOT")
        try:
            with (root / (sha(event) + ".reserved")).open("xb") as stream:
                stream.write(b"RESERVED\n")
                stream.flush()
                os.fsync(stream.fileno())
        except FileExistsError:
            return False
        return True

    return reserve


@contextmanager
def _memory_smtp(server: SimpleNamespace, timeout: float) -> Iterator[smtplib.SMTP]:
    """Connect smtplib to the relay with two queues and bounded waits, without sockets."""
    commands: Queue[bytes] = Queue()
    replies: Queue[bytes] = Queue()
    packet = BytesIO()
    idle = 0.0
    sent = monotonic()

    def set_timeout(seconds: float) -> None:
        nonlocal idle
        idle = seconds

    def read_command(size: int) -> bytes:
        nonlocal packet
        line = packet.readline(size)
        if line:
            return line
        packet = BytesIO(commands.get(timeout=idle))
        return packet.readline(size)

    def serve() -> None:
        try:
            SMTP.handle(SimpleNamespace(
                server=server, connection=SimpleNamespace(settimeout=set_timeout),
                rfile=SimpleNamespace(readline=read_command),
                answer=lambda text: replies.put(text.encode("ascii") + b"\r\n"),
            ))
        except Exception:
            # 내부 오류는 응답 단절로 처리한다. 원문 예외를 노출하지 않는다.
            pass
        finally:
            replies.put(b"")

    def send(data: bytes) -> None:
        nonlocal sent
        sent = monotonic()
        commands.put(data)

    def read_answer(size: int) -> bytes:
        try:
            line = replies.get(timeout=timeout)
        except Empty:
            raise TimeoutError() from None
        if monotonic() - sent >= timeout:
            raise TimeoutError()
        return line[:size]

    client = smtplib.SMTP(local_hostname="localhost", timeout=timeout)
    client.sock = SimpleNamespace(sendall=send, close=lambda: commands.put(b""))
    client.file = SimpleNamespace(readline=read_answer, close=lambda: None)
    thread = Thread(target=serve, daemon=True)
    thread.start()
    try:
        with client:
            require(client.getreply()[0] == 220, "SMTP_GREETING")
            yield client
    finally:
        commands.put(b"")
        thread.join(3)
        require(not thread.is_alive(), "SMTP_UNCONFIRMED")


def notify_backup(relay: Relay, *, password: bytes, recipient: str, window: str,
                  codes: list[str], reserve_fn: Reserve, timeout_ms: int,
                  test_id: str | None = None) -> dict[str, str]:
    """Run the pinned B2 producer with a synthetic relay and a preselected read timeout."""
    require(relay.route == "B2" and recipient == recipient.lower(), "BACKUP_ROUTE")
    relay.check(22, recipient)
    require(callable(reserve_fn) and bool(reserve_fn), "FIXTURE_RESERVATION")
    server = SimpleNamespace()
    _, endpoint = wire(server, relay, password, client_timeout_ms=timeout_ms)
    require(endpoint == ("127.0.0.1", 19125), "BACKUP_ROUTE")
    config = dict(transport="sens-relay", host=endpoint[0], port=endpoint[1], sender=SENDER,
                  recipient=recipient, credential_ref="offline", test_id=test_id)

    def memory(host: str, port: int, *, timeout: float) -> AbstractContextManager[smtplib.SMTP]:
        return _memory_smtp(server, timeout)

    return alert_delivery.notify(
        {"alerts": codes}, window, "offline", config,
        lambda _: ("atstudio-app", password.decode("ascii")),
        smtp_factory=backup_smtp_factory(memory, timeout_ms=timeout_ms), reserve_fn=reserve_fn,
    )
