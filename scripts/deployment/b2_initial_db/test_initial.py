"""WI060. Synthetic KST replay on disposable loopback MySQL only. No caller inputs."""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
import runpy
import secrets
import subprocess
import sys
import tempfile
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
HERE = BASE.parent / "b2_data_transition"
ROOT = HERE.parents[2]
BUILD = ROOT / "build"
OUT = BUILD / "WI-20261213-ATS-060"
LAB = ROOT / "scripts/validation/synthetic-full-restore"
SEED = HERE.parent / "b2_enrollment_mysql"
JOB = HERE.parent / "b2_enrollment/PilotMaintenance.java"
JAR = BUILD / "WI-20261213-ATS-044/reg/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar"
MIGRATIONS = ROOT / "scripts/database"
sys.path[:0] = [str(HERE),str(BASE)]
import point
import relay
import time
import guard
import shadow
from guard import require


def pin(path, digest):
    data = path.read_bytes()
    require(path.resolve(strict=True) == path and guard.sha(data) == digest, "INPUT_" + path.name)
    return data


def refused(label, call, *args):
    try:
        call(*args)
    except guard.Hold as failure:
        require(str(failure) == label, "UNEXPECTED_" + str(failure))
        print("REFUSED", label, flush=True)
        return
    raise AssertionError(label)


