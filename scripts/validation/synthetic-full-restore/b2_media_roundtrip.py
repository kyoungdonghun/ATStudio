"""WI-20261212-ATS-023. Rehearse only the pinned B2 JAR and a new local fixture."""

import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import windows_roundtrip as lab
from windows_roundtrip import COVER, MP3, ORIGINAL, SCHEMA, TAG, TITLE, require
from online_capture import Mailbox, PROTOCOL, digest, encoded, utc_now
from backup_protocol import backup_snapshot, exact_id, snapshot_nodes, timestamp

OUTPUT = lab.ROOT / "build/WI-20261212-ATS-023"
JAR = (lab.ROOT / "build/WI-20261212-ATS-020/candidate/backend"
       / "ATStudio-0.0.1-SNAPSHOT-b2-test.jar")
JAR_SHA = "ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75"
SCHEMA_SHA = "582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca"
FFMPEG_SHA = "72a489eccd008c2ec2c0a5856c5c75bc3d8bbfa90166c4566865c246445e6aa3"
PRIVATE = "questions/private.txt"
INACTIVE = "tracks/audio/disabled.wav"
INACTIVE_MP3 = "tracks/audio/disabled.mp3"
NOTE = b"confidential synthetic question attachment\n"
LEDGER = b"ATSTUDIO-B2-EXCLUSIONS-V1\n"
STREAM = "/api/tracks/1/stream"
ROWS = {"b2_trial_control": 1, "users": 1, "tracks": 2, "tags": 1, "track_tags": 1,
        "questions": 1, "question_attachments": 1}
SEED = f"""
INSERT INTO users(id,email,nickname,role)
VALUES(1,'artist@example.invalid','Fixture Artist','ADMIN');
INSERT INTO tracks(id,title,bpm,tonality,user_id,audio_file,stream_audio_file,
                   stream_required,is_active,thumbnail,duration)
VALUES (1,'{TITLE}',100,'D',1,'{ORIGINAL}','{MP3}',1,1,'{COVER}',2),
       (2,'Disabled fixture',90,'C',1,'{INACTIVE}','{INACTIVE_MP3}',1,0,'{COVER}',2);
INSERT INTO tags(id,name,type) VALUES(1,'{TAG}','INSTRUMENT');
INSERT INTO track_tags(track_id,tag_id) VALUES (1,1);
INSERT INTO questions(id,user_id,title,content,category)
VALUES(1,1,'Fixture question','Synthetic','COPYRIGHT');
INSERT INTO question_attachments(id,question_id,original_name,file_path,file_size)
VALUES(1,1,'private.txt','{PRIVATE}',{len(NOTE)});
"""

# B2의 필수 공식 URL은 유지하되 자바 17의 연결 권한은 복구 DB 하나로 한정한다.
# 허용하지 않은 이름은 OS DNS에도 보내지 않도록 별도 hosts 파일도 지정한다.
GUARD = """
@SuppressWarnings("removal")
public final class FixtureSockets extends SecurityManager {
    final int db = Integer.parseInt(System.getProperty("fixture.db"));
    final int web = Integer.parseInt(System.getProperty("fixture.web"));
    public FixtureSockets() { System.err.println("FIXTURE_SOCKET_POLICY_READY"); }
    final String machine = System.getenv("FIXTURE_MACHINE");
    private static void allow(boolean ok, String kind) {
        if (!ok) {
            System.err.println("FIXTURE_SOCKET_DENIAL " + kind);
            throw new SecurityException("Disallowed fixture operation");
        }
    }
    public void checkPermission(java.security.Permission p) {
        allow(!"setSecurityManager".equals(p.getName()), "policy");
    }
    public void checkConnect(String host, int port) {
        if (port == -1 && machine.equalsIgnoreCase(host)) {
            System.err.println("FIXTURE_LOCAL_NAME_LOOKUP");
            return;
        }
        allow(("127.0.0.1".equals(host) || "localhost".equalsIgnoreCase(host))
              && (port == -1 || port == db), port == -1 ? "lookup" : "connect");
    }
    public void checkConnect(String host, int port, Object ctx) { checkConnect(host, port); }
    public void checkAccept(String host, int port) { allow("127.0.0.1".equals(host), "accept"); }
    public void checkListen(int port) { allow(port == web, "listen"); }
    public void checkExec(String cmd) { allow(false, "exec"); }
    public void checkMulticast(java.net.InetAddress addr) { allow(false, "multicast"); }
}
"""


