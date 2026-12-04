"""Offline WI-20261204-ATS-002 rehearsal. Takes no repository, credentials or server address."""
import contextlib
import hashlib
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
import secrets
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/deployment/backup"))
from online_restore import compare_sql
from full_restore_prep import plan as candidate

JAR = ROOT / "build/libs/ATStudio-0.0.1-SNAPSHOT.jar"
JAR_SHA = "199465b5b8f6cdb9a61e43916a305ff7a21941dcc9dfd74a04f2ec6370a83033"
TOOLS = ROOT / "build/WI-20261204-ATS-002-tools"
RESTIC = TOOLS / "restic_0.19.1_windows_amd64.exe"
RESTIC_SHA = "b0dd1fd21eea5d8fe1325f55f7118213c21f36de8a261e04c0624a5ab9fd7830"
MYSQL = Path(os.environ["ProgramFiles"]) / "MySQL/MySQL Server 8.0/bin"
JAVA = Path(os.environ["ProgramFiles"]) / "Java/jdk-17/bin/java.exe"
FFMPEG = (Path(os.environ["LOCALAPPDATA"]) / "ATStudio/tools/ffmpeg-128k-20260909/unpacked"
          / "ffmpeg-9.0.1-essentials_build/bin/ffmpeg.exe")
SCHEMA = "atstudio_restore"
TITLE = "Restore rehearsal tone"
TAG = "Fixture instrument"
MP3 = "tracks/audio/fixture.mp3"
ORIGINAL = "tracks/audio/original.wav"
COVER = "tracks/thumbnail/fixture.png"
ATTACHMENT = "notices/fixture-note.txt"


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(path):
    with path.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def env_for(work):
    system = os.environ["SystemRoot"]
    return dict(SystemRoot=system, WINDIR=system, COMSPEC=str(Path(system) / "System32/cmd.exe"),
                PATH=str(Path(system) / "System32"), TEMP=str(work), TMP=str(work),
                USERPROFILE=str(work), HOME=str(work), APPDATA=str(work), LOCALAPPDATA=str(work),
                MYSQL_TEST_LOGIN_FILE=str(work / "no-login-file"), NO_PROXY="127.0.0.1,localhost")


def run(args, work, env, data=None, timeout=90):
    completed = subprocess.run(args, cwd=work, env=env, input=data, capture_output=True, timeout=timeout)
    if completed.returncode:
        # Only report program and error number. Output or argv may contain fixture credentials.
        raise RuntimeError(f"{Path(args[0]).name} exited {completed.returncode}")
    return completed.stdout


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)


@contextlib.contextmanager
def database(work, label, env):
    home = work / label
    home.mkdir()
    data = home / "data"
    port = free_port()
    password = secrets.token_hex(24)
    options = [MYSQL/"mysqld.exe", "--no-defaults", "--no-monitor", f"--basedir={MYSQL.parent}", f"--datadir={data}",
               "--console", "--innodb-buffer-pool-size=64M", "--innodb-redo-log-capacity=16M",
               "--skip-log-bin", "--event-scheduler=DISABLED", "--local-infile=OFF", "--mysqlx=OFF",
               "--secure-file-priv=NULL", "--skip-name-resolve", "--bind-address=127.0.0.1"]
    run([*options, "--initialize-insecure"], home, env)
    init = home / "init.sql"
    init.write_text(f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{password}';\n"
                    f"CREATE USER 'fixture_dba'@'127.0.0.1' IDENTIFIED BY '{password}';\n"
                    "GRANT ALL ON *.* TO 'fixture_dba'@'127.0.0.1' WITH GRANT OPTION;\n", encoding="ascii")
    ini = home / "client.cnf"
    ini.write_text(f"[client]\nprotocol=tcp\nhost=127.0.0.1\nport={port}\nuser=fixture_dba\npassword={password}\n",
                   encoding="ascii")
    with (home/"mysqld.log").open("wb") as log:
        proc = subprocess.Popen([*options, f"--port={port}", f"--init-file={init}"],
                                cwd=home, env=env, stdout=log, stderr=subprocess.STDOUT)
        client = [MYSQL/"mysql.exe", f"--defaults-file={ini}", "--batch", "--skip-column-names",
                  "--default-character-set=utf8mb4", "--connect-timeout=2"]
        ready = False
        try:
            for _ in range(80):
                require(proc.poll() is None, f"{label} database exited")
                result = subprocess.run([*client, "-e", "SELECT @@datadir"], cwd=home, env=env,
                                        capture_output=True, timeout=5)
                if result.returncode == 0:
                    require(Path(result.stdout.decode().strip()).resolve() == data.resolve(), "DB target mismatch")
                    ready = True
                    break
                time.sleep(.25)
            require(ready, f"{label} database unavailable")
            init.unlink()
            yield client, port, ini
        finally:
            try:
                if ready and proc.poll() is None:
                    run([MYSQL/"mysqladmin.exe", f"--defaults-file={ini}", "shutdown"], home, env, timeout=20)
                    proc.wait(timeout=15)
            finally:
                stop(proc)