def exercise():
    require(os.name == "nt" and len(sys.argv) == 1 and sys.flags.isolated and sys.flags.no_site
            and sys.dont_write_bytecode and not sys.flags.optimize, "WINDOWS_ONLY")
    pin(HERE / "guard.py", "59715c771d311c805d6df9ec8c2ce01d5f3b8de25a05a37bed0148bd6e1153b3")
    pin(HERE / "shadow.py", "e09342ff02080155461736f35bde75401395dac9df9fef5599a13669f2565ed5")
    pin(JAR, "39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876")
    pin(JOB, "40bfaf434b05add0242d02c6efb6aabda4354f0b4a2f0f7df11148d0f8c7221c")
    pin(SEED / "check.py", "3c092b8e406758e1e808304b2eb51fa8693fe1bce8bf120fdc4899d94c7b9400")
    pin(SEED / "PilotMysql.java", "0b22d7dc74f154aa65f5800d12a880dcdbd7c3412aa56fc54e8ac6dac4e55f3c")
    pin(HERE / "PilotBridge.java", "a3fae90b96d8275120a1c01913f2a96137142ed28c4c5f9ba43821c58515958e")
    pin(HERE / "relay.py", "039155d8b2c54304eaf4b271a44d88b35da94ab341ff255236a1d1b079293a5e")
    pin(LAB / "windows_roundtrip.py", "dac12f056b3b014c16dc35fe45ddc5d308485b5161f30f3f77bbd9f1aee1c455")
    old = (BUILD / "WI-20261124-ATS-012/gradle/resources/main/schema.sql").read_bytes().replace(b"\r\n", b"\n")
    require(guard.sha(old) == "60f3e427a26a56aa155437f141d92cb440b5255edfb6483a615fccd80261acd4", "ORIGINAL")
    start = time.monotonic()
    day = datetime.now(timezone(timedelta(hours=9))).date()
    require("2026-11-23" <= str(day) <= "2026-12-22", "WINDOW")
    seed = runpy.run_path(str(SEED / "check.py"))["fixture"]().replace(
        b"2026-12-12 15:00:00", (str(day) + " 00:00:00").encode())
    seed += b"""INSERT INTO site_settings(setting_key,setting_value)
        VALUES ('listening.catalog.v1','{"revision":1,"trackIds":[1]}');"""
    sys.path.insert(0, str(LAB))
    import windows_roundtrip as lab
    OUT.mkdir(exist_ok=True)
    require(OUT.resolve(strict=True) == OUT, "OUTPUT")
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp).resolve()
        require(work.parent == OUT, "WORK")
        env = lab.env_for(work)
        with ZipFile(JAR) as archive:
            for name in archive.namelist():
                if name.startswith(("BOOT-INF/lib/", "BOOT-INF/classes/")):
                    archive.extract(name, work)
        cp = os.pathsep.join(map(str, (work, work / "BOOT-INF/classes", work / "BOOT-INF/lib/*")))

        def java(argv, data=b""):
            r = subprocess.run(argv, cwd=work, input=data, capture_output=True, timeout=80, env=env)
            if r.returncode:
                markers = re.findall(rb"(?:[A-Za-z0-9_.]+(?:Error|Exception)|[a-zA-Z.]+\.java:\d+)", r.stdout+r.stderr)
                print("FAIL", markers[:12], markers[-6:], flush=True)
                raise guard.Hold("JVM")
            return r.stdout

        java([lab.JAVA.with_name("javac.exe"), "--release", "17", "-encoding", "UTF-8", "-proc:none",
              "-cp", cp, "-d", work, JOB, SEED / "PilotMysql.java", HERE / "PilotBridge.java",
              BASE / "Admission.java", BASE / "Trial.java"])
        require(all((work/"com/atstudio/atstudio/service"/(k+".class")).is_file()
                    for k in ("Admission","Trial","PilotBridge","PilotMaintenance")), "CLASS_IDENTITY")
        print("COMPILED", flush=True)
        schema = "ats_trial_" + secrets.token_hex(6)
        password = secrets.token_hex(24)
        def invoke(mode, endpoint, port, head=guard.EMPTY):
            result = java([lab.JAVA, "-Xmx384m", "-Duser.timezone=Asia/Seoul", f"-Djava.io.tmpdir={work}",
                          "-cp", cp, "com.atstudio.atstudio.service.Trial", mode],
                          f"{port}:{schema}:{password}:{endpoint.server_uuid}:{head}".encode())
            require(("VERIFIED_"+mode).encode() in result, "JAVA_"+mode)
            return True

        def init(cli, ini, member=False):
            ident = lab.run(cli, work, env, b"SELECT @@server_uuid;").decode().strip()
            lab.run(cli, work, env, f"CREATE DATABASE {schema} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;".encode())
            if member:
                lab.run(cli, work, env, (f"CREATE USER 'pilot_fixture'@'127.0.0.1' IDENTIFIED BY '{password}';"
                    f"GRANT SELECT,INSERT,UPDATE,DELETE ON `{escaped}`.* TO 'pilot_fixture'@'127.0.0.1';").encode())
            return shadow.Endpoint(ini, ident)

        def single(endpoint,label):
            folder = work/label
            folder.mkdir()
            return point.Point(endpoint,schema,lab.MYSQL/"mysql.exe",folder,lambda: True,lambda: True,
                               old,MIGRATIONS)

        (work/"public").mkdir()
        (work/"private").mkdir()
        ledger = work/"authority"
        ledger.write_bytes(guard.HEADER)
        issued = ("B1-ISSUANCE-V1\n" + "".join(f"{i}\n" for i in range(1,31))).encode()
        grants = (f"B1-GRANTS-V1,{day}\n" + "".join(
            f"{i},{i+100},1,2026-11-23,2026-12-22,5,{int(i==1)}\n" for i in range(1,31))).encode()
        (work/"issued").write_bytes(issued)
        (work/"grants").write_bytes(grants)
        escaped = schema.replace("_", "\\_")
        capture = work/"capture"
        capture.mkdir()
        database = capture/"db"
        database.mkdir()
        (capture/"authority").mkdir()
        mysql = lab.MYSQL/"mysql.exe"
        with lab.database(work,"original",env) as (a,_,ini_a), lab.database(work,"middle",env) as (b,port_b,ini_b), \
                lab.database(work,"new",env) as (c,port_c,ini_c):
            origin,owner,dest = init(a,ini_a),init(b,ini_b),init(c,ini_c,True)
            lab.run(a+[schema], work, env, old)
            lab.run(a+[schema], work, env, seed+b"ALTER TABLE users AUTO_INCREMENT=800;")
            rows = ",".join(f"('proof-{n}',CONCAT(REPEAT('x',256),CONVERT(X'EC9585EAB8B0270A095C' USING utf8mb4)))"
                            for n in range(2874))
            lab.run(a+[schema],work,env,("INSERT INTO site_settings(setting_key,setting_value) VALUES "+rows+";").encode())
            key = secrets.token_hex(24)
            lab.run(b,work,env,(f"CREATE USER 'reader'@'127.0.0.1' IDENTIFIED BY '{key}';"
                    f"GRANT SELECT ON `{escaped}`.* TO 'reader'@'127.0.0.1';").encode())
            cfg = work/"reader.cnf"
            cfg.write_text(f"[client]\nprotocol=tcp\nhost=127.0.0.1\nport={port_b}\nuser=reader\npassword={key}\n",encoding="ascii")
            reader = shadow.Endpoint(cfg,owner.server_uuid)
            (work/"relay").mkdir()
            (work/"destination").mkdir()
            job = relay.Relay(origin,owner,reader,dest,schema,mysql,lab.MYSQL/"mysqldump.exe",
                              work,lambda:True,lambda:True,4*1024**2)
            baseline = job.capture()
            require(baseline.baseline.rows==2941,"SCALE")
            job.migrate_once(baseline,old,MIGRATIONS,guard.HEADER)
            print("WI057 43 43 52",flush=True)
            # A newly introduced table has no rows, but a reserved next ID. MAX(id) cannot recover it.
            lab.run(c+[schema],work,env,b"ALTER TABLE mail_campaigns AUTO_INCREMENT=911;")
            invoke("enroll",dest,port_c)
            sealed = ledger.read_bytes()
            anchor = sealed,sealed.split()[-1].decode()
            job.verify(baseline,sealed,tuple(range(1,31)))
            print("WI044 30 ADMITTED",flush=True)
            source = single(dest,"capture_control")
            trusted = source.capture(database,baseline,guard.sha(issued),guard.sha(grants),lambda:anchor)
            (capture/"authority/exclusions.v1").write_bytes(sealed)
            parts,meta = point.read_verified(database,trusted)
            require(meta["rows"]==2972,"ROW_COUNT")
            print("POINT 2972 ROWS 52 TABLES 44 NEXT 8 NULL",len(parts["database.sql"]),flush=True)
            invoke("withdraw",dest,port_c)
            latest = ledger.read_bytes()
            latest_proof = latest,latest.split()[-1].decode()
            expect = point._dump(source._read,source.order,meta["rows"]-5)
            require(latest.startswith(sealed) and latest != sealed, "EXTERNAL")
            require(job.capture()==baseline,"ORIGINAL")
            print("SOURCE SINGLE WITHDRAWAL",flush=True)
        # The original three DB processes have now stopped. Recovery has no connection to them.
        for label,proof in (("current",anchor),("behind",latest_proof)):
            with lab.database(work,label,env) as (client,port,ini):
                recovered = init(client,ini,True)
                require(recovered.server_uuid not in (origin.server_uuid,owner.server_uuid,dest.server_uuid),"UUID")
                restore = single(recovered,label+"_claim")
                def recon(received):
                    require(received==proof and ledger.read_bytes()==received[0],"MIRROR")
                    return invoke(label,recovered,port,received[1])
                # Simulated latest independently witnessed at each respective recovery date.
                ledger.write_bytes(proof[0])
                refused("ROOT",restore.restore_once,database,guard.EMPTY,lambda:proof,recon)
                refused("FRESHNESS",restore.restore_once,database,trusted,lambda:None,recon)
                refused("FRESHNESS",restore.restore_once,database,trusted,lambda:(sealed,latest_proof[1]),recon)
                drift = iter((proof,None))
                refused("FRESHNESS",restore.restore_once,database,trusted,lambda:next(drift),recon)
                require(not (restore.work/"b2-shadow.claim").exists(),"CLAIM")
                require(restore._read("SHOW TABLES;")=="","EARLY")
                restore.restore_once(database,trusted,lambda:proof,recon)
                refused("NONEMPTY",restore.restore_once,database,trusted,lambda:proof,recon)
                q = restore._read
                count = 30 if label=="current" else 29
                require(q("SELECT COUNT(*) FROM b2_trial_members;")==str(count),"PILOTS")
                require(point.counters(q,restore.order)["mail_campaigns"]==911,"NEW_SEQUENCE")
                if label=="behind":
                    require(point._dump(q,restore.order,meta["rows"]-5)==expect,"REVIVED")
                print("RESTORE",label,count,"PENDING COUNTERS_PRESERVED",flush=True)
        # Retain only this synthetic WI058 integration fixture from the first successful run.
        export = OUT/"capture"
        if not export.exists():
            export.mkdir()
            (export/"db").mkdir()
            point._private_write(export/"db",parts)
            (export/"authority").mkdir()
            (export/"authority/exclusions.v1").write_bytes(sealed)
            point.read_verified(export/"db",trusted)
    require(not work.exists(),"CLEANUP")
    print("PASS CLEANUP WALL",round(time.monotonic()-start,2),flush=True)


if __name__ == "__main__":
    exercise()
