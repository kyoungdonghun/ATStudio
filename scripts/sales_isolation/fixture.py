"""WI039/042. Offline, disposable, single-host rehearsal. No external DB address inputs."""
from contextlib import contextmanager
from hashlib import sha256
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile

ROOT = Path(__file__).resolve().parent
JAR = ROOT/"bundle/app.jar"
JAR_PIN = "18fb4c035b5cf13a6eaadca7adf6308e29fe5372cadb99f178d4e7a0f062c98d"
RELEASE = "ats-local-11c-20261220"
MODE = "RESTRICTED "+RELEASE
NGINX = ROOT/"restricted/nginx.conf"
SCHEMA = ROOT/"schema"
SQL = ("schema.sql", "sales-order-evidence.sql", "sales-license-evidence.sql", "sales-refund.sql")


def check(valid):
    if not valid:
        raise RuntimeError("isolation check failed")


def run(argv, folder, data=None, timeout=30):
    return subprocess.run(argv, cwd=folder, input=data, capture_output=True,
                          timeout=timeout, check=True).stdout


def bcrypt(java, jar, root, login):
    check(sha256(jar.read_bytes()).hexdigest()==JAR_PIN)
    with zipfile.ZipFile(jar) as archive:
        for lib in ["spring-security-crypto-7.0.7.jar", "commons-logging-1.3.6.jar"]:
            (root/lib).write_bytes(archive.read("BOOT-INF/lib/"+lib))
    code = root/"Hash.java"
    code.write_text("""import org.springframework.security.crypto.bcrypt.BCrypt;
class Hash { public static void main(String[] args) throws Exception {
 System.out.print(BCrypt.hashpw(new String(System.in.readAllBytes()), BCrypt.gensalt()));
}}""")
    result = run([java,"-cp",str(root/"*"),code], root,login.encode()).decode()
    check(re.fullmatch(r"\$2[aby]\$[0-9]{2}\$[./A-Za-z0-9]{53}",result))
    return result


