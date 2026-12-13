"""No service starts. Model exclusive boot order and failures with generated inputs only."""
from contextlib import ExitStack
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import uuid

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/"b2_data_transition"),str(HERE.parent/"b2_initial_db"),
                str(HERE.parent/"b2_initial_db/operator")]
import database as d


class Sim(d.Host):
    def __init__(self,path):
        self.path = path
        self.mysql = path/"mysql"
        self.ids = {"original":str(uuid.uuid4())}
        self.instance = str(uuid.uuid4())
        self.prepared = {"mid"}
        self.active = {}
        self.log = []
        self.inject = None

    def _check(self):
        return True

    def _save(self,path,raw=b"",mode=0o600):
        with path.open("xb") as stream:
            stream.write(raw)

    def _socket(self,role,boot):
        path = d.home(role)/"socket/mysqld.sock"
        if not boot:
            path.touch(exist_ok=False)
        return path

    def _ping(self,command,expected):
        d.need(expected==self.instance,"INSTANCE")

    def action(self,*argv):
        if argv[0]=="start":
            marker = "offline" if "bootstrap" in argv[1] else "online"
            self.log.append(marker)
            if marker=="online":
                d.need(self.log[:4]==["offline","password","create","stop"],"EARLY_NETWORK")
                d.need((d.home("mid")/"bootstrap-complete").read_bytes()==self.instance.encode(),"MARKER")
        if argv[0]=="stop":
            self.log.append("stop")

    def query(self,command,sql):
        d.need(not any("password" in str(arg).lower() or "IDENTIFIED BY" in str(arg) for arg in command),
               "SECRET_ARGUMENT")
        if b"ALTER USER" in sql or b"CREATE DATABASE" in sql:
            d.need(sql.startswith(d._assertion(self.instance).encode()),"MISSING_ASSERTION")
            stage = "password" if b"ALTER USER" in sql else "create"
            self.log.append(stage)
            d.need(self.inject!=stage,"UNCERTAIN_"+stage)
            return ""
        if b"@@global.time_zone" in sql:
            return "+00:00\tKST\t8.0.46\t0"
        if b"@@version" in sql:
            return "8.0.46-0ubuntu0.test\t0"
        if b"@@bind_address" in sql:
            return "13317\t127.0.0.1\t+00:00\tNONE\tatstudio_prod"
        if b"SHOW GRANTS" in sql:
            if self.inject=="grants":
                return "GRANT ALL ON *.* TO root"
            role = "loader" if b"loader" in sql or "loader.cnf" in str(command) else "reader"
            suffix = " TO \x60"+d._account("mid",role)+"\x60@\x60127.0.0.1\x60"
            return ("GRANT USAGE ON *.*"+suffix+"\nGRANT "+d.RIGHTS[role]+
                    " ON \x60"+d.MASK+"\x60.*"+suffix)
        raise AssertionError("COMMAND")


def exercise(condition):
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as scope:
        work = Path(tmp)
        (work/"mid").mkdir()
        for leaf in ("data","socket"):
            (work/"next"/leaf).mkdir(parents=True)
        job = Sim(work)
        job.inject = condition
        if condition=="source":
            job.instance = job.ids["original"]
        scope.enter_context(patch.multiple(d,ROOT=work,home=lambda r:work/"next",_sys=job.action,
                           _auto=lambda r:job.instance,_invoke=job.query,_service=lambda r,b,a:int(a)*99,
                           fragment=lambda r:work/"new.service"))
        try:
            d.need(job.provision("mid")==job.instance,"ID")
        except d.guard.Hold as error:
            expected = {"source":"INSTANCE","password":"UNCERTAIN_password",
                        "create":"UNCERTAIN_create","grants":"GRANTS"}
            d.need(condition in expected and str(error)==expected[condition] and "online" not in job.log
                   and (work/"mid/provision.claim").is_file() and not (work/"new.service").exists(),"PARTIAL")
            print("REFUSED",condition)
        else:
            d.need(condition is None and job.log==["offline","password","create","stop","online"],"ORDER")
            print("ORDER VERIFIED")


if __name__=="__main__":
    d.need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
           and not sys.flags.optimize and len(sys.argv)==1,"TEST")
    for condition in ("source","password","create","grants",None):
        exercise(condition)
