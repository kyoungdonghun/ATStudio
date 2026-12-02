"""One WI009 TEST merchant hosted registration, KRW 1,000 charge and full refund."""
import argparse
import contextlib
import ctypes
import getpass
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
from importlib import util
import json
import msvcrt
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.parse
import uuid
import webbrowser

HERE = Path(__file__).resolve().parent
_shared_spec = util.spec_from_file_location("billing_notice_trial", HERE / "billing_notice_trial.py")
shared = util.module_from_spec(_shared_spec)
_shared_spec.loader.exec_module(shared)
JAR = HERE.parents[2] / "build/WI-20261201-ATS-009/sealed/libs/ATStudio-0.0.1-SNAPSHOT.jar"
JAR_DIGEST = "ea2fca33df269d1829be4e476f11d4c42026fbf25376234cdccd384896793aaf"
SOURCES = ("hosted_toss_trial.py", "HostedTossStep.java", "billing_notice_trial.py", "TossNoticeTrial.java")
TOKEN = r"[A-Za-z0-9_=.~\-]{1,512}"
SDK = "https://js.tosspayments.com/v2/standard"
CALLBACK_TIMEOUT_SECONDS = 15 * 60
CALLBACK_FAILURE_CODES = frozenset({"INVALID_CARD_NUMBER", "NOT_SUPPORTED_CARD_TYPE", "USER_CANCEL", "REJECT_CARD_COMPANY",
                                    "PAY_PROCESS_CANCELED", "PAY_PROCESS_ABORTED", "REJECT_CARD_PAYMENT"})
require = shared.require


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def prepare(work, expected):
    bundle = hashlib.sha256()
    for name in SOURCES:
        content = (HERE / name).read_bytes()
        bundle.update(name.encode("ascii") + b"\0" + hashlib.sha256(content).digest())
        if name.endswith(".java"):
            (work / name).write_bytes(content)
    actual = bundle.hexdigest()
    require(expected is None or hmac.compare_digest(actual, expected.lower()), "Reviewed runner digest mismatch")
    print("Hosted runner SHA-256 " + actual, flush=True)
    cmd = shared.prepare(JAR, JAR_DIGEST, work, toss=True)
    subprocess.run([shared.binary("javac"), "-proc:none", "-encoding", "UTF-8", "-cp", cmd[-1], "-d",
                    str(work / "probe"), str(work / "HostedTossStep.java")], check=True, env=shared.restricted_environment())
    return [*cmd, "HostedTossStep"]


class Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.c_void_p)]


def protect(value, decrypt=False):
    raw = ctypes.create_string_buffer(value)
    source = Blob(len(value), ctypes.cast(raw, ctypes.c_void_p))
    out = Blob()
    fn = ctypes.windll.crypt32.CryptUnprotectData if decrypt else ctypes.windll.crypt32.CryptProtectData
    # CRYPTPROTECT_UI_FORBIDDEN, default current Windows user. LocalFree owns the output buffer.
    if not fn(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(out)):
        raise shared.Hold("Windows user protection unavailable")
    try:
        return ctypes.string_at(out.data, out.size)
    finally:
        ctypes.memset(out.data, 0, out.size)
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(out.data))


def matching_clipboard(target):
    user = ctypes.windll.user32
    kernel = ctypes.windll.kernel32
    if not user.OpenClipboard(None):
        return None
    try:
        user.GetClipboardData.restype = ctypes.c_void_p
        handle = user.GetClipboardData(13)  # CF_UNICODETEXT
        if not handle:
            return None
        kernel.GlobalSize.restype = ctypes.c_size_t
        size = kernel.GlobalSize(ctypes.c_void_p(handle))
        if not 16 <= size <= 4096 or size % 2:
            return None
        kernel.GlobalLock.restype = ctypes.c_void_p
        pointer = kernel.GlobalLock(ctypes.c_void_p(handle))
        if not pointer:
            return None
        try:
            value = ctypes.string_at(pointer, size).decode("utf-16-le", errors="replace").split("\0", 1)[0]
        finally:
            kernel.GlobalUnlock(ctypes.c_void_p(handle))
        if re.fullmatch(r"test_sk_[A-Za-z0-9_-]+", value) and hmac.compare_digest(digest(value), target):
            require(user.EmptyClipboard(), "Could not clear matching merchant credential from clipboard")
            return value
        return None
    finally:
        user.CloseClipboard()


