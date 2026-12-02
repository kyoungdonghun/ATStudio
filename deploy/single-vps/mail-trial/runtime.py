"""WI003. Temporary on-host isolated backend and bounded operator worker."""
import base64
import getpass
import hashlib
import http.client
import json
import os
from pathlib import Path
import queue
import re
import secrets
import socketserver
import struct
import subprocess
import sys
import threading
import time

from mail_lifecycle import Capture


BASE = Path("/opt/atstudio/mail-trial")
RUN = Path("/run/atstudio-mail-domain")
SPOOL = Path("/run/atstudio-mail-operator")
CLAIMS = Path("/var/lib/atstudio-mail-trial-claims/WI-20261201-ATS-003")
UNIT = "atstudio-mail-domain-trial.service"
ORIGIN = "https://atmusic.co.kr"
PREFIX = ORIGIN + "/_mail-trial/"
JAR_HASH = "0636bac94982d18d39e64f602eb4435e3dc45e319ba66bea7ee4a5f498916ae1"
H2_HASH = "29b70e427cc1c40cdc376283adbb0cc62853073797bb5fe5761f81fe73d57ce0"


def routing_pin(name):
    directory = (Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private/routing-pins"
                 if os.name == "nt" else Path("/etc/atstudio/routing-pins"))
    try:
        return (directory / (name + ".sha256")).read_text(encoding="ascii").strip()
    except FileNotFoundError:
        return ""  # No digest can match an absent approval.


RECIPIENT_HASH = routing_pin("recipient")
SERVICE_HASH = routing_pin("service")
JAVA = "/usr/bin/java"
API_PORT = 19412
LOADER = "org.springframework.boot.loader.launch.PropertiesLauncher"
STAGES = (1, 2, 3)


def check(test, message):
    if not test:
        raise RuntimeError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pinned():
    for name, expected in (("app.jar", JAR_HASH), ("h2.jar", H2_HASH)):
        item = BASE / name
        check(item.is_file() and not item.is_symlink() and digest(item.read_bytes()) == expected,
              "Unexpected candidate artifact: " + name)


def api_request(method, path, body=None, *, timeout=12):
    conn = http.client.HTTPConnection("127.0.0.1", API_PORT, timeout=timeout)
    try:
        conn.request(method, path, json.dumps(body) if body is not None else None,
                     {"Content-Type": "application/json", "Origin": ORIGIN})
        response = conn.getresponse()
        return response.status, response.read(16384)
    finally:
        conn.close()


def require_sidecar():
    pid = subprocess.check_output(["systemctl", "show", UNIT, "-p", "MainPID", "--value"],
                                  text=True).strip()
    check(pid.isdigit() and int(pid) > 1, "Isolated service not running")
    sockets = subprocess.check_output(["ss", "-H", "-ltnp", "sport", "=", ":19412"], text=True)
    lines = sockets.strip().splitlines()
    local = lines[0].split()[3] if len(lines) == 1 and len(lines[0].split()) >= 5 else ""
    check(local in ("127.0.0.1:19412", "[::ffff:127.0.0.1]:19412")
          and ("pid=" + pid + ",") in lines[0],
          "Loopback socket does not belong to isolated service")
    status, data = api_request("GET", "/api/utils/public-capabilities")
    check(status == 200 and json.loads(data)["data"]["passwordReset"]["deliveryMode"] == "LOCAL_SMTP",
          "Isolated application not ready")


