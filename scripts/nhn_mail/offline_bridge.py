"""Offline tests only. No fallback to Main.main or any HTTP transport."""

import os
from pathlib import Path
import shutil
import subprocess

from nhn_bridge import Bridge, _JVM, _check_launcher, _environment, _pin


class _Offline(Bridge):
    def _command(self, work, cp):
        _check_launcher(self.java, compiler=True)
        (work / "OfflineBridge.class").write_bytes(_compile(self.java, cp, work))
        return [str(self.java), *_JVM, "-cp", cp + os.pathsep + ".", "OfflineBridge"]


def _compile(java, cp, work):
    global _compiled
    if _compiled is None:
        source = Path(__file__).resolve().parent / "test" / "OfflineBridge.java"
        subprocess.run([str(java.with_name("javac" + java.suffix)), "-proc:none",
                        "-encoding", "UTF-8", "-cp", cp, "-d", ".", str(source)],
                       cwd=work, env=_environment(), stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12, check=True)
        _compiled = (work / "OfflineBridge.class").read_bytes()
    return _compiled


_compiled = None


def offline_bridge(dist, route, admin=None, trial=None):
    app, secret = "synthetic_" + route, "offline_fixture_only"
    if os.name == "nt":
        home = Path(os.environ.get("JAVA_HOME", "C:/Program Files/Java/jdk-17"))
        java = home / "bin/java.exe"
        _check_launcher(java, compiler=True)
    else:
        java = Path(shutil.which("java")).absolute()
    return _Offline(dist=Path(dist).resolve(), java=java, route=route,
                    app_key=app, secret_key=secret,
                    binding=_pin("\n".join(("v1", route, app, secret))),
                    admin_pin=_pin(admin or "ops@example.invalid"),
                    trial_pin=_pin(trial or "trial@example.invalid"))
