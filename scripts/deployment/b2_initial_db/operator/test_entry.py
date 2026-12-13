"""WI063. Loopback-only MySQL and a separate scratch database. No operator inputs."""
from datetime import datetime, timezone, timedelta
import os
from pathlib import Path
import runpy
import secrets
import stat
import sys
import tempfile
import time
from types import SimpleNamespace
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build_helper as builder
import entry
from entry import _need as check, _sha as sha

BUILD = builder.BUILD
OUT = builder.OUT
LAB = BUILD.parent/"scripts/validation/synthetic-full-restore"
SEED = builder.DEPLOY/"b2_enrollment_mysql/check.py"
PIN = entry.PINS[entry.HELPER]
JAR = OUT/("helper-"+PIN+".jar")
sys.path[:0] = [str(LAB),str(HERE.parent),str(builder.DEPLOY/"b2_data_transition"),
                str(builder.DEPLOY/"b2_release_check")]
builder.source(LAB/"windows_roundtrip.py","dac12f056b3b014c16dc35fe45ddc5d308485b5161f30f3f77bbd9f1aee1c455")
builder.source(SEED,"3c092b8e406758e1e808304b2eb51fa8693fe1bce8bf120fdc4899d94c7b9400")
builder.source(builder.DEPLOY/"b2_release_check/runtime.py",entry.PINS[entry.RUNTIME])
import runtime
import windows_roundtrip as lab
import point
import shadow
import guard


def blocked(name,task):
    try:
        task()
    except ValueError:
        print("REFUSED",name,flush=True)
        return
    raise AssertionError(name)


def inputs():
    consent = {runtime.PREFIX+"BIND_AT_SIGNUP":"true",runtime.PREFIX+"MARKETING_VALID_DAYS":"0"}
    manifest = dict(versions={},notice_sha256=sha(b"notice"),effective="2026-12-13",marketing_valid_days=0)
    for role,suffix in runtime.POLICIES.items():
        title = role+"\n시험 확인"
        consent[runtime.PREFIX+suffix+"_VERSION"] = "v1"
        consent[runtime.PREFIX+suffix+"_TEXT"] = title
        manifest["versions"][role] = "v1@"+runtime.sha(title)
    manifest["digest"] = runtime.fingerprint(manifest)
    return consent,manifest


def checks():
    for mode,n in (("enroll",3),("replay",4)):
        ids = tuple(str(uuid.uuid4()) for _ in range(n))
        check(entry._target(mode,ids)==ids[-1])
        blocked("WRONG_UUID_SET_"+mode,lambda:entry._target(mode,(*ids[:-1],ids[0])))
    check(set(entry._paths("enroll")).isdisjoint(set(entry._paths("replay"))))
    good = dict(st_uid=999,st_gid=988,st_nlink=1,st_ino=2,st_dev=3,st_mode=stat.S_IFREG|0o600)
    check(entry._owned(SimpleNamespace(**good),False)==(3,2))
    for key,value in (("st_uid",0),("st_gid",0),("st_nlink",2),("st_mode",stat.S_IFREG|0o640),
                      ("st_mode",stat.S_IFLNK|0o600)):
        blocked(key,lambda:entry._owned(SimpleNamespace(**(good|{key:value})),False))
    blocked("WINDOWS_FIELD",entry._code)


