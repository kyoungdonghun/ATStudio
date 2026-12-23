"""Single-use retained PC15 MySQL. No command-line launch or automatic disposal."""
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import stat
import subprocess
import time

from scripts.sales_migration import rehearse as migration

RELEASE = "ats-pc-15-20261220"
PW = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
MATCH = b"RECONCILED-PC15-V1"


def require(ok):
    if not ok:
        raise RuntimeError("PC trial database held for review")


def location():
    return Path(os.environ["LOCALAPPDATA"])/"ATStudio/Private/pc15-20261220/database"


def regular(path):
    metadata = path.lstat()
    require(not metadata.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            and (stat.S_ISDIR(metadata.st_mode) or stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1))
    return metadata


def owner(path):
    # Never change the caller's permissions. Refuse an unexpected owner or a non-private root.
    env = {k: os.environ[k] for k in ("SystemRoot","TEMP","TMP")}
    env["ATS_PC_FOLDER"] = str(path)
    script = """
$ErrorActionPreference = 'Stop'
$me = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$acl = Get-Acl -LiteralPath $env:ATS_PC_FOLDER
if ($acl.GetOwner([Security.Principal.SecurityIdentifier]).Value -ne $me) {exit 1}
foreach ($rule in $acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
  if ($rule.AccessControlType -eq 'Allow' -and $rule.IdentityReference.Value -notin @(
      $me,'S-1-5-18','S-1-5-32-544','S-1-3-0')) {exit 1}
}
"""
    result = subprocess.run([PW,"-NoProfile","-NonInteractive","-Command",script],
                            capture_output=True, env=env, timeout=15)
    require(result.returncode == 0)


def validate(state):
    require(os.name == "nt" and state.is_absolute() and state == location()
            and state.parent.resolve(strict=True) == state.parent and state.parent.is_dir())
    regular(state.parent)
    owner(state.parent)


def write(path, data):
    with path.open("xb") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())


def protect(review):
    # Per-user Windows DPAPI. Do not retain the privileged or application password.
    code = """
$ErrorActionPreference = 'Stop'
$value = ConvertTo-SecureString -AsPlainText -Force -String ([Console]::In.ReadToEnd())
[Console]::Write((ConvertFrom-SecureString -SecureString $value))
"""
    result = subprocess.run([PW,"-NoProfile","-NonInteractive","-Command",code],
                            input=review.encode("ascii"),capture_output=True, timeout=15,
                            env={k:os.environ[k] for k in ("SystemRoot","TEMP","TMP")})
    require(result.returncode == 0 and re.fullmatch(rb"[0-9a-fA-F]{128,}",result.stdout))
    return result.stdout


def snapshot(state):
    """Detect additions, replacement, traversal or data changes since a clean shutdown."""
    regular(state)
    require(state.resolve(strict=True) == state)
    digest = sha256()

    def visit(path):
        meta = regular(path)
        digest.update(str((str(path.relative_to(state)),meta.st_dev,meta.st_ino,meta.st_mode)).encode())
        if stat.S_ISDIR(meta.st_mode):
            for child in sorted(path.iterdir()):
                if child != state/"closed":
                    visit(child)
        else:
            digest.update(str(meta.st_size).encode())
            with path.open("rb") as stream:
                while chunk := stream.read(1024*1024):
                    digest.update(chunk)

    visit(state)
    return digest.hexdigest().encode("ascii")


