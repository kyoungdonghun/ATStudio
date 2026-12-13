"""Windows operator for the tunnel-only WI005 TEST storefront."""
import argparse
import base64
import contextlib
import ctypes
from ctypes import wintypes
import getpass
import hashlib
import ipaddress
import http.client
import json
import msvcrt
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time
import webbrowser


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ZIP = ROOT / "build/WI-20261203-ATS-005/sale-web.zip"
PRIVATE = Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private"
STATE = PRIVATE / "wi005-sale-vps"
PINS = PRIVATE / "routing-pins"
KEYS = Path.home() / ".ssh/atstudio-iwinv"
GIT = Path(os.environ["ProgramFiles"]) / "Git"
PORT = 19415
NO_WINDOW = subprocess.CREATE_NO_WINDOW


class Hold(Exception):
    pass


def require(ok, reason):
    if not ok:
        raise Hold(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_pin(name, data):
    wanted = (PINS / (name + ".sha256")).read_text().strip().lower()
    require(re.fullmatch("[a-f0-9]{64}", wanted) and secrets.compare_digest(sha(data), wanted),
            "Approved fingerprint mismatch: " + name)


class Blob(ctypes.Structure):
    _fields_ = [("length", wintypes.DWORD), ("data", ctypes.c_void_p)]


def dpapi(data, decrypt=False):
    raw = ctypes.create_string_buffer(data)
    source, out = Blob(len(data), ctypes.cast(raw, ctypes.c_void_p)), Blob()
    fn = ctypes.windll.crypt32.CryptUnprotectData if decrypt else ctypes.windll.crypt32.CryptProtectData
    require(fn(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(out)), "CurrentUser protection failed")
    try:
        return ctypes.string_at(out.data, out.length)
    finally:
        ctypes.memset(out.data, 0, out.length)
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(out.data))
        ctypes.memset(raw, 0, len(data))


def write_new(path, data):
    with path.open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


@contextlib.contextmanager
def lock(name):
    with (STATE / name).open("a+b") as file:
        file.seek(0)
        try:
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise Hold("Another operation already holds " + name) from None
        try:
            yield
        finally:
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)


def merchant():
    vault = STATE / "merchant.dpapi"
    if vault.exists():
        values = json.loads(dpapi(vault.read_bytes(), True))
    else:
        require(sys.stdin.isatty() and sys.stderr.isatty(), "Use a private operator console")
        webbrowser.open("https://developers.tosspayments.com/my/api-keys")
        values = {}
        for role, tag in (("clientKey", "client"), ("secretKey", "secret")):
            while True:
                value = getpass.getpass("Paste matching Toss TEST " + tag + " key (hidden), then Enter: ").strip()
                require(value, "Input cancelled")
                try:
                    check_pin("toss-test-" + tag, value.encode())
                    break
                except Hold:
                    print("Different merchant fingerprint. Please use the designated TEST billing store.")
            values[role] = value
    for role, tag, prefix in (("clientKey", "client", "ck"), ("secretKey", "secret", "sk")):
        require(re.fullmatch("test_" + prefix + "_[A-Za-z0-9_-]+", values[role]), "TEST billing pair required")
        check_pin("toss-test-" + tag, values[role].encode())
    if not vault.exists():
        write_new(vault, dpapi(json.dumps(values).encode()))
    return values


def window():
    with lock("launch.lock"), lock("agent.lock"):
        for name in ("agent-socket", "agent-bootstrap"):
            path = STATE / name
            if path.exists():
                sock = path.read_text().strip()
                require(valid_agent_socket(sock), "Unrecognized previous session")
                probe = subprocess.run([str(GIT / "usr/bin/ssh-add.exe"), "-l"], capture_output=True,
                                       env=dict(os.environ, SSH_AUTH_SOCK=sock), timeout=5)
                require(probe.returncode == 2, "A private agent is still available")
                path.unlink()
        (STATE / "session-end").unlink(missing_ok=True)
        env = dict(os.environ, ATS_WI005_PY=Path(sys.executable).as_posix(),
                   ATS_WI005_OP=Path(__file__).resolve().as_posix(),
                   ATS_WI005_SCRIPT=(HERE / "operator-window.sh").as_posix(),
                   ATS_WI005_BASH=str(GIT / "bin/bash.exe"))
        for mode, style in (("holder", "Hidden"), ("unlock", "Normal")):
            env["ATS_WI005_MODE"] = mode
            cmd = ("$ErrorActionPreference='Stop'; Start-Process -FilePath $env:ATS_WI005_BASH "
                   "-WindowStyle " + style + " -ArgumentList ([char]34+$env:ATS_WI005_SCRIPT+[char]34)")
            subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd],
                           env=env, check=True)
            if mode == "holder":
                until = time.monotonic() + 12
                while not (STATE / "agent-bootstrap").exists() and time.monotonic() < until:
                    time.sleep(.1)
                require((STATE / "agent-bootstrap").exists(), "Dedicated SSH agent did not start")
    print("PRIVATE_OPERATOR_WINDOW_OPENED")


