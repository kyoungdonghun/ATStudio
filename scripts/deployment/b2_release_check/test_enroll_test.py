"""Entirely local WI048 fake operator, fake crypto, no access to actual credentials."""
import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import credential_host as server
import enroll_test as client


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fake_crypt(mode, data):
    return zlib.compress(data) if mode == "encrypt" else zlib.decompress(data)


class TestProtocol(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.values = dict(zip(server.ROLES, ("test_" + t + "_synthetic_test" for t in ("ck", "sk"))))
        self.pins = [digest(v.encode()) for v in self.values.values()]
        for name, pin in zip(server.FILES, self.pins):
            (self.base / name).write_text(pin,encoding="ascii")

        def check(name, data):
            client.require((self.base / (name + ".sha256")).read_text() == digest(data))
        self.op = dict(PINS=self.base, check_pin=check)
        self.packet = dict(claim=server.CLAIM,mode="enroll",values=self.values,pins=self.pins)
        self.ask = Mock(side_effect=self.values.__getitem__)

    def process(self, rpc, mode="enroll"):
        return client.process(mode, self.op, vars(server), rpc, self.ask)

    def test_frozen_command_no_input(self):
        client.trusted(client.OP,client.OP_SHA)
        cmd = client.command()
        raw = zlib.decompress(base64.b64decode(cmd.split('"')[1]))
        self.assertTrue(raw == client.trusted(client.HOST,client.HOST_SHA))
        compile(cmd.split("'")[1],"wrapper","exec")
        compile(raw,"target","exec")
        self.assertTrue(all(v not in cmd for v in [*self.pins,*self.values.values()]))

    def test_round_trip(self):
        rpc=Mock(side_effect=["ABSENT","ABSENT","INSTALLED","VERIFIED"])
        self.assertEqual(self.process(rpc),"INSTALLED")
        self.assertEqual(self.ask.call_count,2)
        self.assertEqual([c.args[1]["mode"] for c in rpc.call_args_list],["check","check","enroll","check"])
        self.assertTrue(rpc.call_args_list[2].args[1] == self.packet)

    def test_status_no_prompt(self):
        self.assertEqual(self.process(Mock(return_value="ABSENT"), "check"),"ABSENT")
        self.assertEqual(self.process(Mock(return_value="VERIFIED")),"VERIFIED")
        with self.assertRaises(TimeoutError):
            self.process(Mock(side_effect=TimeoutError))
        self.ask.assert_not_called()

    def test_lost_receipt(self):
        for outcome, expected in (("ABSENT","UNKNOWN"),("VERIFIED","VERIFIED"),(TimeoutError,"UNKNOWN")):
            rpc=Mock(side_effect=["ABSENT","ABSENT",TimeoutError,outcome])
            self.assertEqual(self.process(rpc),expected)
            self.assertEqual(sum(c.args[1]["mode"]=="enroll" for c in rpc.call_args_list),1)

    def test_no_overwrite_or_blind_retry(self):
        rpc=Mock(side_effect=["ABSENT","VERIFIED"])
        with self.assertRaises(client.Hold):
            self.process(rpc)
        self.assertEqual(rpc.call_count,2)
        with patch.object(server,"preflight"), patch.object(server,"state",return_value="VERIFIED"), patch.object(server,"commit") as commit:
            with self.assertRaises(ValueError):
                server.execute(self.packet)
            commit.assert_not_called()

    def test_expired_and_changed_input(self):
        rpc=Mock(return_value="ABSENT")
        with patch.object(client.time,"monotonic",side_effect=[0,1,422]),self.assertRaises(client.Hold):
            self.process(rpc)
        self.assertEqual(rpc.call_count,1)
        self.ask.side_effect=lambda role:"other"
        with self.assertRaises(client.Hold):
            self.process(rpc)
        self.assertEqual(rpc.call_count,2)

    def test_target_rejects_wrong_role_malformed_and_wrong_pin(self):
        with patch.object(server,"preflight"), patch.object(server,"state",return_value="ABSENT"), patch.object(server,"commit") as commit:
            for changes in (dict(claim="unknown"),dict(mode="other"),dict(extra=True),dict(pins=self.pins[::-1]),
                            dict(values={}),dict(values={**self.values,"OTP":"other"})):
                with self.assertRaises(ValueError):
                    server.execute(dict(self.packet,**changes))
            for role in self.values:
                changed={**self.values, role:self.values[role].replace("test_","live_",1)}
                with self.assertRaises(ValueError):
                    server.execute(dict(self.packet,values=changed,pins=[digest(v.encode()) for v in changed.values()]))
            commit.assert_not_called()

    def test_atomic_cipher_validation(self):
        with patch.object(server,"preflight"),patch.object(server,"state",side_effect=["ABSENT","VERIFIED"]), \
             patch.object(server,"crypt",side_effect=fake_crypt),patch.object(server,"commit") as commit:
            self.assertEqual(server.execute(self.packet),"INSTALLED")
            encrypted=commit.call_args.args[1]
            self.assertTrue(all(v.encode() not in encrypted for v in self.values.values()))
            self.assertTrue(json.loads(zlib.decompress(encrypted))==self.values)
        for bad in (lambda m,d:d, lambda m,d:b"{}",lambda m,d:b""):
            with patch.object(server,"preflight"),patch.object(server,"state",return_value="ABSENT"), \
                 patch.object(server,"crypt",side_effect=bad),patch.object(server,"commit") as commit, \
                 self.assertRaises(ValueError):
                server.execute(self.packet)
            commit.assert_not_called()

    def test_argv_redaction_and_silenced_diagnostics(self):
        self.op["ssh"]=Mock(return_value=(["dummy","-T","ClearAllForwardings=yes","ForwardAgent=no"],{}))
        with patch.object(client.subprocess,"CREATE_NO_WINDOW",0,create=True), \
             patch.object(client.subprocess,"run",return_value=Mock(returncode=0,stdout=b"WI048 INSTALLED\n")) as run:
            self.assertEqual(client.send(self.op,self.packet),"INSTALLED")
            self.op["ssh"].assert_called_once_with(forward=False)
            args,kw=run.call_args
            self.assertTrue(all(v not in str(args) for v in [*self.pins,*self.values.values()]))
            self.assertTrue(json.loads(kw["input"])==self.packet)
            self.assertEqual(kw["stderr"],client.subprocess.DEVNULL)
            run.return_value.stdout=b"noise\nWI048 INSTALLED\n"
            with self.assertRaises(client.Hold):
                client.send(self.op,self.packet)

    def test_real_no_clobber_link(self):
        target=self.base / "mock-encrypted"
        target.write_bytes(b"existing")
        with patch.object(server.os,"fchmod",create=True),self.assertRaises(FileExistsError):
            server.commit(target,b"other")
        self.assertEqual(target.read_bytes(),b"existing")


if __name__=="__main__":
    unittest.main()
