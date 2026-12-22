"""Process-local protocol checks. No listeners, private configuration or external service."""
from email.message import EmailMessage
from pathlib import Path
from tempfile import TemporaryDirectory
import textwrap
import unittest
from unittest.mock import Mock, patch
import uuid

from scripts.validation.sales_pc import pc_mail as m


class MailTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.state = Path(temporary.name)
        with patch.dict(m.os.environ, {"LOCALAPPDATA":temporary.name}):
            self.smtp = m.protocol()
        self.gmail = "offline."+uuid.uuid4().hex+"@gmail.com"
        self.sql = Mock(return_value="1")
        self.submit = Mock()
        self.relay = m.PcRelay(self.smtp,self.state,self.gmail,self.sql,self.submit)

    def message(self, receipt=False, recipient=None, change=None):
        msg = EmailMessage()
        msg["From"] = self.smtp.SENDER
        msg["To"] = recipient or self.gmail
        msg["Subject"] = m.SUCCESS if receipt else self.smtp.VERIFY
        if receipt:
            order = "ATS-BILL-20261220-192AC36F"
            msg["X-ATStudio-Billing-Event"] = m.digest("3|PAYMENT_SUCCEEDED|"+order)
            html = ("<div><h2>결제가 완료되었습니다</h2><p>[TEST] 시험 결제이며 실제 청구나 자동 갱신은 발생하지 않습니다."
                    f"<br>개인 STANDARD 월간 9,900원<br>주문번호 {order}</p><p>결제 문의 및 권리행사 접수처: {self.gmail}</p></div>")
        else:
            java = (m.ROOT/"src/main/java/com/atstudio/atstudio/service/EmailService.java").read_text(encoding="utf-8")
            template = java.split('private String buildVerificationEmailBody(')[1].split('"""')[1]
            link = m.ORIGIN+"email-verify?token="+str(uuid.uuid4())
            html = textwrap.dedent(template) % ("Maildeadbeef",link,link)
        if change:
            html = html.replace(*change)
        msg.set_content(html,subtype="html")
        return msg

    def deliver(self, msg):
        self.relay.deliver(msg.as_bytes(),self.gmail)

    def test_exact_order(self):
        with self.assertRaises(RuntimeError):
            self.deliver(self.message(True))
        self.deliver(self.message())
        with self.assertRaises(RuntimeError):
            self.deliver(self.message())
        self.deliver(self.message(True))
        with self.assertRaises(FileExistsError):
            self.deliver(self.message(True))
        self.assertEqual([c.args[0] for c in self.submit.call_args_list],["verification","receipt"])
        self.assertEqual({f.name for f in self.state.iterdir()},
                         {"verification.claim","verification.accepted","receipt.claim","receipt.accepted"})

    def test_unknown_verification_cannot_repeat(self):
        self.submit.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            self.deliver(self.message())
        self.relay = m.PcRelay(self.smtp,self.state,self.gmail,self.sql,self.submit)
        with self.assertRaises(FileExistsError):
            self.deliver(self.message())
        with self.assertRaises(RuntimeError):
            self.deliver(self.message(True))
        self.submit.assert_called_once()

    def test_unknown_receipt_cannot_repeat(self):
        self.deliver(self.message())
        self.submit.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            self.deliver(self.message(True))
        with self.assertRaises(FileExistsError):
            self.deliver(self.message(True))
        self.assertEqual(self.submit.call_count,2)
        self.assertFalse((self.state/"receipt.accepted").exists())

    def test_verification_target_and_templates(self):
        for change in [("Maildeadbeef","Mail12345678"),("19413","19414"),("email-verify","password-reset")]:
            with self.assertRaises((RuntimeError,self.smtp.Refusal)):
                self.deliver(self.message(change=change))
        msg = self.message()
        msg.replace_header("Subject",self.smtp.RESET)
        with self.assertRaises(self.smtp.Refusal):
            self.deliver(msg)
        with self.assertRaises(self.smtp.Refusal):
            self.deliver(self.message(recipient="other@example.invalid"))
        with self.assertRaises(RuntimeError):
            self.relay.deliver(self.message().as_bytes(), "other@example.invalid")
        self.submit.assert_not_called()

    def test_missing_proof_event_and_amount(self):
        self.deliver(self.message())
        msg = self.message(True)
        msg.replace_header("X-ATStudio-Billing-Event","1"*64)
        with self.assertRaises(RuntimeError):
            self.deliver(msg)
        for change in [("9,900원","99,000원"),("월간","연간"),("[TEST]",""),(self.gmail,"other@example.invalid")]:
            with self.assertRaises(RuntimeError):
                self.deliver(self.message(True,change=change))
        self.sql.assert_not_called()
        self.sql.return_value="0"
        with self.assertRaises(RuntimeError):
            self.deliver(self.message(True))
        self.submit.assert_called_once()

    def test_today_and_two_free_messages_required(self):
        from datetime import date
        with patch.object(m,"datetime") as now:
            now.now.return_value.date.return_value = date(2026,12,20)
            m.check_budget("2026-12-20",998)
            for value in [None,True,999,-1,998.0]:
                with self.assertRaises(RuntimeError):
                    m.check_budget("2026-12-20",value)
            with self.assertRaises(RuntimeError):
                m.check_budget("2026-12-19",1)
            now.now.return_value.date.return_value = date(2027,1,1)
            with self.assertRaises(RuntimeError):
                m.check_budget("2027-01-01",0)

    def test_unattended_unavailable(self):
        with patch.object(m.sys.stdin,"isatty",return_value=False), patch.object(m,"sender_keys") as sender:
            with self.assertRaises(RuntimeError), m.operator_mail(gmail=self.gmail,service="",usage_date="",month_used=0,
                    state=self.state,jar=None,jar_sha256=None,sql=self.sql):
                self.fail()
            sender.assert_not_called()

    def test_midnight_during_consent_stops_before_routing(self):
        from datetime import date, datetime
        folder = self.state/"ATStudio/Private/pc15-20261220"
        folder.mkdir(parents=True)
        with patch.dict(m.os.environ, {"LOCALAPPDATA":str(self.state)}), \
                patch.object(m.sys.stdin,"isatty",return_value=True), patch.object(m.sys.stdout,"isatty",return_value=True), \
                patch.object(m,"datetime") as now, patch.object(m,"protocol") as protocol, \
                patch.object(m,"sender_keys") as sender, patch("builtins.input",return_value="SEND 2"), \
                patch("builtins.print"):
            now.now.side_effect=[datetime(2026,12,20,23,59,59), datetime(2026,12,21,0,0,1)]
            with self.assertRaises(RuntimeError), m.operator_mail(
                    gmail=self.gmail,service="synthetic",usage_date=date(2026,12,20).isoformat(),month_used=998,
                    state=folder/"mail",jar=None,jar_sha256=None,sql=self.sql):
                self.fail()
            self.assertEqual(now.now.call_count,2)
            protocol.assert_not_called()
            sender.assert_not_called()
