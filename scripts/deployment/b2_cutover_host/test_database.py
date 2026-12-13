"""Local-only WI065. Four disposable Windows MySQL processes, no systemctl or real input."""
from contextlib import ExitStack
from datetime import datetime, timezone, timedelta
import os
from pathlib import Path
import runpy
import secrets
import sys
import tempfile
import time
from unittest.mock import patch
import uuid

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/"b2_initial_db"
sys.path[:0] = [str(HERE),str(BASE/"operator")]
import test_entry as lab63
import database as d
from database import guard, shadow, entry

OUT = lab63.BUILD/"WI-20261213-ATS-065"
lab = lab63.lab
need = guard.require


def static():
    need(len({d.home(k) for k in d.PORTS})==3,"HOMES")
    need(d.unit("b2")=="atstudio-b2-db.service","SERVICE")
    for role,port in d.PORTS.items():
        new = d.render(role).decode()
        old = d.render(role,True).decode()
        for unit in (old,new):
            need(unit.count("BindPaths=")==2 and unit.count(" -ef ")==2 and
                 "TemporaryFileSystem=/run:" in unit and "RuntimeDirectory" not in unit
                 and "User=110\nGroup=112" in unit and "Restart=no" in unit and
                 "password" not in unit and "ProtectSystem=strict" in unit,"UNIT")
        need("PrivateNetwork=yes" in old and old.count("--skip-networking")==2 and
             "--initialize-insecure" in old and "--port=" not in old and
             f"--bind-address=127.0.0.1 --port={port}" in new and "bootstrap-complete" in new
             and "--initialize" not in new,"NETWORK")
    lab63.blocked("ROLE",lambda:d.render("original"))
    lab63.blocked("LOGIN",lambda:d._login("mid","0"*64))
    lab63.blocked("BROAD",lambda:d._grants("GRANT ALL ON *.* TO root","b2","member"))
    lab63.blocked("FIELD",lambda:d.Host({},str(uuid.uuid4()),lambda:True,lambda:True))
    print("UNITS 3 BOOT 3 SERVE",flush=True)