def isolated_app_environment():
    return {
        "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "TZ": "Asia/Seoul",
        "SPRING_CONFIG_LOCATION": "classpath:/application.yml",
        "SERVER_ADDRESS": "127.0.0.1", "SERVER_PORT": "19412",
        "SPRING_DATASOURCE_URL": "jdbc:h2:mem:maildomain;MODE=MySQL;DB_CLOSE_DELAY=-1",
        "SPRING_DATASOURCE_DRIVER_CLASS_NAME": "org.h2.Driver", "SPRING_DATASOURCE_USERNAME": "sa",
        "SPRING_DATASOURCE_PASSWORD": secrets.token_urlsafe(28),
        "SPRING_JPA_HIBERNATE_DDL_AUTO": "create-drop", "SPRING_SQL_INIT_MODE": "never",
        "SPRING_DATASOURCE_HIKARI_MAXIMUM_POOL_SIZE": "3",
        "JWT_SECRET": base64.b64encode(secrets.token_bytes(64)).decode(),
        "PAYMENT_BILLING_KEY_ACTIVE_KEY_ID": "trial", "PAYMENT_BILLING_KEY_0_ID": "trial",
        "PAYMENT_BILLING_KEY_0_SECRET": base64.b64encode(secrets.token_bytes(32)).decode(),
        "APP_BACKGROUND_TASKS_ENABLED": "false", "APP_AUDIO_WORKER_ENABLED": "false",
        "APP_BOOTSTRAP_TEST_USERS_ENABLED": "false", "APP_STORAGE_INTEGRITY_AUDIT_ON_STARTUP": "false",
        "APP_LISTENING_ENABLED": "false", "APP_ACCEPTANCE_ENABLED": "false",
        "APP_MAIL_TRANSPORT": "smtp", "MAIL_HOST": "127.0.0.1", "MAIL_PORT": "19125",
        "MAIL_FROM": "noreply@atmusic.co.kr", "APP_BASE_URL": PREFIX.rstrip("/"),
        "CORS_ALLOWED_ORIGINS": ORIGIN,
    }
def launch_app(directory, env):
    argv = [JAVA, "-Xms96m", "-Xmx384m", "-XX:MaxMetaspaceSize=192m",
            "-XX:+ExitOnOutOfMemoryError", "-Djava.io.tmpdir=/tmp",
            "-Dloader.path=" + str(directory / "h2.jar"), "-cp", str(directory / "app.jar"), LOADER]
    os.execve(JAVA, argv, env)


def serve():
    check(os.geteuid() != 0 and Path.cwd() == RUN, "Expected isolated systemd service")
    pinned()
    launch_app(BASE, isolated_app_environment())


def worker(mode, stage, fields):
    packed = bytearray()
    for field in fields:
        data = field.encode()
        check(0 < len(data) <= 8192, "Unexpected input size")
        packed.extend(struct.pack(">I", len(data)))
        packed.extend(data)
    cmd = [JAVA, "-Xmx96m", "-Dloader.path=" + str(BASE / "classes"),
           "-Dloader.main=DomainTrialSend", "-cp", str(BASE / "app.jar"), LOADER, mode, str(stage)]
    completed = subprocess.run(cmd, input=packed, env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
                               cwd="/", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=35)
    check(completed.returncode == 0, "Worker did not confirm stage " + str(stage))


def recipient(value):
    check(digest(value.encode()) == RECIPIENT_HASH, "Unexpected recipient")
    return value


def stage(address):
    require_sidecar()
    pinned()
    check(not CLAIMS.exists() or not any(CLAIMS.iterdir()), "Existing claims require reconciliation")
    SPOOL.mkdir(mode=0o700, exist_ok=False)
    with socketserver.ThreadingTCPServer(("127.0.0.1", 19125), Capture) as smtp:
        smtp.recipient = address
        smtp.mail = queue.Queue()
        threading.Thread(target=smtp.serve_forever, daemon=True).start()
        try:
            for n in STAGES:
                req = {"email": address}
                if n == 1:
                    req.update(nickname="Mail" + secrets.token_hex(4), password=secrets.token_urlsafe(32),
                               phonePersonal="010-0000-0001", userType="INDIVIDUAL", job="ARTIST",
                               termsAgreed=True, privacyAgreed=True, marketingAgreed=False)
                    path, want = "/api/users", 201
                elif n == 2:
                    time.sleep(62)
                    path, want = "/api/auth/resend-verification", 204
                else:
                    path, want = "/api/auth/forgot-password", 200
                status, _ = api_request("POST", path, req)
                check(status == want, f"Isolated stage {n} returned {status}")
                msg = smtp.mail.get(timeout=12)
                check(str(msg["To"]) == address, "SMTP recipient mismatch")
                html = msg.get_body(preferencelist=("html",)).get_content()
                links = set(re.findall(r'href="([^"]+)"', html))
                check(len(links) == 1, "Unexpected link count")
                fields = [address, str(msg["subject"]), html, links.pop()]
                worker("dry", n, [*fields, "synthetic", "synthetic", "ncp:mail:kr:fixture:atstudio-mail"])
                with (SPOOL / (str(n) + ".json")).open("x", encoding="utf-8") as out:
                    json.dump(fields, out)
                print("Stage", n, "captured and template verified", flush=True)
        finally:
            smtp.shutdown()