def fixture_schema() -> tuple[bytes, list[str]]:
    """Check pinned local tools and extract the packaged schema."""
    for path, expected in ((JAR, JAR_SHA), (lab.RESTIC, lab.RESTIC_SHA), (lab.FFMPEG, FFMPEG_SHA)):
        require(lab.sha(path) == expected, "fixture pin mismatch")
    with zipfile.ZipFile(JAR) as jar:
        require("BOOT-INF/classes/atstudio-b2-test" in jar.namelist(), "missing B2 marker")
        schema = jar.read("BOOT-INF/classes/schema.sql")
    require(hashlib.sha256(schema).hexdigest() == SCHEMA_SHA, "schema mismatch")
    tables = sorted(re.findall(r"^CREATE TABLE ([a-z_0-9]+)", schema.decode(), re.MULTILINE))
    require(len(tables) == len(set(tables)) == 52, "B2 schema table mismatch")
    return schema, tables


def generate_media(work: Path, env: dict, source: Path) -> bytes:
    """Generate source bytes without using existing uploads."""
    original, stream, image = (source / "public" / key for key in (ORIGINAL, MP3, COVER))
    for path in (original, stream, image, source / "private" / PRIVATE):
        path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = [lab.FFMPEG, "-v", "error", "-nostdin"]
    lab.run([*ffmpeg, "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
             "-c:a", "pcm_s16le", original], work, env)
    lab.run([*ffmpeg, "-i", original, "-c:a", "libmp3lame", "-b:a", "128k", stream], work, env)
    disabled = source / "public" / INACTIVE
    lab.run([*ffmpeg, "-f", "lavfi", "-i", "sine=frequency=660:duration=2",
             "-c:a", "pcm_s16le", disabled], work, env)
    lab.run([*ffmpeg, "-i", disabled, "-c:a", "libmp3lame", "-b:a", "128k",
             source / "public" / INACTIVE_MP3], work, env)
    lab.run([*ffmpeg, "-f", "lavfi", "-i", "color=c=green:s=8x8",
             "-frames:v", "1", "-threads", "1", image], work, env)
    (source / "private" / PRIVATE).write_bytes(NOTE)
    shutil.copyfile(JAR, source / "app.jar")
    require(lab.sha(source / "app.jar") == JAR_SHA, "source JAR mismatch")
    return stream.read_bytes()


def roundtrip(work: Path, env: dict, source: Path, dest: Path) -> tuple[dict, str, str]:
    """Restore one exact encrypted restic snapshot into a fresh destination."""
    expected = {p.relative_to(source).as_posix(): lab.sha(p)
                for p in source.rglob("*") if p.is_file()}
    key = work / "key"
    key.write_text(secrets.token_hex(32), encoding="ascii")
    cmd = [lab.RESTIC, "--repo", work / "repo", "--password-file", key, "--no-cache"]
    lab.run([*cmd, "init"], work, env)
    config = json.loads(lab.run([*cmd, "cat", "config"], work, env))
    require(config["version"] == 2, "restic repository format")
    repo = exact_id(config["id"])
    raw = lab.run([*cmd, "backup", "--json", "--host", "synthetic-b2", "."], source, env)
    snapshot = backup_snapshot(raw, 0)
    nodes = snapshot_nodes(lab.run([*cmd, "ls", "--json", snapshot], work, env), snapshot)
    wanted = {"/" + name: (source / name).stat().st_size for name in expected}
    require({p: n["size"] for p, n in nodes.items() if n["type"] == "file"} == wanted
            and all(n["type"] in {"file", "dir"} for n in nodes.values()), "snapshot inventory")
    lab.run([*cmd, "restore", snapshot, "--target", dest, "--verify"], work, env)
    lab.verify_tree(dest, expected)
    for path in (ORIGINAL, MP3, COVER, INACTIVE, INACTIVE_MP3):
        lab.run([lab.FFMPEG, "-v", "error", "-nostdin", "-xerror", "-i",
                 dest / "public" / path, "-f", "null", "-"], work, env)
    print("RESTORED", snapshot, json.dumps(expected, sort_keys=True), flush=True)
    return expected, snapshot, repo


def check_db(proof: dict) -> None:
    """Reject unexpected rows, including any queued mail or billing activity."""
    rows = proof["rows"]
    require(proof["tables"] == len(rows) == 52, "unexpected table total")
    require({k: v for k, v in rows.items() if v} == ROWS, "unexpected fixture population")


