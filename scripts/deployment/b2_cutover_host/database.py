"""WI065. Owner-only, fresh Linux instances. No CLI, exposure, B1 write or automatic retry."""
from pathlib import Path
import hashlib
import os
import re
import secrets
import stat
import subprocess
import sys
import threading
import time
import uuid

if __package__:
    from ..b2_data_transition import guard, relay, shadow
    from ..b2_initial_db import point
    from ..b2_initial_db.operator import entry
else:
    import guard, relay, shadow, point, entry

SCHEMA = "atstudio_prod"
PORTS = {"mid":13317, "b2":13316, "replay":13318}
UID, GID = 110,112
ROOT = Path("/var/lib/atstudio-b2-db-owner")
ENV = {"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","HOME":"/nonexistent",
       "MYSQL_TEST_LOGIN_FILE":"/nonexistent/login.cnf"}
RIGHTS = {"loader": "SELECT, INSERT, CREATE, REFERENCES, INDEX, ALTER",
          "reader": "SELECT", "member": "SELECT, INSERT, UPDATE, DELETE"}
MASK = SCHEMA.replace("_","\\_")
SYS = Path("/usr/bin/systemctl")
MYSQLD = Path("/usr/sbin/mysqld")
SOCKET = Path("/run/mysqld/mysqld.sock")
LIVE = Path("/var/lib/mysql")
need = guard.require


def _base(role):
    need(role in PORTS,"ROLE")
    return "atstudio-b2" + ("" if role=="b2" else "-"+role)


def home(role):
    return Path("/var/lib")/(_base(role)+"-mysql")


def unit(role, boot=False):
    return _base(role)+"-db"+("-bootstrap" if boot else "")+".service"


def fragment(role, boot=False):
    return Path("/etc/systemd/system" if role=="b2" and not boot else "/run/systemd/system")/unit(role,boot)


def render(role, boot=False):
    """Root-owned fixed paths. A private /run contains the socket mount point, not RuntimeDirectory."""
    data = home(role)/"data"
    sock = home(role)/"socket"
    options = ("/usr/sbin/mysqld --no-defaults --datadir=/var/lib/mysql --socket=/run/mysqld/mysqld.sock "
               "--pid-file=/run/mysqld/mysqld.pid --secure-file-priv=NULL --local-infile=OFF "
               "--skip-name-resolve --skip-log-bin --mysqlx=OFF --persisted-globals-load=OFF "
               "--skip-slave-start --event-scheduler=DISABLED --performance-schema=OFF "
               "--default-time-zone=+00:00 --innodb-buffer-pool-size=134217728 "
               "--innodb-redo-log-capacity=67108864 --max-connections=48")
    lines = ["[Unit]", "Description=ATStudio isolated "+unit(role,boot),"After=local-fs.target",
             "[Service]","Type=exec","User=110","Group=112","UMask=0077","Environment=TZ=Asia/Seoul",
             "Restart=no","NoNewPrivileges=yes","LimitCORE=0","CapabilityBoundingSet=",
             "ProtectHome=yes","ProtectSystem=strict","PrivateTmp=yes","PrivateDevices=yes",
             "ProtectKernelTunables=yes","ProtectKernelModules=yes","ProtectControlGroups=yes",
             "KillMode=control-group","TimeoutStartSec=100","TimeoutStopSec=75",
             "TasksMax=150","MemoryMax=805306368","MemorySwapMax=0","CPUQuota=100%",
             "StandardOutput=null","StandardError=null","TemporaryFileSystem=/run:rw,nosuid,nodev,noexec",
             f"BindPaths={data}:/var/lib/mysql",f"BindPaths={sock}:/run/mysqld",
             "ReadWritePaths=/var/lib/mysql /run/mysqld","IPAddressDeny=any",
             f"ExecStartPre=/usr/bin/test /var/lib/mysql -ef {data}",
             f"ExecStartPre=/usr/bin/test /run/mysqld -ef {sock}"]
    if boot:
        lines.extend(["PrivateNetwork=yes","RestrictAddressFamilies=AF_UNIX","RuntimeMaxSec=150",
                      "ExecStartPre=/usr/bin/test ! -e /var/lib/mysql/auto.cnf",
                      "ExecStartPre="+options+" --skip-networking --initialize-insecure",
                      "ExecStart="+options+" --skip-networking --upgrade=NONE"])
    else:
        lines.extend(["RestrictAddressFamilies=AF_UNIX AF_INET","IPAddressAllow=127.0.0.1/32",
                      "ExecStartPre=/usr/bin/test -f /var/lib/mysql/auto.cnf",
                      f"ExecStartPre=/usr/bin/test -f {home(role)}/bootstrap-complete",
                      "ExecStart="+options+f" --bind-address=127.0.0.1 --port={PORTS[role]} --upgrade=NONE"])
        if role=="b2":
            lines.extend(["[Install]","WantedBy=multi-user.target"])
    return ("\n".join(lines)+"\n").encode("ascii")


