"""Unprivileged synthetic clone worker. Executed only within the lab root."""
import os
from pathlib import Path
import re
import subprocess
import sys
import time


DBDIR = Path("/var/lib/mysql")
SOCKET = "/run/mysqld/mysqld.sock"
SCHEMA = "atstudio_restore"


def require(ok, code):
    if not ok:
        raise RuntimeError(code)


def check_scratch(role, limit=2*1024**3):
    require(role in ("db","app","probe"),"invalid role")
    rows=[line.split() for line in Path("/proc/self/mountinfo").read_text().splitlines()]
    for dest, prefix in (("/tmp","tmp"),("/var/tmp","vartmp")):
        f=os.statvfs(dest)
        mounts=[r for r in rows if r[4]==dest]
        require(len(mounts)==1 and mounts[0][3]==f"/{prefix}-{role}"
                and "rw" in mounts[0][5].split(",") and 0<f.f_blocks*f.f_frsize <= limit,
                "isolated scratch backing "+dest)


def invoke(args, body=None, timeout=60):
    return subprocess.run(args, input=body, capture_output=True, timeout=timeout,
                          env=dict(PATH="/usr/bin:/bin", LANG="C.UTF-8", HOME="/tmp"))


def private_sql(client, statement):
    result = invoke(client, statement, 65)
    if result.returncode:
        # Only the operation-independent numeric error code leaves the process.
        code = re.search(rb"\bERROR\s+(\d+)", result.stderr)
        raise RuntimeError("synthetic SQL failed " + (code[1].decode() if code else str(result.returncode)))
    return result.stdout.strip()


def initialize(trial):
    end = time.monotonic() + 55
    while (not os.access(DBDIR, os.W_OK) or not os.access("/run/mysqld", os.W_OK)) and time.monotonic() < end:
        time.sleep(.2)
    require(os.access(DBDIR, os.W_OK) and not any(DBDIR.iterdir()), "nonempty or unowned clone DB")
    args = ["/usr/sbin/mysqld", "--no-defaults", "--initialize-insecure", "--datadir=/var/lib/mysql",
            "--innodb-buffer-pool-size=64M","--innodb-redo-log-capacity=16M","--skip-log-bin"]
    result = invoke(args, timeout=85)
    if result.returncode:
        # Initialization knows only fixture values. Retain native MySQL error IDs.
        codes = ",".join(sorted(set(re.findall(r"MY-[0-9]+", result.stderr.decode(errors="replace")))))
        raise RuntimeError(f"clone initialization {result.returncode} {codes}")
    outcome = subprocess.run(["/usr/bin/python3","-I","-B","/lab/native_fixture.py","access","db",trial],
                             env={"PATH":"/usr/bin:/bin","ATS_WI003_FIXTURE_DB":trial},timeout=12)
    require(outcome.returncode == 0,"DB canary refused")


def seed():
    admin = ["/usr/bin/mysql", "--no-defaults", "--protocol=socket", "--socket="+SOCKET, "--user=root",
             "--batch", "--skip-column-names", "--default-character-set=utf8mb4", "--connect-timeout=2"]
    deadline = time.monotonic() + 50
    while time.monotonic() < deadline:
        result = invoke(admin, b"SELECT @@datadir, @@port;")
        if result.returncode == 0:
            require(result.stdout.strip() == b"/var/lib/mysql/\t19306", "wrong database target")
            break
        time.sleep(.25)
    else:
        raise RuntimeError("clone socket not ready")
    sql = Path("/lab/seed-all.sql").read_bytes()
    require(1000 < len(sql) < 3_000_000, "fixture input size")
    private_sql(admin, sql)
    print("NATIVE_FIXTURE_SEEDED",flush=True)


def access():
    read = ["/usr/bin/mysql", "--defaults-file=/lab/read.cnf","--batch","--skip-column-names","--connect-timeout=2"]
    require(private_sql(read,b"SELECT CURRENT_USER(), COUNT(*) FROM atstudio_restore.tracks;")
            == b"atsrestoreapp@127.0.0.1\t2","clone account or track count")
    denied = invoke(read,b"UPDATE atstudio_restore.tracks SET bpm=bpm WHERE 1=0;")
    require(denied.returncode != 0 and b"ERROR 1142" in denied.stderr,"read-only clone user")
    print("NATIVE_DB_GRANT_CHECK_OK",flush=True)


def exercise(trial):
    access()
    for cli in (["http"], ["cpu",trial]):
        result = invoke(["/usr/bin/python3","-I","-B","/lab/native_fixture.py",*cli],timeout=125)
        if result.returncode:
            # Fixture owns and sanitizes its public category output.
            print((result.stdout+result.stderr).decode(errors="replace")[-1600:],flush=True)
            raise RuntimeError("synthetic probe " + cli[0])
        print(result.stdout.decode(errors="replace")[:1200],flush=True)


if __name__ == "__main__":
    require(os.geteuid() != 0 and Path("/lab/access-sentinel").read_bytes() == b"ATS_FIXTURE_CONTROL\n",
            "clone root required")
    action, trial = sys.argv[1:]
    require(re.fullmatch("[a-f0-9]{32}",trial),"invalid id")
    if action.startswith("scratch-"): check_scratch(action.removeprefix("scratch-"))
    elif action == "init": initialize(trial)
    elif action == "seed": seed()
    elif action == "check": exercise(trial)
    else: raise ValueError("unknown worker")
