"""B2 synthetic-only split-role smoke. Not a launcher for a production MySQL or JAR."""
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import secrets
import signal
import socket
import stat
import subprocess
import sys
import time

LAB = Path("/opt/lab")
WORK = Path("/work")
DEST = Path("/input/restored")
DB, WEB = 19306, 19480
SCHEMA = "atstudio_restore"
TITLE, TAG = "Restore rehearsal tone", "Fixture instrument"
MP3, ORIGINAL = "tracks/audio/fixture.mp3", "tracks/audio/original.wav"
COVER, PRIVATE = "tracks/thumbnail/fixture.png", "questions/private.txt"
INACTIVE, INACTIVE_MP3 = "tracks/audio/disabled.wav", "tracks/audio/disabled.mp3"
NOTE = b"confidential synthetic question attachment\n"
LEDGER = b"ATSTUDIO-B2-EXCLUSIONS-V1\n"
STREAM = "/api/tracks/1/stream"
ROWS = {"b2_trial_control": 1, "users": 1, "tracks": 2, "tags": 1, "track_tags": 1,
        "questions": 1, "question_attachments": 1}
MARKER = b"/work/state\n/input/restored/public\n/input/restored/private\n"
GUARD = "ff3823f7b4493f95be4064fc62c91dc56413917f90d809fa3eac6c13c838eadd"
SEAL = "fdb93d57aa02e56a977fdb49cf30d258b7c88d802b7c0d7d944552c5e79f939c"
USER = "media_locker"
ENV = dict(HOME="/work", LANG="C.UTF-8", PATH="/usr/bin:/bin", TMPDIR="/tmp")


def require(ok, message="HOLD"):
    if not ok:
        raise ValueError(message)


def http(port, route, headers=None):
    conn = HTTPConnection("127.0.0.1", port, timeout=4)
    try:
        conn.request("GET", route, headers=headers or {})
        response = conn.getresponse()
        data = response.read(262145)
        require(len(data) <= 262144)
        return response.status, {k.lower(): v for k, v in response.getheaders()}, data
    finally:
        conn.close()