def _sync(path):
    fd = os.open(path,os.O_NOFOLLOW|os.O_RDONLY|os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _directory(path,uid=0,gid=0,mode=0o700):
    path.mkdir(mode=0o700)
    os.chown(path,uid,gid,follow_symlinks=False)
    path.chmod(mode)
    _sync(path.parent)
    s = path.lstat()
    need(stat.S_ISDIR(s.st_mode) and path.resolve(strict=True)==path and
         (s.st_uid,s.st_gid,stat.S_IMODE(s.st_mode))==(uid,gid,mode),"DIR")
    need(not any(x.startswith("system.posix_acl") for x in os.listxattr(path)),"ACL")


def _exclusive(path,data=b"",mode=0o600):
    fd = os.open(path, os.O_WRONLY|os.O_NOFOLLOW|os.O_CREAT|os.O_EXCL,0o600)
    try:
        need(os.write(fd,data)==len(data),"WRITE")
        os.fchmod(fd,mode)
        os.fsync(fd)
    finally:
        os.close(fd)
    _sync(path.parent)


def _id(path):
    s = path.lstat()
    return s.st_dev,s.st_ino


def _read(path,cap):
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and 0<info.st_size<=cap,"SIZE")
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW),"rb") as f:
        need(os.path.samestat(os.fstat(f.fileno()),info),"DRIFT")
        raw = f.read(cap+1)
        need(len(raw)==info.st_size,"LENGTH")
        return raw


def _invoke(cmd,sql=b"",timeout=12):
    need(len(sql)<8192,"ADMIN_SIZE")
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                          env=ENV,cwd="/",close_fds=True) as p:
        clock = threading.Timer(timeout,p.kill)
        try:
            clock.start()
            with p.stdin:
                p.stdin.write(sql)
            result = p.stdout.read(32769)
            need(len(result)<=32768,"OUTPUT_LIMIT")
            status = p.wait()
            absent = (cmd[:5]==[SYS,"--no-pager","--no-ask-password","show","--value"]
                      and cmd[5:6]==["--property=LoadState"] and result==b"not-found\n")
            need(status==0 or (status==4 and absent),"COMMAND_UNCERTAIN")
            return result.decode("utf-8").rstrip("\r\n")
        finally:
            clock.cancel()
            if p.poll() is None:
                p.kill()
            p.wait()


def _sys(*args):
    return _invoke([SYS,"--no-pager","--no-ask-password",*args],timeout=115)


def _service(role,boot,active):
    path = fragment(role,boot)
    fields = "FragmentPath,DropInPaths,NeedDaemonReload,LoadState,ActiveState,MainPID,User,Group"
    props = dict(line.split("=",1) for line in _sys("show","--property="+fields,path.name).splitlines())
    need(props.get("FragmentPath")==str(path) and props.get("DropInPaths")=="" and
         props.get("NeedDaemonReload")=="no" and props["LoadState"]=="loaded" and
         props.get("User")=="110" and props.get("Group")=="112" and
         props.get("ActiveState")==("active" if active else "inactive"),"UNIT")
    need(_read(path,8192)==render(role,boot),"UNIT_BYTES")
    return int(props["MainPID"])


def _mysql(mysql,cnf,sock=None):
    args = [mysql,"--defaults-file="+str(cnf) if cnf else "--no-defaults",
            "--batch","--raw","--skip-column-names","--skip-reconnect","--skip-force",
            "--binary-mode","--local-infile=0","--connect-timeout=3","--default-character-set=utf8mb4"]
    if sock:
        args.extend(["--protocol=SOCKET","--socket="+str(sock),"--user=root"])
    return args


def _uuid(s):
    need(type(s) is str and str(uuid.UUID(s))==s and uuid.UUID(s).int!=0,"UUID")
    return s


def _auto(role):
    raw = _read(home(role)/"data/auto.cnf",128)
    match = re.fullmatch(rb"\[auto\]\nserver-uuid=([0-9a-f-]{36})\n",raw)
    need(match,"AUTO")
    return _uuid(match[1].decode())