def merchant():
    client = os.environ.get("ATS_WI009_TOSS_CLIENT_KEY", "")
    client_pin = os.environ.get("ATS_WI009_TOSS_CLIENT_SHA256", "")
    secret_pin = os.environ.get("ATS_WI009_TOSS_SECRET_SHA256", "")
    require(re.fullmatch(r"test_ck_[A-Za-z0-9_-]+", client) and hmac.compare_digest(digest(client), client_pin)
            and re.fullmatch("[a-f0-9]{64}", secret_pin), "Provide both designated TEST merchant fingerprints and TEST client key")
    secret = matching_clipboard(secret_pin)
    if secret is None:
        require(sys.stdin.isatty() and sys.stderr.isatty(), "Copy the verified TEST merchant secret or use a private console")
        secret = getpass.getpass("Designated Toss TEST secret (hidden): ")
    require(re.fullmatch(r"test_sk_[A-Za-z0-9_-]+", secret) and hmac.compare_digest(digest(secret), secret_pin),
            "Designated TEST merchant secret mismatch")
    return client, secret, [client_pin, secret_pin]


def callback(client, customer, open_browser):
    launch_path = "/" + secrets.token_urlsafe(32)
    return_path = "/" + secrets.token_urlsafe(32)
    result = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Callback URLs include a transient credential.

        def send(self, status, body="", location=None):
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            if location:
                self.send_header("Location", location)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get_all("Host") != [authority] or len(self.path) > 4096:
                return self.send(400)
            url = urllib.parse.urlsplit(self.path)
            if url.netloc or url.scheme or url.fragment:
                return self.send(400)
            if url.path == launch_path and not url.query:
                opts = dict(method="CARD", successUrl=origin + return_path + "/success", failUrl=origin + return_path + "/fail")
                body = """<!doctype html><html lang="ko"><meta charset="utf-8"><title>ATStudio TEST</title>
<h1>토스페이먼츠 TEST 카드 등록</h1><p>등록을 마치면 지정 시험 상점에서 1,000원 승인과 전액 환불을 한 번 진행합니다.</p>
<p>카드 정보는 토스페이먼츠 결제창에서만 입력해 주세요.</p>
<button id="go">토스 TEST 결제창 열기</button><p id="status"></p>"""
                body += '<script src="' + SDK + '"></script><script>go.onclick=async()=>{go.disabled=true;try{await TossPayments('
                body += json.dumps(client) + ').payment({customerKey:' + json.dumps(customer) + '}).requestBillingAuth('
                body += json.dumps(opts) + ')}catch(e){statusText()}};function statusText(){document.getElementById("status").textContent="결제창을 열지 못했거나 등록을 중단했습니다.";go.disabled=false}</script></html>'
                return self.send(200, body)
            if url.path in (return_path + "/success", return_path + "/fail"):
                try:
                    query = urllib.parse.parse_qs(url.query, keep_blank_values=True, strict_parsing=True, max_num_fields=12)
                except ValueError:
                    return self.send(400)
                if result or any(len(items) != 1 for items in query.values()):
                    return self.send(409)
                if url.path.endswith("/success"):
                    auth = query.get("authKey", [""])[0]
                    if query.get("customerKey") != [customer] or not re.fullmatch(TOKEN, auth):
                        return self.send(400)
                    result.append(("success", auth))
                else:
                    code = query.get("code", [""])[0]
                    result.append(("fail", code if code in CALLBACK_FAILURE_CODES else "UNCLASSIFIED"))
                return self.send(303, location=return_path + "/result")
            if url.path == return_path + "/result" and not url.query and result:
                if result[0][0] == "success":
                    return self.send(200, "토스 TEST 카드 인증 응답을 받았습니다. 승인 및 환불 결과는 운영 실행 기록에서 확인하세요.")
                return self.send(200, "토스 TEST 카드 등록 실패 응답을 받았습니다. 운영 실행 기록에서 진단을 확인하세요.")
            self.send(404)

    class Loopback(HTTPServer):
        def get_request(self):
            sock, addr = super().get_request()
            sock.settimeout(3)
            return sock, addr

        def handle_error(self, *args):
            pass

    with Loopback(("127.0.0.1", 0), Handler) as server:
        authority = "127.0.0.1:" + str(server.server_port)
        origin = "http://" + authority
        entry = origin + launch_path
        print("Registration URL " + entry, flush=True)
        if open_browser:
            webbrowser.open(entry)
        server.timeout = 0.5
        deadline = time.monotonic() + CALLBACK_TIMEOUT_SECONDS
        while not result and time.monotonic() < deadline:
            server.handle_request()
        if result:
            # Serve the clean redirect target. The callback never renders third-party content.
            server.timeout = 1
            server.handle_request()
        require(result, "HOSTED_REGISTRATION_TIMEOUT")
        outcome, value = result[0]
        if outcome == "fail":
            raise shared.Hold("HOSTED_REGISTRATION_FAILED " + value)
        print("HOSTED_REGISTRATION_AUTH_RETURNED", flush=True)
        return value


