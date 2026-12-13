"""Single-request HTTPS profile for WI046. No activation or ambient trust."""

from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
import re
import socket
import socketserver
import ssl
from time import monotonic

from evening_transfer import ProtectedStore, Pair

ORIGIN = ("atmusic.co.kr", 443)
SNI = "b2-link.atmusic.co.kr"
LIMIT = 4096 + 64
TIMEOUT = 10


class Hold(Exception):
    """A transport failure never proves absence or permits a repeat."""


def _check(ok):
    if not ok:
        raise Hold("B2_LINK_HOLD")


def _context(protocol, certificate, key, peer, pin):
    try:
        pem = Path(peer).read_text(encoding="ascii")
        _check(type(pin) is str and pem.count("BEGIN CERTIFICATE") == 1 and
               sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest() == pin)
        local = Path(certificate).read_text(encoding="ascii")
        _check(local.count("BEGIN CERTIFICATE") == 1 and
               sha256(ssl.PEM_cert_to_DER_cert(local)).hexdigest() != pin)
        ctx = ssl.SSLContext(protocol)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_3
        ctx.verify_mode = ssl.CERT_REQUIRED
        ctx.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
        ctx.load_verify_locations(cadata=pem)
        ctx.load_cert_chain(certificate, key, password=lambda: b"")
        ctx.peer_sha256 = pin
        return ctx
    except Exception:
        raise Hold("B2_TLS_SETUP") from None


def client_context(certificate, key, server_cert, server_sha256):
    ctx = _context(ssl.PROTOCOL_TLS_CLIENT, certificate, key, server_cert, server_sha256)
    ctx.hostname_checks_common_name = False
    return ctx


def server_context(certificate, key, client_cert, client_sha256):
    ctx = _context(ssl.PROTOCOL_TLS_SERVER, certificate, key, client_cert, client_sha256)
    ctx.num_tickets = 0
    ctx.sni_callback = lambda sock, name, context: (
        None if name == SNI else ssl.ALERT_DESCRIPTION_UNRECOGNIZED_NAME)
    return ctx


def _validate(ctx, protocol):
    _check(isinstance(ctx, ssl.SSLContext) and ctx.protocol == protocol and
           ctx.minimum_version == ssl.TLSVersion.TLSv1_3 and ctx.verify_mode == ssl.CERT_REQUIRED
           and (ctx.sni_callback is not None and ctx.num_tickets == 0
                if protocol == ssl.PROTOCOL_TLS_SERVER else
                ctx.check_hostname and not ctx.hostname_checks_common_name)
           and re.fullmatch("[a-f0-9]{64}", getattr(ctx, "peer_sha256", "")))


def _peer(sock, ctx):
    _check(sha256(sock.getpeercert(binary_form=True)).hexdigest() == ctx.peer_sha256)


def _route(first, day):
    _check(type(day) is date and 0 <= (day - first).days < 7)
    return f"/.well-known/atstudio-b2-link/ats-b2e-{first:%Y%m%d}/{day}"


def _pack(pair: Pair):
    _check(type(pair) is tuple and len(pair) == 2 and all(type(v) is bytes for v in pair)
           and 0 < len(pair[0]) <= 4096 and len(pair[1]) == 64)
    return pair[0] + pair[1]


def _unpack(body):
    _check(64 < len(body) <= LIMIT)
    return body[:-64], body[-64:]


def _frame(start, body=b""):
    return (f"{start}\r\nContent-Length: {len(body)}\r\nCache-Control: no-store\r\n"
            "Connection: close\r\n\r\n").encode("ascii") + body