def agent_holder():
    sock = os.environ.get("SSH_AUTH_SOCK", "")
    require(valid_agent_socket(sock), "Invalid private SSH bootstrap")
    with lock("holder.lock"):
        bootstrap = STATE / "agent-bootstrap"
        write_new(bootstrap, sock.encode())
        try:
            until = time.monotonic() + 2700
            while time.monotonic() < until and not (STATE / "session-end").exists():
                time.sleep(1)
        finally:
            bootstrap.unlink(missing_ok=True)
            (STATE / "agent-socket").unlink(missing_ok=True)
            (STATE / "merchant.dpapi").unlink(missing_ok=True)


def valid_agent_socket(sock):
    # Git for Windows 10.x defaults to a random socket below ~/.ssh/agent.
    # Older bundled clients create a numeric agent socket in a random /tmp directory.
    home = Path.home()
    posix_home = "/" + home.drive[0].lower() + home.as_posix()[2:]
    return (re.fullmatch(r"/tmp/ssh-[A-Za-z0-9_.-]+/agent\.\d+", sock)
            or any(re.fullmatch(re.escape(base) + r"/\.ssh/agent/s\.[A-Za-z0-9_.-]+", sock, re.IGNORECASE)
                   for base in (posix_home, home.as_posix())))


def key_window():
    with lock("agent.lock"):
        sock = (STATE / "agent-bootstrap").read_text().strip()
        os.environ["SSH_AUTH_SOCK"] = sock
        require(valid_agent_socket(sock), "Missing private session agent")
        ctypes.windll.kernel32.SetConsoleTitleW("ATStudio - VPS TEST keys (private)")
        (STATE / "session-end").unlink(missing_ok=True)
        ssh_add = GIT / "usr/bin/ssh-add.exe"
        print("ATStudio private sales rehearsal. Enter your existing SSH key passphrase.", flush=True)
        require(subprocess.run([str(ssh_add), "-t", "2700", (KEYS / "id_ed25519").as_posix()]).returncode == 0,
                "SSH unlock failed")
        if not (STATE / "start.claim").exists():
            merchant()
        write_new(STATE / "agent-socket", sock.encode())
        print("KEY READY. You may close this window.", flush=True)
        input("Press Enter to close: ")


def ssh(forward=False):
    pin = KEYS / "known_hosts.first-host"
    check_pin("ssh-host-file", pin.read_bytes())
    entry = re.fullmatch(r"([0-9.]+) ssh-ed25519 [A-Za-z0-9+/]+=*", pin.read_text().strip())
    require(entry, "Invalid pinned host entry")
    addr = ipaddress.IPv4Address(entry[1])
    sock = (STATE / "agent-socket").read_text().strip()
    require(valid_agent_socket(sock), "Missing approved SSH session")
    opts = ["BatchMode=yes", "IdentitiesOnly=yes", "StrictHostKeyChecking=yes", "GlobalKnownHostsFile=/dev/null",
            "UserKnownHostsFile=" + pin.as_posix(), "UpdateHostKeys=no", "HostKeyAlgorithms=ssh-ed25519",
            "ForwardAgent=no", "ConnectTimeout=12", "ServerAliveInterval=15", "ServerAliveCountMax=3",
            "ExitOnForwardFailure=yes" if forward else "ClearAllForwardings=yes"]
    args = [str(GIT / "usr/bin/ssh.exe"), "-F", "/dev/null", "-T", "-i", (KEYS / "id_ed25519").as_posix()]
    for opt in opts:
        args.extend(["-o", opt])
    if forward:
        args.extend(["-N", "-L", f"127.0.0.1:{PORT}:127.0.0.1:{PORT}"])
    return args + ["atadmin@" + str(addr)], dict(os.environ, SSH_AUTH_SOCK=sock)


def open_tunnel(ready):
    with lock("tunnel.lock"):
        args, env = ssh(True)
        proc = subprocess.Popen(args, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
        try:
            deadline = time.monotonic() + 15
            while proc.poll() is None and time.monotonic() < deadline:
                try:
                    ready_http = http.client.HTTPConnection("127.0.0.1", PORT, timeout=1)
                    try:
                        ready_http.request("GET", "/login")
                        response = ready_http.getresponse()
                        if (response.status == 200 and "text/html" in response.getheader("Content-Type", "")
                                and b'<div id="root"></div>' in response.read(32768)):
                            require(proc.poll() is None, "SSH could not bind private forward")
                            write_new(ready, b"ready")
                            break
                    finally:
                        ready_http.close()
                except (OSError, http.client.HTTPException):
                    time.sleep(.2)
            require(ready.exists(), "SSH forward not ready")
            while (proc.poll() is None and (STATE / "agent-socket").exists()
                   and not (STATE / "session-end").exists() and not (STATE / "tunnel-end").exists()
                   and time.time() < (STATE / "forward-deadline").stat().st_mtime + 30 * 60):
                time.sleep(1)
        finally:
            ready.unlink(missing_ok=True)
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=10)


