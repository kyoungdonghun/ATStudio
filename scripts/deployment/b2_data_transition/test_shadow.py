"""Synthetic-only pair of disposable MySQL instances for WI049. No arguments."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import guard
import shadow
from guard import require

ROOT = HERE.parents[2]
OUT = ROOT / "build/WI-20261213-ATS-049"
LAB = ROOT / "scripts/validation/synthetic-full-restore"
SEED = HERE.parent / "b2_enrollment_mysql/check.py"
MIGRATIONS = ROOT / "scripts/database"


def refused(label, call, *args):
    try:
        call(*args)
    except guard.Hold as failure:
        require(str(failure) == label, "UNEXPECTED_" + str(failure))
        print("REFUSED", label, flush=True)
        return
    raise AssertionError(label)


def test():
    require(os.name == "nt" and sys.flags.isolated and sys.flags.no_site and len(sys.argv) == 1, "LOCAL")
    require(guard.sha((LAB / "windows_roundtrip.py").read_bytes()) ==
            "dac12f056b3b014c16dc35fe45ddc5d308485b5161f30f3f77bbd9f1aee1c455", "LAB")
    require(guard.sha(SEED.read_bytes()) == "3c092b8e406758e1e808304b2eb51fa8693fe1bce8bf120fdc4899d94c7b9400", "SEED")
    old = subprocess.check_output(["git","show","1649de5da033eb3142301490559097e3307c23be:src/main/resources/schema.sql"], cwd=ROOT)
    require(guard.sha(old) == "60f3e427a26a56aa155437f141d92cb440b5255edfb6483a615fccd80261acd4", "OLD")
    seed = runpy.run_path(str(SEED))["fixture"]()
    sys.path.insert(0, str(LAB))
    import windows_roundtrip as lab
    OUT.mkdir(exist_ok=True)
    require(OUT.resolve() == OUT, "OUT")
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp).resolve()
        require(work.parent == OUT, "WORK")
        env = lab.env_for(work)
        schema = "ats_trial_shadow"
        with lab.database(work,"first",env) as (client, _, first), lab.database(work,"second",env) as (other, _, second):
            def init(cli, ini):
                origin = lab.run(cli, work, env, b"SELECT @@server_uuid;").decode().strip()
                lab.run(cli, work, env, f"CREATE DATABASE {schema} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;".encode())
                return shadow.Endpoint(ini, origin)
            a, b = init(client,first), init(other,second)
            lab.run(client+[schema],work,env,old)
            lab.run(client+[schema],work,env,seed+b"""
                INSERT INTO site_settings(setting_key,setting_value)
                    VALUES('listening.catalog.v1','{"revision":1,"trackIds":[1]}');
                START TRANSACTION;
                INSERT INTO tracks(id,title,bpm,tonality,user_id,audio_file) VALUES(1200,'Gap',70,'C',31,'fixture/gap.mp3');
                ROLLBACK;
                ALTER TABLE questions AUTO_INCREMENT=555;
                ALTER TABLE users AUTO_INCREMENT=800;
            """)
            def make(dest, label, fence):
                directory = work/label
                directory.mkdir()
                return shadow.Copy(a,dest,schema,lab.MYSQL/"mysql.exe",lab.MYSQL/"mysqldump.exe",directory,fence)
            refused("SAME_INSTANCE", make, a, "same", lambda: True)
            wrong = make(shadow.Endpoint(second,str(uuid.uuid4())), "wrong", lambda:True)
            refused("CLIENT_OR_SIZE",wrong.target_read,"SHOW TABLES;")
            job = make(b, "copy", lambda: True)
            snapshot = job.capture()
            require({"tracks\tid\t1201","users\tid\t800","questions\tid\t555"} <= set(snapshot.next_ids), "GAPS")
            print("BASE", len(snapshot.next_ids), "GAPS",snapshot.baseline.rows,flush=True)
            gate = make(b,"held",lambda:False)
            refused("FENCE",gate.migrate_once,snapshot,MIGRATIONS,guard.HEADER,old)
            refused("CLAIM",gate.migrate_once,snapshot,MIGRATIONS,guard.HEADER,old)
            require(job.target_read("SHOW TABLES;") == "", "PREWRITE")
            job.migrate_once(snapshot,MIGRATIONS,guard.HEADER,old)
            print("PASS COPY 43 44 46 49 49 52",flush=True)
            refused("CLAIM",job.migrate_once,snapshot,MIGRATIONS,guard.HEADER,old)
            refused("NONEMPTY",make(b,"other",lambda:True).migrate_once,snapshot,MIGRATIONS,guard.HEADER,old)
            lab.run(other+[schema],work,env,b"ALTER TABLE tracks AUTO_INCREMENT=1400;")
            guard.compare(job.target_read,snapshot.baseline,guard.HEADER)
            refused("NEXT_DRIFT", job.verify, snapshot, guard.HEADER)
            require(job.capture()==snapshot,"ORIGINAL")
            print("PASS ORIGINAL PRESERVED",flush=True)
    require(not work.exists(), "CLEANUP")
    print("PASS CLEANUP",flush=True)


if __name__ == "__main__":
    test()