@contextmanager
def isolated(state):
    root = state/"fixture"
    root.mkdir()
    data = root/"data"
    init = root/"init.sql"
    system = {k: os.environ[k] for k in ("SystemRoot","TEMP","TMP")}
    with socket.socket() as probe:
        probe.bind(("127.0.0.1",0))
        port = str(probe.getsockname()[1])
    base = [migration.MYSQL/"mysqld.exe", "--no-defaults", "--no-monitor", "--datadir="+str(data),
            "--secure-file-priv=NULL", "--innodb-buffer-pool-size=64M", "--skip-log-bin",
            "--log-error="+str(root/"server.log"),"--local-infile=0","--tmpdir="+str(root)]
    subprocess.run([*base,"--initialize-insecure"],cwd=root, env=system, timeout=90, check=True,
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    secret = secrets.token_hex(24)
    write(init, f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{secret}';\n".encode("ascii"))
    process = None
    ready = False
    try:
        process = subprocess.Popen([*base,"--port="+port,"--bind-address=127.0.0.1","--mysqlx=OFF",
                                    "--event-scheduler=OFF","--init-file="+str(init)],cwd=root,env=system,
                                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

        def sql(statement, username="root", password=secret):
            require(process.poll() is None)
            result = subprocess.run([migration.MYSQL/"mysql.exe","--no-defaults","--protocol=TCP",
                                     "-h127.0.0.1","-P"+port,"-u"+username,"-BN","--default-character-set=utf8mb4",
                                     "--skip-reconnect","--local-infile=0"], input=statement.encode(),cwd=root,
                                    capture_output=True,timeout=30,
                                    env=dict(system,MYSQL_TEST_LOGIN_FILE=str(root/"empty.cnf"),MYSQL_PWD=password))
            require(result.returncode == 0)
            return result.stdout.decode().replace("\r\n","\n").rstrip("\n")

        for _ in range(100):
            require(process.poll() is None)
            try:
                row = sql("SELECT @@datadir, @@server_uuid, @@port, @@bind_address;")
            except RuntimeError:
                time.sleep(.2)
                continue
            directory, server, actual, address = row.split("\t")
            require(Path(directory.replace("\\\\","\\")).resolve(strict=True) == data and actual == port
                    and address == "127.0.0.1" and re.fullmatch(r"[0-9a-f-]{36}", server))
            ready = True
            break
        require(ready)
        init.unlink()
        yield sql, root, port
    finally:
        if process is not None and process.poll() is None:
            try:
                if ready:
                    sql("SHUTDOWN;")
                else:
                    process.terminate()
                process.wait(25)
                require(ready and process.returncode == 0)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(10)
        else:
            ready = False
        init.unlink(missing_ok=True)
        require(ready)


@contextmanager
def trial_database(state):
    state = Path(state)
    validate(state)
    require(not (state.parent/"matched").exists())
    state.mkdir()  # Never reuse a previous attempt, even after interruption.
    owner(state)
    write(state/"identity", RELEASE.encode())
    with isolated(state) as (sql, root, port):
        # Neither seed user may ever authenticate. Avoid PATH Java and unpinned
        # Gradle cache jars for credentials this trial has no use for.
        encoded = "!pc15-disabled"
        proof = migration.setup(sql,root,encoded)
        previous = migration.p.RELEASE
        try:
            migration.p.RELEASE = RELEASE
            migration.p.transfer(sql,root,proof)
        finally:
            migration.p.RELEASE = previous
        token = secrets.token_hex(24)
        review = secrets.token_hex(24)
        target = migration.p.TARGET
        sql(f"""USE {target};
          INSERT INTO users(id,nickname,email,password,is_verified,role)
             VALUES(2,'member','user@example.invalid','{encoded}',1,'USER');
          CREATE USER 'ats11b'@'127.0.0.1' IDENTIFIED BY '{token}';
          GRANT SELECT,INSERT,UPDATE,DELETE ON {target}.* TO 'ats11b'@'127.0.0.1';
          GRANT SELECT ON {migration.p.CONTROL}.launch TO 'ats11b'@'127.0.0.1';
          CREATE USER 'pc_review'@'127.0.0.1' IDENTIFIED BY '{review}';
          GRANT SELECT ON {target}.* TO 'pc_review'@'127.0.0.1';
          GRANT SELECT ON {migration.p.CONTROL}.launch TO 'pc_review'@'127.0.0.1';""")
        write(state/"review.dpapi",protect(review))

        def read(statement):
            require(statement.lstrip().upper().startswith("SELECT ") and ";" not in statement.strip().rstrip(";"))
            return sql(f"USE {target};\n"+statement,"pc_review",review)

        failure = None
        try:
            yield dict(PORT=port,USER="ats11b",PASSWORD=token,RECEIPT=str(root/"receipt"),
                       PUBLIC=str(root/"public"),PRIVATE=str(root/"private"),sql=read)
        except BaseException as interrupted:
            failure = interrupted
    write(state/"closed",snapshot(state))
    if failure is not None:
        raise failure


def cleanup_database(state):
    """Only a successful private comparison may release this exact stopped fixture."""
    state = Path(state)
    validate(state)
    regular(state)
    owner(state)
    for name in ("identity","closed","review.dpapi","fixture","fixture/receipt","fixture/reserved"):
        regular(state/name)
    require((state/"identity").read_bytes() == RELEASE.encode()
            and (state/"fixture/receipt").read_bytes() == (state/"fixture/reserved").read_bytes())
    proof = state.parent/"matched"
    regular(proof)
    require(proof.read_bytes() == MATCH)
    mail = state.parent/"mail"
    regular(mail)
    for kind in ("verification","receipt"):
        for stage in ("claim","accepted"):
            path = mail/(kind+"."+stage)
            regular(path)
            require(path.read_bytes() == b"1")
    require(state.resolve(strict=True) == location() and (state/"closed").read_bytes() == snapshot(state))
    shutil.rmtree(state)
