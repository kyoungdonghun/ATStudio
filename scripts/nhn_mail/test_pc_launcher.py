"""Offline only. Opt in to the disposable retained-DB Chrome exercise explicitly."""
from contextlib import contextmanager, nullcontext
from dataclasses import replace
from datetime import datetime
from email.message import EmailMessage
from functools import cached_property, partial
from http.client import HTTPConnection
from io import BytesIO
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, main, skipUnless
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pc_launcher as launcher

m = launcher.modules()
from package_runner import Reservations, SAMPLE


class LauncherTest(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory(prefix="ats-nhn-pc-"))).resolve()
        self.enterContext(patch.object(m.op, "private_root", return_value=self.root))
        self.state = m.op.run_state()
        self.enterContext(patch.object(m.db, "location", return_value=self.state / "database"))
        self.day = datetime.now(m.mail.monitor.KST).date().isoformat()
        self.bridge = m.trial.offline_bridge(launcher.DIST, "TRIAL", trial=m.app.GMAIL)
        self.plan = replace(SAMPLE, month=self.day[:7])
        self.enrollment = launcher.Enrollment("a"*64, self.day, m.edge.OFFLINE_USER,
                                             self.bridge.binding, True, True, 0)

    @cached_property
    def book(self):
        return Reservations.fixture(self.root / "quota.sqlite", "TRIAL", self.plan)

    def test_hold_before_measurement_or_private_inputs(self):
        with patch.object(launcher, "modules", side_effect=AssertionError()), \
                patch.object(launcher, "fingerprint", side_effect=AssertionError()), patch("builtins.print"):
            for args in ([], ["--run"], ["--run", "--fingerprint"], ["--status"],
                         ["--once"], ["--dispose-once"]):
                self.assertEqual(launcher.main(args), 2)
            with self.assertRaises(RuntimeError):
                launcher.operator()
        self.assertFalse(self.state.exists())

    def test_network_bridge_blocked_even_with_matching_pins(self):
        inert = m.nhn.Bridge(dist=launcher.DIST, java=launcher.JAVA, route="TRIAL",
                             binding=self.bridge.binding, trial_pin=self.enrollment.recipient_pin,
                             app_key=self.bridge.app_key, secret_key=self.bridge.secret_key)
        with patch.object(launcher, "validate", side_effect=AssertionError()), self.assertRaises(RuntimeError):
            launcher._session(m, self.enrollment, inert, m.app.GMAIL, self.book,
                              m.edge.OFFLINE, Mock(), Mock())
        self.assertFalse(self.state.exists())

    def test_synthetic_protected_review_and_merchant_binding(self):
        from test_pc_approval import MERCHANT, fixture
        root = self.root / "enrollment"
        root.mkdir()
        self.enterContext(patch.object(m.op, "private_root", return_value=root))
        self.enterContext(patch.object(m.db, "owner"))
        self.enterContext(patch.object(m.nhn.Bridge, "_command", side_effect=AssertionError()))
        self.enterContext(patch.object(m.op, "tty"))
        self.enterContext(patch.object(m.op, "supervise_children"))
        _, pin = fixture(m, launcher, root)
        self.enterContext(patch.object(launcher, "trusted_digest", return_value=pin))
        enrollment, provision = launcher.external_review()
        bridge, recipient, ledger = provision()
        launcher.current_review(m, enrollment, recipient)
        with patch.object(m.op, "reserve", side_effect=AssertionError()), self.assertRaises(RuntimeError):
            launcher._session(m, enrollment, bridge, recipient, ledger, "0"*64, Mock(), Mock())
        for role in ("CLIENT", "SECRET", None):
            keys = MERCHANT.copy()
            if role:
                keys["ATS_PC_" + role + "_SHA256"] = "0"*64
            with patch.object(m.op, "merchant", return_value=keys), \
                    patch("builtins.input", side_effect=["TEST 9900 ONCE", "SEND 2"]), \
                    patch.object(launcher, "_session") as session:
                if role:
                    with self.assertRaises(RuntimeError):
                        launcher.operator()
                    session.assert_not_called()
                else:
                    launcher.operator()
                    session.assert_called_once()
                    self.assertEqual(session.call_args.args[1], enrollment)
                    self.assertEqual(session.call_args.args[5], enrollment.client_pin)
                self.assertEqual(keys, {})
        self.assertFalse(m.op.run_state().exists())

    def protected_fixture(self):
        from test_pc_approval import fixture
        self.enterContext(patch.object(m.db, "owner"))
        self.enterContext(patch.object(m.nhn.Bridge, "_command", side_effect=AssertionError()))
        self.enterContext(patch.object(launcher, "fingerprint", return_value=self.enrollment.reviewed))
        _, pin = fixture(m, launcher, self.root)
        self.enterContext(patch.object(launcher, "trusted_digest", return_value=pin))
        enrolled, provision = launcher.external_review()
        return enrolled, *provision()

    @staticmethod
    def consume(state, db):
        state.mkdir()
        db.write(state / "consumed", b"1")

    def test_claim_binds_original_ledger_and_rechecks_after_database_shutdown(self):
        enrolled, bridge, recipient, book = self.protected_fixture()
        self.assertEqual(enrolled.ledger_id, f"{book.identity.st_dev}:{book.identity.st_ino}")
        self.enterContext(patch.object(m.app, "_listeners", return_value=[]))
        self.enterContext(patch.object(m.op, "owns", return_value=True))
        reserve = self.enterContext(patch.object(m.op, "reserve", side_effect=self.consume))
        self.enterContext(patch.object(launcher, "QuietSMTP"))
        self.enterContext(patch.object(launcher, "serving", side_effect=lambda *_: nullcontext()))
        self.enterContext(patch.object(m.edge, "make_edge"))
        compare = self.enterContext(patch.object(launcher, "reconcile", return_value=[]))
        seal = self.enterContext(patch.object(m.disposition, "record_match"))
        child = SimpleNamespace(pid=1, poll=lambda: None)
        application = Mock(return_value=nullcontext(child))

        @contextmanager
        def database(_):
            yield {"sql": Mock()}
            compare.assert_called_once()
            (self.root / "routing-pins/toss-test-client.sha256").write_text("e"*64, encoding="ascii")

        self.enterContext(patch.object(m.db, "trial_database", side_effect=database))
        for candidate in (self.book, book):
            with self.assertRaises(RuntimeError):
                launcher._session(m, enrolled, bridge, recipient, candidate, enrolled.client_pin,
                                  application, Mock())
            if candidate is self.book:
                reserve.assert_not_called()
        reserve.assert_called_once()
        application.assert_called_once()
        compare.assert_called_once()
        seal.assert_not_called()
        self.assertFalse((self.state / "matched").exists())
        self.assertEqual(m.op.status(self.state), "CONSUMED_REVIEW_REQUIRED")
        with self.assertRaises(RuntimeError):
            book.take("TRIAL", launcher.RELEASE, self.day)

    def test_smtp_rechecks_claim_within_original_deadline_after_payment(self):
        from scripts.validation.sales_pc.test_pc_mail import MailTest
        enrolled, bridge, recipient, book = self.protected_fixture()
        with self.assertRaises(RuntimeError):
            launcher.current_review(m, enrolled, recipient, claimed=True)
        self.consume(self.state, m.db)
        units = book.take("TRIAL", launcher.RELEASE, self.day)
        approval = m.mail.Approval("TRIAL", bridge.binding, enrolled.recipient_pin, self.day,
                                   units, launcher.RELEASE, True, launcher.RELEASE)
        message = SimpleNamespace(smtp=m.mail.vps_smtp, gmail=recipient)
        verification = MailTest.message(message).as_bytes()
        receipt = MailTest.message(message, True).as_bytes()
        instant = datetime.fromisoformat(self.day).replace(hour=12, tzinfo=m.mail.monitor.KST)
        route = self.root / "routing-pins/toss-test-secret.sha256"

        def review():
            launcher.current_review(m, enrolled, recipient, claimed=True)
            if case == "late":
                clock.return_value += m.mail.SMTP_START_WINDOW

        for case in ("active", "late", "changed"):
            folder = self.state / case
            folder.mkdir()
            clock = Mock(return_value=0)
            client = launcher.guarded_mail(m, review)(folder, bridge, approval, recipient, instant.timestamp)
            relay = client.trial(Mock(return_value="1"))
            with self.subTest(case=case), patch.object(m.mail, "monotonic", clock), \
                    patch.object(launcher, "time", SimpleNamespace(monotonic=clock)), \
                    patch.object(m.nhn.Bridge, "submit", side_effect=[
                        dict(status="ACCEPTED", requestId=str(k), resultCode=0) for k in (1, 10)
                    ]) as submit:
                if case == "late":
                    with self.assertRaises(RuntimeError):
                        relay.deliver(verification, recipient)
                    self.assertTrue((folder / "verification.claim").exists())
                    submit.assert_not_called()
                    continue
                relay.deliver(verification, recipient)
                if case == "changed":
                    route.write_text("e"*64, encoding="ascii")
                    with self.assertRaises(RuntimeError):
                        relay.deliver(receipt, recipient)
                    self.assertTrue((folder / "receipt.claim").exists())
                    self.assertFalse((folder / "receipt.accepted").exists())
                    with self.assertRaises(FileExistsError):
                        relay.deliver(receipt, recipient)
                    submit.assert_called_once()
                else:
                    relay.deliver(receipt, recipient)
                    self.assertEqual([call.args[0] for call in submit.call_args_list], [1, 10])

    def test_operator_connects_approved_callbacks_without_starting_providers(self):
        address = "offline.operator@gmail.com"
        recipient_pin = m.op.digest(address)
        reviewed = replace(self.enrollment, recipient_pin=recipient_pin,
                           client_pin="f"*64, secret_pin="e"*64)
        inert = m.nhn.Bridge(dist=launcher.DIST, java=launcher.JAVA, route="TRIAL",
                             binding=self.bridge.binding, trial_pin=recipient_pin,
                             app_key=self.bridge.app_key, secret_key=self.bridge.secret_key)
        path = self.root / ("nhn-trial-" + self.day[:7] + ".sqlite")
        book = Reservations.fixture(path, "TRIAL", self.plan)
        provision = Mock(return_value=(inert, address, book))
        keys = {"ATS_PC_CLIENT_SHA256": "f"*64, "ATS_PC_SECRET_SHA256": "e"*64}
        for obj, name, value in (
            (launcher, "external_review", (reviewed, provision)),
            (launcher, "modules", m), (launcher, "fingerprint", reviewed.reviewed),
            (m.op, "tty", None), (m.op, "check_pin", recipient_pin),
            (m.db, "owner", None), (m.op, "merchant", keys), (m.op, "supervise_children", None),
        ):
            self.enterContext(patch.object(obj, name, return_value=value))
        def inspect_session(*args):
            self.assertEqual(args[:6], (m, reviewed, inert, address, book, "f"*64))
            self.assertIs(args[-1], m.op.instructions)
            self.assertEqual(keys["ATS_PC_CLIENT_SHA256"], "f"*64)
            args[-2]({}, "synthetic")
            app.assert_called_once_with(m, {}, "synthetic", address, keys, reviewed)

        with patch("builtins.input", side_effect=["TEST 9900 ONCE", "SEND 2"]), \
                patch.object(launcher, "_session", side_effect=inspect_session) as session, \
                patch("builtins.print"), patch.object(launcher, "application") as app:
            launcher.operator()
            provision.assert_called_once_with()
            session.assert_called_once()
        self.assertEqual(keys, {})
        self.assertFalse(self.state.exists())

    def test_wrong_jar_and_source_drift(self):
        jar, helper = self.root / "pc.jar", self.root / "helper.py"
        jar.write_bytes(b"synthetic")
        helper.write_bytes(b"0")
        with patch.multiple(launcher, ROOT=self.root, FILES=(jar, helper), ARCHIVE=jar, JAVA=helper,
                            FIXTURES={}):
            with self.assertRaises(RuntimeError):
                launcher.fingerprint()
            with patch.object(launcher, "JAR", launcher.digest(jar)):
                first = launcher.fingerprint()
                helper.write_bytes(b"1")
                self.assertNotEqual(first, launcher.fingerprint())
                with patch.object(launcher, "FIXTURES", {helper: m.op.digest("0")}):
                    with self.assertRaises(RuntimeError):
                        launcher.fingerprint()

    def test_current_approval_before_copy_and_before_process(self):
        recipient = "offline.operator@gmail.com"
        enrolled = replace(self.enrollment, recipient_pin=m.op.digest(recipient))
        database = self.state / "database"
        database.mkdir(parents=True)
        (self.state / "consumed").write_bytes(b"1")
        fx = {"RECEIPT": database / "fixture/receipt"}
        jar = self.root / "archive"
        jar.write_bytes(b"synthetic")
        keys = {}
        for name, prefix in (("CLIENT", "ck"), ("SECRET", "sk")):
            value = "test_" + prefix + "_synthetic"
            keys["ATS_PC_" + name + "_KEY"] = value
            keys["ATS_PC_" + name + "_SHA256"] = m.op.digest(value)
        enrolled = replace(enrolled, client_pin=keys["ATS_PC_CLIENT_SHA256"],
                           secret_pin=keys["ATS_PC_SECRET_SHA256"])
        bad = replace(enrolled, sender_verified=False, incremental_krw=1)
        self.enterContext(patch.multiple(launcher, ARCHIVE=jar, JAR=launcher.digest(jar)))
        self.enterContext(patch.object(m.db, "validate"))
        self.enterContext(patch.object(m.app, "_listeners", return_value=[]))
        self.enterContext(patch.object(m.app, "db_env", return_value={}))
        self.enterContext(patch.object(m.op, "check_pin", return_value=enrolled.recipient_pin))
        process = self.enterContext(patch.object(launcher.subprocess, "Popen", side_effect=AssertionError()))
        for before, after in ((bad, enrolled), (enrolled, bad)):
            with patch.object(launcher, "external_review", side_effect=[(before, None), (after, None)]), \
                    patch.object(launcher, "fingerprint", return_value=enrolled.reviewed), \
                    self.assertRaises(RuntimeError), launcher.application(m, fx, "mock", recipient, keys, enrolled):
                self.fail("approval drift reached launch")
            self.assertEqual((database / "pc.jar").exists(), before == enrolled)
        process.assert_not_called()

    def test_current_day_recipient_and_remeasured_set(self):
        approved = self.enrollment
        with patch.object(launcher, "fingerprint", return_value=approved.reviewed):
            for changed in (replace(approved, day="2000-01-01"), replace(approved, recipient_pin="f"*64),
                            replace(approved, reviewed="b"*64)):
                with self.assertRaises(RuntimeError):
                    launcher.current_review(m, changed, m.app.GMAIL)

    def test_unreviewed_or_wrong_enrollment_precedes_claim(self):
        with patch.object(launcher, "fingerprint", return_value=self.enrollment.reviewed):
            for change in (dict(reviewed="f"*64), dict(binding="b"*64), dict(recipient_pin="c"*64),
                           dict(day="2000-01-01"), dict(incremental_krw=1), dict(incremental_krw=False),
                           dict(sender_verified=False), dict(billing_verified=False)):
                with self.subTest(change=change), self.assertRaises(RuntimeError):
                    launcher._session(m, replace(self.enrollment, **change), self.bridge, m.app.GMAIL,
                                      self.book, m.edge.OFFLINE, Mock(), Mock())
        self.assertFalse(self.state.exists())
        self.assertEqual(self.book.take("TRIAL", launcher.RELEASE, self.day), 2)

    def test_midnight_during_local_checks_stops_the_next_claim(self):
        today = datetime.fromisoformat(self.day)
        tomorrow = datetime.fromordinal(today.toordinal() + 1)
        clock = self.enterContext(patch.object(launcher, "datetime"))
        self.enterContext(patch.object(launcher, "fingerprint", return_value=self.enrollment.reviewed))
        take = self.enterContext(patch.object(self.book, "take", side_effect=AssertionError()))

        def listeners(_):
            if stage == "ports":
                clock.now.return_value = tomorrow
            return []

        def reserve(state, db):
            self.consume(state, db)
            clock.now.return_value = tomorrow

        self.enterContext(patch.object(m.app, "_listeners", side_effect=listeners))
        reserved = self.enterContext(patch.object(m.op, "reserve", side_effect=reserve))
        for stage in ("ports", "reservation"):
            clock.now.return_value = today
            with self.subTest(stage=stage), self.assertRaises(RuntimeError):
                launcher._session(m, self.enrollment, self.bridge, m.app.GMAIL, self.book,
                                  m.edge.OFFLINE, Mock(), Mock())
            self.assertEqual(self.state.exists(), stage == "reservation")
        reserved.assert_called_once()
        take.assert_not_called()

    def test_designated_owner_and_consumed_token_required(self):
        owner = m.op.digest("designated@example.invalid")
        relay = Mock()
        relay.check_verification.return_value = "d" * 64
        sql, dispatch = Mock(return_value="0"), Mock()
        gate = launcher.purchase(m, relay, sql, owner)
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                gate.forward(m.trial.STEPS[0], dispatch)
        sql.assert_called_once()
        query = sql.call_args.args[0]
        self.assertIn(owner, query)
        self.assertNotIn(m.edge.OFFLINE_USER, query)
        self.assertIn("d"*64, query)
        self.assertIn("t.used=1", query)
        dispatch.assert_not_called()

    def test_unknown_confirmation_cannot_repeat(self):
        relay = Mock()
        relay.check_verification.return_value = "d" * 64
        gate = launcher.purchase(m, relay, Mock(return_value="1"), "a"*64)
        dispatch = Mock(side_effect=[(200,), (200,), TimeoutError()])
        for step in m.trial.STEPS[:2]:
            gate.forward(step, dispatch)
        with self.assertRaises(TimeoutError):
            gate.forward(m.trial.STEPS[2], dispatch)
        for step in m.trial.STEPS:
            with self.assertRaises(RuntimeError):
                gate.forward(step, dispatch)
        self.assertEqual(dispatch.call_count, 3)
        self.assertTrue(gate.held)

    def test_final_check_follows_caps_and_blocks_late_confirm_or_replay(self):
        edge = m.edge
        start = datetime(2026, 12, 25, 23, 58, 9, tzinfo=m.mail.monitor.KST).timestamp()
        approval = m.mail.Approval("TRIAL", self.bridge.binding, edge.OFFLINE_USER, "2026-12-25",
                                   2, launcher.RELEASE, True, launcher.RELEASE)
        client = m.mail.PcMail(self.root, self.bridge, approval, m.app.GMAIL, clock=lambda: now[0])
        for case in ("near-midnight", "closed", "expired", "review", "late-review", "active"):
            now = [start]
            relay, current = Mock(), Mock()
            timer = Mock(return_value=0)
            relay.check_verification.side_effect = lambda: client.budget(m.mail.CHECKOUT_SECONDS) and "d"*64
            gate = launcher.purchase(m, relay, Mock(return_value="1"), edge.OFFLINE_USER)
            for step in m.trial.STEPS[:2]:
                gate.forward(step, lambda: (200,))
            window = launcher.CheckoutWindow(current)
            window.signup_accepted.set()  # Signup and the first two checkout steps already succeeded.
            handler = object.__new__(launcher.guarded_handler(m, window))
            handler.command, handler.path = "POST", m.trial.STEPS[-1]
            handler.server = SimpleNamespace(purchase=gate, pin=edge.OFFLINE)
            handler.request_version = "HTTP/1.1"
            handler.requestline = "POST " + handler.path + " HTTP/1.1"
            handler.client_address = (edge.IP, 0)
            handler.headers = EmailMessage()
            for key, value in {"Host": edge.HOST, "Origin": edge.ORIGIN, edge.MODE: edge.MARKER,
                               "Content-Type": "application/json", "Content-Length": "2",
                               "Sec-Fetch-Site": "same-origin", "Authorization": "Bearer synthetic"}.items():
                handler.headers[key] = value
            handler.rfile = BytesIO(b"{}")

            def capabilities(*_):
                if case == "near-midnight":
                    now[0] += 5
                elif case == "closed":
                    window.close()
                elif case == "expired":
                    window.expiry = 0
                elif case == "review":
                    current.side_effect = RuntimeError()
                elif case in ("active", "late-review"):
                    timer.return_value = 1
                    current.side_effect = lambda: setattr(timer, "return_value", 4.35 if case == "active" else 12)

            conn = Mock(timeout=100)
            with self.subTest(case=case), patch.object(edge, "HTTPConnection", return_value=conn), \
                    patch.object(launcher, "time", SimpleNamespace(monotonic=timer)), \
                    patch.object(edge, "_capabilities", side_effect=capabilities) as caps, \
                    patch.object(edge, "_read", return_value=(200, b"{}")):
                if case == "active":
                    self.assertEqual(handler._dispatch()[0], 200)
                else:
                    with self.assertRaises(RuntimeError):
                        handler._dispatch()
                    self.assertTrue(gate.held)
                with self.assertRaises(RuntimeError):
                    handler._dispatch()
                caps.assert_called_once()
                self.assertEqual(conn.request.call_count, int(case == "active"))
                self.assertEqual(gate.index, 3 if case == "active" else 2)

    def test_participant_exit_and_interruption_close_window(self):
        for failure in (None, KeyboardInterrupt(), TimeoutError()):
            window = launcher.CheckoutWindow(Mock())
            participant = Mock(side_effect=failure, return_value="")
            if failure:
                with self.assertRaises(type(failure)):
                    window.participate(participant, None, self.day)
            else:
                window.participate(participant, None, self.day)
            dispatch = Mock()
            with self.assertRaises(RuntimeError):
                window.send(Mock(), dispatch)
            dispatch.assert_not_called()

    def test_signup_rechecks_session_without_prior_verification(self):
        for case in ("closed", "revoked", "active"):
            current = Mock(side_effect=RuntimeError() if case == "revoked" else None)
            window = launcher.CheckoutWindow(current)
            handler = object.__new__(launcher.guarded_handler(m, window))
            handler.command = "POST"
            handler.started = launcher.time.monotonic()
            conn = Mock(timeout=100)
            if case == "closed":
                window.close()
            if case == "active":
                handler._send_upstream(conn, "/api/users", b"{}", {})
                conn.request.assert_called_once()
            else:
                for _ in range(2):
                    with self.assertRaises(RuntimeError):
                        handler._send_upstream(conn, "/api/users", b"{}", {})
                conn.request.assert_not_called()

    def receipts(self):
        client = Mock()
        client._attempt.side_effect = lambda kind: {"attempt": str(kind), "grouping": "g" + str(kind)}
        client.delivery_state.return_value = "UNCHECKED"
        values = {kind: dict(status="ACCEPTED", requestId="offline-id", mailSeq=kind) for kind in (1, 10)}
        client._result.side_effect = lambda kind, attempt: dict(values[kind])
        return client, values

    def test_distinct_mail_evidence_and_attempt_binding(self):
        client, results = self.receipts()
        launcher.submissions(m, client, Mock())
        self.assertEqual([c.args for c in client._result.call_args_list], [(1, "1"), (10, "10")])
        for left, right in ((1, 1), (None, 1), (1, None), (None, None)):
            for kind, seq in ((1, left), (10, right)):
                if seq is None:
                    results[kind].pop("mailSeq", None)
                else:
                    results[kind]["mailSeq"] = seq
            with self.assertRaises(RuntimeError):
                launcher.submissions(m, client, Mock())
        results[10]["requestId"] = "other"
        launcher.submissions(m, client, Mock())
        for same in ("attempt", "grouping"):
            client._attempt.side_effect = lambda kind: {"attempt": str(kind), "grouping": "g" + str(kind),
                                                       same: "reused"}
            with self.assertRaises(RuntimeError):
                launcher.submissions(m, client, Mock())

    def test_changed_result_during_receipt_comparison_holds(self):
        client, results = self.receipts()
        with patch.object(m.op, "compare_receipt", side_effect=lambda *_: results[10].update(requestId="other")), \
                self.assertRaises(RuntimeError):
            launcher.reconcile(m, SimpleNamespace(index=3, held=False), client, Mock(), self.state, {}, "")

    def test_conflicting_receipt_never_marks_match(self):
        client, _ = self.receipts()
        with patch.object(m.op, "compare_receipt") as compare:
            for status in ("UNKNOWN", "SST7", "SST3"):
                client.delivery_state.return_value = status
                with self.assertRaises(RuntimeError):
                    launcher.reconcile(m, SimpleNamespace(index=3, held=False), client,
                                       Mock(), self.state, {}, "")
            compare.assert_not_called()
        self.assertFalse((self.state / "matched").exists())

    @skipUnless(os.environ.get("ATS_PC15_LOCAL_SYNTHETIC") == "1", "dedicated offline fixture")
    def test_standalone_jar_readiness(self):
        self.assertTrue(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode)
        self.assertFalse(any(m.app._listeners(p) for p in m.op.PORTS))
        m.op.reserve(self.state, m.db)
        keys = {}
        for tag, prefix in (("CLIENT", "ck"), ("SECRET", "sk")):
            value = "test_" + prefix + "_offline_stub"
            keys["ATS_PC_" + tag + "_KEY"] = value
            keys["ATS_PC_" + tag + "_SHA256"] = m.op.digest(value)
        approved = replace(self.enrollment, reviewed=launcher.fingerprint(), once=True,
                           client_pin=keys["ATS_PC_CLIENT_SHA256"], secret_pin=keys["ATS_PC_SECRET_SHA256"])
        book = m.once.Claim(m, approved)
        self.assertEqual(book.take("TRIAL", launcher.RELEASE, self.day), 2)
        with m.db.trial_database(self.state / "database") as fx:
            password = launcher.secrets.token_urlsafe(32)
            with launcher.application(m, fx, password, m.app.GMAIL, keys, approved, claim=book) as child:
                conn = HTTPConnection(m.edge.IP, 19412, timeout=10)
                try:
                    self.assertTrue(m.edge._capabilities(conn, m.edge.OFFLINE))
                finally:
                    conn.close()
                self.assertIsNone(child.poll())
                self.assertFalse(m.app._listeners(19125) or m.app._listeners(19413))
            for table in ("payment_orders", "email_verification_tokens", "billing_mail_notices", "billing_agreements"):
                self.assertEqual(fx["sql"]("SELECT COUNT(*) FROM " + table), "0")
            with self.assertRaises(FileExistsError), launcher.application(
                    m, fx, password, m.app.GMAIL, keys, approved, claim=book):
                self.fail("reused archive")
        self.assertEqual(book.snapshot()["units"], 2)
        self.assertFalse(any(m.app._listeners(p) for p in m.op.PORTS))

    @skipUnless(os.environ.get("ATS_PC15_LOCAL_SYNTHETIC") == "1", "dedicated offline fixture")
    def test_retained_mysql_chrome_nhn(self):
        self.chrome_trial(once=False)

    @skipUnless(os.environ.get("ATS_PC15_LOCAL_SYNTHETIC") == "1", "dedicated offline fixture")
    def test_direct_once_mysql_chrome_nhn(self):
        self.chrome_trial(once=True)

    @skipUnless(os.environ.get("ATS_PC15_LOCAL_SYNTHETIC") == "1", "dedicated offline fixture")
    def test_direct_lost_receipt_mysql_chrome_nhn(self):
        self.chrome_trial(once=True, lost=True)

    def direct_checkout(self, approved, application, participant, capture, lost):
        """Exercise the real operator and session with no private prompts or provider process."""
        keys = {"ATS_PC_CLIENT_SHA256": approved.client_pin, "ATS_PC_SECRET_SHA256": approved.secret_pin}
        answers = [self.day, "SEND 2 FREE", "TEST 9900 ONCE"]
        if not lost:
            answers.append("MATCHED 2")

        def synthetic(mod, fx, password, recipient, supplied, enrollment, *, claim):
            self.assertIs(mod, m)
            self.assertIs(supplied, keys)
            self.assertEqual((recipient, enrollment), (m.app.GMAIL, approved))
            self.assertEqual(claim.snapshot()["units"], 2)
            self.book = claim
            return application(fx, password)

        self.enterContext(patch.object(launcher, "modules", return_value=m))
        self.enterContext(patch.object(launcher, "trusted_once", return_value=approved.reviewed))
        self.enterContext(patch.object(m.op, "tty"))
        self.enterContext(patch.object(m.once, "getpass", side_effect=AssertionError()))
        self.enterContext(patch.object(m.op.getpass, "getpass", side_effect=AssertionError()))
        with patch("builtins.input", side_effect=answers) as prompts, \
                patch.object(m.once, "provision", return_value=(self.bridge, m.app.GMAIL)) as provision, \
                patch.object(m.op, "merchant", return_value=keys) as merchant, \
                patch.object(m.op, "supervise_children") as supervise, \
                patch.object(m.op, "instructions", side_effect=participant) as browser, \
                patch.object(launcher, "application", side_effect=synthetic) as app, \
                patch.object(launcher, "_session", wraps=partial(launcher._session, wrap_relay=capture)) as session, \
                patch.object(launcher, "reconcile", wraps=launcher.reconcile) as reconcile, \
                patch.object(m.op, "compare_receipt", wraps=m.op.compare_receipt) as compare:
            if lost:
                with self.assertRaises(RuntimeError):
                    launcher.once_operator()
                compare.assert_not_called()
            else:
                launcher.once_operator()
                compare.assert_called_once()
        self.assertEqual(prompts.call_count, len(answers))
        provision.assert_called_once_with(m, launcher, self.day)
        merchant.assert_called_once_with(self.state.parent)
        self.assertEqual(keys, {})
        for action in (supervise, session, app, browser, reconcile):
            action.assert_called_once()
        self.assertIs(session.call_args.args[4], self.book)

    def check_retained_direct(self, lost):
        state = self.state
        before = m.db.snapshot(state)
        with patch("builtins.input", side_effect=AssertionError()), \
                patch.object(m.once, "provision", side_effect=AssertionError()), self.assertRaises(RuntimeError):
            launcher.once_operator()
        if lost:
            for name in ("matched", "summary", "disposing", m.disposition.PROOF, "mail/receipt.accepted"):
                self.assertFalse((state / name).exists())
            self.assertEqual((state / "mail/receipt.claim").read_bytes(), b"1")
            result = m.mail.monitor.opened(state / "mail/receipt.nhn.result.dpapi")
            attempt = m.mail.monitor.opened(state / "mail/receipt.nhn.attempt.dpapi")
            self.assertEqual(result, dict(attempt=attempt["attempt"], status="UNKNOWN"))
            with patch("builtins.input", side_effect=AssertionError()), \
                    self.assertRaises((FileNotFoundError, RuntimeError, m.mail.monitor.Hold)):
                launcher.once_operator(dispose=True)
        else:
            # A match is not permission to delete the retained trial.
            with patch("builtins.input", return_value="MATCHED 2") as confirm, self.assertRaises(RuntimeError):
                launcher.once_operator(dispose=True)
            confirm.assert_called_once()
        self.assertEqual(m.op.status(state), "CONSUMED_REVIEW_REQUIRED")
        self.assertEqual(m.db.snapshot(state), before)

    def chrome_trial(self, *, once, lost=False):
        self.assertTrue(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode)
        # A disposable private ACL outside the run directory.
        private = self.state
        m.op.reserve(private, m.db)
        self.enterContext(patch.object(m.op, "private_root", return_value=private))
        self.state = m.op.run_state()
        self.enterContext(patch.object(m.db, "location", return_value=self.state / "database"))
        copies = [private / name for name in (m.approval.APPROVAL, m.approval.CREDENTIALS)]
        approved = replace(self.enrollment, reviewed=launcher.fingerprint())
        if once:
            self.enterContext(patch.object(Reservations, "fixture", side_effect=AssertionError()))
            self.enterContext(patch.object(launcher, "external_review", side_effect=AssertionError()))
            approved = replace(approved, once=True, client_pin=m.edge.OFFLINE,
                               secret_pin=m.op.digest("test_sk_offline_stub"))
        else:
            path = private / ("nhn-trial-" + self.day[:7] + ".sqlite")
            self.book = Reservations.fixture(path, "TRIAL", self.plan)
            for path in copies:
                m.mail.monitor.seal(path, {"fixture": path.name})
            approved = replace(approved, ledger_id=f"{self.book.identity.st_dev}:{self.book.identity.st_ino}",
                               approval_digest=launcher.digest(copies[0]), credentials_digest=launcher.digest(copies[1]))
        with patch.object(m.app, "ROOT", launcher.BUILD):
            package = m.app.package()
        self.assertEqual(package, (launcher.ARCHIVE, launcher.JAR))
        self.enterContext(patch.object(m.app, "package", return_value=package))
        self.enterContext(patch.object(m.nhn.Bridge, "_command", side_effect=AssertionError()))
        self.enterContext(patch.object(m.op, "merchant", side_effect=AssertionError()))
        self.enterContext(patch.object(m.op, "contacts", side_effect=AssertionError()))
        self.enterContext(patch("builtins.input", side_effect=AssertionError()))
        from trial_faults import database, exchange
        counter = self.root / "submissions.txt"
        counter.touch(exist_ok=False)
        fixture = exchange(10, "lost", counter) if lost else exchange(0, "ok", counter)
        self.enterContext(patch.object(m.offline._Offline, "_command", type(fixture)._command))
        inbox, logs = m.app.Inbox(), []

        @contextmanager
        def application(fx, password):
            with m.app.synthetic(fx, password) as log:
                logs.append((log, fx["sql"]))
                yield SimpleNamespace(pid=int(m.app._listeners(19412)[0][1]), poll=lambda: None)

        def participant(*_):
            m.trial.slow_browser(self.root / "browser", inbox)
            log, sql = logs[0]
            if lost:
                self.assertIsNone(inbox.order)
                self.assertTrue(database(sql, 10, "lost", log))
                return ""
            markers = log.read_bytes().splitlines()
            for marker in (b"WI141_ISSUE", b"WI141_CHARGE", b"ATS_PC_RECEIPT_ACCEPTED"):
                self.assertEqual(markers.count(marker), 1)
            self.assertNotIn(b"WI141_REFUSED", markers)
            return inbox.order

        def capture(relay):
            return m.trial.Capture(relay, inbox)

        if once:
            self.direct_checkout(approved, application, participant, capture, lost)
        else:
            with patch("builtins.input", side_effect=["MATCHED 2"]):
                launcher._session(m, approved, self.bridge, m.app.GMAIL, self.book, m.edge.OFFLINE,
                                  application, participant, capture)
        self.assertEqual(counter.read_text("ascii").splitlines(), ["POST 1", "POST 10"])
        self.assertEqual(m.op.status(self.state), "CONSUMED_REVIEW_REQUIRED")
        self.assertFalse((self.state / "complete").exists())
        self.assertFalse(any(m.app._listeners(p) for p in m.op.PORTS))
        self.assertEqual(launcher.fingerprint(), approved.reviewed)
        if not lost:
            self.assertEqual((self.state / "matched").read_bytes(), m.db.MATCH)
        self.assertTrue((self.state / "database/closed").is_file())
        with self.assertRaises(RuntimeError):
            self.book.take("TRIAL", launcher.RELEASE, self.day)
        with self.assertRaises(RuntimeError):
            m.op.reserve(self.state, m.db)
        if once:
            claim = m.once.snapshot(m, self.state)
            self.assertEqual(set(claim), {"day", "release", "units", "reviewed", "identity", "digest"})
            self.assertEqual((claim["units"], claim["day"], claim["reviewed"]), (2, self.day, approved.reviewed))
            self.assertFalse(any(path.exists() for path in copies))
            self.assertFalse(list(self.root.rglob("*.sqlite*")))
            self.check_retained_direct(lost)
            self.assertEqual(counter.read_text("ascii").splitlines(), ["POST 1", "POST 10"])
            if lost:
                return
            with patch("builtins.input", return_value="DISPOSE PC15 MATCHED") as confirm:
                launcher.once_operator(dispose=True)
                confirm.assert_called_once()
        else:
            m.disposition.dispose(m, lambda: "DISPOSE PC15 MATCHED")
        self.assertFalse(any(path.exists() for path in copies))
        self.assertEqual(m.op.status(self.state), "MATCHED_LOCAL_CLEANUP_COMPLETE")
        for name in ("mail", "database"):
            self.assertFalse((self.state / name).exists())
        for name in ("summary", "consumed", "complete"):
            self.assertTrue((self.state / name).is_file())
        with self.assertRaises(RuntimeError):
            m.op.reserve(self.state, m.db)
        with self.assertRaises(RuntimeError):
            self.book.take("TRIAL", launcher.RELEASE, self.day)
        if once:
            with self.assertRaises(RuntimeError):
                launcher.once_operator()
            with patch.object(m.op, "reserve", side_effect=AssertionError()), self.assertRaises(RuntimeError):
                launcher._session(m, approved, self.bridge, m.app.GMAIL, m.once.Claim(m, approved),
                                  m.edge.OFFLINE, application, participant)
            self.assertEqual(m.once.snapshot(m, self.state), claim)
            self.assertFalse(list(self.root.rglob("*.sqlite*")))
            self.assertEqual(counter.read_text("ascii").splitlines(), ["POST 1", "POST 10"])


if __name__ == "__main__":
    main()