def dump(ini, work, env):
    return run([MYSQL/"mysqldump.exe", f"--defaults-file={ini}", "--single-transaction", "--quick", "--hex-blob",
                "--routines", "--events", "--triggers", "--set-gtid-purged=OFF", "--no-tablespaces",
                "--skip-extended-insert", "--skip-add-drop-table", "--tz-utc", "--default-character-set=utf8mb4",
                "--databases", SCHEMA], work, env)


def build_fixture(source, work, env, baseline):
    public = source / "public"
    orig = public / ORIGINAL
    stream, image = public / MP3, public / COVER
    for path in (orig, stream, image):
        path.parent.mkdir(parents=True, exist_ok=True)
    run([FFMPEG, "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-c:a", "pcm_s16le", orig],
        work, env)
    run([FFMPEG, "-v", "error", "-i", orig, "-c:a", "libmp3lame", "-b:a", "128k", stream], work, env)
    run([FFMPEG, "-v", "error", "-f", "lavfi", "-i", "color=c=green:s=8x8",
         "-frames:v", "1", "-threads", "1", image], work, env)
    attachment = source/"private"/ATTACHMENT
    attachment.parent.mkdir(parents=True)
    attachment.write_bytes(b"synthetic notice attachment\n")
    shutil.copyfile(JAR, source/"app.jar")
    seed = f"""
INSERT INTO users(id,email,nickname,role) VALUES(1,'fixture@example.invalid','Fixture Artist','ADMIN');
INSERT INTO tracks(id,title,bpm,tonality,user_id,audio_file,stream_audio_file,stream_required,is_active,thumbnail,duration)
VALUES (1,'{TITLE}',100,'D',1,'{ORIGINAL}','{MP3}',1,1,'{COVER}',2),
       (2,'Unlisted fixture',90,'C',1,'{ORIGINAL}','{MP3}',1,1,'{COVER}',2);
INSERT INTO tags(id,name,type) VALUES(1,'{TAG}','INSTRUMENT');
INSERT INTO track_tags(track_id,tag_id) VALUES (1,1);
INSERT INTO notices(id,user_id,title,content) VALUES(1,1,'Fixture notice','Fixture text');
INSERT INTO notice_attachments(id,notice_id,original_name,file_path,file_size)
VALUES(1,1,'fixture-note.txt','{ATTACHMENT}',{attachment.stat().st_size});
INSERT INTO site_settings(setting_key,setting_value) VALUES('listening.catalog.v1','{{"revision":1,"trackIds":[1]}}');
"""
    with database(work, "source-db", env) as (client, _, ini):
        run(client, work, env, f"CREATE DATABASE {SCHEMA} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;".encode())
        run([*client, SCHEMA], work, env, baseline)
        run([*client, SCHEMA], work, env, seed.encode())
        (source/"database.sql").write_bytes(dump(ini, work, env))
    return {p.relative_to(source).as_posix(): sha(p) for p in source.rglob("*") if p.is_file()}


def http(port, route, headers=None):
    with contextlib.closing(HTTPConnection("127.0.0.1", port, timeout=4)) as conn:
        conn.request("GET", route, headers=headers or {})
        response = conn.getresponse()
        return response.status, dict((k.lower(), v) for k,v in response.getheaders()), response.read()


