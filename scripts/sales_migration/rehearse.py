"""Only for frozen local rehearsals. No server discovery or live credentials."""
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MYSQL = Path("C:/Program Files/MySQL/MySQL Server 8.0/bin")
DDL = [ROOT / "src/main/resources/schema.sql"] + [
    ROOT / "src/salesCandidate/resources" / name
    for name in ("sales-order-evidence.sql", "sales-license-evidence.sql", "sales-refund.sql")]


def hashed(password, root):
    jars = Path.home() / ".gradle/caches/modules-2/files-2.1"
    cp = os.pathsep.join(str(sorted((jars / dep).glob("*/*/*.jar"))[-1]) for dep in
                         ("org.springframework.security/spring-security-crypto", "commons-logging/commons-logging"))
    src = root / "Password.java"
    src.write_text("""import org.springframework.security.crypto.bcrypt.BCrypt;
class Password { public static void main(String[] args) throws Exception {
 System.out.print(BCrypt.hashpw(new String(System.in.readAllBytes()), BCrypt.gensalt()));
}}""")
    return subprocess.check_output(["java", "-cp", cp, str(src)], input=password.encode()).decode()


@contextmanager
def isolated():
    with tempfile.TemporaryDirectory(prefix="ats11b-") as folder:
        root = Path(folder).resolve()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = str(s.getsockname()[1])
        secret = secrets.token_hex(20)
        base = [str(MYSQL / "mysqld.exe"), "--no-defaults", "--no-monitor", "--datadir=" + str(root / "data"),
                "--secure-file-priv=NULL", "--innodb-buffer-pool-size=64M", "--skip-log-bin",
                "--log-error=" + str(root / "server.log")]
        subprocess.run(base + ["--initialize-insecure"], check=True, timeout=90)
        init = root / "init.sql"
        init.write_text(f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{secret}';\n")
        env = dict(MYSQL_TEST_LOGIN_FILE=str(root / "empty.cnf"), MYSQL_PWD=secret,
                   **{k: os.environ[k] for k in ("SystemRoot","TEMP","TMP")})
        server = subprocess.Popen(base + ["--port="+port, "--bind-address=127.0.0.1",
                                          "--mysqlx=OFF", "--event-scheduler=OFF", "--init-file="+str(init)])

        verified = False

        def sql(statement):
            if server.poll() is not None:
                raise RuntimeError("isolated mysqld stopped")
            result = subprocess.run([str(MYSQL / "mysql.exe"), "--no-defaults", "--protocol=TCP",
                                     "-h127.0.0.1", "-P"+port, "-uroot", "-BN", "--default-character-set=utf8mb4",
                                     "--skip-reconnect", "--local-infile=0"], input=statement.encode(),
                                    capture_output=True, timeout=30, env=env)
            if result.returncode:
                import re
                code = re.search(rb"ERROR [0-9]+",result.stderr)
                raise RuntimeError(code.group().decode() if code else "local SQL error")
            return result.stdout.decode().replace("\r\n", "\n").rstrip("\n")
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("isolated mysqld failed to start")
                try:
                    actual = sql("SELECT @@datadir;")
                except RuntimeError:
                    time.sleep(.2)
                    continue
                if Path(actual.replace("\\\\", "\\")).resolve() != root / "data":
                    raise RuntimeError("datadir mismatch")
                verified = True
                break
            else:
                raise RuntimeError("local readiness timed out")
            init.unlink()
            yield sql, root, port
        finally:
            if server.poll() is None:
                try:
                    if verified:
                        sql("SHUTDOWN;")
                    else:
                        server.terminate()
                    server.wait(15)
                except (RuntimeError, subprocess.TimeoutExpired):
                    server.kill()
                    server.wait(10)

if __package__:
    from . import project as p
else:
    import project as p
FFMPEG = p.FFMPEG


def setup(sql, root, password):
    schema = [f.read_text(encoding="utf-8-sig") for f in DDL]
    for name, assets in [(p.SOURCE, schema[:1]),(p.TARGET,schema)]:
        sql(f"CREATE DATABASE {name}; USE {name};\n"+"\n".join(assets))
    sql(f"""CREATE DATABASE {p.CONTROL};
      CREATE TABLE {p.CONTROL}.launch(id INT PRIMARY KEY CHECK(id=1),release_id VARCHAR(64) NOT NULL,
        digest CHAR(64) NOT NULL,server_uuid VARCHAR(36) NOT NULL) ENGINE=InnoDB;""")
    seed = (ROOT/"src/main/resources/seed.sql").read_text()
    sql(f"""USE {p.SOURCE};
      {seed}
      UPDATE b2_trial_control SET closed_at=NOW(),erasure_head=REPEAT('a',64);
      INSERT INTO users(id,nickname,email,password,is_verified,role,refresh_token)
        VALUES(1,'admin','admin@example.invalid','{password}',1,'ADMIN','retired');
      INSERT INTO email_verification_tokens(user_id,token,expires_at) VALUES(1,'retired',NOW());
      INSERT INTO tracks(title,bpm,tonality,audio_file,stream_audio_file,stream_required,audio_generation,user_id,is_active,play_count,download_count,like_count,thumbnail)
        VALUES('Demo',100,'C','tracks/audio/source.wav','tracks/audio/stream.mp3',1,2,1,1,77,88,55,'tracks/thumbnail/demo.jpg');
      INSERT INTO tags(name,type) VALUES('test','GENRE');
      INSERT INTO track_tags(track_id,tag_id) VALUES(1,1);
      INSERT INTO likes(user_id,track_id) VALUES(1,1);
      INSERT INTO albums(title,created_by,like_count) VALUES('Album',1,17);
      INSERT INTO album_tracks VALUES(1,1,1);
      INSERT INTO album_likes(user_id,album_id) VALUES(1,1);
      INSERT INTO notices(user_id,title,content) VALUES(1,'test','local');
      INSERT INTO notice_attachments(notice_id,original_name,file_path,file_size) VALUES(1,'a.txt','notices/attachments/a.txt',5);""")
    audio = root/"source/public/tracks/audio"
    audio.mkdir(parents=True)
    art = root/"source/public/tracks/thumbnail"
    art.mkdir()
    docs = root/"source/private/notices/attachments"
    docs.mkdir(parents=True)
    (docs/"a.txt").write_bytes(b"demo!")
    def ff(*args):
        subprocess.run([str(FFMPEG), "-nostdin", "-v", "error", "-xerror", *args],
                       cwd=root, timeout=15, check=True)
    ff("-f","lavfi","-i","sine=frequency=440:duration=2","-c:a","pcm_s16le",audio/"source.wav")
    ff("-i",audio/"source.wav","-c:a","libmp3lame","-b:a","128k",audio/"stream.mp3")
    ff("-f","lavfi","-i","color=c=green:s=8x8","-frames:v","1",art/"demo.jpg")
    sql(f"UPDATE {p.SOURCE}.tracks SET duration=2 WHERE id=1")
    files = p.manifest(sql, root/"source")
    names = p.inventory(sql,p.SOURCE)
    return dict(source=p.contents(sql,p.SOURCE,names),schema=p.fingerprint(sql,p.SOURCE,names),
                target_schema=p.fingerprint(sql,p.TARGET,p.inventory(sql,p.TARGET)), files=files,
                recordings={"1":("2",files["public/tracks/audio/source.wav"][1],"ZZAAA2600001")},
                control_schema=p.fingerprint(sql,p.CONTROL,["launch"]), generators=p.generators(sql,p.SOURCE),
                instance=sql("SELECT @@server_uuid"),linked=["1"],listen_only=[],admins=["1"],active=["1"],retired=True,reconciled=True,head="a"*64)


@contextmanager
def fixture():
    with isolated() as (sql, root, port):
        login = "At!" + secrets.token_hex(8)
        password = hashed(login,root)
        proof = setup(sql, root, password)
        p.transfer(sql, root, proof)
        token = secrets.token_hex(20)
        sql(f"""USE {p.TARGET};
          INSERT INTO users(id,nickname,email,password,is_verified,role) VALUES(2,'member','user@example.invalid','{password}',1,'USER');
          CREATE USER 'ats11b'@'127.0.0.1' IDENTIFIED BY '{token}';
          GRANT SELECT,INSERT,UPDATE,DELETE ON {p.TARGET}.* TO 'ats11b'@'127.0.0.1';
          GRANT SELECT ON {p.CONTROL}.launch TO 'ats11b'@'127.0.0.1';""")
        yield dict(PORT=port, USER="ats11b", PASSWORD=token, RECEIPT=str(root/"receipt"),
                   PUBLIC=str(root/"public"), PRIVATE=str(root/"private"), LOGIN=login,
                   sql=lambda statement: sql(f"USE {p.TARGET};\n"+statement))


if __name__ == "__main__":
    with fixture() as env:
        print("projected plans, tracks, users",env["sql"]("SELECT (SELECT COUNT(*) FROM subscriptions),(SELECT COUNT(*) FROM tracks),(SELECT COUNT(*) FROM users);"))