def readonly_user(client: list, port: int, work: Path, env: dict, cold: bool) -> tuple[str, str]:
    """Verify both read-only roles against the empty recovery queue and DML probes."""
    password = secrets.token_hex(24)
    name = "media_locker" if cold else "media_reader"
    permissions = "SELECT, LOCK TABLES" if cold else "SELECT"
    lab.run(client, work, env, (
        f"CREATE USER '{name}'@'127.0.0.1' IDENTIFIED BY '{password}';"
        f"GRANT {permissions} ON {SCHEMA}.* TO '{name}'@'127.0.0.1';").encode())
    ini = work / "reader.cnf"
    ini.write_text(f"[client]\nprotocol=tcp\nhost=127.0.0.1\nport={port}\n"
                   f"user={name}\npassword={password}\n", encoding="ascii")
    db = [lab.MYSQL / "mysql.exe", f"--defaults-file={ini}", "--batch", "--skip-column-names",
          "--connect-timeout=2", SCHEMA, "-e"]
    identity = lab.run([*db, "SELECT CURRENT_USER(), COUNT(*) FROM tracks"], work, env)
    require(identity.strip() == f"{name}@127.0.0.1\t2".encode(), "reader identity")
    for sql in ("UPDATE tracks SET bpm=bpm WHERE 1=0", "DELETE FROM tracks WHERE 1=0",
                "INSERT INTO tags (name,type) SELECT 'No','GENRE' WHERE 1=0",
                "SELECT id FROM storage_mutations LIMIT 50 FOR UPDATE"):
        attempt = subprocess.run([*db, sql], cwd=work, env=env, capture_output=True, timeout=10)
        if cold and sql.startswith("SELECT"):
            require(attempt.returncode == 0 and not attempt.stdout, "locking read failed")
        else:
            require(attempt.returncode and b"ERROR 1142" in attempt.stderr, "unexpected privilege")
    print("READ_ONLY", permissions, "DML_DENIED_1142", "LOCKING_READ",
          "EMPTY" if cold else "DENIED_1142", flush=True)
    return name, password