def validate_http(port, restored):
    status, _, raw = http(port, "/api/tracks")
    require(status == 200, f"catalog HTTP {status}")
    catalog = json.loads(raw)["dataList"]
    require([t["id"] for t in catalog] == [1], "catalog visibility")
    status, _, body = http(port, "/api/tracks/1")
    track = json.loads(body)["data"]
    require(status == 200 and track["title"] == TITLE and track["artistName"] == "Fixture Artist"
            and [(t["name"],t["type"]) for t in track["tags"]] == [(TAG,"INSTRUMENT")], "track/tag mismatch")
    require(http(port, "/api/tracks/2/stream")[0] == 404, "unlisted track exposure")
    require(http(port, "/uploads/"+ORIGINAL)[0] in (401,403,404), "direct original exposure")
    require(http(port, "/uploads/"+ATTACHMENT)[0] in (401,403,404), "direct attachment exposure")
    status, _, body = http(port, "/uploads/" + COVER)
    require(status == 200 and body == (restored/"public"/COVER).read_bytes(), "cover mismatch")
    stream = (restored/"public"/MP3).read_bytes()
    for begin in (0, len(stream)//2, len(stream)-256):
        end = begin + 255
        status, headers, body = http(port, "/api/tracks/1/stream", {"Range": f"bytes={begin}-{end}"})
        require(status == 206 and headers.get("content-range") == f"bytes {begin}-{end}/{len(stream)}"
                and body == stream[begin:end+1], "stream range mismatch")


def boot_check(restored, client, db_port, tables, work, env):
    app_port = free_port()
    app_password, properties = candidate.fresh_clone_credentials()
    props_path = work/"clone.properties"
    props_path.write_bytes(properties)
    setup = [f"CREATE USER 'atsrestoreapp'@'127.0.0.1' IDENTIFIED BY '{app_password}';", *candidate.grants(SCHEMA,tables)]
    run(client,work,env,"\n".join(setup).encode())
    app_ini = work/"app-client.cnf"
    app_ini.write_text(f"[client]\nprotocol=tcp\nhost=127.0.0.1\nport={db_port}\nuser=atsrestoreapp\npassword={app_password}\n",
                       encoding="ascii")
    app_db = [MYSQL/"mysql.exe", f"--defaults-file={app_ini}", "--batch", "--skip-column-names", SCHEMA]
    require(run([*app_db,"-e","SELECT CURRENT_USER()"],work,env).strip() == b"atsrestoreapp@127.0.0.1",
            "clone account identity")
    denied = subprocess.run([*app_db, "-e", "UPDATE tracks SET bpm=bpm WHERE 1=0"], cwd=work, env=env,
                            capture_output=True,timeout=15)
    require(denied.returncode != 0 and b"ERROR 1142" in denied.stderr, "clone write privilege")
    trial = "a" * 32
    unit = candidate.units(trial,SCHEMA)[f"atsrestore{trial}-app.service"]
    launches = [line.removeprefix("ExecStart=") for line in unit.splitlines() if line.startswith("ExecStart=")]
    require(len(launches) == 1,"candidate Java launch")
    linux_args = shlex.split(launches[0])
    opts = linux_args[linux_args.index("/usr/bin/java")+1:]
    replacement = {
        "/lab/app.jar": str(restored/"app.jar"),
        "--server.port=19480": f"--server.port={app_port}",
        "--spring.config.location=classpath:/application.yml,file:/lab/clone.properties":
            "--spring.config.location=classpath:/application.yml," + props_path.as_uri(),
        f"--spring.datasource.url=jdbc:mysql://127.0.0.1:19306/{SCHEMA}?serverTimezone=Asia/Seoul":
            f"--spring.datasource.url=jdbc:mysql://127.0.0.1:{db_port}/{SCHEMA}?serverTimezone=Asia/Seoul",
        "--app.storage.public-path=/lab/public": f"--app.storage.public-path={restored/'public'}",
        "--app.storage.private-path=/lab/private": f"--app.storage.private-path={restored/'private'}",
    }
    require(all(opts.count(key)==1 for key in replacement),"candidate Windows mapping mismatch")
    args = [JAVA,f"-Duser.home={work}",f"-Djava.io.tmpdir={work}",*[replacement.get(option,option) for option in opts]]
    # Windows has no clone network namespace. Override provider defaults to closed loopback endpoints as well.
    deny = "http://127.0.0.1:1"
    app_env = dict(env, TOSS_CANCEL_URL=deny+"/cancel/{paymentKey}", TOSS_BILLING_ISSUE_URL=deny+"/issue",
                   TOSS_BILLING_CHARGE_URL=deny+"/charge/{billingKey}", TOSS_BILLING_DELETE_URL=deny+"/delete/{billingKey}",
                   TOSS_PAYMENT_LOOKUP_BY_ORDER_ID_URL=deny+"/lookup/{orderId}")
    log_path = work / "fixture-app.log"
    with log_path.open("wb") as log:
        proc = subprocess.Popen(args, cwd=work, env=app_env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    diagnostic = [line[:350] for line in log_path.read_text("utf-8",errors="replace").splitlines()
                                  if "Caused by:" in line or "Description:" in line][-3:]
                    raise RuntimeError(f"fixture application exited: {diagnostic}")
                try:
                    if http(app_port, "/api/tracks")[0] == 200:
                        break
                except (OSError, HTTPException):
                    pass
                time.sleep(.5)
            validate_http(app_port,restored)
        finally:
            stop(proc)


def verify_tree(root, expected):
    actual = {p.relative_to(root).as_posix(): sha(p) for p in root.rglob("*") if p.is_file()}
    require(actual == expected, "restored manifest mismatch")


def main():
    require(os.name == "nt" and sha(JAR) == JAR_SHA and sha(RESTIC) == RESTIC_SHA, "fixture tool pin mismatch")
    with zipfile.ZipFile(JAR) as archive:
        schema = archive.read("BOOT-INF/classes/schema.sql")
    with tempfile.TemporaryDirectory(prefix="ats-synth-restore-") as folder:
        work = Path(folder)
        env = env_for(work)
        source = work/"source"
        source.mkdir()
        expected = build_fixture(source, work, env, schema)
        print("SOURCE_DB_STOPPED", flush=True)
        key = work/"restic-secret"
        key.write_text(secrets.token_hex(32), encoding="ascii")
        cmd = [RESTIC, "--repo", str(work/"local-fixture-repository"), "--password-file", key, "--no-cache"]
        run([*cmd,"init"], work, env)
        raw = run([*cmd,"backup","--json","."],source,env)
        snap = next(json.loads(line)["snapshot_id"] for line in raw.splitlines()
                    if json.loads(line).get("message_type") == "summary")
        dest = work/"recovered"
        run([*cmd,"restore",snap,"--target",dest,"--verify"],work,env)
        verify_tree(dest,expected)
        for media in (dest/"public"/COVER,dest/"public"/MP3,dest/"public"/ORIGINAL):
            run([FFMPEG,"-v","error","-xerror","-i",media,"-f","null","-"],work,env)
        print("RESTIC_FIXTURE_CONTENT_VERIFIED",flush=True)
        dump_bytes = (dest/"database.sql").read_bytes()
        with database(work, "restored-db", env) as (client, port, ini):
            run(client,work,env,dump_bytes)
            tables = sorted(run([*client,SCHEMA,"-e","SHOW TABLES"],work,env).decode().splitlines())
            proof = compare_sql(dump_bytes,dump(ini,work,env),SCHEMA,tables)
            boot_check(dest,client,port,tables,work,env)
            stats = {"tables":len(tables),"fixture_rows":sum(proof["rows"].values()),"members":len(expected),
                     "restored_bytes":sum(p.stat().st_size for p in dest.rglob("*") if p.is_file()),
                     "dump_bytes":len(dump_bytes),"ranges_verified":3,"media_and_db_verified":True}
        cover = dest/"public"/COVER
        for action in ("corrupt", "missing"):
            if action == "corrupt":
                cover.write_bytes(b"damaged synthetic fixture")
            else:
                cover.unlink()
            try:
                verify_tree(dest,expected)
            except RuntimeError as exc:
                require(str(exc) == "restored manifest mismatch","unexpected negative result")
            else:
                raise RuntimeError("invalid fixture accepted")
    print("SYNTHETIC_FIXTURE_PASS", json.dumps(stats,sort_keys=True), "CLEANUP_VERIFIED",flush=True)


if __name__ == "__main__":
    main()
