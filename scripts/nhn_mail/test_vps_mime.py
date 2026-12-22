"""Exercise the application renderers and Spring/Jakarta MIME without starting the app."""
import base64
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from nhn_bridge import _environment
from offline_bridge import offline_bridge
import test_vps as fixtures
from vps_smtp import Refusal


ROOT = Path(__file__).resolve().parents[2]
SERVICE = ROOT / "src/main/java/com/atstudio/atstudio/service"
JARS = ("spring-context-support-7.0.9", "spring-core-7.0.9", "spring-beans-7.0.9",
        "commons-logging-1.3.6", "angus-mail-2.0.5", "angus-activation-2.0.3",
        "jakarta.mail-api-2.1.5", "jakarta.activation-api-2.1.4")

RENDER = r"""
import com.atstudio.atstudio.service.campaign.CampaignMailContent;
import com.atstudio.atstudio.service.mail.BillingMailEvent;
import jakarta.mail.Session;
import jakarta.mail.internet.MimeMessage;
import java.util.Base64;
import org.springframework.mail.javamail.MimeMessageHelper;

public class Render {
    static void emit(int kind, String recipient, String subject, String html, String event) throws Exception {
        var p = new java.util.Properties();
        p.put("mail.from", "fixture@example.org");
        p.put("mail.host", "example.org");
        var message = new MimeMessage(Session.getInstance(p));
        var helper = new MimeMessageHelper(message, event == null, "UTF-8");
        helper.setFrom("noreply@atmusic.co.kr");
        helper.setTo(recipient);
        helper.setSubject(subject);
        helper.setText(html, true);
        if (event != null) message.setHeader("X-ATStudio-Billing-Event", event);
        var stream = new java.io.ByteArrayOutputStream();
        message.saveChanges();
        message.writeTo(stream);
        System.out.println(kind + " " + recipient + " " + Base64.getEncoder().encodeToString(stream.toByteArray()));
    }
    public static void main(String[] args) throws Exception {
        var r = new Render();
        String suffix = "?token=ffffffff-0000-0000-0000-000000000001";
        String user = "Member@EXAMPLE.ORG";
        emit(1, user, "[AT.M] 이메일 인증을 완료해주세요",
             r.buildVerificationEmailBody("시험&회원", "https://atmusic.co.kr/email-verify"+suffix), null);
        emit(3, user, "[AT.M] 비밀번호 재설정 안내",
             r.buildResetEmailBody("시험'회원", "https://atmusic.co.kr/password-reset"+suffix), null);
        for (var type : BillingMailEvent.Kind.values()) {
            var ev = switch (type) {
                case OPERATOR_RECONCILIATION -> BillingMailEvent.operatorIncident(1, 1);
                case OPERATOR_INQUIRY -> BillingMailEvent.operatorInquiry(1);
                default -> new BillingMailEvent(1, type, "example", "구독 안내\n시험 & <내용>");
            };
            emit(type.ordinal()+10, type.operatorOnly() ? args[0] : user, type.subject(),
                 type.html(ev.details(), args[0]), ev.fingerprint());
        }
        int kind = 23;
        for (String name : new String[]{"TERMS","PRIVACY"}) {
            emit(kind, user, CampaignMailContent.subject(name),
                 CampaignMailContent.html(name, "가".repeat(3190)+"\n&<안내>", 17L, null, args[0]),
                 String.format("%064x", kind++));
        }
    }
    //AUTH_METHODS
}
"""


def samples():
    cache = Path.home() / ".gradle/caches/modules-2/files-2.1"
    cp = os.pathsep.join(str(next(cache.glob("*/*/*/*/" + jar + ".jar"))) for jar in JARS)
    email = (SERVICE / "EmailService.java").read_text(encoding="utf-8")
    auth = "\n".join(re.search(r"private String " + name + r"\(.*?\n    }", email, re.S)[0]
                     for name in ("buildVerificationEmailBody", "buildResetEmailBody", "escapeHtml"))
    kinds = (SERVICE / "campaign/MailCampaign.java").read_text(encoding="utf-8")
    with TemporaryDirectory() as work:
        path = Path(work)
        (path / "Render.java").write_text(RENDER.replace("//AUTH_METHODS", auth), encoding="utf-8")
        # Only the actual Kind declaration is needed. Avoid loading persistence or any app context.
        (path / "MailCampaign.java").write_text(
            "package com.atstudio.atstudio.service.campaign; class MailCampaign {"
            + re.search(r"public enum Kind \{.*?}", kinds)[0] + "}", encoding="utf-8")
        opts = dict(cwd=work, env=_environment(), stdin=subprocess.DEVNULL, timeout=20, check=True,
                    capture_output=True)
        subprocess.run([shutil.which("javac"), "-proc:none", "-encoding", "UTF-8", "-cp", cp, "-d", ".",
                        "Render.java", "MailCampaign.java", SERVICE / "campaign/CampaignMailContent.java",
                        SERVICE / "mail/BillingMailEvent.java"], **opts)
        data = subprocess.run([shutil.which("java"), "-cp", "." + os.pathsep + cp,
                               "Render", fixtures.ADMIN], **opts).stdout
    for line in data.splitlines():
        kind, to, raw = line.split()
        yield int(kind), to.decode("ascii"), base64.b64decode(raw)


class SpringMimeTests(unittest.TestCase):
    def test_spring_mime(self):
        case = fixtures.Tests()
        case.setUp()
        self.addCleanup(case.doCleanups)
        relay = case.open()
        actual = list(samples())
        self.assertEqual([1, 3, *range(10,22), 23, 24], [k for k, _, _ in actual])
        for kind, recipient, raw in actual:
            with self.subTest(kind=kind):
                relay.deliver(raw, recipient)
                self.assertEqual(kind, case.fake.calls[-1][0])
                if kind in (1, 3):
                    self.assertIn(b"multipart/mixed", raw)
                    self.assertIn(b"multipart/related", raw)
                if kind in (23, 24):
                    self.assertGreater(len(case.fake.calls[-1][3].encode()), 8192)
        self.assertEqual(len(actual), len(case.fake.calls))
        # Confirm reset and a large Korean campaign with the pinned Java worker and fake HTTP.
        other = case.peer("B2")
        worker = other.open(offline_bridge(fixtures.DIST, "B2", fixtures.ADMIN))
        for _, recipient, raw in (actual[1], actual[-1]):
            with self.assertRaises(Refusal):
                worker.deliver(raw, recipient.lower())
            worker.deliver(raw, recipient)
        self.assertEqual([("accepted",), ("accepted",)], other.query("SELECT status FROM requests"))