def _assertion(ident):
    return (f"SET @owner=IF(@@server_uuid='{_uuid(ident)}' AND @@skip_networking=1 "
            "AND @@socket='/run/mysqld/mysqld.sock' AND @@datadir='/var/lib/mysql/' "
            "AND CURRENT_USER()='root@localhost' AND @@partial_revokes=0,'DO 0','HOLD');"
            "PREPARE verified FROM @owner; EXECUTE verified; DEALLOCATE PREPARE verified;\n")


def _account(role,kind):
    need(role in PORTS and kind in RIGHTS,"USER")
    return "ats_"+role+"_"+kind


def _account_sql(role,kind,password):
    need(re.fullmatch("[0-9a-f]{64}",password),"KEY")
    name = _account(role,kind)
    return (f"CREATE USER '{name}'@'127.0.0.1' IDENTIFIED BY '{password}';"
            f"GRANT {RIGHTS[kind]} ON `{MASK}`.* TO '{name}'@'127.0.0.1';")


def _grants(raw,role,kind):
    lines = raw.splitlines()
    user = f"`{_account(role,kind)}`@`127.0.0.1`"
    need(lines==["GRANT USAGE ON *.* TO "+user,
                 f"GRANT {RIGHTS[kind]} ON `{MASK}`.* TO "+user],"GRANTS")


def _login(role,password):
    need(role in ("b2","replay") and re.fullmatch("[a-f0-9]{64}",password),"LOGIN")
    db = dict(SPRING_DATASOURCE_URL=f"jdbc:mysql://127.0.0.1:{PORTS[role]}/{SCHEMA}"
              "?serverTimezone=Asia/Seoul&characterEncoding=UTF-8&zeroDateTimeBehavior=convertToNull",
              SPRING_DATASOURCE_USERNAME=_account(role,"member"),SPRING_DATASOURCE_PASSWORD=password)
    return db,{k:guard.sha(v.encode()) for k,v in db.items()}


def _client(role,kind,password):
    return (f"[client]\nprotocol=tcp\nhost=127.0.0.1\nport={PORTS[role]}\n"
            f"user={_account(role,kind)}\npassword={password}\n").encode()