def _receive(sock):
    # Accept only the exact peer profile. No chunking, duplicate headers or proxy rewriting.
    end = monotonic() + TIMEOUT
    data = bytearray()
    while b"\r\n\r\n" not in data:
        _check(len(data) < 512)
        sock.settimeout(max(0, end - monotonic()))
        chunk = sock.recv(512 - len(data))
        _check(chunk)
        data.extend(chunk)
    headers, body = bytes(data).split(b"\r\n\r\n", 1)
    _check(len(headers) < 512)
    start, framing = headers.decode("ascii").split("\r\nContent-Length: ", 1)
    length = framing.split("\r\n", 1)[0]
    _check(re.fullmatch("[0-9]{1,4}", length) and len(body) <= int(length) <= LIMIT)
    while len(body) < int(length):
        sock.settimeout(max(0, end - monotonic()))
        chunk = sock.recv(int(length) - len(body))
        _check(chunk)
        body += chunk
    _check(headers + b"\r\n\r\n" + body == _frame(start, body))
    return start, body


def _request(method, path):
    return f"{method} {path} HTTP/1.1\r\nHost: {SNI}"


def _read_slot(store, day):
    pair = store.read(day)
    if pair is None:
        # WI046 uses Path.exists(), which can mask I/O errors as absence.
        for path in store._paths(day):
            try:
                path.lstat()
            except FileNotFoundError:
                continue
            raise Hold("B2_LINK_HOLD")
    return pair


class Client:
    def __init__(self, first: date, context: ssl.SSLContext):
        _check(type(first) is date and date(2026, 12, 13) <= first <= date.max - timedelta(days=6))
        _validate(context, ssl.PROTOCOL_TLS_CLIENT)
        self.first, self.context = first, context

    def _call(self, day, method, body=b""):
        try:
            _validate(self.context, ssl.PROTOCOL_TLS_CLIENT)
            request = _frame(_request(method, _route(self.first, day)), body)
            with socket.create_connection(ORIGIN, TIMEOUT) as raw:
                with self.context.wrap_socket(raw, server_hostname=SNI) as sock:
                    _peer(sock, self.context)
                    sock.sendall(request)
                    return _receive(sock)
        except Exception:
            raise Hold("B2_LINK_HOLD") from None

    def deposit(self, day: date, pair: Pair) -> None:
        _check(self._call(day, "PUT", _pack(pair)) == ("HTTP/1.1 201 Created", b""))

    def readback(self, day: date) -> Pair | None:
        status, body = self._call(day, "GET")
        if status == "HTTP/1.1 404 Not Found" and not body:
            return None
        _check(status == "HTTP/1.1 200 OK")
        return _unpack(body)


class _Handler(socketserver.BaseRequestHandler):
    def handle(self):
        ctx = self.server.context
        _validate(ctx, ssl.PROTOCOL_TLS_SERVER)
        self.request.settimeout(TIMEOUT)
        with ctx.wrap_socket(self.request, server_side=True) as sock:
            _peer(sock, ctx)
            try:
                start, body = _receive(sock)
                method, day = self.server.routes[start]
                if method == "PUT":
                    self.server.store.deposit(day, _unpack(body))
                    response = _frame("HTTP/1.1 201 Created")
                else:
                    _check(not body)
                    pair = _read_slot(self.server.store, day)
                    response = (_frame("HTTP/1.1 404 Not Found") if pair is None else
                                _frame("HTTP/1.1 200 OK", _pack(pair)))
            except Exception:
                response = _frame("HTTP/1.1 409 Conflict")
            sock.settimeout(TIMEOUT)
            sock.sendall(response)


class _Recipient(socketserver.TCPServer):
    def handle_error(self, request, client_address):
        # Close silently on TLS failure or lost acknowledgment. Never log peer input.
        pass


def listener(store: ProtectedStore, context: ssl.SSLContext, address=("127.0.0.1", 0)):
    """Explicit loopback-only factory. Caller owns serving, shutdown and close."""
    _validate(context, ssl.PROTOCOL_TLS_SERVER)
    _check(isinstance(store, ProtectedStore) and type(address) is tuple and len(address) == 2
           and address[0] == "127.0.0.1" and type(address[1]) is int)
    first = store.policy.first
    routes = {_request(method, _route(first, day)): (method, day)
              for i in range(7) for day in (first + timedelta(days=i),)
              for method in ("GET", "PUT")}
    server = _Recipient(address, _Handler)
    server.context, server.store, server.routes = context, store, routes
    return server