def check_http(port: int, dest: Path, audio: bytes) -> dict:
    """Compare anonymous responses against original pre-backup bytes."""
    def data(path: str, key: str = "dataList") -> dict | list:
        status, _, body = lab.http(port, path)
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
    status, _, body = lab.http(port, "/uploads/" + COVER)
    require(status == 200 and body == (dest / "public" / COVER).read_bytes(), "cover mismatch")
    denials = {}
    for path, valid in (
            ("/api/tracks/2", (404,)), ("/api/tracks/2/stream", (404,)),
            ("/api/questions/1/attachments/1", (401, 403)),
            ("/uploads/" + ORIGINAL, (401, 403, 404)), ("/uploads/" + MP3, (401, 403, 404)),
            ("/uploads/" + INACTIVE, (401, 403, 404)), ("/uploads/" + INACTIVE_MP3, (401, 403, 404)),
            ("/uploads/" + PRIVATE, (401, 403, 404)),
            ("/private-uploads/" + PRIVATE, (401, 403, 404))):
        status, _, body = lab.http(port, path)
        require(status in valid and NOTE not in body, f"unexpected HTTP {status} for {path}")
        denials[path] = status

    status, headers, body = lab.http(port, STREAM)
    require(len(audio) > 1024 and status == 200 and headers.get("content-type") == "audio/mpeg"
            and body == audio, "full MP3 mismatch")
    ranges = []
    for begin in (0, len(audio) // 2, len(audio) - 256):
        end = begin + 255
        status, headers, body = lab.http(port, STREAM, {"Range": f"bytes={begin}-{end}"})
        expected = f"bytes {begin}-{end}/{len(audio)}"
        require(status == 206 and headers.get("content-range") == expected
                and headers.get("accept-ranges") == "bytes"
                and headers.get("content-length") == "256"
                and body == audio[begin:end+1], "stream range mismatch")
        ranges.append(expected)
    status, headers, _ = lab.http(port, STREAM, {"Range": f"bytes={len(audio)}-"})
    require(status == 416 and headers.get("content-range") == f"bytes */{len(audio)}",
            "unexpected handling of invalid range")
    return {"catalog": 1, "tag_endpoints": 2, "mp3_bytes": len(audio), "ranges_206": ranges,
            "invalid_range": status, "denials": denials}


def initial_freeze(path: Path) -> str:
    """Model a synthetic pre-seal restart with admission already closed."""
    path.mkdir()
    capture = str(uuid.uuid4())
    body = f"ATS-CONTINUITY-1\n{capture}\nFROZEN\n".encode()
    (path / "capture.state").write_bytes(body + f"SHA256:{digest(body)}\nEND\n".encode())
    return capture


def check_references(refs: list) -> None:
    """Require the distinct disabled track, the active files and a private attachment."""
    expected = {("PUBLIC", name) for name in (ORIGINAL, MP3, COVER, INACTIVE, INACTIVE_MP3)}
    expected.add(("PRIVATE", PRIVATE))
    actual = {(item["root"], item["key"]) for item in refs
              if item["present"] is True and item["required"] is True}
    require(actual == expected and len(refs) == len(expected), "capture reference mismatch")


def check_mailbox(directory: Path, initial: str | None) -> None:
    """Reconcile the initial freeze, exercise a new one and confirm the final state."""
    mailbox = Mailbox(directory, lambda: None, 8)
    for capture in filter(None, (initial, str(uuid.uuid4()))):
        first = mailbox.request("STATUS", capture)
        if capture == initial:
            require(first["status"] == "FROZEN", "initial freeze missing")
        else:
            require(first["status"] == "EMPTY", "unexpected prior claim")
            freeze = mailbox.request("FREEZE", capture, request_id=capture, timeout_seconds=3)
            require(freeze["status"] == "FROZEN", "freeze failed")
        current = mailbox.request("REFERENCES", capture)
        require(current["status"] == "FROZEN", "manifest without freeze")
        _, manifest = mailbox.reference_manifest(capture, current)
        check_references(manifest["refs"])
        if capture != initial:
            require(freeze["manifest_sha256"] == current["manifest_sha256"], "manifest drift")
        # 합성 제어 시험에서는 내보내기나 별도 읽기 작업을 시작하지 않는다.
        folder = directory / "captures" / capture
        require(not (folder / "seal.json").exists(), "unexpected seal")
        receipt = encoded(dict(version=1, protocol=PROTOCOL, capture_id=capture,
                               run_id=uuid.UUID(capture).hex, status="ABANDONED",
                               helpers_ended=True, readers_ended=True, reconciled_at=utc_now()))
        mailbox.publish(folder / "abandon-receipt.json", receipt)
        reply = mailbox.request("ABORT", capture, receipt_sha256=digest(receipt))
        require(reply["status"] == "ABORTED" and reply["receipt_sha256"] == digest(receipt)
                and mailbox.request("STATUS", capture)["status"] == "EMPTY", "abort failed")
        print("MAILBOX", first["status"], "RESTART" if capture == initial else "FREEZE",
              "REFERENCES", len(manifest["refs"]), "ABORTED EMPTY", flush=True)


def capture_release(work: Path, env: dict, tree: Path, ini: Path, tables: list[str],
                    mailbox: Mailbox) -> None:
    """Bind a fresh local snapshot to the running B2 mailbox before resuming playback."""
    capture = str(uuid.uuid4())
    require(mailbox.request("STATUS", capture)["status"] == "EMPTY", "busy mailbox")
    frozen = mailbox.request("FREEZE", capture, request_id=capture, timeout_seconds=3)
    require(frozen["status"] == "FROZEN", "capture freeze")
    captured = utc_now()
    dump = lab.dump(ini, work, env)
    check_db(lab.compare_sql((tree / "database.sql").read_bytes(), dump, SCHEMA, tables))
    reply = mailbox.request("REFERENCES", capture)
    raw, manifest = mailbox.reference_manifest(capture, reply)
    require(reply["status"] == "FROZEN" and digest(raw) == frozen["manifest_sha256"],
            "capture reference drift")
    check_references(manifest["refs"])
    binding = dict(manifest_sha256=digest(raw), dump_sha256=digest(dump))
    sealed = mailbox.request("SEAL", capture, **binding)
    require(sealed["status"] == "PINNED" and all(sealed[k] == v for k, v in binding.items())
            and mailbox.request("STATUS", capture)["status"] == "PINNED", "pin mismatch")
    print("CAPTURE FROZEN DUMP_52 REFERENCES_6 PINNED", flush=True)

    # Windows 시험에서는 설치 설정이나 개인 파일 없이 승인된 합성 파일만 옮긴다.
    stage = work / "staged"
    stage.mkdir()
    files = ["app.jar", *(row["root"].lower() + "/" + row["key"] for row in manifest["refs"])]
    for name in files:
        path = stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(tree / name, path)
    (stage / "database.sql").write_bytes(dump)
    (stage / "references.json").write_bytes(raw)
    members = {name: {"size": (stage / name).stat().st_size, "sha256": lab.sha(stage / name)}
               for name in [*files, "database.sql", "references.json"]}
    content = encoded(dict(version=1, protocol=PROTOCOL, capture_id=capture, captured_at=captured,
                           members=members, **binding))
    (stage / "manifest.json").write_bytes(content)
    restored = work / "readback"
    actual, snapshot, repository = roundtrip(work, env, stage, restored)
    require(actual == {**{k: v["sha256"] for k, v in members.items()},
                       "manifest.json": digest(content)}, "capture content drift")
    require(all(actual[name] == lab.sha(tree / name) for name in files)
            and actual["app.jar"] == JAR_SHA and actual["database.sql"] == digest(dump)
            and actual["references.json"] == digest(raw), "pinned sources changed")
    require(mailbox.request("STATUS", capture)["status"] == "PINNED", "lost pin")
    # 모든 하위 명령 종료와 복원 파일 대조가 끝난 뒤에만 전달 확인을 기록한다.
    # 이 두 번째 덤프는 재수입하지 않으므로 restore_verified는 false다.
    verified = utc_now()
    require(timestamp(captured) <= timestamp(verified), "clock reversal")
    receipt = dict(version=1, protocol=PROTOCOL, status="VERIFIED", capture_id=capture,
                   run_id=uuid.UUID(capture).hex, content_manifest_sha256=digest(content),
                   snapshot_id=snapshot, repository_id=repository, captured_at=captured,
                   verified_at=verified, helpers_ended=True, inventory_verified=True,
                   content_verified=True, restore_verified=False, **binding)
    receipt_sha = mailbox.publish_receipt(capture, receipt)
    require(receipt_sha == digest(encoded(receipt)), "receipt digest")
    released = mailbox.request("RELEASE", capture, receipt_sha256=receipt_sha, **binding)
    require(released["status"] == "RELEASED" and released["receipt_sha256"] == receipt_sha
            and mailbox.request("STATUS", capture)["status"] == "EMPTY", "release mismatch")
    print("CAPTURE VERIFIED RELEASED EMPTY", json.dumps({
        "receipt_sha256": receipt_sha, "repository_id": repository, "snapshot_id": snapshot,
        "content_manifest_sha256": digest(content), **binding}, sort_keys=True), flush=True)


def boot(work: Path, env: dict, dest: Path, db: int, user: str, password: str,
         audio: bytes, cold: bool, ini: Path, tables: list[str]) -> dict:
    """Launch the recovered unmodified B2 JAR with a per-process JDK 17 socket guard."""
    policy = work / "policy"
    policy.mkdir()
    java = policy / "FixtureSockets.java"
    java.write_text(GUARD, encoding="ascii")
    lab.run([lab.JAVA.with_name("javac.exe"), "-proc:none", java], work, env)
    hosts = work / "hosts"
    machine = socket.gethostname()
    require(re.fullmatch(r"[A-Za-z0-9_.-]+", machine), "machine name shape")
    hosts.write_text(f"127.0.0.1 localhost {machine}\n", encoding="ascii")
    state, mailbox = work / "state", work / "mailbox"
    require(not state.exists(), "reused state")
    initial = None if cold else initial_freeze(state)
    ledger = work / "trial-exclusions"
    ledger.write_bytes(LEDGER)
    site = "https://atmusic.co.kr"
    web = lab.free_port()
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
    args = [lab.JAVA, "-Xmx512m", f"-Duser.home={work}", f"-Djava.io.tmpdir={work}",
            f"-Xbootclasspath/a:{policy}", "-Djava.security.manager=FixtureSockets",
            "-Dlogging.level.org.springframework.boot.availability.ApplicationAvailabilityBean=DEBUG",
            f"-Dfixture.db={db}", f"-Dfixture.web={web}", f"-Djdk.net.hosts.file={hosts}",
            "-Djava.net.preferIPv4Stack=true", "-jar", dest / "app.jar"]
    log = work / "app.log"
    with socket.socket() as closed, log.open("wb") as out:
        closed.bind(("127.0.0.1", 19125))
        proc = subprocess.Popen(args, cwd=work, env=config, stdout=out, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 90
            while time.monotonic() < deadline and proc.poll() is None:
                raw = log.read_bytes()
                if (b"FIXTURE_SOCKET_POLICY_READY" in raw and
                        b"ACCEPTING_TRAFFIC" in raw and
                        b"Storage integrity startup audit passed. checkedReferences=7" in raw):
                    print("B2_ACCEPTING_TRAFFIC STORAGE_REFERENCES_7", flush=True)
                    break
                time.sleep(.25)
            else:
                raise RuntimeError("B2 startup")
            check_mailbox(mailbox, initial)
            if cold:
                capture_release(work, env, dest, ini, tables, Mailbox(mailbox, lambda: None, 8))
            result = check_http(web, dest, audio)
            require(proc.poll() is None, "early application exit")
        finally:
            lab.stop(proc)
            raw = log.read_bytes()
            causes = re.findall(rb"Caused by: ([.a-zA-Z0-9$]+)", raw)
            print("JAVA_STOPPED", json.dumps({
                "guard": b"FIXTURE_SOCKET_POLICY_READY" in raw,
                "local_lookups": raw.count(b"FIXTURE_LOCAL_NAME_LOOKUP"),
                "denials": [x.decode() for x in re.findall(rb"FIXTURE_SOCKET_DENIAL (\w+)", raw)],
                "sql_codes": [x.decode() for x in re.findall(rb"SQL Error: (\d+)", raw)],
                "errors": raw.count(b" ERROR "), "causes": [x.decode() for x in causes[-3:]]}),
                flush=True)
    require(b"FIXTURE_SOCKET_DENIAL" not in raw and b" ERROR " not in raw, "Java diagnostics")
    require(ledger.read_bytes() == LEDGER, "trial ledger changed")
    return result


def main() -> None:
    """Use independent local servers and dispose of the generated workspace on exit."""
    require(os.name == "nt" and len(sys.argv) == 1, "offline Windows fixture, no arguments")
    schema, tables = fixture_schema()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    require(OUTPUT.resolve() == OUTPUT and OUTPUT.is_relative_to(lab.ROOT), "workspace")
    with tempfile.TemporaryDirectory(prefix="media-", dir=OUTPUT) as path:
        work = Path(path).resolve()
        require(work.parent == OUTPUT and work.name.startswith("media-"), "temporary workspace")
        env = lab.env_for(work)
        source, dest = work / "source", work / "recovered"
        audio = generate_media(work, env, source)
        with lab.database(work, "source-db", env) as (client, _, ini):
            lab.run(client, work, env, (
                f"CREATE DATABASE {SCHEMA} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
            ).encode())
            lab.run([*client, SCHEMA], work, env, schema)
            lab.run([*client, SCHEMA], work, env, SEED.encode())
            (source / "database.sql").write_bytes(lab.dump(ini, work, env))
        print("SOURCE_DB_STOPPED", flush=True)
        manifest, _, _ = roundtrip(work, env, source, dest)
        dump = (dest / "database.sql").read_bytes()
        with lab.database(work, "restored-db", env) as (client, db, ini):
            lab.run(client, work, env, dump)
            proof = lab.compare_sql(dump, lab.dump(ini, work, env), SCHEMA, tables)
            check_db(proof)
            print("MYSQL_VERIFIED", len(tables), "TABLES", sum(ROWS.values()), "ROWS", flush=True)
            copy = work / "cold-copy"
            shutil.copytree(dest, copy)
            results = []
            for mode, tree in (("frozen", dest), ("cold", copy)):
                case = work / mode
                case.mkdir()
                lab.verify_tree(tree, manifest)
                cold = mode == "cold"
                user, password = readonly_user(client, db, case, env, cold)
                outcome = boot(case, env, tree, db, user, password, audio, cold, ini, tables)
                check_db(lab.compare_sql(dump, lab.dump(ini, work, env), SCHEMA, tables))
                marker = tree / "private/.continuity-owner"
                roots = (case / "state", tree / "public", tree / "private")
                binding = "".join(f"{root}\n" for root in roots).encode()
                require(marker.read_bytes() == binding, "continuity binding")
                lab.verify_tree(tree, {**manifest, "private/.continuity-owner": digest(binding)})
                results.append(outcome)
                print("HTTP_DB_MEDIA_VERIFIED", mode, flush=True)
            require(results[0] == results[1], "reader outcomes diverged")
        print("RESTORED_DB_STOPPED", flush=True)
    require(not work.exists(), "fixture cleanup")
    print("B2_MEDIA_PASS", json.dumps(results[0], sort_keys=True), "CLEANUP_VERIFIED", flush=True)


if __name__ == "__main__":
    main()