@contextmanager
def managed(args, work, extra=None, *, expected_exit=(0,)):
    child = subprocess.Popen(args, env={**os.environ, **(extra or {})}, cwd=work,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        yield child
        # Even a zero exit before the requested shutdown is an unexpected stop.
        check(child.poll() is None)
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                status = child.wait(20)
            except subprocess.TimeoutExpired:
                # These are foreground, single-process services. Do not kill
                # any unrelated process group if the leader raced with exit.
                child.kill()
                child.wait(5)
                raise
            check(status in expected_exit)


def check_proxy(root):
    for conf in (ROOT/"bundle/nginx.conf", NGINX):
        args=["/usr/sbin/nginx","-e","stderr","-p",str(root)+"/","-c",str(conf),
              "-g","daemon off; master_process off;"]
        probe = subprocess.run(args+["-t"], cwd=root, stdin=subprocess.DEVNULL,
                               capture_output=True, check=True, timeout=15)
        check(not re.search(rb"\[(?:emerg|alert|crit|error|warn)\]",probe.stderr+probe.stdout))
    return args  # only the RESTRICTED configuration may run


@contextmanager
def database():
    from preflight import database_root
    root = database_root()
    with socket.socket() as listener:
        listener.bind(("127.0.0.1",0))
        port=str(listener.getsockname()[1])
        check(int(port)>=1024 and int(port) not in (18083,18084))
    check(not (root/"data").exists())
    base=["/usr/sbin/mysqld","--no-defaults","--datadir="+str(root/"data"),
          "--socket="+str(root/"db.sock"),"--pid-file="+str(root/"mysql.pid"),
          "--tmpdir="+str(root),"--log-error="+str(root/"mysql.log"),"--secure-file-priv=NULL",
          "--skip-log-bin","--innodb-buffer-pool-size=64M","--mysqlx=OFF","--event-scheduler=OFF",
          "--bind-address=127.0.0.1","--port="+port,"--skip-name-resolve"]
    run(base+["--initialize-insecure"],root,timeout=120)
    password=secrets.token_hex(24)
    init=root/"init.sql"
    init.write_text(f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{password}';\n")
    settings=root/"private.cnf"
    settings.write_text(f"[client]\npassword={password}\n")
    with managed(base+["--init-file="+str(init)],root) as server:
        wait_listener(server,int(port))
        def sql(statement):
            check(server.poll() is None)
            output=run(["/usr/bin/mysql","--defaults-file="+str(settings),"--protocol=SOCKET",
                        "--socket="+str(root/"db.sock"),"-uroot","-BN","--skip-reconnect",
                        "--local-infile=0","--default-character-set=utf8mb4"],root,statement.encode())
            return output.decode().rstrip("\n")
        deadline = time.monotonic()+30
        while time.monotonic() < deadline:
            try:
                identity=sql("SELECT @@datadir,@@port,@@pid_file,@@version;")
            except subprocess.CalledProcessError:
                time.sleep(.15)
                continue
            folder, observed, pidfile, version=identity.split("\t")
            check(Path(folder)==root/"data" and observed==port and version.startswith("8.0.")
                  and Path(pidfile)==root/"mysql.pid" and int(Path(pidfile).read_text())==server.pid)
            break
        else:
            raise TimeoutError()
        init.unlink()
        yield sql, port, server


def setup(sql, root, password, p, schema_root):
    schema = [f.read_text(encoding="utf-8-sig") for f in (schema_root/name for name in SQL)]
    for name, assets in [(p.SOURCE, schema[:1]),(p.TARGET,schema)]:
        sql(f"CREATE DATABASE {name}; USE {name};\n"+"\n".join(assets))
    sql(f"""CREATE DATABASE {p.CONTROL};
      CREATE TABLE {p.CONTROL}.launch(id INT PRIMARY KEY CHECK(id=1),release_id VARCHAR(64) NOT NULL,
        digest CHAR(64) NOT NULL,server_uuid VARCHAR(36) NOT NULL) ENGINE=InnoDB;""")
    seed = (schema_root/"seed.sql").read_text(encoding="utf-8-sig")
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
        subprocess.run([str(p.FFMPEG), "-nostdin", "-v", "error", "-xerror", *args],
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


def provision(sql, root, password, p, schema, port):
    proof = setup(sql, root, password, p, schema)
    p.transfer(sql, root, proof)
    token = secrets.token_hex(20)
    sql(f"""USE {p.TARGET};
      INSERT INTO users(id,nickname,email,password,is_verified,role) VALUES(2,'member','user@example.invalid','{password}',1,'USER');
      CREATE USER 'ats11b'@'127.0.0.1' IDENTIFIED BY '{token}';
      GRANT SELECT,INSERT,UPDATE,DELETE ON {p.TARGET}.* TO 'ats11b'@'127.0.0.1';
      GRANT SELECT ON {p.CONTROL}.launch TO 'ats11b'@'127.0.0.1';""")
    return {"ATS_11B_PORT":port,"ATS_11B_USER":"ats11b","ATS_11B_PASSWORD":token,
            "ATS_11B_RECEIPT":str(root/"receipt"),"ATS_11B_PUBLIC":str(root/"public"),
            "ATS_11B_PRIVATE":str(root/"private")}


def listeners(proc):
    for family in ("tcp","tcp6"):
        lines=(proc/"net"/family).read_text().splitlines()
        check(lines and "local_address" in lines[0])
        for row in lines[1:]:
            fields=row.split()
            check(len(fields)>=10)
            if fields[3]=="0A":
                yield fields[1],f"socket:[{fields[9]}]"


def owned(process, port, proc=Path("/proc")):
    check(process.poll() is None)
    address = f"0100007F:{port:04X}"
    sockets = []
    for local,inode in listeners(proc):
        if local.endswith(address[8:]):
            check(local==address)
            sockets.append(inode)
    if not sockets:
        return False
    check(len(sockets)==1)
    for descriptor in (proc/str(process.pid)/"fd").iterdir():
        try:
            if os.readlink(descriptor)==sockets[0]:
                return process.poll() is None
        except FileNotFoundError:
            continue
    return False


def wait_listener(process, port):
    for _ in range(300):
        if owned(process,port):
            return
        time.sleep(.2)
    raise TimeoutError()


def smoke(root, login, processes, sql):
    def request(path, expected=200, data=None, headers=None, content_range=None):
        check(all(owned(child,port) for child,port in processes))
        conn=HTTPConnection("127.0.0.1",18084,timeout=10)
        try:
            fields = dict(headers or {})
            body = None
            if data is not None:
                fields.update({"Content-Type":"application/json","Origin":"http://127.0.0.1:18084"})
                body=json.dumps(data).encode()
            conn.request("POST" if data is not None else "GET",path,body,fields)
            response=conn.getresponse()
            check(response.status==expected and response.getheader("X-ATStudio-Sales-Mode")==MODE)
            if expected==206:
                check(content_range and response.getheader("Content-Range")==content_range
                      and response.getheader("Content-Type")=="audio/mpeg")
            payload=response.read(1048577)
            length=response.getheader("Content-Length")
            check(len(payload)<=1048576 and (length is None or int(length)==len(payload)))
            if expected==404:
                # Both pinned proxies disable server_tokens. A mislabeled
                # payload or the application fallback is not nginx denial.
                check(response.getheader("Content-Type")=="text/html"
                      and response.getheader("Content-Disposition") is None
                      and payload.splitlines()==[
                          b"<html>",b"<head><title>404 Not Found</title></head>",b"<body>",
                          b"<center><h1>404 Not Found</h1></center>",
                          b"<hr><center>nginx</center>",b"</body>",b"</html>"])
            return payload
        finally:
            conn.close()
    check(request("/login")== (root/"web/index.html").read_bytes())
    sales=json.loads(request("/api/utils/public-capabilities"))["data"]["sales"]
    check(sales["phase"]=="RESTRICTED" and sales["environment"]=="TEST" and sales["releaseId"]==RELEASE
          and all(sales[key] is False for key in ("signupEnabled","downloadsEnabled","checkoutEnabled")))
    stream=(root/"public/tracks/audio/stream.mp3").read_bytes()
    check(len(stream)>2048)
    for start in (0,len(stream)//2,len(stream)-16):
        end=start+15
        part=request("/api/tracks/1/stream",206,headers={"Range":f"bytes={start}-{end}"},
                     content_range=f"bytes {start}-{end}/{len(stream)}")
        check(part==stream[start:end+1])
    for user_id,role in ((2,"USER"),(1,"ADMIN")):
        data={"email":role.lower()+"@example.invalid","password":login}
        token=json.loads(request("/api/auth/login",data=data))["data"]["accessToken"]
        headers={"Authorization":"Bearer "+token}
        profile=json.loads(request("/api/users/me",headers=headers))["data"]
        check(profile["role"]==role and profile["id"]==user_id and profile["email"]==data["email"])
        session="SELECT id FROM ats11b_sales.users WHERE refresh_token IS NOT NULL ORDER BY id;"
        check(sql(session)==str(user_id))
        request("/api/tracks/1/download",404,headers=headers)
        request("/api/auth/logout",204,{},headers)
        check(sql(session)=="")


def rehearse(root,p):
    os.environ.update(HOME=str(root),MYSQL_TEST_LOGIN_FILE=str(root/"empty.cnf"),TMPDIR=str(root))
    login="At!"+secrets.token_hex(8)
    java="/usr/bin/java"
    password=bcrypt(java,JAR,root,login)
    shutil.copytree(ROOT/"bundle/web",root/"web")
    (root/"logs").mkdir()
    nginx=check_proxy(root)
    print("TEST proxy configuration validated",flush=True)
    with database() as (sql,port,server):
        env=provision(sql,root,password,p,SCHEMA,port)
        print("TEST projection validated",flush=True)
        check(owned(server,int(port)))
        cmd=[java,"-Xmx432m","-Djava.net.preferIPv4Stack=true","-Djava.io.tmpdir=/tmp",
             "-jar",str(JAR),"--restricted-local"]
        with managed(cmd,root,env,expected_exit=(0,143)) as app:
            wait_listener(app,18083)
            with managed(nginx,root) as proxy:
                wait_listener(proxy,18084)
                smoke(root,login,[(server,int(port)),(app,18083),(proxy,18084)],sql)
    check(not list(listeners(Path("/proc"))))


def interrupt(*_):
    raise SystemExit(130)


def main():
    if (sys.argv[1:]!=["--rehearse"] or sys.platform!="linux" or os.geteuid()==0
            or not sys.flags.isolated or not sys.dont_write_bytecode or Path.cwd()!=ROOT):
        print("HOLD private Linux archive only")
        return 2
    os.umask(0o077)
    marker=os.environ.get("ATS_C_TRIAL_MOUNT","")
    os.environ.clear()
    os.environ["ATS_C_TRIAL_MOUNT"]=marker
    os.environ.update(PATH="/usr/bin:/usr/sbin:/bin",HOME="/nonexistent",LANG="C.UTF-8",TZ="Asia/Seoul")
    signal.signal(signal.SIGTERM,interrupt)
    try:
        subprocess.run([sys.executable,"-I","-B",ROOT/"preflight.py"],check=True,timeout=90)
        sys.path.insert(0,str(ROOT))
        import project
        with tempfile.TemporaryDirectory(dir="/tmp",prefix="ats-") as folder:
            rehearse(Path(folder).resolve(),project)
    except Exception as exc:
        print("HOLD synthetic rehearsal", type(exc).__name__,getattr(exc,"errno",None),
              "lines",*(x.lineno for x in traceback.extract_tb(exc.__traceback__)))
        return 1
    print("TEST ONLY synthetic projection, proxy, member/admin, stream and download denial passed")
    return 0


if __name__=="__main__":
    sys.exit(main())