def control(mode, digest, control_digest):
    require(mode in ("stage", "start", "status", "stop"), "Unsupported remote action")
    script = (HERE / "control.sh").read_bytes().replace(b"\r\n", b"\n")
    require(re.fullmatch("[a-f0-9]{64}", digest) and sha(ZIP.read_bytes()) == digest, "ZIP identity mismatch")
    require(re.fullmatch("[a-f0-9]{64}", control_digest) and sha(script) == control_digest, "Control identity mismatch")
    data = b""
    args, env = ssh()
    if mode == "stage":
        data = ZIP.read_bytes()
    if mode == "start":
        require(not (STATE / "start.claim").exists(), "Startup previously claimed. Inspect status before further action")
        keys = merchant()
        password_file = STATE / "browser-password.dpapi"
        if password_file.exists():
            password = dpapi(password_file.read_bytes(), True).decode()
        else:
            password = secrets.token_urlsafe(24) + "Aa1!"
            write_new(password_file, dpapi(password.encode()))
        data = json.dumps(dict(keys, password=password), separators=(",", ":")).encode()
    command = 'sh -c "$(printf %s ' + base64.b64encode(script).decode() + ' | base64 -d)" ats ' + mode
    command += " " + digest + " " + str(ZIP.stat().st_size)
    if mode == "start":
        write_new(STATE / "start.claim", digest.encode())
    proc = subprocess.run(args + [command], env=env, input=data, capture_output=True, timeout=360)
    # Remote entries may carry private credentials in provider or Spring exceptions.
    for raw in proc.stdout.splitlines():
        line = raw.decode("ascii", "replace")
        if (re.fullmatch(r"[A-Z][A-Z0-9_]{1,64}(?:=[0-9]{1,8})?", line)
                or line in ("active", "inactive", "failed", "activating", "deactivating")
                or re.fullmatch(r"(?:prepared|completed|paid|active_grants|active_agreements)=[0-9]{1,8}", line)):
            print(line)
    require(proc.returncode == 0, "Remote " + mode + " returned " + str(proc.returncode) + ". Inspect status")
    if mode == "start":
        (STATE / "merchant.dpapi").unlink(missing_ok=True)
    print("REMOTE_" + mode.upper() + "_EXIT_0")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("window", "key-window", "agent-holder", "stage", "start", "status", "stop", "tunnel", "serve-tunnel", "close-session"))
    parser.add_argument("--zip-sha256")
    parser.add_argument("--control-sha256")
    parser.add_argument("--instance")
    args = parser.parse_args()
    require(PRIVATE.is_dir(), "Existing private operator directory required")
    STATE.mkdir(exist_ok=True)
    if args.action == "window":
        window()
    elif args.action == "agent-holder":
        agent_holder()
    elif args.action == "key-window":
        key_window()
    elif args.action == "close-session":
        (STATE / "session-end").touch()
    elif args.action == "serve-tunnel":
        require(re.fullmatch("[a-f0-9]{32}", args.instance or ""), "Tunnel instance missing")
        open_tunnel(STATE / ("tunnel-" + args.instance + ".ready"))
    elif args.action == "tunnel":
        require((STATE / "forward-deadline").exists(), "Approved forward window missing")
        (STATE / "tunnel-end").unlink(missing_ok=True)
        instance = secrets.token_hex(16)
        ready = STATE / ("tunnel-" + instance + ".ready")
        p = subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                              "serve-tunnel", "--instance", instance], creationflags=NO_WINDOW,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + 18
        while p.poll() is None and not ready.exists() and time.monotonic() < deadline:
            time.sleep(.2)
        require(p.poll() is None and ready.exists(), "Tunnel failed. Inspect agent, port and existing tunnel")
        print("LOOPBACK_SSH_TUNNEL_READY")
    else:
        with lock("command.lock"):
            control(args.action, args.zip_sha256, args.control_sha256)


if __name__ == "__main__":
    try:
        main()
    except Hold as error:
        sys.exit(str(error))
    except (Exception, KeyboardInterrupt) as error:
        sys.exit("Stopped (" + type(error).__name__ + "); inspect session and remote status")
