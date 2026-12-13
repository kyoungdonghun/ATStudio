"""Reproduce WI010 and add a fixed denial label without changing any permission."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v3 import BUILD, edit, require, sha

ORIGINAL = BUILD / "WI-20261213-ATS-010"
BASE = BUILD / "WI-20261213-ATS-035"
SOURCE = "e73ed79cc4f9a2593e539a744da96c7338827a473101d2eb4836d92f258a099d"
GUARD = "ff3823f7b4493f95be4064fc62c91dc56413917f90d809fa3eac6c13c838eadd"
ADDED = b"""
    private static String selfAttempt() {
        boolean connect = false;
        boolean wake = false;
        for (StackTraceElement frame : new Throwable().getStackTrace()) {
            if ("java.net.Socket".equals(frame.getClassName()) && "connect".equals(frame.getMethodName())) {
                connect = true;
            }
            if (connect && "org.apache.tomcat.util.net.AbstractEndpoint".equals(frame.getClassName())
                    && "unlockAccept".equals(frame.getMethodName())) {
                wake = true;
            }
            if (wake && "org.apache.tomcat.util.net.AbstractEndpoint".equals(frame.getClassName())
                    && "pause".equals(frame.getMethodName())) {
                return "tomcat_pause";
            }
        }
        return wake ? "tomcat_wake" : "self_other";
    }
"""


def sources():
    original = (ORIGINAL / "FixtureSockets.java").read_bytes()
    require(sha(original) == SOURCE and sha((ORIGINAL / "FixtureSockets.class").read_bytes()) == GUARD)
    updated = edit(original, [
        (b'port == -1 ? "lookup" : "connect");',
         b'port == -1 ? "lookup" :\n'
         b'                 ("127.0.0.1".equals(host) && port == web ? selfAttempt() : "connect"));'),
        (b'    public void checkAccept(', ADDED + b'    public void checkAccept('),
    ])
    return original, updated


if __name__ == "__main__":
    for directory, body in zip(("guard_original", "guard_v7"), sources(), strict=True):
        folder = BASE / directory
        if sys.argv[1:] == ["--build"]:
            folder.mkdir()
            with (folder / "FixtureSockets.java").open("xb") as fp:
                require(fp.write(body) == len(body))
        else:
            require(sys.argv[1:] == ["--check"])
            code = (folder / "FixtureSockets.class").read_bytes()
            if directory == "guard_original":
                require(sha(code) == GUARD)
            print(directory, len(code), sha(code))
        require((folder / "FixtureSockets.java").read_bytes() == body)
