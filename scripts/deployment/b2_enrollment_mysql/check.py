"""Use WI020 and a throwaway 52-table fixture. Accept no credentials or connection arguments."""
import hashlib
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "build/WI-20261213-ATS-018"
JAR = ROOT / "build/WI-20261212-ATS-020/candidate/backend/ATStudio-0.0.1-SNAPSHOT-b2-test.jar"
JOB = HERE.parent / "b2_enrollment/PilotMaintenance.java"
LAB = ROOT / "scripts/validation/synthetic-full-restore"
DDL = ROOT / "src/main/resources/schema.sql"

def pin(path, expected):
    if path.resolve(strict=True) != path or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise RuntimeError("INPUT_DRIFT")

def fixture():
    rows = ["INSERT INTO subscriptions (id,name,user_type,price_monthly,price_yearly,download_per_day,max_whitelist_channels)"
            " VALUES (1,'STANDARD','INDIVIDUAL',1000,10000,5,1);"]
    for i in range(1,33):
        role = "ADMIN" if i == 31 else "USER"
        rows.append(f"INSERT INTO users(id,nickname,email,password,is_verified,role) VALUES"
                    f" ({i},'fixture{i}','trial{i}@example.invalid','fixture',1,'{role}');")
        if i <= 30:
            rows.append("INSERT INTO user_subscriptions(id,user_id,subscription_id,billing_cycle,status,started_at,expires_at)"
                        f" VALUES ({100+i},{i},1,'MONTHLY','CANCELLED','2026-11-23','2026-12-22');")
    rows.extend(["INSERT INTO tracks(id,title,bpm,tonality,user_id,audio_file,stream_audio_file,stream_required,is_active)"
                 " VALUES (1,'First',100,'D',31,'fixture/1.wav','fixture/1.mp3',1,1);",
                 "INSERT INTO track_downloads(user_id,track_id,downloaded_at) VALUES (1,1,'2026-12-12 15:00:00');",
                 "INSERT INTO licenses(user_id,track_id,license_code) VALUES (1,1,'00000000-0000-4000-8000-000000000001');"])
    return "".join(rows).encode()

def run():
    if os.name != "nt" or len(sys.argv) != 1 or not sys.flags.isolated or not sys.flags.no_site:
        raise RuntimeError("WINDOWS_ONLY")
    pin(JAR, "ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75")
    pin(DDL, "582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca")
    pin(JOB, "40bfaf434b05add0242d02c6efb6aabda4354f0b4a2f0f7df11148d0f8c7221c")
    pin(LAB/"windows_roundtrip.py","dac12f056b3b014c16dc35fe45ddc5d308485b5161f30f3f77bbd9f1aee1c455")
    sys.path.insert(0, str(LAB))
    import windows_roundtrip as lab
    OUT.mkdir(exist_ok=True)
    lab.require(OUT.resolve(strict=True) == OUT, "OUTPUT")
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp).resolve()
        lab.require(work.parent == OUT, "INPUT")
        env = lab.env_for(work)
        with ZipFile(JAR) as archive:
            for member in archive.namelist():
                if member.startswith(("BOOT-INF/lib/", "BOOT-INF/classes/")):
                    archive.extract(member, work)
        cp = os.pathsep.join(map(str,(work,work/"BOOT-INF/classes",work/"BOOT-INF/lib/*")))
        def java(args, data=b""):
            r = subprocess.run(args,input=data,cwd=work,env=env,capture_output=True,timeout=65)
            if r.returncode:
                markers = re.findall(rb"(?:[A-Za-z0-9_.]+(?:Error|Exception)|[a-zA-Z.]+\.java:\d+)",r.stdout+r.stderr)
                print("FAIL",markers[:12],markers[-6:],flush=True)
                raise RuntimeError("JVM")
            return r.stdout
        java([lab.JAVA.with_name("javac.exe"),"--release","17","-proc:none","-cp",cp,"-d",work,JOB,HERE/"PilotMysql.java"])
        print("COMPILED",flush=True)
        with lab.database(work,"mysql",env) as (client,port,_):
            password = secrets.token_hex(24)
            lab.run(client,work,env,f"CREATE USER 'pilot_fixture'@'127.0.0.1' IDENTIFIED BY '{password}';".encode())
            for label in ("normal","abort","usage"):
                name = "ats_trial_"+secrets.token_hex(6)
                lab.run(client,work,env,(f"CREATE DATABASE {name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
                    f"GRANT SELECT,INSERT,UPDATE ON {name}.* TO 'pilot_fixture'@'127.0.0.1';").encode())
                def query(sql):
                    return lab.run(client+[name],work,env,sql)
                query(DDL.read_bytes())
                query(fixture())
                def snapshot():
                    return [query(f"SELECT * FROM {table} ORDER BY id;".encode()) for table in
                            ("users","subscriptions","user_subscriptions","tracks","track_downloads","licenses")]
                before = snapshot()
                raw = java([lab.JAVA,"-Xmx384m","-Duser.timezone=UTC",f"-Djava.io.tmpdir={work}",
                            "-cp",cp,"com.atstudio.atstudio.service.PilotMysql",label],f"{port}:{name}:{password}".encode())
                lab.require(("VERIFIED_"+label).encode() in raw and before==snapshot(),"integrity")
                print("PASS",label,"SIX_TABLES_UNCHANGED",flush=True)
    lab.require(not work.exists(),"cleanup")
    print("CLEAN")

if __name__=="__main__":
    run()
