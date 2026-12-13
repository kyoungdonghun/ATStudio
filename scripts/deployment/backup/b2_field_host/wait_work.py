"""Allow the monitor to verify the pre-start process and assign the private directory."""
import os
import stat
import time


def ready():
    until = time.monotonic() + 30
    uid = os.getuid()
    while 61184 <= uid <= 65519 and time.monotonic() < until:
        meta = os.lstat("/work")
        if not stat.S_ISDIR(meta.st_mode) or stat.S_IMODE(meta.st_mode) != 0o700:
            return False
        if meta.st_uid == uid:
            return True
        if meta.st_uid != 0:
            return False
        time.sleep(0.2)
    return False


if __name__ == "__main__":
    raise SystemExit(0 if ready() else 2)
