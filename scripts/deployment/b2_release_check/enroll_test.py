"""WI048 operator. Run in an existing Windows console with python -I -B -S."""
import base64
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time
import warnings
import zlib

HERE = Path(__file__).resolve().parent
OP = HERE.parents[1] / "validation/vps-selling-web/operator.py"
HOST = HERE / "credential_host.py"
OP_SHA = "bce34eced97e3548ef43aaa8b9489ea6b1b3e982fb4e2e2a2c60d49ef8ea04e6"
HOST_SHA = "b99a173b13243a384dd31d8c568112e74ddfd6e4010de0b62058a5dbbcc908fb"


class Hold(Exception):
    pass


def require(ok):
    if not ok:
        raise Hold()


def trusted(path, sha):
    data = path.read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(data).hexdigest() == sha)
    return data


def command():
    data = base64.b64encode(zlib.compress(trusted(HOST, HOST_SHA), 9)).decode()
    return ("sudo -n /usr/bin/python3 -I -B -S -c 'import base64,zlib;"
            'exec(zlib.decompress(base64.b64decode("' + data + '")))' + "'")


def send(op, packet):
    args, env = op["ssh"](forward=False)
    require("ClearAllForwardings=yes" in args and "ForwardAgent=no" in args and "-T" in args)
    result = subprocess.run(args + [command()], env=env,
                            input=json.dumps(packet, separators=(",", ":")).encode("ascii"),
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=62,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    require(result.returncode == 0)
    outcomes = {b"WI048 VERIFIED\n": "VERIFIED", b"WI048 ABSENT\n": "ABSENT",
                b"WI048 INSTALLED\n": "INSTALLED"}
    require(result.stdout in outcomes)
    return outcomes[result.stdout]


def read_pins(op, names):
    pins = []
    for name in names:
        path = op["PINS"] / name
        require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 128)
        pin = path.read_text(encoding="ascii").strip().lower()
        require(re.fullmatch("[a-f0-9]{64}", pin))
        pins.append(pin)
    require(len(set(pins)) == 2)
    return pins


def prompt(role):
    require(os.name == "nt" and sys.stdin is sys.__stdin__
            and all(x.isatty() for x in (sys.stdin, sys.stdout, sys.stderr)))
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        return getpass.getpass("Matching TEST " + role + " (hidden): ")


def process(mode, op, host, rpc=send, ask=prompt):
    require(mode in ("check", "enroll"))
    names = host["FILES"]
    pins = read_pins(op, names)
    pre = dict(claim=host["CLAIM"], mode="check", pins=pins)
    before = rpc(op, pre)
    require(before in ("ABSENT", "VERIFIED"))
    if mode == "check" or before == "VERIFIED":
        return before
    # Never prompt before a successful authenticated no-write target check.
    started = time.monotonic(), time.time()
    def fresh():
        elapsed = time.monotonic() - started[0]
        require(0 <= elapsed <= 420 and abs(time.time() - started[1] - elapsed) < 15)
        require(read_pins(op, names) == pins)
    values = {}
    for name, role in zip(names, host["ROLES"]):
        fresh()
        value = ask(role)
        fresh()
        op["check_pin"](name.removesuffix(".sha256"), value.encode("ascii"))
        values[role] = value
    host["verify"](values, pins)
    # A stale agent, changed host, competing write or time jump cancels the transfer.
    require(rpc(op, pre) == "ABSENT")
    fresh()
    try:
        require(rpc(op, dict(pre, mode="enroll", values=values)) == "INSTALLED")
        require(rpc(op, pre) == "VERIFIED")
        return "INSTALLED"
    except (Exception, KeyboardInterrupt):
        # Unknown transmission outcome. Only one read-only reconciliation is safe.
        try:
            if rpc(op, pre) == "VERIFIED":
                return "VERIFIED"
        except (Exception, KeyboardInterrupt):
            pass
        return "UNKNOWN"


def main():
    require(os.name == "nt" and sys.flags.isolated and sys.dont_write_bytecode
            and sys.flags.no_site and len(sys.argv) == 2)
    trusted(OP, OP_SHA)
    trusted(HOST, HOST_SHA)
    op = runpy.run_path(str(OP))
    host = runpy.run_path(str(HOST))
    if sys.argv[1] == "check":
        return process("check", op, host)
    require(sys.argv[1] == "enroll")
    with op["lock"]("b2-enrollment.lock"):
        return process("enroll", op, host)


if __name__ == "__main__":
    try:
        outcome = main()
    except (Exception, KeyboardInterrupt):
        outcome = "HELD"
    print("WI048 " + outcome, flush=True)
    sys.exit({"VERIFIED": 0, "INSTALLED": 0, "ABSENT": 3, "HELD": 4, "UNKNOWN": 5}[outcome])