def exercise():
    check(os.name=="nt" and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site
          and not sys.flags.optimize and len(sys.argv)==1)
    checks()
    builder.source(builder.APP,entry.PINS[entry.APP])
    day = datetime.now(timezone(timedelta(hours=9))).date()
    check("2026-11-23"<=str(day)<="2026-12-22")
    issued = ("B1-ISSUANCE-V1\n"+"".join(f"{i}\n" for i in range(1,31))).encode()
    grants = (f"B1-GRANTS-V1,{day}\n"+"".join(
        f"{i},{i+100},1,2026-11-23,2026-12-22,5,{int(i==1)}\n" for i in range(1,31))).encode()
    material = issued,sha(issued),grants,sha(grants)
    old = (BUILD/"WI-20261124-ATS-012/gradle/resources/main/schema.sql").read_bytes().replace(b"\r\n",b"\n")
    check(sha(old)==point.relay.SCHEMA_PIN)
    migrations = BUILD.parent/"scripts/database"
    consent,manifest = inputs()
    start = time.monotonic()
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        work = Path(folder).resolve()
        check(work.parent==OUT)
        env = lab.env_for(work)
        helper = work/"kit/helper.jar"
        helper.parent.mkdir()
        helper.write_bytes(builder.source(JAR,PIN))
        capture = work / "capture"
        capture.mkdir()
        for mode in ("enroll","replay"):
            dbdir = work/mode
            dbdir.mkdir()
            paths = tuple(dbdir/k for k in ("ledger","public","private","claims","tmp"))
            for path in paths[1:]:
                path.mkdir()
            command = entry._command(lab.JAVA,builder.APP,helper,paths[-1])
            with lab.database(work,"mysql-"+mode,env) as (cli,port,ini):
                pwd = secrets.token_hex(30)
                usr = "fixture_owner"
                expected = lab.run(cli,work,env,b"SELECT @@server_uuid;").decode().strip()
                lab.run(cli,work,env,("SET GLOBAL time_zone='+00:00';"
                    "CREATE DATABASE atstudio_prod CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
                    f"CREATE USER '{usr}'@'127.0.0.1' IDENTIFIED BY '{pwd}';"
                    f"GRANT SELECT,INSERT,UPDATE,DELETE ON \x60atstudio\\_prod\x60.* TO '{usr}'@'127.0.0.1';").encode())
                def query(sql):
                    return lab.run(cli+["atstudio_prod"],work,env,sql)
                endpoint = shadow.Endpoint(ini,expected)
                recovery = point.Point(endpoint,"atstudio_prod",lab.MYSQL/"mysql.exe",dbdir,
                                       lambda:True,lambda:True,old,migrations)
                login = {"SPRING_DATASOURCE_USERNAME":usr,"SPRING_DATASOURCE_PASSWORD":pwd,
                         "SPRING_DATASOURCE_URL":f"jdbc:mysql://127.0.0.1:{port}/atstudio_prod"
                         "?serverTimezone=Asia/Seoul&characterEncoding=UTF-8&zeroDateTimeBehavior=convertToNull"}
                pins = {k:runtime.sha(v) for k,v in login.items()}
                def prepare(data,ident=expected,policies=consent,credentials=login):
                    return entry._frame(runtime,mode,ident,port,paths,credentials,pins,policies,manifest,
                                        manifest["digest"],data)
                def call(frame,success=lambda:True):
                    check(pwd not in repr(command) and pwd not in repr(env))
                    entry._exchange(command,helper.parent,env,{},frame,success)
                    return True
                if mode=="enroll":
                    paths[0].write_bytes(entry.FRESH)
                    query(old)
                    seed = runpy.run_path(str(SEED))["fixture"]().replace(
                        b"2026-12-12 15:00:00",(str(day)+" 00:00:00").encode())
                    query(seed+b"""INSERT INTO site_settings(setting_key,setting_value)
                        VALUES ('listening.catalog.v1','{"revision":1,"trackIds":[1]}');""")
                    base = guard.snapshot(recovery._read,False)
                    baseline = shadow.Capture(base,shadow.next_ids(recovery._read,base.tables),
                                              shadow.Copy._settings(recovery._read))
                    for name,pin in guard.STEPS:
                        query(builder.source(migrations/name,pin))
                    blocked("ROSTER",lambda:prepare((issued+b"1",*material[1:])))
                    blocked("POLICY",lambda:prepare(material,policies=consent|{
                        "APP_CONSENT_POLICY_TERMS_OF_SERVICE_TEXT":"다른 내용"}))
                    blocked("CREDENTIAL",lambda:prepare(material,credentials=login|{
                        "SPRING_DATASOURCE_PASSWORD":secrets.token_hex(30)}))
                    blocked("CONNECTION_GUARD",lambda:call(prepare(material,str(uuid.uuid4()))))
                    check(not any(paths[3].iterdir()))
                    permit = iter([True,False])
                    blocked("FENCE_LOSS",lambda:call(prepare(material),lambda:next(permit)))
                    check(not any(paths[3].iterdir()) and paths[0].read_bytes()==entry.FRESH)
                    check(query(b"SELECT COUNT(*) FROM b2_trial_members;").strip()==b"0")
                    check(call(prepare(material)) and (paths[3]/"b2-pilot.claim").is_file())
                    check(query(b"SELECT COUNT(*) FROM b2_trial_members WHERE accepted_at IS NULL;").strip()==b"30")
                    print("ENROLL 30 PENDING REAL POLICY BINDER",flush=True)
                    first = paths[0].read_bytes()
                    seal = first.split()[-1].decode()
                    trusted = recovery.capture(capture,baseline,material[1],material[3],lambda:(first,seal))
                    print("CAPTURED FRESH 52 TABLES",flush=True)
                    key = query(b"SELECT trial_key FROM b2_trial_members WHERE user_id=1;").strip()
                else:
                    # Simulate a newer independent revocation on a disposable DB only.
                    parts,meta = point.read_verified(capture,trusted)
                    token = sha(b"trial-key:"+key)
                    head = sha((meta["seal_head"]+":"+token).encode())
                    proof = (first+(token+" "+head+"\n").encode(),head)
                    paths[0].write_bytes(proof[0])
                    blocked("STALE_FRAME",lambda:prepare((first,head)))
                    recovery.restore_once(capture,trusted,lambda:proof,lambda p:call(prepare(p)))
                    check(query(b"SELECT COUNT(*) FROM b2_trial_members WHERE accepted_at IS NULL;").strip()==b"29")
                    print("REPLAY 29 PENDING THEN 0 CHANGES",flush=True)
    check(not work.exists())
    print("PASS CLEANUP",round(time.monotonic()-start,2),flush=True)


if __name__=="__main__":
    exercise()
