"""Synthetic TLS peers and isolated WI046 store. No public network calls."""

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import socket
import ssl
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
LAB = BUILD / "WI-20261213-ATS-004"
OPENSSL = Path(r"C:\Program Files\Git\usr\bin\openssl.exe")
PC = BUILD / "WI-20261212-ATS-046/b2-evening-pc.zip"
if sha256(PC.read_bytes()).hexdigest() != "2253473e9fbfc42e5c489957ab6950a1e3e8a4e3ccdd882779fed68c29f3e734":
    raise ValueError("PC_DRIFT")
if "evening_transfer" not in sys.modules:
    sys.path[:0] = [str(PC), str(HERE), str(HERE.parent)]
import evening_transfer as transfer
import secure_link as link


def _cert(folder, name, host):
    if sha256(OPENSSL.read_bytes()).hexdigest() != "21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b":
        raise ValueError("OPENSSL_DRIFT")
    cert, key = folder / (name + ".pem"), folder / (name + ".key")
    if cert.exists() or key.exists():
        raise ValueError("EXISTING_FIXTURE")
    subprocess.run([OPENSSL, "req", "-x509", "-newkey", "ec", "-pkeyopt",
                    "ec_paramgen_curve:P-256", "-nodes", "-days", "1", "-subj", "/CN=" + host,
                    "-addext", "subjectAltName=DNS:" + host, "-addext", "basicConstraints=CA:FALSE",
                    "-keyout", key.name, "-out", cert.name], cwd=folder, capture_output=True,
                   check=True, timeout=10)
    return cert, key, sha256(ssl.PEM_cert_to_DER_cert(cert.read_text("ascii"))).hexdigest()


@contextmanager
def loopback(store, folder):
    """Used by WI003 as well. Route only the expected TCP target to the ephemeral port."""
    sc, sk, sp = _cert(folder, "service", "b2-link.atmusic.co.kr")
    cc, ck, cp = _cert(folder, "pc", "synthetic.invalid")
    client = link.client_context(cc, ck, sc, sp)
    server = link.server_context(sc, sk, cc, cp)
    connect = socket.create_connection
    with link.listener(store, server) as endpoint:
        def local(address, timeout):
            if address != ("atmusic.co.kr", 443) or endpoint.server_address[0] != "127.0.0.1":
                raise ValueError("NETWORK")
            return connect(endpoint.server_address, timeout)

        thread = Thread(target=endpoint.serve_forever, args=(0.02,))
        thread.start()
        try:
            with patch.object(socket, "create_connection", local):
                yield client
        finally:
            endpoint.shutdown()
            thread.join()


class LinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        LAB.mkdir(parents=True, exist_ok=True)
        cls.folder = Path(cls.enterClassContext(TemporaryDirectory(dir=LAB)))
        cls.enterClassContext(patch.object(transfer, "checked_path", lambda p, **kw: p))
        first = datetime(2026, 12, 29, 22, 51, tzinfo=transfer.KST)
        cls.day = first.date()
        cls.policy = transfer.Policy(cls.day, "REQ-20261213-ATS-999/WI-20261213-ATS-999",
                                     "a" * 64, "b" * 64, "c" * 64)
        cls.store = transfer.ProtectedStore(cls.folder / "witnesses", cls.policy,
                                             lambda pin, data, sig: sig == bytes(range(64)),
                                             first.timestamp)
        cls.store.folder.mkdir()
        cls.ctx = cls.enterClassContext(loopback(cls.store, cls.folder))
        cls.client = link.Client(cls.day, cls.ctx)
        cls.pair = (transfer.encoded(dict(version=1, day=str(cls.day), policy_id=cls.policy.name,
                    issued_at=first.astimezone(timezone.utc).isoformat(),
                    approval_ref=cls.policy.approval_ref, repository_id="a" * 64,
                    machine_sha256="b" * 64, witness_public_key_sha256="c" * 64,
                    ledger_sha256="d" * 64, erasure_head="e" * 64)), bytes(range(64)))

    def test_delivery_and_replay(self):
        self.assertIsNone(self.client.readback(self.day))
        self.client.deposit(self.day, self.pair)
        for pair in (self.pair, (self.pair[0], bytes(64))):
            with self.assertRaises(link.Hold):
                self.client.deposit(self.day, pair)
        self.assertEqual(self.client.readback(self.day), self.pair)

    def test_partial_is_not_absent(self):
        day = self.day + timedelta(days=1)
        (self.store.folder / f"{day}.json").write_bytes(b"partial")
        with self.assertRaises(link.Hold):
            self.client.readback(day)

    def test_indeterminate_slot_is_not_absent(self):
        day = self.day + timedelta(days=4)
        target = self.store.folder / f"{day}.json"
        target.write_bytes(b"partial")
        lstat = Path.lstat
        exists = Path.exists

        def uncertain(path, *args, **kwargs):
            if path == target:
                raise PermissionError("synthetic")
            return lstat(path, *args, **kwargs)

        # Simulate a masked metadata error on a real partial slot (Python 3.14).
        def masked(path, *args, **kwargs):
            return False if path == target else exists(path, *args, **kwargs)

        with patch.object(Path, "exists", masked), patch.object(Path, "lstat", uncertain), \
                self.assertRaises(link.Hold):
            self.client.readback(day)
        self.assertEqual(target.read_bytes(), b"partial")

    def test_same_certificate_for_both_roles(self):
        sc, sk = self.folder / "service.pem", self.folder / "service.key"
        for factory in (link.client_context, link.server_context):
            with self.subTest(factory=factory.__name__), self.assertRaises(link.Hold):
                factory(sc, sk, sc, self.ctx.peer_sha256)

    def test_lost_acknowledgment(self):
        day = self.day + timedelta(days=3)
        doc = json.loads(self.pair[0])
        doc["day"] = str(day)
        doc["issued_at"] = (datetime.fromisoformat(doc["issued_at"]) + timedelta(days=3)).isoformat()
        pair = transfer.encoded(doc), self.pair[1]
        send = ssl.SSLSocket.sendall

        def interrupt(sock, data):
            if data.startswith(b"HTTP/1.1 201"):
                raise ConnectionResetError()
            return send(sock, data)

        with patch.object(self.store, "clock", return_value=self.store.clock() + 3 * 86400), \
                patch.object(self.store, "deposit", wraps=self.store.deposit) as deposit, \
                patch.object(ssl.SSLSocket, "sendall", interrupt):
            with self.assertRaises(link.Hold):
                self.client.deposit(day, pair)
            deposit.assert_called_once()
        self.assertEqual(self.client.readback(day), pair)

    def test_reject_ambiguous_http(self):
        path = link._route(self.day, self.day)
        request = link._frame(link._request("PUT", path), link._pack(self.pair))
        with patch.object(self.store, "deposit") as deposit:
            for bad in (request.replace(b"Content-Length:", b"Content-Length: 0\r\nContent-Length:"),
                        request.replace(b"Cache-Control:", b"Transfer-Encoding: chunked\r\nCache-Control:"),
                        request.replace(path.encode(), path.encode() + b"?untrusted"),
                        request.replace(b"PUT ", b"POST ")):
                with socket.create_connection(link.ORIGIN, 5) as raw, \
                        self.ctx.wrap_socket(raw, server_hostname=link.SNI) as sock:
                    sock.sendall(bad)
                    self.assertEqual(link._receive(sock), ("HTTP/1.1 409 Conflict", b""))
            deposit.assert_not_called()

    def test_public_site_sni_rejected(self):
        with socket.create_connection(link.ORIGIN, 5) as raw, self.assertRaises(ssl.SSLError):
            self.ctx.wrap_socket(raw, server_hostname="atmusic.co.kr")

    def test_wrong_day_and_expired(self):
        with self.assertRaises(link.Hold):
            self.client.deposit(self.day + timedelta(days=2), self.pair)
        with patch.object(self.store, "clock", return_value=self.store.clock() + 540):
            with patch.object(self.store, "read", side_effect=AssertionError()) as read:
                with self.assertRaises(link.Hold):
                    self.client.deposit(self.day, self.pair)
                read.assert_not_called()

    def test_wrong_peer(self):
        cc, ck, _ = _cert(self.folder, "other", "other.invalid")
        sc = self.folder / "service.pem"
        other = link.client_context(cc, ck, sc, self.ctx.peer_sha256)
        with self.assertRaises(link.Hold):
            link.Client(self.day, other).readback(self.day)
        with self.assertRaises(link.Hold):
            link.client_context(cc, ck, sc, "0" * 64)
        with patch.object(self.ctx, "peer_sha256", "0" * 64):
            with self.assertRaises(link.Hold):
                self.client.readback(self.day)

    def test_no_client_certificate(self):
        no_cert = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        no_cert.load_verify_locations(self.folder / "service.pem")
        no_cert.minimum_version = ssl.TLSVersion.TLSv1_3
        no_cert.hostname_checks_common_name = False
        no_cert.peer_sha256 = self.ctx.peer_sha256
        with self.assertRaises(link.Hold):
            link.Client(self.day, no_cert).readback(self.day)

    def test_no_retry_or_redirect(self):
        for status in ("HTTP/1.1 307 Temporary Redirect", "HTTP/1.1 500 Internal Server Error"):
            with patch.object(self.client, "_call", return_value=(status, b"")) as request:
                with self.assertRaises(link.Hold):
                    self.client.readback(self.day)
                request.assert_called_once()
        with patch.object(socket, "create_connection", side_effect=TimeoutError("secret")) as dial:
            with self.assertRaisesRegex(link.Hold, "^B2_LINK_HOLD$"):
                self.client.deposit(self.day, self.pair)
            dial.assert_called_once()

    def test_reject_unsafe_inputs_before_connect(self):
        with patch.object(socket, "create_connection") as dial:
            for day in (self.day - timedelta(days=1), self.day + timedelta(days=7)):
                with self.assertRaises(link.Hold):
                    self.client.readback(day)
            for pair in ((b"", bytes(64)), (bytes(4097), bytes(64)), (b"x", bytes(65))):
                with self.assertRaises(link.Hold):
                    self.client.deposit(self.day, pair)
            with self.assertRaises(link.Hold):
                link.Client(self.day, ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
            dial.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
