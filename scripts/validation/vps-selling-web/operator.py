"""Pinned SSH and CurrentUser DPAPI for the backup operator on Windows."""

import argparse
import contextlib
import ctypes
from ctypes import wintypes
import hashlib
import ipaddress
import msvcrt
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
PRIVATE = Path(os.environ["LOCALAPPDATA"]) / "ATStudio/Private"
STATE = PRIVATE / "wi005-sale-vps"
PINS = PRIVATE / "routing-pins"
KEYS = Path.home() / ".ssh/atstudio-iwinv"
GIT = Path(os.environ["ProgramFiles"]) / "Git"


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
        ctypes.windll.kernel32.SetConsoleTitleW("ATStudio - Backup SSH key (private)")
        (STATE / "session-end").unlink(missing_ok=True)
        ssh_add = GIT / "usr/bin/ssh-add.exe"
        print("ATStudio backup operation. Enter your existing SSH key passphrase.", flush=True)
        require(subprocess.run([str(ssh_add), "-t", "2700", (KEYS / "id_ed25519").as_posix()]).returncode == 0,
                "SSH unlock failed")
        write_new(STATE / "agent-socket", sock.encode())
        print("KEY READY. You may close this window.", flush=True)
        input("Press Enter to close: ")


def ssh():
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
            "ClearAllForwardings=yes"]
    args = [str(GIT / "usr/bin/ssh.exe"), "-F", "/dev/null", "-T", "-i", (KEYS / "id_ed25519").as_posix()]
    for opt in opts:
        args.extend(["-o", opt])
    return args + ["atadmin@" + str(addr)], dict(os.environ, SSH_AUTH_SOCK=sock)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("window","agent-holder","key-window","close-session"))
    action = parser.parse_args().action
    STATE.mkdir(parents=True,exist_ok=True)
    if action == "close-session":
        (STATE/"session-end").touch()
    else:
        {"window":window,"agent-holder":agent_holder,"key-window":key_window}[action]()
