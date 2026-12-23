"""Disposable loopback friends-pilot target for the local mixed audio rehearsal."""
import contextlib
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
import secrets
import struct
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/validation/synthetic-full-restore"))
import windows_roundtrip as lab

SCHEMA = "ats_audio_rehearsal"
TITLE = "Rehearsal tone"
PASSWORD_HELPER = ROOT / ("scripts/reconstruction/retained-20261026/files/build/"
                          "WI20261023-005-account-fixture/FixturePasswords.java")


def media(work, env):
    audio = work / "public" / "tracks" / "audio"
    audio.mkdir(parents=True)
    (work / "private").mkdir()
    original, stream = audio / "rehearsal.wav", audio / "rehearsal.mp3"
    lab.run([lab.FFMPEG, "-nostdin", "-v", "error", "-f", "lavfi", "-i",
             "sine=frequency=440:sample_rate=44100:duration=64", "-ac", "2",
             "-c:a", "pcm_s16le", original], work, env)
    lab.run([lab.FFMPEG, "-nostdin", "-v", "error", "-i", original, "-c:a", "libmp3lame",
             "-b:a", "128k", stream], work, env)
    return original, stream


def seed(work, env, client, properties):
    creds = [secrets.token_urlsafe(20) for _ in range(2)]
    with zipfile.ZipFile(lab.JAR) as archive:
        baseline = archive.read("BOOT-INF/classes/schema.sql")
        libs = work / "libs"
        libs.mkdir()
        for member in archive.namelist():
            if member.startswith(("BOOT-INF/lib/spring-security-crypto-", "BOOT-INF/lib/commons-logging-")):
                (libs / Path(member).name).write_bytes(archive.read(member))
    cp = os.pathsep.join(str(jar) for jar in libs.glob("*.jar"))
    payload = b"".join(struct.pack(">I", len(value)) + value.encode("ascii") for value in creds)
    hashes = lab.run([lab.JAVA, "-cp", cp, PASSWORD_HELPER], work, env, payload).decode().splitlines()
    lab.require(len(hashes) == 2 and all(v.startswith("$2a$10$") and len(v) == 60 for v in hashes),
                "fixture password hash")
    sql = f"""
CREATE DATABASE {SCHEMA} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'atsrestoreapp'@'127.0.0.1' IDENTIFIED BY '{properties}';
GRANT SELECT, INSERT, UPDATE, DELETE ON {SCHEMA}.* TO 'atsrestoreapp'@'127.0.0.1';
"""
    lab.run(client, work, env, sql.encode())
    lab.run([*client, SCHEMA], work, env, baseline)
    sql = f"""
INSERT INTO users(id,email,nickname,role,password,is_verified)
VALUES (1,'member@example.invalid','Fixture member','USER','{hashes[0]}',1),
       (2,'admin@example.invalid','Fixture artist','ADMIN','{hashes[1]}',1);
INSERT INTO subscriptions(id,name,user_type,price_monthly,price_yearly,download_per_day,max_whitelist_channels)
VALUES (1,'Local rehearsal','INDIVIDUAL',0,0,8,0);
INSERT INTO user_subscriptions(user_id,subscription_id,billing_cycle,status,started_at,expires_at)
VALUES (1,1,'MONTHLY','CANCELLED',CURRENT_DATE - INTERVAL 1 DAY,CURRENT_DATE + INTERVAL 1 DAY);
INSERT INTO tracks(id,title,bpm,tonality,user_id,audio_file,stream_audio_file,stream_required,is_active,duration)
VALUES (1,'{TITLE}',100,'D',2,'tracks/audio/rehearsal.wav','tracks/audio/rehearsal.mp3',1,1,64);
INSERT INTO site_settings(setting_key,setting_value)
VALUES ('listening.catalog.v1','{{"revision":1,"trackIds":[1]}}');
"""
    lab.run([*client, SCHEMA], work, env, sql.encode())
    return creds


def login(port, name, password):
    body = json.dumps({"email": name + "@example.invalid", "password": password})
    with contextlib.closing(HTTPConnection("127.0.0.1", port, timeout=10)) as conn:
        conn.request("POST", "/api/auth/login", body=body,
                     headers={"Content-Type": "application/json", "X-ATStudio-Client-IP": "192.0.2.55"})
        res = conn.getresponse()
        lab.require(res.status == 200, f"local {name} login HTTP {res.status}")
        return json.loads(res.read())["data"]["accessToken"]