class Host:
    """One trusted session. Confirm authority on preparation, plus full continuous fence for cutover."""
    def __init__(self,cfg,source_uuid,authority,fence):
        need(sys.platform=="linux" and sys.flags.isolated and sys.flags.no_site and
             sys.flags.dont_write_bytecode and not sys.flags.optimize and os.geteuid()==os.getuid()==0,"HOST")
        need(authority() is True,"AUTHORITY")
        self.authority,self.fence = authority,fence
        self.original = shadow.Endpoint(Path(cfg["mysql_defaults_file"]),_uuid(source_uuid))
        online = cfg["online"]
        self.mysql,self.dump = map(Path,(online["mysql_binary"],online["mysqldump_binary"]))
        need(online["schema"]==SCHEMA and len(online["tables"])==43,"SOURCE")
        for tool in (SYS,MYSQLD,self.mysql,self.dump,Path("/usr/bin/test")):
            entry._root(tool.parent)
            s = tool.lstat()
            need(stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022
                 and os.access(tool,os.X_OK),"BINARY")
        for name,path in (("mysql",self.mysql),("mysqldump",self.dump)):
            with path.open("rb") as f:
                need(hashlib.file_digest(f,"sha256").hexdigest()==online[name+"_sha256"],"TOOL_PIN")
        cnf = self.original.defaults
        entry._root(cnf.parent)
        info = cnf.lstat()
        need(info.st_uid==0 and stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode)==0o600
             and info.st_nlink==1,"DEFAULTS")
        self.inputs = {p:relay._identity(p) for p in (cnf,SYS,MYSQLD,self.mysql,self.dump)}
        need(stat.S_ISDIR(LIVE.lstat().st_mode) and stat.S_ISSOCK(SOCKET.lstat().st_mode)
             and LIVE.resolve(strict=True)==LIVE and SOCKET.resolve(strict=True)==SOCKET,"B1_PATH")
        self.physical = {p:_id(p) for p in (LIVE,SOCKET.parent,SOCKET)}
        self.ids = {"original":source_uuid}
        self.prepared = set()
        self.active = {}
        self.new_files = {}
        self.bound = self.connection = self.policy = self.claim = None
        entry._root(ROOT.parent)
        _directory(ROOT)
        self.physical[ROOT] = _id(ROOT)
        for name in ("relay","destination","capture","restore"):
            path = ROOT/name
            _directory(path)
            self.physical[path] = _id(path)
        self._check()

    def _check(self):
        need(self.authority() is True,"AUTHORITY")
        need(all(_id(p)==v for p,v in self.physical.items()) and
             len(self.physical)==len(set(self.physical.values())),"ALIAS")
        need(all(relay._identity(p)==v for group in (self.inputs,self.new_files) for p,v in group.items()),"DRIFT")
        for role,identity in self.active.items():
            path = home(role)/"socket/mysqld.sock"
            need(_id(path)==identity and _auto(role)==self.ids[role],"DB_DRIFT")
        return True

    def _held(self):
        need(self._check() and self.fence() is True,"FENCE")
        return True

    def _save(self,p,raw=b"",mode=0o600):
        _exclusive(p,raw,mode)
        self.new_files[p] = relay._identity(p)

    def prepare(self,role):
        self._check()
        need(role in PORTS and role not in self.prepared,"ROLE")
        for boot in (True,False):
            target = fragment(role,boot)
            entry._root(target.parent)
            need(not os.path.lexists(target) and
                 _sys("show","--value","--property=LoadState",unit(role,boot))=="not-found","EXISTS")
        for path,uid,gid,mode in ((ROOT/role,0,0,0o700),(home(role),0,GID,0o710),
                                  (home(role)/"data",UID,GID,0o700),(home(role)/"socket",UID,GID,0o700)):
            _directory(path,uid,gid,mode)
            self.physical[path] = _id(path)
            self._check()
        self._save(fragment(role,True),render(role,True),0o644)
        _sys("daemon-reload")
        need(_service(role,True,False)==0,"BUSY")
        self.prepared.add(role)

    def _socket(self,role,boot):
        path = home(role)/"socket/mysqld.sock"
        deadline = time.monotonic()+35
        while not path.exists() and time.monotonic()<deadline:
            time.sleep(0.2)
        s = path.lstat()
        need(stat.S_ISSOCK(s.st_mode) and s.st_uid==UID and _id(path)!=self.physical[SOCKET]
             and _service(role,boot,True)>1,"SOCKET")
        self._check()
        return path

    def _ping(self,command,expected):
        # Only this read is retried during server startup. Never repeat an INSERT, DDL or grant.
        end = time.monotonic()+24
        while True:
            self._check()
            try:
                status = _invoke(command,b"SELECT @@server_uuid;")
            except guard.Hold:
                if time.monotonic()>=end:
                    raise
                time.sleep(0.25)
                continue
            need(status==expected,"INSTANCE")
            return

    def provision(self,role):
        self._check()
        need(role in self.prepared and role not in self.ids,"PHASE")
        folder = ROOT/role
        self._save(folder/"provision.claim")
        need(not any((home(role)/"data").iterdir()) and not any((home(role)/"socket").iterdir())
             and _service(role,True,False)==0,"NOT_EMPTY")
        _sys("start",unit(role,True))
        sock = self._socket(role,True)
        ident = _auto(role)
        need(ident not in self.ids.values(),"INSTANCE")
        self.ids[role] = ident
        root = _mysql(self.mysql,None,sock)
        self._ping(root,ident)
        secret = secrets.token_hex(32)
        admin = folder/"admin.cnf"
        self._save(admin,("[client]\nuser=root\nprotocol=socket\nsocket="+str(sock)+"\npassword="+secret+"\n").encode())
        assertion = _assertion(ident)
        self._check()
        _invoke(root,(assertion+f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{secret}';").encode())
        admin_cli = _mysql(self.mysql,admin,sock)
        need(_invoke(admin_cli,(assertion+"SELECT @@global.time_zone,@@system_time_zone,"
              "@@version,@@lower_case_table_names;").encode()).split("\t")[:2]==["+00:00","KST"],"TZ")
        version = _invoke(admin_cli,b"SELECT @@version,@@lower_case_table_names;")
        need(re.fullmatch(r"8\.0\.46(?:-[^\s]+)?\t0",version),"ENGINE")
        sql = assertion + f"CREATE DATABASE {SCHEMA} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        kinds = ("loader","reader" if role=="mid" else "member")
        for kind in kinds:
            password = secrets.token_hex(32)
            self._save(folder/(kind+".cnf"),_client(role,kind,password))
            sql += _account_sql(role,kind,password)
        self._check()
        _invoke(admin_cli,sql.encode())
        for kind in kinds:
            name = _account(role,kind)
            evidence = _invoke(admin_cli,(assertion+f"SHOW GRANTS FOR '{name}'@'127.0.0.1';").encode())
            _grants(evidence,role,kind)
        self._check()
        _sys("stop",unit(role,True))
        need(_service(role,True,False)==0 and not os.path.lexists(sock),"BOOT_SHUTDOWN")
        self._save(home(role)/"bootstrap-complete",ident.encode(),0o444)
        self._save(fragment(role),render(role),0o644)
        _sys("daemon-reload")
        need(_service(role,False,False)==0 and _auto(role)==ident,"ENGINE_READY")
        self._check()
        _sys("start",unit(role))
        path = self._socket(role,False)
        self.active[role] = _id(path)
        self._ping(_mysql(self.mysql,admin,sock),ident)
        for kind in kinds:
            cli = _mysql(self.mysql,folder/(kind+".cnf"))+[SCHEMA]
            self._ping(cli,ident)
            status = _invoke(cli,b"SELECT @@port,@@bind_address,@@session.time_zone,CURRENT_ROLE(),DATABASE();")
            need(status.split("\t")==[str(PORTS[role]),"127.0.0.1","+00:00","NONE",SCHEMA],"ROLE")
            _grants(_invoke(cli,b"SHOW GRANTS;"),role,kind)
        self._check()
        return ident

    def login(self,role):
        self._check()
        need(role in self.active and role in ("b2","replay"),"ROLE")
        raw = _read(ROOT/role/"member.cnf",1024)
        secret = raw.decode("ascii").split("password=")[-1].strip()
        need(raw==_client(role,"member",secret),"CNF")
        return _login(role,secret)

    def _endpoint(self,role,kind="loader"):
        need(role in self.active,"INACTIVE")
        return shadow.Endpoint(ROOT/role/(kind+".cnf"),self.ids[role])

    def transition(self,ddl,migrations):
        self._held()
        need(self.bound is None and set(self.active)==set(PORTS),"STATE")
        job = relay.Relay(self.original,self._endpoint("mid"),self._endpoint("mid","reader"),
                          self._endpoint("b2"),SCHEMA,self.mysql,self.dump,ROOT,self._check,self.fence)
        baseline = job.capture()
        job.migrate_once(baseline,ddl,migrations,guard.HEADER)
        self.bound = (job,baseline)
        self.connection = (ddl,migrations)
        return self.bound

    def _jvm(self,mode,material,latest=None):
        self._held()
        role = "b2" if mode=="enroll" else "replay"
        args = ("original","mid","b2") + (() if role=="b2" else ("replay",))
        login,pins = self.login(role)
        consent,manifest,pin = self.policy
        return entry.run_once(mode,instances=tuple(self.ids[k] for k in args),db=login,db_pins=pins,
            consent=consent,manifest=manifest,policy_pin=pin,material=material,
            authority=self._check,fence=self.fence,latest=latest)

    def enroll(self,job,baseline,material,consent,manifest,policy_pin):
        self._held()
        need(self.bound==(job,baseline) and self.policy is None,"ORDER")
        job.verify(baseline,guard.HEADER)
        self.policy = (consent,manifest,policy_pin)
        need(self._jvm("enroll",material) is True,"ADMISSION")
        sealed = entry._ledger(entry._paths("enroll")[0])
        members = tuple(map(int,material[0].decode("ascii").splitlines()[1:]))
        job.verify(baseline,sealed,members)
        self.claim = material[1],material[3],sealed
        return sealed

    def _point(self,role,name):
        self._held()
        return point.Point(self._endpoint(role),SCHEMA,self.mysql,ROOT/name,self._check,self.fence,*self.connection)

    def capture(self,db_path,latest):
        need(self.claim is not None,"ORDER")
        roster,grants,sealed = self.claim
        current = latest()
        need(type(current) is tuple and len(current)==2 and current[0]==sealed,"LATEST")
        self._held()
        self._save(ROOT/"capture/point.claim")
        return self._point("b2","capture").capture(db_path,self.bound[1],roster,grants,latest)

    def replay(self,db_path,trusted_db_digest,latest):
        need(self.claim is not None and self.policy is not None,"ORDER")
        self._point("replay","restore").restore_once(db_path,trusted_db_digest,latest,
                                                       lambda proof:self._jvm("replay",proof,latest))
        return self._held()

    def stop(self,role):
        self._check()
        need(role in self.active and role in ("mid","replay") and _service(role,False,True)>1,"STOP")
        _sys("stop",unit(role))
        need(_service(role,False,False)==0 and not os.path.lexists(home(role)/"socket/mysqld.sock"),"STOP_FAILED")
        del self.active[role]
        return self._check()