def read_field(pipe):
    header = pipe.read(4)
    check(len(header) == 4, "No operator credential input")
    size = struct.unpack(">I", header)[0]
    check(0 < size <= 512, "Invalid operator input")
    raw = pipe.read(size)
    check(len(raw) == size, "Incomplete operator input")
    return raw.decode("utf-8", errors="strict")


def send(local_console=True):
    if local_console:
        check(sys.stdin.isatty() and os.isatty(sys.stdout.fileno()), "Use a private operator terminal")
    require_sidecar()
    pinned()
    messages = []
    for n in STAGES:
        path = SPOOL / (str(n) + ".json")
        st = path.lstat()
        check(path.is_file() and not path.is_symlink() and st.st_uid == 0 and st.st_size < 16384
              and 0 <= time.time() - st.st_mtime <= 3000, "Missing or expired trial message")
        fields = json.loads(path.read_text())
        check(isinstance(fields, list) and len(fields) == 4, "Invalid message")
        recipient(fields[0])
        worker("dry", n, [*fields, "synthetic", "synthetic", "ncp:mail:kr:fixture:atstudio-mail"])
        messages.append(fields)
    check(not CLAIMS.exists() or not any(CLAIMS.iterdir()), "Prior run requires reconciliation")
    if local_console:
        svc = getpass.getpass("SENS project service ID: ")
        access = getpass.getpass("SENS sender access key: ")
        secret = getpass.getpass("SENS sender secret key: ")
        consent = input("Send exactly three mail messages? Type SEND: ")
    else:
        check(not sys.stdin.isatty() and not os.isatty(sys.stdout.fileno()), "Use the bounded SSH operator tool")
        print("WI003 READY 3", flush=True)
        pipe = sys.stdin.buffer
        svc, access, secret, consent = [read_field(pipe) for _ in range(4)]
        check(pipe.read(1) == b"", "Unexpected operator input")
    check(digest(svc.encode()) == SERVICE_HASH, "Unexpected SENS project")
    check(access and secret and consent == "SEND", "Not submitted")
    CLAIMS.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Reserve the entire batch exclusively; unknown outcomes are never replayed.
    with (CLAIMS / "reserved").open("x") as out:
        out.write("OPERATOR_CLAIM\n")
    for n, fields in enumerate(messages, 1):
        age = time.time() - (SPOOL / (str(n) + ".json")).stat().st_mtime
        check(0 <= age <= 3000, "Message expired during handoff")
        (CLAIMS / f"{n}.claim").touch(exist_ok=False)
        worker("operator", n, [*fields, access, secret, svc])
        (CLAIMS / f"{n}.accepted").touch(exist_ok=False)
        print("Stage", n, "provider accepted", flush=True)


def main():
    os.umask(0o077)
    if sys.argv[1:] == ["serve"]:
        serve()
        return
    check(os.geteuid() == 0, "Run in privileged operator context")
    if sys.argv[1:] == ["stage"]:
        value = getpass.getpass("Confirmed inbox: ") if sys.stdin.isatty() else sys.stdin.readline().strip()
        stage(recipient(value))
    elif sys.argv[1:] == ["send"]:
        send()
    elif sys.argv[1:] == ["send-console"]:
        send(local_console=False)
    elif sys.argv[1:] == ["check"]:
        require_sidecar()
        print("Isolated loopback service ready")
    else:
        raise RuntimeError("Choose stage / send / check")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, ValueError, KeyError, queue.Empty, subprocess.SubprocessError) as err:
        # Only controlled RuntimeError text may be shown. Other errors could contain mail data.
        print(str(err) if type(err) is RuntimeError else type(err).__name__, file=sys.stderr)
        sys.exit(1)
