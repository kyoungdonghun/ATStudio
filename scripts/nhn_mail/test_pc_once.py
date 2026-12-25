"""Local confirmation, synthetic pins and one-time consumption. No sockets or provider."""
from dataclasses import replace
from email.message import EmailMessage
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pc_launcher as launcher

m = launcher.modules()


class DirectTest(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory(prefix="pc15-once-"))).resolve()
        self.enterContext(patch.object(m.op, "private_root", return_value=self.root))
        self.enterContext(patch.object(launcher, "ONCE_REVIEW", self.root / "reviewed.sha256"))
        self.enterContext(patch.object(launcher, "fingerprint", return_value="a"*64))
        self.state = m.op.run_state()
        self.day = m.once.today(m)
        self.answers = [self.day, "SEND 2 FREE", "TEST 9900 ONCE"]
        self.enrollment = launcher.Enrollment("a"*64, self.day, "b"*64, "c"*64, True, True, 0,
                                             client_pin="d"*64, secret_pin="e"*64, once=True)

    def test_review_precedes_private_reads(self):
        with patch.object(launcher, "modules") as load, patch("builtins.print"):
            for value in (None, "a"*65, "b"*64, "A"*64):
                if value:
                    launcher.ONCE_REVIEW.write_text(value, encoding="ascii")
                for args in (["--once"], ["--dispose-once"], ["--once", "a"*64]):
                    self.assertEqual(launcher.main(args), 2)
            load.assert_not_called()

    def test_explicit_confirmation_and_midnight(self):
        for index in range(3):
            answers = self.answers.copy()
            answers[index] = "YES"
            with patch("builtins.input", side_effect=answers), self.assertRaises(RuntimeError):
                m.once.confirm(m)
        with patch("builtins.input", side_effect=self.answers), patch.object(
                m.once, "today", side_effect=[self.day, "2099-01-01"]), self.assertRaises(RuntimeError):
            m.once.confirm(m)

    def test_claim_is_anonymous_nonrepeatable_and_bound_to_original_file(self):
        m.op.reserve(self.state, m.db)
        book = m.once.Claim(m, self.enrollment)
        args = ("TRIAL", launcher.RELEASE, self.day)
        with patch.object(m.once, "today", return_value="2099-01-01"), self.assertRaises(RuntimeError):
            book.take(*args)
        self.assertFalse(book.path.exists())
        self.assertEqual(book.take(*args), 2)
        data = m.mail.monitor.opened(book.path)
        self.assertEqual(data, dict(day=self.day, release=launcher.RELEASE, units=2, reviewed="a"*64))
        self.assertEqual(book.snapshot()["units"], 2)
        for other in (book, m.once.Claim(m, self.enrollment)):
            with self.assertRaises(RuntimeError):
                other.take(*args)
        book.path.rename(self.state / "prior")
        book.path.write_bytes((self.state / "prior").read_bytes())
        with self.assertRaises(RuntimeError):
            book.snapshot()
        self.assertEqual(m.op.status(self.state), "CONSUMED_REVIEW_REQUIRED")

    def test_synthetic_operator_and_pin_drift(self):
        self.assertTrue(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode)
        launcher.ONCE_REVIEW.write_text("a"*64, encoding="ascii")
        pins = self.root / "routing-pins"
        pins.mkdir()
        address = "synthetic.pc15@gmail.com"
        keys = ["test_ck_synthetic_pc15", "test_sk_synthetic_pc15"]
        for name, value in zip(m.approval.PINS, [address, *keys], strict=True):
            (pins / (name + ".sha256")).write_text(m.op.digest(value), encoding="ascii")
        for obj, name in ((m.db, "owner"), (m.op, "tty"), (m.op, "supervise_children")):
            self.enterContext(patch.object(obj, name))
        self.enterContext(patch.object(m.app, "_listeners", return_value=[]))
        self.enterContext(patch.object(m.nhn.Bridge, "_command", side_effect=AssertionError()))
        self.enterContext(patch("builtins.input", side_effect=self.answers))
        self.enterContext(patch.object(m.once, "getpass", side_effect=[
            address, "synthetic_approval", "offline_fixture_only"]))
        self.enterContext(patch.object(m.op.getpass, "getpass", side_effect=keys))
        with patch.object(launcher, "_session") as session:
            launcher.once_operator()
        mod, e, bridge, recipient, book = session.call_args.args[:5]
        launcher.validate(mod, e, bridge, recipient, book)
        launcher.current_review(mod, e, recipient)
        with self.assertRaises(RuntimeError):
            launcher.validate(mod, replace(e, billing_verified=False), bridge, recipient, book)
        for name in m.approval.PINS:
            path = pins / (name + ".sha256")
            raw = path.read_bytes()
            path.write_bytes(b"0"*64)
            with self.assertRaises(RuntimeError):
                launcher.current_review(mod, e, recipient)
            path.write_bytes(raw)
        self.assertFalse(self.state.exists())

    def test_prior_resources_hold(self):
        ledger = f"nhn-trial-{self.day[:7]}.sqlite"
        for name in (m.approval.APPROVAL, m.approval.CREDENTIALS,
                     ledger, ledger + "-wal", ledger + "-shm", ledger + "-journal"):
            path = self.root / name
            path.touch()
            with self.assertRaises(RuntimeError):
                m.once.unmixed(m, self.root, self.day)
            path.unlink()

    def test_original_claim_required_before_copy_and_launch(self):
        database = self.state / "database"
        database.mkdir(parents=True)
        (self.state / "consumed").write_bytes(b"1")
        e = replace(self.enrollment, recipient_pin=m.edge.OFFLINE_USER)
        book = m.once.Claim(m, e)
        self.assertEqual(book.take("TRIAL", launcher.RELEASE, self.day), 2)
        jar = self.root / "archive"
        jar.write_bytes(b"synthetic")
        self.enterContext(patch.multiple(launcher, ARCHIVE=jar, JAR=launcher.digest(jar)))
        self.enterContext(patch.object(m.db, "validate"))
        self.enterContext(patch.object(m.app, "_listeners", return_value=[]))
        process = self.enterContext(patch.object(launcher.subprocess, "Popen", side_effect=AssertionError()))
        keys = {}
        for name, prefix in (("CLIENT", "ck"), ("SECRET", "sk")):
            value = "test_" + prefix + "_offline_stub"
            keys["ATS_PC_" + name + "_KEY"] = value
            keys["ATS_PC_" + name + "_SHA256"] = m.op.digest(value)
        fx = {"RECEIPT": database / "fixture/receipt"}
        args = (m, fx, "mock", m.app.GMAIL, keys, e)
        with self.assertRaises(RuntimeError), launcher.application(*args):
            self.fail("missing original claim")
        self.assertFalse((database / "pc.jar").exists())

        def replace_claim(_):
            old = self.state / "prior"
            book.path.rename(old)
            book.path.write_bytes(old.read_bytes())
            return {}

        with patch.object(m.app, "db_env", side_effect=replace_claim), self.assertRaises(RuntimeError), \
                launcher.application(*args, claim=book):
            self.fail("replaced claim reached startup")
        self.assertTrue((database / "pc.jar").exists())
        self.assertTrue((self.state / "prior").exists())
        self.assertEqual(m.op.status(self.state), "CONSUMED_REVIEW_REQUIRED")
        process.assert_not_called()

    def test_signup_single_forward_and_confirmed_recipient_before_billing(self):
        edge = m.edge
        body = json.dumps(dict(email=m.app.GMAIL)).encode()
        user = dict(id=3, role="USER", userType="INDIVIDUAL", email=m.app.GMAIL)
        good = json.dumps(dict(data=user)).encode()
        other = json.dumps(dict(data=dict(user, email="other@example.invalid"))).encode()
        cases = {"success": (201, good), "timeout": TimeoutError(), "refusal": (409, b"{}"),
                 "wrong-status": (200, good), "missing-account": (201, b"{}"), "wrong-inbox": (201, other)}
        for name, reply in cases.items():
            window = launcher.CheckoutWindow(Mock())
            handler = object.__new__(launcher.guarded_handler(m, window))
            handler.command, handler.path = "POST", "/api/users"
            handler.server = SimpleNamespace(pin=edge.OFFLINE, recipient=edge.OFFLINE_USER)
            handler.request_version = "HTTP/1.1"
            handler.requestline = "POST /api/users HTTP/1.1"
            handler.client_address = (edge.IP, 0)
            handler.headers = EmailMessage()
            for key, value in {"Host": edge.HOST, "Origin": edge.ORIGIN, edge.MODE: edge.MARKER,
                               "Content-Type": "application/json", "Content-Length": str(len(body)),
                               "Sec-Fetch-Site": "same-origin"}.items():
                handler.headers[key] = value
            conn, billing = Mock(timeout=100), Mock()
            with self.subTest(case=name), patch.object(edge, "HTTPConnection", return_value=conn), \
                    patch.object(edge, "_capabilities"), patch.object(edge, "_read", side_effect=[reply]):
                handler.rfile = BytesIO(body)
                if name == "success":
                    self.assertEqual(handler._dispatch()[0], 201)
                    window.send(Mock(), billing)
                    billing.assert_called_once()
                else:
                    with self.assertRaises((RuntimeError, TimeoutError)):
                        handler._dispatch()
                    with self.assertRaises(RuntimeError):
                        window.send(Mock(), billing)
                    billing.assert_not_called()
                handler.rfile = BytesIO(body)
                with self.assertRaises(RuntimeError):
                    handler._dispatch()
                conn.request.assert_called_once()


if __name__ == "__main__":
    main()
