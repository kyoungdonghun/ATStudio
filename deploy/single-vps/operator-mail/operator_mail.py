"""Persistent operator-only mailbox adapter for the friends pilot."""
import hashlib
import json
import os
from email.message import EmailMessage
from email import policy
from pathlib import Path
import smtplib
import subprocess
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import relay

SUBJECT = "[AT.M] 관리자 알림 수신 시험"
STATE = Path("/var/lib/atstudio-operator-mail")
ETC = Path("/etc/atstudio-operator-mail")
PORT = 19437
relay.BILLING_TYPES[SUBJECT] = 26


class OperatorWorker(relay.Worker):
    def validate(self, stage, fields):
        relay.require(stage in (22, 26), "OPERATOR_KIND_REFUSED")
        super().validate(stage, fields)


def serve():
    creds = Path(os.environ["CREDENTIALS_DIRECTORY"])
    keys = json.loads((creds / "provider.json").read_bytes())
    relay.require(relay.sha(keys["serviceId"]) == relay.routing_pin("service"), "SERVICE_REFUSED")
    target = relay.routing_pin("contact")
    relay.require(len(target) == 64, "CONTACT_MISSING")
    password = (creds / "smtp-auth").read_bytes()
    relay.require(relay.re.fullmatch(rb"[A-Za-z0-9_-]{43}", password), "AUTH_REFUSED")
    limits = dict(activation="SALES_MAIL_APPROVED", recipientPolicy="allowlist", recipientHashes=[target],
                  monthlyLimit=30, recipientDailyLimit=4, minimumIntervalSeconds=60, billingNotices=True,
                  operatorRecipientHash=target, operationalNotices=True)
    worker = OperatorWorker(BASE, keys, True)
    worker.entry = "OperationalMailSubmit"
    with relay.SMTPServer(("127.0.0.1", PORT), relay.SMTP) as server:
        server.relay = relay.SalesRelay(STATE / "sales.sqlite", limits, worker)
        server.password = password
        server.serve_forever()


def probe():
    target = (ETC / "contact").read_text().strip()
    relay.require(relay.sha(target) == (BASE / "namespace/routing-pins/contact.sha256").read_text().strip(),
                  "CONTACT_MISMATCH")
    html = subprocess.check_output(["/usr/bin/java", "-Dfile.encoding=UTF-8", "-cp", str(BASE / "classes"),
                                    "OperationalMailSubmit", "render"]).decode()
    msg = EmailMessage(policy=policy.SMTP)
    msg["From"], msg["To"], msg["Subject"] = relay.SENDER, target, SUBJECT
    msg["X-ATStudio-Billing-Event"] = hashlib.sha256(b"WI007/operator-connectivity/v1").hexdigest()
    msg.set_content(html, subtype="html", charset="utf-8")
    with smtplib.SMTP("127.0.0.1", PORT, timeout=50) as c:
        c.login("atstudio-app", (ETC / "smtp-auth").read_text())
        c.send_message(msg)
    print("OPERATOR_TEST_SMTP_ACCEPTED")


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        serve()
    elif sys.argv[1:] == ["probe"]:
        probe()
    else:
        sys.exit(2)
