"""WI060 local continuation. Consume the first synthetic readback retained by WI058 only."""
import os
from pathlib import Path
import secrets
import sys
import tempfile
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from test_initial import BUILD, HERE, OUT, JAR, LAB, SEED, JOB, MIGRATIONS, point, guard, require, shadow, pin

READBACK = BUILD/"WI-20261213-ATS-058/readback"


def exercise():
    require(os.name=="nt" and sys.flags.isolated and sys.dont_write_bytecode and sys.flags.no_site
            and not sys.flags.optimize and len(sys.argv)==1,"LAB")
    pin(JAR,point.JAR)
    pin(JOB,"40bfaf434b05add0242d02c6efb6aabda4354f0b4a2f0f7df11148d0f8c7221c")
    pin(SEED/"PilotMysql.java","0b22d7dc74f154aa65f5800d12a880dcdbd7c3412aa56fc54e8ac6dac4e55f3c")
    pin(HERE/"PilotBridge.java","a3fae90b96d8275120a1c01913f2a96137142ed28c4c5f9ba43821c58515958e")
    pin(LAB/"windows_roundtrip.py","dac12f056b3b014c16dc35fe45ddc5d308485b5161f30f3f77bbd9f1aee1c455")
    sys.path.insert(0,str(LAB))
    import windows_roundtrip as lab
    original = OUT/"capture"
    trusted = guard.sha((original/"db/bindings.json").read_bytes())
    parts,meta = point.read_verified(READBACK/"db",trusted)
    require(point.read_verified(original/"db",trusted)==(parts,meta) and meta["rows"]==2972,"DIFFERENT")
    raw = (original/"authority/exclusions.v1").read_bytes()
    witness = raw,meta["seal_head"]
    require((READBACK/"authority/exclusions.v1").read_bytes()==raw
            and point._ledger(witness,witness[1])==raw,"LEDGER")
    old = (BUILD/"WI-20261124-ATS-012/gradle/resources/main/schema.sql").read_bytes().replace(b"\r\n",b"\n")
    print("MATCH WI058 DATABASE COUNTERS BINDINGS AUTHORITY",flush=True)
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        work = Path(folder).resolve()
        require(work.parent==OUT,"WORK")
        env = lab.env_for(work)
        with ZipFile(JAR) as archive:
            for name in archive.namelist():
                if name.startswith(("BOOT-INF/lib/","BOOT-INF/classes/")):
                    archive.extract(name,work)
        cp = os.pathsep.join(map(str,(work,work/"BOOT-INF/classes",work/"BOOT-INF/lib/*")))
        lab.run([lab.JAVA.with_name("javac.exe"),"--release","17","-encoding","UTF-8","-proc:none",
                 "-cp",cp,"-d",work,JOB,SEED/"PilotMysql.java",HERE/"PilotBridge.java",BASE/"Admission.java",
                 BASE/"Trial.java"], work,env)
        (work/"public").mkdir()
        (work/"private").mkdir()
        (work/"authority").write_bytes(raw)
        with lab.database(work,"readback",env) as (client,port,ini):
            schema = "ats_trial_"+secrets.token_hex(6)
            pattern = schema.replace("_","\\_")
            pwd = secrets.token_hex(24)
            ident = lab.run(client,work,env,b"SELECT @@server_uuid;").decode().strip()
            lab.run(client,work,env,(
                f"CREATE DATABASE {schema} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
                f"CREATE USER 'pilot_fixture'@'127.0.0.1' IDENTIFIED BY '{pwd}';"
                f"GRANT SELECT,INSERT,UPDATE,DELETE ON `{pattern}`.* TO 'pilot_fixture'@'127.0.0.1';").encode())
            restore = point.Point(shadow.Endpoint(ini,ident),schema,lab.MYSQL/"mysql.exe",work,
                                  lambda:True,lambda:True,old,MIGRATIONS)
            def replay(current):
                require(current==witness,"FRESHNESS")
                result = lab.run([lab.JAVA,"-Xmx384m","-Duser.timezone=Asia/Seoul",f"-Djava.io.tmpdir={work}",
                     "-cp",cp,"com.atstudio.atstudio.service.Trial","current"],work,env,
                     f"{port}:{schema}:{pwd}:{ident}:{current[1]}".encode())
                return b"VERIFIED_current" in result
            restore.restore_once(READBACK/"db",trusted,lambda:witness,replay)
            require(restore._read("SELECT COUNT(*) FROM b2_trial_members;")=="30","MEMBERS")
            print("RESTIC MYSQL RESTORED 52 2972 44 NEXT 8 NULL 30 PENDING REPLAY 0",flush=True)
    require(not work.exists(),"CLEANUP")
    print("PASS CLEANUP",flush=True)


if __name__=="__main__":
    exercise()
