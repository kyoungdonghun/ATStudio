import dataclasses
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import nhn_bridge as bridge
from offline_bridge import offline_bridge

DIST = Path(__file__).resolve().parents[2] / "build/WI-20261222-ATS-010/dist"
ADMIN = "ops@example.invalid"
IDS = ("a" * 32, "b" * 32)
DATES = ("2026-12-22 00:00:00", "2026-12-22 01:00:00")
TITLE = "[AT.M] 백업 점검 요청"
BODY = "<div><h2>백업 점검 요청</h2><p>백업 점검 항목<br>CAPTURE_FAILED</p></div>"
ARGS = (22, ADMIN, TITLE, BODY, *IDS)


class BridgeTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows JDK launcher")
    def test_direct_jdk_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            wrapper = home / "javapath/java.exe"
            wrapper.parent.mkdir()
            wrapper.write_bytes(b"wrapper")
            with patch("offline_bridge.shutil.which", return_value=str(wrapper)):
                worker = offline_bridge(DIST, "PC")
            self.assertNotEqual(worker.java, wrapper)
            self.assertTrue((worker.java.parent / "server/jvm.dll").is_file())
            with self.assertRaises(ValueError):
                dataclasses.replace(worker, java=wrapper)
            with patch.dict(os.environ, {"JAVA_HOME": str(home)}), self.assertRaises(ValueError):
                offline_bridge(DIST, "PC")
            # Reject a copy of a wrapper even when stored under a JDK-shaped directory.
            java = home / "bin/java.exe"
            (home / "bin/server").mkdir(parents=True)
            (home / "bin/server/jvm.dll").touch()
            (home / "bin/jli.dll").touch()
            (home / "release").write_text('JAVA_VERSION="17.0.12"\n')
            java.write_bytes(b"wrapper")
            with self.assertRaises(ValueError):
                dataclasses.replace(worker, java=java)
            shutil.copyfile(worker.java, java)
            (home / "release").write_text('JAVA_VERSION="21.0.1"\n')
            with self.assertRaises(ValueError):
                dataclasses.replace(worker, java=java)
            (home / "release").write_text('JAVA_VERSION="17.0.99"\n')
            self.assertEqual(dataclasses.replace(worker, java=java).java, java)
            (home / "bin/javac.exe").write_bytes(b"wrapper")
            with patch.dict(os.environ, {"JAVA_HOME": str(home)}), self.assertRaises(ValueError):
                offline_bridge(DIST, "PC")

    @unittest.skipUnless(os.name == "nt", "Windows JDK launcher")
    def test_hung_java_is_bounded(self):
        worker = offline_bridge(DIST, "PC")
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "Stall.java").write_text(
                "class Stall { public static void main(String[] args) throws Exception {"
                " java.nio.file.Files.createFile(java.nio.file.Path.of(\"started\"));"
                " Thread.sleep(15000); } }")
            subprocess.run([worker.java.with_name("javac.exe"), "-proc:none", "Stall.java"],
                           env=bridge._environment(), cwd=tmp, timeout=12, check=True)
            start = time.monotonic()
            out = bridge._exchange([str(worker.java), "-cp", ".", "Stall"], tmp,
                                   bridge._environment(), b"", start + 3)
            self.assertLess(time.monotonic() - start, 8)
            self.assertTrue(Path(tmp, "started").exists())
            self.assertEqual(out, b"")

    def test_launcher_pins(self):
        original = bridge._exchange

        for target in ("ops@example.org", ADMIN):
            worker = offline_bridge(DIST, "PC", admin=target)
            args = (22, target, TITLE, BODY, *IDS)
            self.assertEqual(worker.submit(*args)["status"], "ACCEPTED")
            for pin in ("NHN_ADMIN_SHA256", "NHN_ROUTE_SHA256", "NHN_FRAME_SHA256"):
                def wrong_pin(command, work, env, raw, deadline):
                    env[pin] = "0" * 64
                    return original(command, work, env, raw, deadline)

                with self.subTest(target=target, pin=pin), patch("nhn_bridge._exchange", wrong_pin):
                    self.assertEqual(worker.submit(*args)["status"], "REFUSED")

    def test_retry_settings(self):
        worker = offline_bridge(DIST, "PC")
        original = bridge._exchange
        for flag in ("-Djdk.httpclient.disableRetryConnect=true", "-Djdk.httpclient.redirects.retrylimit=1"):
            def missing_flag(command, work, env, raw, deadline):
                command.remove(flag)
                return original(command, work, env, raw, deadline)

            with self.subTest(flag=flag), patch("nhn_bridge._exchange", missing_flag):
                self.assertEqual(worker.submit(*ARGS), {"status": "UNKNOWN"})

    def test_main_command_only(self):
        worker = offline_bridge(DIST, "PC")
        with self.assertRaises(ValueError):
            bridge.Bridge._command(worker, None, "fixture")
        key, secret = "A" * 32, "S" * 32
        command = bridge.Bridge(dist=DIST, java=worker.java, route="PC", app_key=key, secret_key=secret,
                                binding=bridge._pin("\n".join(("v1", "PC", key, secret))),
                                admin_pin=worker.admin_pin)._command(None, "fixture")
        self.assertEqual(command, [str(worker.java), "-Djdk.httpclient.disableRetryConnect=true",
                                   "-Djdk.httpclient.redirects.retrylimit=1", "-cp", "fixture", "Main"])

    def test_java(self):
        for route in ("B2", "PC", "OPERATOR"):
            target = "offline_admin_fixture@gmail.com"
            worker = offline_bridge(DIST, route, admin=target)
            with self.subTest(route=route):
                self.assertEqual(worker.submit(22, target, TITLE, BODY, *IDS)["status"], "ACCEPTED")
        self.assertEqual(worker.submit(22, target, TITLE, BODY + "!", *IDS)["status"], "REFUSED")
        for route in ("B2", "OPERATOR"):
            self.assertEqual(offline_bridge(DIST, route, admin=ADMIN).submit(*ARGS)["status"], "REFUSED")
        target = "offline_trial_fixture@gmail.com"
        worker = offline_bridge(DIST, "TRIAL", trial=target)
        title = "[AT.M] 결제가 완료되었습니다"
        body = ("<div><h2>결제가 완료되었습니다</h2><p>[TEST] 시험 결제이며 실제 청구나 자동 갱신은 발생하지 않습니다."
                "<br>개인 STANDARD 월간 9,900원<br>주문번호 ATS-BILL-20261222-12345678</p>"
                f"<p>결제 문의 및 권리행사 접수처: {target}</p></div>")
        result = worker.submit(10, target, title, body, *IDS)
        self.assertEqual(result["status"], "ACCEPTED")
        lookup = worker.lookup(10, target, *IDS, *DATES, result["requestId"], result["mailSeq"])
        self.assertEqual(lookup["status"], "MATCHED")

    @patch("nhn_bridge._exchange")
    def test_preflight(self, exchange):
        worker = offline_bridge(DIST, "PC")
        with self.assertRaises(ValueError):
            dataclasses.replace(worker, route="B2")
        for args in ((25, ADMIN, TITLE, BODY, *IDS), (22, "wrong@example.invalid", TITLE, BODY, *IDS),
                     (22, ADMIN, TITLE, BODY, IDS[0], IDS[0]), (22, ADMIN, TITLE, "가" * 30000, *IDS)):
            self.assertEqual(worker.submit(*args)["status"], "REFUSED")
        long_address = "a" * 64 + "@" + "b" * 28 + ".invalid"
        too_long = offline_bridge(DIST, "PC", admin=long_address)
        self.assertEqual(too_long.submit(22, long_address, TITLE, BODY, *IDS)["status"], "REFUSED")
        with tempfile.TemporaryDirectory() as temp:
            for name in bridge._JARS:
                shutil.copyfile(DIST / name, Path(temp) / name)
            for name in bridge._JARS:
                (Path(temp) / name).write_bytes(b"changed")
                self.assertEqual(offline_bridge(temp, "PC").submit(*ARGS)["status"], "REFUSED")
                shutil.copyfile(DIST / name, Path(temp) / name)
        exchange.assert_not_called()

    @patch.dict(os.environ, {"JAVA_TOOL_OPTIONS": "bad", "JDK_JAVA_OPTIONS": "bad", "_JAVA_OPTIONS": "bad"})
    @patch("nhn_bridge._exchange")
    def test_lost(self, exchange):
        exchange.return_value = b""
        self.assertEqual(offline_bridge(DIST, "PC").submit(*ARGS)["status"], "UNKNOWN")
        exchange.assert_called_once()
        cmd, _, env, raw, _ = exchange.call_args.args
        self.assertEqual(set(env) - {"SystemRoot"}, {"NHN_FRAME_SHA256", "NHN_ROUTE_SHA256",
                                                     "NHN_ADMIN_SHA256", "NHN_TRIAL_SHA256"})
        self.assertEqual(env["NHN_FRAME_SHA256"], bridge._pin(raw.decode()))
        self.assertNotIn(ADMIN, str(cmd))
        self.assertNotIn(ADMIN, str(env))

    def test_result(self):
        row = dict(v=1, status="ACCEPTED", attemptId=IDS[0], requestId="id", resultCode=0)
        frame = dict(action="SUBMIT", attemptId=IDS[0])
        for changes in (dict(v=True), dict(attemptId="other"), dict(requestId=""), dict(resultCode=False),
                        dict(resultCode=1), dict(resultCode=777, status="REJECTED"), dict(mailSeq=-1),
                        dict(mailSeq=2**63), dict(extra="bad"), dict(status="MATCHED")):
            self.assertEqual(bridge._result(json.dumps(row | changes).encode(), frame)["status"], "UNKNOWN")
        unknown = dict(status="UNKNOWN", requestId="id")
        self.assertEqual(bridge._result(json.dumps(dict(v=1, attemptId=IDS[0], **unknown)).encode(), frame), unknown)

    def test_match_result(self):
        frame = dict(action="LOOKUP", attemptId=IDS[0], requestId="id", mailSeq=2**63 - 1)
        row = dict(status="MATCHED", requestId="id", mailSeq=2**63 - 1, mailStatusCode="SST3", isReceived=False)

        def result(**changes):
            raw = json.dumps(dict(v=1, attemptId=IDS[0], **row) | changes).encode()
            return bridge._result(raw, frame)

        self.assertEqual(result(), row)
        for changes in (dict(status="ACCEPTED"), dict(requestId="other"), dict(mailSeq=0),
                        dict(isReceived=1), dict(mailStatusCode="SST4"), dict(extra="unexpected")):
            self.assertEqual(result(**changes), {"status": "UNKNOWN"})

    def test_pipe_limits(self):
        with tempfile.TemporaryDirectory() as temp:
            for script, timeout in (("import time; time.sleep(5)", 0.3),
                                    ("import sys; sys.stdin.read(); print('x'*2049)", 3)):
                result = bridge._exchange([sys.executable, "-I", "-S", "-c", script], temp,
                                          bridge._environment(), b"x"*65536, time.monotonic()+timeout)
                self.assertEqual(result, b"")
