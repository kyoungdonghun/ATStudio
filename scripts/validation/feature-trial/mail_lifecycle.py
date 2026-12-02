"""Exercise a running loopback selling candidate with an in-memory SMTP sink."""

import http.client
import argparse
import json
import queue
import re
import secrets
import socketserver
import threading
import time
from email import policy
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import urlencode


class Capture(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(10)
        self.wfile.write(b"220 localhost SMTP\r\n")
        recipient = None
        while line := self.rfile.readline(4096):
            command = line.split(None, 1)[0].upper()
            response = b"250 OK"
            if command == b"RCPT":
                recipient = self.server.recipient
                if line.strip().lower() != f"rcpt to:<{recipient}>".encode():
                    recipient = None
                    response = b"550 Synthetic recipient only"
            elif command == b"DATA" and recipient:
                self.wfile.write(b"354 End with dot\r\n")
                data = bytearray()
                while len(data) < 65536:
                    line = self.rfile.readline(8192)
                    if line == b".\r\n":
                        break
                    if not line:
                        return
                    data.extend(line[1:] if line.startswith(b"..") else line)
                else:
                    return
                self.server.mail.put(BytesParser(policy=policy.default).parsebytes(data))
                recipient = None
            elif command == b"QUIT":
                self.wfile.write(b"221 Bye\r\n")
                return
            elif command not in (b"HELO", b"EHLO", b"MAIL", b"RSET", b"NOOP"):
                response = b"503 Bad sequence"
            self.wfile.write(response + b"\r\n")


def api(path, data, expected):
    conn = http.client.HTTPConnection("127.0.0.1", 19413, timeout=12)
    try:
        conn.request("GET" if data is None else "POST", path,
                     None if data is None else json.dumps(data),
                     {"Content-Type": "application/json", "Origin": "http://127.0.0.1:19413"})
        response = conn.getresponse()
        response.read()
        if response.status not in expected:
            raise RuntimeError(f"{path.split('?')[0]} returned {response.status}")
        return response.status
    finally:
        conn.close()


def register(address, password):
    api("/api/users", {**address, "nickname": "Mail" + secrets.token_hex(4),
        "password": password, "phonePersonal": f"010-{secrets.randbelow(10000):04d}-{secrets.randbelow(10000):04d}",
        "userType": "INDIVIDUAL", "job": "ARTIST", "termsAgreed": True,
        "privacyAgreed": True, "marketingAgreed": False}, {201})


def token(server, route):
    msg = server.mail.get(timeout=10)
    assert str(msg["To"]) == server.recipient
    html = msg.get_body(preferencelist=("html",)).get_content()
    found = set(re.findall(r"http://127\.0\.0\.1:19413/" + route + r"\?token=([0-9a-f-]{36})", html))
    if len(found) != 1:
        raise RuntimeError("Expected a single distinct loopback link")
    return found.pop()


def stage_messages(directory):
    """Write synthetic mail to a fresh operator-protected staging directory."""
    if not directory.is_dir() or any(directory.iterdir()):
        raise RuntimeError("A fresh, empty, owner-only directory is required")
    paths = []
    with socketserver.ThreadingTCPServer(("127.0.0.1", 19125), Capture) as smtp:
        smtp.recipient = "mail-trial-" + secrets.token_hex(6) + "@example.invalid"
        smtp.mail = queue.Queue()
        threading.Thread(target=smtp.serve_forever, daemon=True).start()
        address = {"email": smtp.recipient}

        def save(number, route):
            msg = smtp.mail.get(timeout=12)
            assert str(msg["To"]) == smtp.recipient
            html = msg.get_body(preferencelist=("html",)).get_content()
            links = set(re.findall(r'href="([^"]+)"', html))
            assert len(links) == 1
            link = links.pop()
            assert re.fullmatch(r"http://127\.0\.0\.1:19413/" + route + r"\?token=[0-9a-f-]{36}", link)
            dest = directory / f"{number}.json"
            with dest.open("x", encoding="utf-8") as fp:
                json.dump({"subject": str(msg["subject"]), "html": html, "link": link}, fp)
            paths.append(dest)
            print(f"Staged message {number}", flush=True)

        try:
            register(address, secrets.token_urlsafe(24))
            save(1, "email-verify")
            time.sleep(62)
            api("/api/auth/resend-verification", address, {204})
            save(2, "email-verify")
            api("/api/auth/forgot-password", address, {200})
            save(3, "password-reset")
            deadline = time.monotonic() + 55 * 60
            while time.monotonic() < deadline and not (directory / "finish").exists():
                time.sleep(1)
        finally:
            smtp.shutdown()
            for path in paths:
                path.unlink(missing_ok=True)


def main():
    with socketserver.ThreadingTCPServer(("127.0.0.1", 19125), Capture) as smtp:
        smtp.recipient = "fixture-" + secrets.token_hex(6) + "@example.invalid"
        smtp.mail = queue.Queue()
        threading.Thread(target=smtp.serve_forever, daemon=True).start()
        address = {"email": smtp.recipient}
        password = secrets.token_urlsafe(24)
        replacement = secrets.token_urlsafe(24)
        try:
            register(address, password)
            old = token(smtp, "email-verify")
            print("Signup and local SMTP capture passed", flush=True)
            api("/api/auth/resend-verification", address, {204})
            assert smtp.mail.empty()
            time.sleep(62)
            api("/api/auth/resend-verification", address, {204})
            fresh = token(smtp, "email-verify")
            assert fresh != old
            verify = "/api/auth/verify-email?"
            api(verify + urlencode({"token": old}), None, {400, 401, 403, 404})
            api(verify + urlencode({"token": fresh}), None, {200})
            api("/api/auth/forgot-password", address, {200})
            reset = token(smtp, "password-reset")
            api("/api/auth/reset-password", {"token": reset, "newPassword": replacement}, {200})
            api("/api/auth/reset-password", {"token": reset, "newPassword": password}, {400, 401, 403, 404})
            api("/api/auth/login", {**address, "password": password}, {400, 401, 403})
            api("/api/auth/login", {**address, "password": replacement}, {200})
            print("Resend cooldown, replacement link, verification, reset, reuse rejection and new login passed")
        finally:
            smtp.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", type=Path,
                        help="Operator-provisioned private directory for synthetic test messages")
    args = parser.parse_args()
    if args.stage:
        stage_messages(args.stage)
    else:
        main()