@contextlib.contextmanager
def locked(state):
    state.mkdir(parents=True, exist_ok=True)
    with (state / "session.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise shared.Hold("Hosted TEST campaign already running")
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def persist(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".pending-", delete=False) as temp:
        temp.write(data)
        temp.flush()
        os.fsync(temp.fileno())
        name = temp.name
    os.replace(name, path)


def adapter(cmd, secret, session):
    def call(step, **fields):
        payload = dict(step=step, secret=secret, order=session["order"], customer=session["customer"], **fields)
        try:
            child = subprocess.run(cmd, input=json.dumps(payload).encode(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   timeout=80, env=shared.restricted_environment())
        except subprocess.TimeoutExpired:
            raise shared.Hold("Adapter outcome unknown")
        reply = child.stdout.decode("ascii", errors="replace").strip()
        require(child.returncode == 0, "Adapter unavailable")
        parts = reply.split(" ")
        if len(parts) == 2 and parts[0] == "ERROR" and re.fullmatch("[A-Z_]{2,70}", parts[1]):
            raise shared.Hold(step + " " + parts[1])
        if parts[0] in ("ISSUED", "CHARGED", "DONE", "CANCELED") and len(parts) == 2 and re.fullmatch(TOKEN, parts[1]):
            return parts
        require(reply in ("DELETED", "REFUNDED"), "Invalid private worker response")
        return [reply]
    return call


class Trial:
    def __init__(self, state, pins, create):
        self.path = state / "trial.json"
        self.vault = state / "cleanup.dpapi"
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="ascii"))
            require(self.data["merchant"] == pins, "Use the originally designated merchant TEST pair")
        else:
            require(create and not self.vault.exists(), "No recoverable hosted session")
            self.data = dict(merchant=pins, order="ATS-WI009-H-" + uuid.uuid4().hex,
                             customer="ats_wi009_" + uuid.uuid4().hex, events=[])
            self.save()

    def save(self):
        persist(self.path, json.dumps(self.data).encode("ascii"))

    def has(self, event):
        return event in self.data["events"]

    def mark(self, event):
        if not self.has(event):
            self.data["events"].append(event)
            self.save()
            print(event, flush=True)

    def response_unknown(self, step, failure):
        # Only native status codes/known fixed text enter the nonsecret journal.
        match = re.fullmatch(re.escape(step) + r" ([A-Z_]{2,70})", str(failure))
        self.mark(step.upper() + "_RESPONSE_" + (match[1] if match else "UNCONFIRMED"))

    def seal_key(self, key):
        record = dict(order=self.data["order"], customer=self.data["customer"], merchant=self.data["merchant"], key=key)
        persist(self.vault, protect(json.dumps(record).encode("ascii")))

    def cleanup_key(self):
        record = json.loads(protect(self.vault.read_bytes(), decrypt=True))
        require(all(self.data[field] == record.get(field) for field in ("order", "customer", "merchant"))
                and isinstance(record.get("key"), str) and re.fullmatch(TOKEN, record["key"]),
                "Encrypted cleanup key does not belong to this campaign")
        return record["key"]

    def reconcile(self, call):
        require(self.has("CHARGE_CLAIMED"), "Charge was never submitted")
        status, transaction = call("lookup")
        require(status in ("DONE", "CANCELED"), "Unresolved TEST payment status")
        fingerprint = digest(transaction)
        require(self.data.get("transaction", fingerprint) == fingerprint, "Transaction mismatch")
        self.data["transaction"] = fingerprint
        if status == "CANCELED":
            require(self.has("REFUND_CLAIMED") and self.has("LOOKUP_DONE"), "CANCELED outside the recorded refund sequence")
            self.mark("LOOKUP_CANCELED")
            return
        self.mark("LOOKUP_DONE")
        require(not self.has("REFUND_CLAIMED"), "Prior refund remains unresolved. No repeat submitted")
        self.mark("REFUND_CLAIMED")
        try:
            require(call("refund", transaction=transaction) == ["REFUNDED"], "Refund unconfirmed")
        except shared.Hold as error:
            self.response_unknown("refund", error)
        else:
            self.mark("REFUND_ACCEPTED")
        status, final_transaction = call("lookup")
        require(status == "CANCELED" and final_transaction == transaction, "Full refund/canceled lookup unconfirmed")
        self.mark("LOOKUP_CANCELED")

    def cleanup(self, call, memory_key=None, verified_active=False):
        if self.has("KEY_DELETED"):
            self.vault.unlink(missing_ok=True)
            return
        if not memory_key and not self.vault.exists():
            require(not self.has("ISSUE_CLAIMED"), "Issuance outcome needs merchant-side review")
            return
        key = memory_key or self.cleanup_key()
        if self.has("DELETE_CLAIMED"):
            require(verified_active and not self.has("VERIFIED_ACTIVE_RETRY"),
                    "Prior deletion unresolved. Preserve the encrypted key and verify active status before an explicit cleanup retry")
            self.mark("VERIFIED_ACTIVE_RETRY")
        else:
            self.mark("DELETE_CLAIMED")
        try:
            require(call("delete", key=key) == ["DELETED"], "TEST billing key deletion unconfirmed")
        except shared.Hold as error:
            self.response_unknown("delete", error)
            raise
        self.mark("KEY_DELETED")
        self.vault.unlink(missing_ok=True)

    def start(self, call, auth):
        require(not self.has("ISSUE_CLAIMED"), "Prior issuance is reserved. Use recover")
        self.mark("ISSUE_CLAIMED")
        try:
            status, key = call("issue", auth=auth)
        except shared.Hold as error:
            self.response_unknown("issue", error)
            raise
        require(status == "ISSUED", "Issuance unconfirmed")
        try:
            self.seal_key(key)
            self.mark("KEY_ISSUED")
            self.mark("CHARGE_CLAIMED")
            try:
                status, transaction = call("charge", key=key)
                require(status == "CHARGED", "Charge response unconfirmed")
            except shared.Hold as error:
                self.response_unknown("charge", error)
            else:
                self.data["transaction"] = digest(transaction)
                self.mark("CHARGE_ACCEPTED")
            self.reconcile(call)
        finally:
            self.cleanup(call, memory_key=key)

    def recover(self, call):
        try:
            if self.has("CHARGE_CLAIMED"):
                self.reconcile(call)
        finally:
            self.cleanup(call)

    def completed(self):
        return all(self.has(stage) for stage in ("KEY_ISSUED", "LOOKUP_DONE", "LOOKUP_CANCELED", "KEY_DELETED"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("dry", "start", "recover", "cleanup-active"))
    parser.add_argument("--review-sha256")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    require(args.mode == "dry" or args.review_sha256 and re.fullmatch("[a-f0-9]{64}", args.review_sha256),
            "Provide the independently reviewed hosted source bundle digest")
    with tempfile.TemporaryDirectory(prefix="ats-hosted-trial-") as folder:
        cmd = prepare(Path(folder), args.review_sha256)
        probe = b"local-synthetic-DPAPI-probe"
        require(protect(protect(probe), decrypt=True) == probe, "DPAPI current-user test failed")
        if args.mode == "dry":
            print("Pinned adapter compiled. DPAPI round trip passed. External requests: 0.")
            return
        state = Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private/wi009-toss-hosted-20261202"
        with locked(state):
            client, secret, pins = merchant()
            trial = Trial(state, pins, args.mode == "start")
            call = adapter(cmd, secret, trial.data)
            if args.mode == "start":
                require(not trial.has("ISSUE_CLAIMED"), "Existing hosted claim. Use recover")
                require(shared.toss_read(secret, trial.data["order"]) == (404, "NOT_FOUND_PAYMENT"),
                        "Read-only merchant preflight did not confirm an unused order")
                auth = callback(client, trial.data["customer"], not args.no_browser)
                trial.start(call, auth)
            elif args.mode == "recover":
                trial.recover(call)
            else:
                require(trial.has("DELETE_CLAIMED") and not trial.has("KEY_DELETED") and sys.stdin.isatty()
                        and input("After merchant-side confirmation that this exact key remains active, type ACTIVE: ") == "ACTIVE",
                        "Active-key confirmation required to retry one deletion")
                trial.cleanup(call, verified_active=True)
            require(trial.completed(), "Hosted TEST incomplete. Preserve the private journal")
            print("HOSTED_TEST_CONFIRMED")


if __name__ == "__main__":
    try:
        main()
    except shared.Hold as error:
        sys.exit(str(error))
    except (Exception, KeyboardInterrupt) as error:
        sys.exit("Stopped (" + type(error).__name__ + "). Preserve the local campaign for reconciliation.")