def serve(work, env, db_port, creds, props, original, stream):
    port = lab.free_port()
    config = work / "settings.properties"
    config.write_bytes(props)
    opts = [
        "server.address=127.0.0.1", f"server.port={port}",
        "spring.config.location=classpath:/application.yml," + config.as_uri(),
        f"spring.datasource.url=jdbc:mysql://127.0.0.1:{db_port}/{SCHEMA}?serverTimezone=Asia/Seoul",
        "spring.jpa.hibernate.ddl-auto=validate", "spring.sql.init.mode=never",
        "app.listening.enabled=true", "app.listening.pilot-enabled=true", "app.listening.pilot-user-ids=1",
        "app.listening.operator-access=AUTHENTICATED_ADMIN", "app.listening.catalog-source=DATABASE",
        "app.security.trusted-client-identity.enabled=true", "app.bootstrap.test-users.enabled=false",
        "app.background-tasks.enabled=true", "app.background-tasks.audio-only=true",
        "app.storage.capture-control-enabled=false", "app.audio.worker-enabled=true",
        "app.audio.poll-interval-ms=500", f"app.audio.ffmpeg-path={lab.FFMPEG}",
        f"app.storage.public-path={work/'public'}", f"app.storage.private-path={work/'private'}",
        "app.acceptance.enabled=false", "spring.mail.host=127.0.0.1", "spring.mail.port=1",
        "app.mail.campaigns.dispatch-enabled=false", "app.mail.billing.enabled=false",
        "app.mail.billing.dispatch-enabled=false",
    ]
    deny = "http://127.0.0.1:1"
    app_env = dict(env, TOSS_CANCEL_URL=deny+"/cancel/{paymentKey}", TOSS_BILLING_ISSUE_URL=deny+"/issue",
                   TOSS_BILLING_CHARGE_URL=deny+"/charge/{billingKey}", TOSS_BILLING_DELETE_URL=deny+"/delete/{billingKey}",
                   TOSS_PAYMENT_LOOKUP_BY_ORDER_ID_URL=deny+"/lookup/{orderId}")
    args = [lab.JAVA, "-Xmx512m", f"-Duser.home={work}", f"-Djava.io.tmpdir={work}",
            "-jar", lab.JAR, *["--"+opt for opt in opts]]
    log_path = work / "app.log"
    with log_path.open("wb") as log:
        app = subprocess.Popen(args, cwd=work, env=app_env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                if app.poll() is not None:
                    errors = [s[:220] for s in log_path.read_text("utf-8",errors="replace").splitlines()
                              if "Caused by:" in s or "Description:" in s]
                    raise RuntimeError(f"local app failed at startup: {errors[-3:]}")
                try:
                    status, _, data = lab.http(port, "/api/tracks")
                    if status == 200 and [r["title"] for r in json.loads(data)["dataList"]] == [TITLE]:
                        break
                except (OSError, HTTPException):
                    pass
                time.sleep(.5)
            else:
                raise RuntimeError("local catalog startup deadline")
            stop = work / "stop"
            receipt = {"baseUrl": f"http://127.0.0.1:{port}", "memberToken": login(port, "member", creds[0]),
                       "adminToken": login(port, "admin", creds[1]), "trackId": 1, "searchTerm": "Rehearsal",
                       "expectedOriginalPath": str(original), "expectedStreamPath": str(stream),
                       "stopFile": str(stop)}
            client_config = work / "client.json"
            client_config.write_text(json.dumps(receipt),encoding="utf-8")
            print("LOCAL_TARGET_READY", client_config, flush=True)
            deadline = time.monotonic() + 1200
            while app.poll() is None and not stop.exists() and time.monotonic() < deadline:
                time.sleep(.25)
            lab.require(app.poll() is None and stop.exists(), "target stopped or timed out before client release")
        finally:
            lab.stop(app)


def main():
    lab.require(os.name == "nt" and lab.sha(lab.JAR) == lab.JAR_SHA, "pinned friends pilot JAR required")
    with tempfile.TemporaryDirectory(prefix="ats-local-load-") as folder:
        work = Path(folder)
        env = lab.env_for(work)
        original, stream = media(work, env)
        with lab.database(work, "dedicated-mysql", env) as (client, db_port, _):
            password, props = lab.candidate.fresh_clone_credentials()
            creds = seed(work, env, client, password)
            serve(work, env, db_port, creds, props, original, stream)
    lab.require(not Path(folder).exists(), "fixture directory still present")
    print("LOCAL_TARGET_CLEANUP_OK", flush=True)


if __name__ == "__main__":
    main()
