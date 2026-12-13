"""One-request stdlib HTTPS connection over paired in-memory TLS records."""

import base64
import http.client
import io
import ssl

from stages import NAME, check, openssl

HOST = "atmusic.co.kr"
PASSWORD = "x" * 43


def contexts(root):
    """Create and trust only the isolated test leaf for this process and fixture."""
    key, cert = root / "tls.key", root / "tls.pem"
    openssl("req", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
            "-x509", "-nodes", "-days", "1", "-subj", "/CN=WI048 synthetic fixture",
            "-addext", f"subjectAltName=DNS:{HOST}", "-addext", "subjectKeyIdentifier=hash",
            "-addext", "basicConstraints=critical,CA:FALSE", "-addext", "extendedKeyUsage=serverAuth",
            "-keyout", key, "-out", cert)
    client = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    client.load_verify_locations(cafile=cert)
    server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(cert, key)
    return client, server


class Wire:
    """Move encrypted records between SSLObjects without creating sockets."""

    def __init__(self, client, server, host, route):
        self.route = route
        to_server, to_client = ssl.MemoryBIO(), ssl.MemoryBIO()
        self.client = client.wrap_bio(to_client, to_server, server_hostname=host)
        self.server = server.wrap_bio(to_server, to_client, server_side=True)
        for _ in range(8):
            try:
                self.client.do_handshake()
            except ssl.SSLWantReadError:
                pass
            try:
                self.server.do_handshake()
            except ssl.SSLWantReadError:
                pass
            if self.client.version() and self.server.version():
                break
        check(self.client.version() in ("TLSv1.2", "TLSv1.3")
              and self.client.version() == self.server.version(), "TLS_HANDSHAKE")

    def sendall(self, data):
        check(self.client.write(data) == len(data), "TLS_SEND")
        request = self.server.read(4096)
        lines = request.decode("ascii").split("\r\n")
        method, path, version = lines[0].split(" ")
        headers = dict(line.split(": ", 1) for line in lines[1:] if line)
        auth = base64.b64encode(f"{NAME}:{PASSWORD}".encode()).decode()
        check((method, version) == ("GET", "HTTP/1.1") and headers["Host"] == HOST
              and headers["Cache-Control"] == "no-cache"
              and headers["Authorization"] == "Basic " + auth, "TLS_REQUEST")
        code, body = self.route(path)
        raw = (f"HTTP/1.1 {code} Test\r\nConnection: close\r\n"
               f"Content-Length: {len(body)}\r\n\r\n").encode() + body
        check(self.server.write(raw) == len(raw), "TLS_REPLY")
        self.reply = self.client.read(len(raw))
        check(self.reply == raw, "TLS_RESPONSE")

    def makefile(self, mode):
        check(mode == "rb", "HTTP_READ")
        return io.BytesIO(self.reply)

    def close(self):
        pass


def connection(server, route, *, hostname=HOST):
    class Isolated(http.client.HTTPSConnection):
        def connect(self):
            check(self.host == HOST and self.port == 443 and self.timeout == 10, "TLS_ORIGIN")
            self.sock = Wire(self._context, server, hostname, route)

    return Isolated