def check_http(port: int, dest: Path, audio: bytes) -> dict:
    """Compare anonymous responses against original pre-backup bytes."""
    def data(path: str, key: str = "dataList") -> dict | list:
        status, _, body = http(port, path)
        require(status == 200 and ORIGINAL.encode() not in body, "catalog response " + path)
        return json.loads(body)[key]

    def check_tags(tags: list) -> None:
        require([(t["id"], t["name"], t["type"]) for t in tags] ==
                [(1, TAG, "INSTRUMENT")], "tag mismatch")

    catalog = data("/api/tracks")
    require(len(catalog) == 1, "catalog visibility")
    detail = data("/api/tracks/1", "data")
    for track in (catalog[0], detail):
        require(track["id"] == 1 and track["title"] == TITLE and
                track["artistName"] == "Fixture Artist" and track["duration"] == 2 and
                track.get("audioFile") is None, "track mismatch")
        check_tags(track["tags"])
    for path in ("/api/tags", "/api/tags/available"):
        check_tags(data(path))
    status, _, body = http(port, "/uploads/" + COVER)
    require(status == 200 and body == (dest / "public" / COVER).read_bytes(), "cover mismatch")
    denials = {}
    for path, valid in (
            ("/api/tracks/2", (404,)), ("/api/tracks/2/stream", (404,)),
            ("/api/questions/1/attachments/1", (401, 403)),
            ("/uploads/" + ORIGINAL, (401, 403, 404)), ("/uploads/" + MP3, (401, 403, 404)),
            ("/uploads/" + INACTIVE, (401, 403, 404)), ("/uploads/" + INACTIVE_MP3, (401, 403, 404)),
            ("/uploads/" + PRIVATE, (401, 403, 404)),
            ("/private-uploads/" + PRIVATE, (401, 403, 404))):
        status, _, body = http(port, path)
        require(status in valid and NOTE not in body, f"unexpected HTTP {status} for {path}")
        denials[path] = status

    status, headers, body = http(port, STREAM)
    require(len(audio) > 1024 and status == 200 and headers.get("content-type") == "audio/mpeg"
            and body == audio, "full MP3 mismatch")
    ranges = []
    for begin in (0, len(audio) // 2, len(audio) - 256):
        end = begin + 255
        status, headers, body = http(port, STREAM, {"Range": f"bytes={begin}-{end}"})
        expected = f"bytes {begin}-{end}/{len(audio)}"
        require(status == 206 and headers.get("content-range") == expected
                and headers.get("accept-ranges") == "bytes"
                and headers.get("content-length") == "256"
                and body == audio[begin:end+1], "stream range mismatch")
        ranges.append(expected)
    status, headers, _ = http(port, STREAM, {"Range": f"bytes={len(audio)}-"})
    require(status == 416 and headers.get("content-range") == f"bytes */{len(audio)}",
            "unexpected handling of invalid range")
    return {"catalog": 1, "tag_endpoints": 2, "mp3_bytes": len(audio), "ranges_206": ranges,
            "invalid_range": status, "denials": denials}


def boot(work, env, dest, db, password, web, java, policy):
    user = USER
    audio = (dest / "public" / MP3).read_bytes()
    hosts = work / "hosts"
    machine = socket.gethostname()
    require(re.fullmatch(r"[A-Za-z0-9_.-]+", machine), "machine name shape")
    hosts.write_text(f"127.0.0.1 localhost {machine}\n", encoding="ascii")
    state, mailbox = work / "state", work / "mailbox"
    require(not state.exists(), "reused state")

    ledger = work / "trial-exclusions"
    ledger.write_bytes(LEDGER)
    site = "https://atmusic.co.kr"

    require(web != 19125 and db != 19125, "relay port collision")
    config = dict(
        env, SERVER_ADDRESS="127.0.0.1", SERVER_PORT=str(web), SPRING_SQL_INIT_MODE="never",
        FIXTURE_MACHINE=machine, APP_STORAGE_CONTINUITY_STATE_PATH=str(state),
        APP_STORAGE_CAPTURE_CONTROL_PATH=str(mailbox), APP_STORAGE_CAPTURE_CONTROL_ENABLED="true",
        APP_STORAGE_CAPTURE_CONTROL_POLL_MS="150",
        SPRING_CONFIG_LOCATION="classpath:/application.yml", APP_B2_TRIAL_LEDGER=str(ledger),
        SPRING_JPA_HIBERNATE_DDL_AUTO="validate", SPRING_DATASOURCE_USERNAME=user,
        SPRING_DATASOURCE_PASSWORD=password, JWT_SECRET=secrets.token_hex(48),
        SPRING_DATASOURCE_URL=f"jdbc:mysql://127.0.0.1:{db}/{SCHEMA}?serverTimezone=Asia/Seoul",
        APP_STORAGE_PUBLIC_PATH=str(dest / "public"), APP_STORAGE_PRIVATE_PATH=str(dest / "private"),
        APP_STORAGE_REQUIRE_EXPLICIT_ROOTS="true", APP_STORAGE_INTEGRITY_STRICT_ON_STARTUP="true",
        APP_AUDIO_WORKER_ENABLED="false", PAYMENT_BILLING_KEY_ACTIVE_KEY_ID="fixture",
        PAYMENT_BILLING_KEY_0_ID="fixture", PAYMENT_BILLING_KEY_0_SECRET=secrets.token_hex(32),
        APP_BASE_URL=site, APP_MAIL_TRANSPORT="smtp", MAIL_FROM="noreply@atmusic.co.kr",
        MAIL_HOST="127.0.0.1", MAIL_PORT="19125", MAIL_USERNAME="atstudio-app",
        MAIL_PASSWORD=secrets.token_hex(32), MAIL_SMTP_AUTH="true",
        APP_MAIL_SMTP_EXTERNAL_DELIVERY="true", APP_MAIL_BILLING_ENABLED="true",
        APP_MAIL_BILLING_DISPATCH_ENABLED="true", APP_MAIL_BILLING_CONTACT_EMAIL="test.operator@gmail.com",
        TOSS_CLIENT_KEY="test_ck_fixture", TOSS_SECRET_KEY="test_sk_fixture",
        TOSS_BILLING_AUTH_SUCCESS_URL=site + "/subscriptions/checkout/success",
        TOSS_BILLING_AUTH_FAIL_URL=site + "/subscriptions/checkout/fail",
        APP_CONSENT_POLICY_BIND_AT_SIGNUP="true", APP_CONSENT_POLICY_TERMS_OF_SERVICE_TEXT="fixture",
        APP_CONSENT_POLICY_PRIVACY_COLLECTION_AND_USE_TEXT="fixture", APP_CONSENT_POLICY_MARKETING_TEXT="fixture")
    args = [java, "-Xmx448m", "-XX:MaxMetaspaceSize=216m", "-XX:ActiveProcessorCount=1", f"-Duser.home={work}", f"-Djava.io.tmpdir={work}",
            f"-Xbootclasspath/a:{policy}", "-Djava.security.manager=FixtureSockets",
            "-Dlogging.level.org.springframework.boot.availability.ApplicationAvailabilityBean=DEBUG",
            f"-Dfixture.db={db}", f"-Dfixture.web={web}", f"-Djdk.net.hosts.file={hosts}",
            "-Djava.net.preferIPv4Stack=true", "-jar", dest / "app.jar"]
    log = work / "app.log"
    with socket.socket() as closed, log.open("xb") as out:
        closed.bind(("127.0.0.1", 19125))
        proc = subprocess.Popen(args, cwd=work, env=config, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 110
            while time.monotonic() < deadline and proc.poll() is None:
                raw = log.read_bytes()
                if (b"FIXTURE_SOCKET_POLICY_READY" in raw and
                        b"ACCEPTING_TRAFFIC" in raw and
                        b"Storage integrity startup audit passed. checkedReferences=7" in raw):
                    break
                time.sleep(.25)
            else:
                raise RuntimeError("B2 startup")
            result = check_http(web, dest, audio)
            require(proc.poll() is None)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=14)
            require(proc.returncode in ((0, 143, -15) if os.name == "posix" else (0, 1)))
    raw = log.read_bytes()
    require(b"FIXTURE_SOCKET_DENIAL" not in raw and b" ERROR " not in raw
            and b"SQL Error:" not in raw and ledger.read_bytes() == LEDGER)
    return result


def inspect_rows(dump, query):
    import hashlib
    tables = sorted(re.findall(rb"(?m)^CREATE TABLE `([a-z_0-9]+)` \(", dump))
    require(len(tables) == len(set(tables)) == 52)
    actual = query(b"SHOW TABLES FROM atstudio_restore;").splitlines()
    require(sorted(actual) == tables)
    sql = b" UNION ALL ".join(b"SELECT COUNT(*) FROM atstudio_restore.`" + table + b"`"
                              for table in tables)
    require(query(sql + b";").splitlines() == [str(ROWS.get(t.decode(), 0)).encode() for t in tables])
    # Pin every populated row from the sealed WI007 dump, including non-public data.
    # The batch clients escape tabs and line feeds. Use the same time zone on both OSes.
    census = hashlib.sha256()
    for name in sorted(ROWS):
        rows = query(f"SET time_zone='+00:00'; SELECT * FROM atstudio_restore.`{name}` ORDER BY 1,2;".encode("ascii"))
        census.update(name.encode("ascii") + b"\0" + rows.replace(b"\r\n", b"\n") + b"\0")
    require(census.hexdigest() == "0891a023f9ff3c9407f57cdea100abc88828e29996a4680072e116c469f89f95")


def load(client, work, env, dump, password):
    require(re.fullmatch("[0-9a-f]{48}", password))
    def query(sql):
        return subprocess.run(client, cwd=work, env=env, input=sql, capture_output=True, timeout=35,
                              check=True).stdout.strip()
    require(query(b"SHOW DATABASES LIKE 'atstudio_restore';") == b"")
    query(dump)
    inspect_rows(dump, query)
    query((f"CREATE USER '{USER}'@'127.0.0.1' IDENTIFIED BY '{password}';"
           f"GRANT SELECT,LOCK TABLES ON {SCHEMA}.* TO '{USER}'@'127.0.0.1';").encode("ascii"))
    return query


def check_reader(config, work, env, mysql):
    client = [mysql, f"--defaults-file={config}", "--batch", "--skip-column-names",
              "--connect-timeout=2", SCHEMA]
    for sql in (b"UPDATE tracks SET bpm=bpm WHERE 1=0;",
                b"INSERT INTO tags(name,type) SELECT 'No','GENRE' WHERE 1=0;",
                b"DELETE FROM tracks WHERE 1=0;"):
        result = subprocess.run(client, cwd=work, env=env, input=sql, capture_output=True, timeout=5)
        require(result.returncode != 0 and b"ERROR 1142" in result.stderr)
    result = subprocess.run(client, cwd=work, env=env, check=True, capture_output=True, timeout=5,
                            input=b"SELECT CURRENT_USER(), COUNT(*) FROM tracks;"
                                  b"SELECT id FROM storage_mutations LIMIT 50 FOR UPDATE;")
    require(result.stdout.strip() == b"media_locker@127.0.0.1\t2")


def verify_account(work, env, port, password, mysql):
    require(re.fullmatch("[0-9a-f]{48}", password))
    config = work / "reader.cnf"
    with config.open("x", encoding="ascii") as stream:
        stream.write(f"[client]\nprotocol=tcp\nhost=127.0.0.1\nport={port}\n"
                     f"user={USER}\npassword={password}\n")
    check_reader(config, work, env, mysql)


def linux_db(password):
    sock = "/run/mysqld/mysqld.sock"
    init = ["/usr/sbin/mysqld", "--no-defaults", "--datadir=/var/lib/mysql",
            "--innodb-buffer-pool-size=64M", "--innodb-redo-log-capacity=16M", "--skip-log-bin"]
    subprocess.run(init + ["--initialize-insecure"], env=ENV, stdin=subprocess.DEVNULL,
                   capture_output=True, check=True, timeout=85)
    opts = ["--socket=" + sock, "--pid-file=/run/mysqld/mysqld.pid", "--bind-address=127.0.0.1",
            "--port=19306", "--mysqlx=0", "--event-scheduler=DISABLED", "--skip-replica-start",
            "--skip-name-resolve", "--local-infile=0", "--secure-file-priv=NULL", "--max-connections=12"]
    client = ["/usr/bin/mysql", "--no-defaults", "--protocol=socket", "--socket=" + sock, "--user=root",
              "--batch", "--skip-column-names", "--default-character-set=utf8mb4", "--connect-timeout=2"]
    proc = subprocess.Popen(init + opts, env=ENV, stdin=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    try:
        end = time.monotonic() + 45
        while proc.poll() is None and time.monotonic() < end:
            r = subprocess.run(client, input=b"SELECT @@datadir,@@port,CURRENT_USER(),@@version;",
                               env=ENV, timeout=5, capture_output=True)
            if r.returncode == 0:
                require(re.fullmatch(rb"/var/lib/mysql/\t19306\troot@localhost\t8\.0\.[^\s]+", r.stdout.strip()))
                break
            time.sleep(.25)
        else:
            raise RuntimeError("DB unavailable")
        dump = (DEST / "database.sql").read_bytes()
        query = load(client, WORK, ENV, dump, password)
        verify_account(WORK, ENV, DB, password, "/usr/bin/mysql")
        # Supervisor requests the final census only after checking the app result and cgroup.
        done = []
        signal.signal(signal.SIGUSR1, lambda *_: done.append(True))
        print("SYNTHETIC_DB_READY_52_8", flush=True)
        end = time.monotonic() + 185
        while not done and proc.poll() is None and time.monotonic() < end:
            time.sleep(.25)
        require(done == [True] and proc.poll() is None)
        inspect_rows(dump, query)
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=18)
        require(proc.returncode == 0)


def mounts(role, text):
    required = {"/work": "/work-" + role, "/tmp": "/tmp-" + role, "/var/tmp": "/vartmp-" + role}
    if role == "db":
        required.update({"/var/lib/mysql": "/mysql", "/run/mysqld": "/mysql-run"})
    found = set()
    devices = set()
    for line in text.splitlines():
        left, right = line.split(" - ", 1)
        parts = left.split()
        name = parts[4]
        if name in required:
            require(name not in found and parts[3] == required[name] and right.startswith("ext4 ")
                    and {"rw", "nosuid", "nodev", "noexec"} <= set(parts[5].split(",")))
            devices.add(parts[2])
            found.add(name)
        else:
            require(not any(name.startswith(p + "/") for p in required))
    require(len(devices) == 1 and set(required) == found)
    return found


def allowed(role, seal):
    require(role in ("db", "app"))
    expected = {"database.sql"} if role == "db" else set(seal.FILES) - {"database.sql", "b2-daily.zip"}
    paths = {DEST / name for name in expected}
    if role == "app":
        paths.add(DEST / "private/.continuity-owner")
    tree = set(paths)
    for path in paths:
        tree.update(parent for parent in path.parents if DEST in parent.parents)
    require(set(DEST.rglob("*")) == tree)
    for path in paths:
        require(path.resolve(strict=True) == path)
        if path.name == ".continuity-owner":
            require(path.read_bytes() == MARKER)
        else:
            size, digest = seal.FILES[path.relative_to(DEST).as_posix()]
            seal.regular(path, size)
            require(seal.sha(path) == digest)
    return paths


def readonly(path):
    info = path.lstat()
    require(path.resolve(strict=True) == path and info.st_uid == 0 and stat.S_ISREG(info.st_mode)
            and info.st_nlink == 1 and not info.st_mode & 0o022 and os.statvfs(path).f_flag & os.ST_RDONLY)


def require_loopback():
    # ProcSubset=pid retains the calling process's network view. Never require
    # AF_NETLINK or a global /proc/net mount to enumerate interfaces.
    rows = Path("/proc/self/net/dev").read_text(encoding="ascii").splitlines()
    require(len(rows) == 3 and rows[0].startswith("Inter-|") and rows[1].lstrip().startswith("face |"))
    require(re.fullmatch(r"[ \t]*lo:(?:[ \t]+[0-9]+){16}[ \t]*", rows[2]))


def main():
    import hashlib
    require(sys.platform == "linux" and sys.version_info[:2] == (3, 12) and sys.flags.isolated
            and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize
            and len(sys.argv) == 2 and sys.argv[0] == "/opt/lab/db_smoke.py" and sys.argv[1] in ("db", "app")
            and 61184 <= os.getuid() == os.geteuid() <= 65519)
    role = sys.argv[1]
    os.umask(0o077)
    status = dict(row.split(":", 1) for row in Path("/proc/self/status").read_text().splitlines())
    require(int(status["NoNewPrivs"]) == 1 and int(status["Seccomp"]) == 2
            and all(int(status[k], 16) == 0 for k in ("CapEff", "CapBnd", "CapInh", "CapPrm", "CapAmb")))
    require_loopback()
    require(not any(p.exists() or p.is_symlink() for p in map(
        Path, ("/srv/atstudio", "/etc/atstudio", "/opt/atstudio", "/var/lib/atstudio-backup",
               "/root/.ssh", "/run/docker.sock", "/run/dbus/system_bus_socket"))))
    for name in mounts(role, Path("/proc/self/mountinfo").read_text()):
        path = Path(name)
        fs = os.statvfs(path)
        require(path.resolve() == path and not any(path.iterdir())
                and 512 * 1024**2 <= fs.f_bavail * fs.f_frsize <= fs.f_blocks * fs.f_frsize <= 2 * 1024**3)
        if name not in ("/tmp", "/var/tmp"):
            require(path.stat().st_uid == os.getuid() and stat.S_IMODE(path.stat().st_mode) == 0o700)
    pw = Path("/input/password")
    for path in (pw, LAB / "db_smoke.py", LAB / "seal.py"):
        readonly(path)
    require(hashlib.sha256((LAB / "seal.py").read_bytes()).hexdigest() == SEAL)
    sys.path.insert(0, str(LAB))
    import seal
    require(Path(seal.__file__) == LAB / "seal.py")
    password = pw.read_bytes().decode("ascii")
    require(re.fullmatch("[0-9a-f]{48}", password))
    for path in allowed(role, seal):
        readonly(path)
    os.chdir(WORK)
    if role == "db":
        linux_db(password)
    else:
        require(not any(Path("/var/lib/mysql").iterdir()) and not Path("/run/mysqld/mysqld.sock").exists())
        readonly(LAB / "FixtureSockets.class")
        require(seal.sha(LAB / "FixtureSockets.class") == GUARD)
        boot(WORK, ENV, DEST, DB, password, WEB, "/usr/bin/java", LAB)
    allowed(role, seal)
    print("SYNTHETIC_DB_STOPPED_52_8" if role == "db" else "SYNTHETIC_B2_AUDIO_200_206_416")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("HOLD")
        raise SystemExit(2)
