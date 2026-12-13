"""Offline compilation of the reviewed WI023 Java 17 socket restriction."""
import ast
import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / "scripts/validation/synthetic-full-restore/b2_media_roundtrip.py"
OUTPUT = ROOT / "build/WI-20261213-ATS-010"
PIN = "97bd78406c0ba80b43f449577d7bf9a7538816306c7fa06f423cceb958c531d6"


def prepare():
    code = SOURCE.read_bytes()
    if (os.name != "nt" or len(sys.argv) != 1 or hashlib.sha256(code).hexdigest() != PIN
            or OUTPUT.resolve() != OUTPUT):
        raise RuntimeError("HOLD")
    guard, = [ast.literal_eval(node.value) for node in ast.parse(code).body
              if isinstance(node, ast.Assign) and node.targets[0].id == "GUARD"]
    compiler = Path(os.environ["ProgramFiles"]) / "Java/jdk-17/bin/javac.exe"
    OUTPUT.mkdir()
    path = OUTPUT / "FixtureSockets.java"
    path.write_bytes(guard.encode("ascii"))
    subprocess.run([compiler, "--release", "17", "-proc:none", "-g:none", path],
                   cwd=OUTPUT, env={"SystemRoot": os.environ["SystemRoot"], "TEMP": str(OUTPUT),
                                    "TMP": str(OUTPUT)}, capture_output=True, check=True, timeout=24)
    print(hashlib.sha256((OUTPUT / "FixtureSockets.class").read_bytes()).hexdigest())


if __name__ == "__main__":
    prepare()
