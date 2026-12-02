"""Use a real local socket and simulated systemd/ss ownership output."""
import http.server
import importlib.util
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
source = HERE.parents[2] / "deploy/single-vps/mail-trial/runtime.py"
spec = importlib.util.spec_from_file_location("mail_domain_fixture", source)
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)


class Capabilities(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/api/utils/public-capabilities" or self.headers["Origin"] != runtime.ORIGIN:
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"data":{"passwordReset":{"deliveryMode":"LOCAL_SMTP"}}}')

    def log_message(self, *args):
        pass


class TrialReadiness(unittest.TestCase):
    def test_owned_loopback_socket_and_response(self):
        with http.server.HTTPServer(("127.0.0.1", 0), Capabilities) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with patch.object(runtime, "API_PORT", server.server_port):
                    for addr in ("127.0.0.1", "[::ffff:127.0.0.1]"):
                        row = f'LISTEN 0 100 {addr}:19412 *:* users:(("java",pid=1234,fd=6))'
                        with self.subTest(addr=addr), patch.object(runtime.subprocess, "check_output",
                                                                  side_effect=["1234\n", row]):
                            runtime.require_sidecar()
            finally:
                server.shutdown()
                thread.join()

    def test_reject_unowned_or_public_socket(self):
        for addr, pid in (("0.0.0.0", 1234), ("127.0.0.1", 12345), ("*", 1234)):
            row = f'LISTEN 0 100 {addr}:19412 *:* users:(("java",pid={pid},fd=6))'
            with self.subTest(addr=addr, pid=pid), patch.object(runtime.subprocess, "check_output",
                                                                side_effect=["1234\n", row]):
                with self.assertRaisesRegex(RuntimeError, "does not belong"):
                    runtime.require_sidecar()


if __name__ == "__main__":
    unittest.main()