class Lab(d.Host):
    def __init__(self,work):
        self.work = work
        self.env = lab.env_for(work)
        self.frozen = True
        self.fence = lambda:self.frozen
        self.active,self.ids = {},{}
        self.mysql,self.dump = lab.MYSQL/"mysql.exe",lab.MYSQL/"mysqldump.exe"
        self.claim = self.policy = self.bound = self.connection = None
        self.kit = work/"kit/helper.jar"
        self.kit.parent.mkdir()
        self.kit.write_bytes(lab63.builder.source(lab63.JAR,lab63.PIN))
        self.layout = {}
        for mode in ("enroll","replay"):
            root = work/("media-"+mode)
            root.mkdir()
            self.layout[mode] = tuple(root/k for k in ("ledger","public","private","claims","tmp"))
            for path in self.layout[mode][1:]:
                path.mkdir()
        self.layout["enroll"][0].write_bytes(entry.FRESH)
        for folder in ("relay","destination","capture","restore"):
            (work/folder).mkdir()

    def _check(self):
        return True

    def _save(self,path,raw=b"",mode=0o600):
        with path.open("xb") as f:
            f.write(raw)

    def _jvm(self,mode,material,latest=None):
        role = "b2" if mode=="enroll" else "replay"
        db,pins = self.login(role)
        paths = self.layout[mode]
        if mode=="replay":
            need(latest()==material,"STALE")
            paths[0].write_bytes(material[0])
        frame = entry._frame(lab63.runtime,mode,self.ids[role],d.PORTS[role],paths,db,pins,*self.policy,material)
        command = entry._command(lab.JAVA,lab63.builder.APP,self.kit,paths[-1])
        entry._exchange(command,self.kit.parent,self.env,{},frame,self._held)
        return True

    def prepare_lab(self,stack,role):
        cli,port,ini = stack.enter_context(lab.database(self.work,"db"+role,self.env))
        def run(sql):
            return lab.run(cli,self.work,self.env,sql)
        ident = run(b"SELECT @@server_uuid;").decode().strip()
        need(ident not in self.ids.values(),"UUID")
        self.ids[role] = ident
        run(b"SET GLOBAL time_zone='+00:00'; CREATE DATABASE atstudio_prod CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        if role=="original":
            self.original = shadow.Endpoint(ini,ident)
            return cli+["atstudio_prod"]
        d.PORTS[role] = port
        self.active[role] = True
        (self.work/role).mkdir()
        for kind in ("loader","reader" if role=="mid" else "member"):
            password = secrets.token_hex(32)
            run(d._account_sql(role,kind,password).encode())
            path = self.work/role/(kind+".cnf")
            path.write_bytes(d._client(role,kind,password))
            live = d._mysql(self.mysql,path)+[d.SCHEMA]
            grants = lab.run(live,self.work,self.env,b"SHOW GRANTS;").decode().strip()
            d._grants(grants,role,kind)
            user = d._account(role,kind)
            raw = lab.run(cli+["--raw"],self.work,self.env,
                          f"SHOW GRANTS FOR '{user}'@'127.0.0.1';".encode()).decode().strip()
            d._grants(raw,role,kind)
            if kind=="reader":
                import subprocess
                r = subprocess.run(live,input=b"CREATE TABLE forbidden(id INT);",cwd=self.work,env=self.env,
                                   capture_output=True,timeout=6)
                need(r.returncode!=0,"READER_WRITE")
        print("EXACT GRANTS",role,flush=True)


def test():
    need(os.name=="nt" and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
         and not sys.flags.optimize and len(sys.argv)==1,"LOCAL")
    static()
    lab63.builder.source(lab63.builder.APP,entry.PINS[entry.APP])
    OUT.mkdir(exist_ok=True)
    check = OUT.resolve(strict=True)
    need(check==OUT,"OUTPUT")
    today = datetime.now(timezone(timedelta(hours=9))).date()
    need("2026-11-23"<=str(today)<="2026-12-22","WINDOW")
    issued = ("B1-ISSUANCE-V1\n"+"".join(f"{i}\n" for i in range(1,31))).encode()
    grants = (f"B1-GRANTS-V1,{today}\n"+"".join(
        f"{i},{i+100},1,2026-11-23,2026-12-22,5,{int(i==1)}\n" for i in range(1,31))).encode()
    material = issued,guard.sha(issued),grants,guard.sha(grants)
    old = (lab63.BUILD/"WI-20261124-ATS-012/gradle/resources/main/schema.sql").read_bytes().replace(b"\r\n",b"\n")
    need(guard.sha(old)==d.relay.SCHEMA_PIN,"DDL")
    seed = runpy.run_path(str(lab63.SEED))["fixture"]().replace(
        b"2026-12-12 15:00:00",(str(today)+" 00:00:00").encode())
    seed += b"""INSERT INTO site_settings(setting_key,setting_value)
          VALUES ('listening.catalog.v1','{"revision":1,"trackIds":[1]}'); ALTER TABLE users AUTO_INCREMENT=800;"""
    start = time.monotonic()
    with tempfile.TemporaryDirectory(dir=OUT) as temp, ExitStack() as stack:
        work = Path(temp).resolve()
        need(work.parent==OUT,"BASE")
        owner = Lab(work)
        for item in (patch.object(d,"ROOT",work),patch.dict(d.PORTS),
                     patch.object(os,"O_NOFOLLOW",0,create=True),patch.object(os,"O_NONBLOCK",0,create=True),
                     patch.object(entry,"_paths",side_effect=owner.layout.__getitem__),
                     patch.object(entry,"_ledger",side_effect=lambda p:p.read_bytes())):
            stack.enter_context(item)
        original = owner.prepare_lab(stack,"original")
        lab.run(original,work,owner.env,old)
        lab.run(original,work,owner.env,seed)
        for role in d.PORTS:
            owner.prepare_lab(stack,role)
        owner.frozen = False
        migrations = lab63.BUILD.parent/"scripts/database"
        lab63.blocked("NO_FENCE",lambda:owner.transition(old,migrations))
        owner.frozen = True
        job,baseline = owner.transition(old,migrations)
        print("B1 RELAY MIGRATED",flush=True)
        consent,manifest = lab63.inputs()
        sealed = owner.enroll(job,baseline,material,consent,manifest,manifest["digest"])
        print("30 ADMITTED",flush=True)
        latest = lambda:(sealed,sealed.split()[-1].decode())
        dbdir = work/"db"
        dbdir.mkdir()
        digest = owner.capture(dbdir,latest)
        need((work/"capture/point.claim").exists(),"CAPTURE_CLAIM")
        print("52 CAPTURED",flush=True)
        need(owner.replay(dbdir,digest,latest) and job.capture()==baseline,"DRIFT")
        need(all((work/x/"b2-shadow.claim").exists() for x in ("relay","destination","restore")),"CLAIMS")
        print("52 RECOVERED SOURCE UNCHANGED",flush=True)
    need(not work.exists(),"CLEANUP")
    print("PASS CLEANUP",round(time.monotonic()-start,2),flush=True)


if __name__=="__main__":
    test()
