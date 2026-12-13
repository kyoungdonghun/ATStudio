"""WI052. Fixed B2 TEST launch path. No configurable child, shell, writes or logging."""
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
from types import ModuleType

UNIT = 'atstudio.service'
UID, GID = 999, 988
ROOT = Path('/opt/atstudio/b2-launch')
APPROVAL = Path('/etc/atstudio-b2-launch/approval.json')
CREDENTIALS = Path('/run/credentials') / UNIT
TOSS = 'atstudio-b2-test'
ROLES = ('TOSS_CLIENT_KEY', 'TOSS_SECRET_KEY')
JAVA = Path('/usr/lib/jvm/java-17-openjdk-amd64/bin/java')
JAR = Path('/opt/atstudio/releases/20261212-b2-test/app.jar')
APP_SHA = '39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876'
MAIL_SHA = 'd89b841b6dd8d5af96f17b3636835ad2c11007f8942702a5108107399aed77f3'
LIBRARIES = {
    'runtime.py': 'dd987f3f4acbe15b6dc8e2dd0d292a86a7789fb395cee6f63852f4a7d7fe50e0',
    'policy_046.py': '7f426ffe94578bda9c28c5037c1feb08adbefff692b3790271701a2cdbf7f562',
}
DATABASE = {'SPRING_DATASOURCE_URL','SPRING_DATASOURCE_USERNAME','SPRING_DATASOURCE_PASSWORD','JWT_SECRET'}


def require(ok):
    if not ok:
        raise ValueError('HOLD')


def unique(pairs):
    require(len(pairs) == len(dict(pairs)))
    return dict(pairs)


def pair(raw, pins):
    """Same canonical envelope as WI048. The in-unit path has no enrollment logic."""
    require(type(raw) is bytes and 0 < len(raw) <= 512)
    data = json.loads(raw.decode('ascii'), object_pairs_hook=unique)
    require(type(data) is dict and set(data) == set(ROLES))
    for key, tag in zip(ROLES, ('ck','sk')):
        value = data[key]
        require(type(value) is str and re.fullmatch('test_' + tag + r'_[a-zA-Z0-9_-]{8,200}',value))
        require(hmac.compare_digest(hashlib.sha256(value.encode()).hexdigest(),pins[key]))
    require(hmac.compare_digest(raw,json.dumps(data,sort_keys=True,separators=(',',':')).encode()))
    return data


def protected_tree(path):
    for component in (path, *path.parents):
        s = component.lstat()
        require(stat.S_ISDIR(s.st_mode) and s.st_uid == 0 and not s.st_mode & 0o022)


def regular(s):
    require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_uid == 0 and not s.st_mode & 0o022)


def trusted(path, cap, *, pin=None):
    protected_tree(path.parent)
    with os.fdopen(os.open(path,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK),'rb') as fh:
        s = os.fstat(fh.fileno())
        regular(s)
        require(0 < s.st_size <= cap)
        if path == APPROVAL:
            require(s.st_gid == GID and stat.S_IMODE(s.st_mode) == 0o440)
        if path == JAR:
            require(hashlib.file_digest(fh,'sha256').hexdigest() == APP_SHA)
            return APP_SHA
        raw = fh.read(cap+1)
        require(len(raw) == s.st_size)
        if pin:
            require(hashlib.sha256(raw).hexdigest() == pin)
        return raw


def library(name):
    path = ROOT/name
    body = trusted(path,32768,pin=LIBRARIES[name])
    module = ModuleType(path.stem)
    exec(compile(body,str(path),'exec'),module.__dict__)
    return module


def credential_mode(s, directory, readonly, acl):
    """Noble POSIX ACL. Only root and the service UID, never its whole group."""
    bits = 5 if directory else 4
    entries = [(1,bits,-1),(2,bits,UID),(4,0,-1),(16,bits,-1),(32,0,-1)]
    expected = struct.pack('<I',2) + b''.join(struct.pack('<HHi',*item) for item in entries)
    require(readonly and s.st_uid == s.st_gid == 0 and acl == expected)
    require(stat.S_IMODE(s.st_mode) == (0o550 if directory else 0o440))
    if directory:
        require(stat.S_ISDIR(s.st_mode))
    else:
        require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and 0 < s.st_size <= 512)


def verify_fd(fd, directory):
    s = os.fstat(fd)
    credential_mode(s, directory, os.fstatvfs(fd).f_flag & os.ST_RDONLY,
                    os.getxattr(fd,'system.posix_acl_access'))
    return s


def credential():
    require(os.environ.get('CREDENTIALS_DIRECTORY') == str(CREDENTIALS))
    protected_tree(CREDENTIALS.parent)
    flags = os.O_NOFOLLOW | os.O_NONBLOCK | os.O_RDONLY | os.O_CLOEXEC
    directory = os.open(CREDENTIALS,flags | os.O_DIRECTORY)
    try:
        verify_fd(directory,True)
        require(os.listdir(directory) == [TOSS])
        with os.fdopen(os.open(TOSS,flags,dir_fd=directory),'rb') as stream:
            s = verify_fd(stream.fileno(),False)
            data = stream.read(513)
            require(len(data) == s.st_size)
            return data
    finally:
        os.close(directory)


def configuration(env, context, raw, runtime, policy, app_sha):
    require(type(context) is dict and set(context) == {
        'pins','manifest','consent','bridge','continuity','database','sender_sha256'})
    require(context['sender_sha256'] == MAIL_SHA and runtime.JAR == JAR.as_posix())
    require(not any(k.upper().startswith(('TOSS_', 'APP_PAYMENT_TOSS_', 'SPRING_APPLICATION_JSON',
                                         'SPRING_CONFIG_', 'JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS',
                                         'JDK_JAVA_OPTIONS', 'LD_PRELOAD')) for k in env))
    db = {k:env[k] for k in DATABASE}
    require(type(context['database']) is dict and set(context['database']) == DATABASE)
    for key, value in db.items():
        require(type(value) is str and 0 < len(value) <= 2048 and value.isprintable()
                and not any(marker in value for marker in ('$'+'{','#{')))
        runtime.match(runtime.sha(value),context['database'][key],'DB_PIN')
    require(db['SPRING_DATASOURCE_URL'] == 'jdbc:mysql://127.0.0.1:13316/atstudio_prod'
            '?serverTimezone=Asia/Seoul&characterEncoding=UTF-8&zeroDateTimeBehavior=convertToNull')
    require(len(base64.b64decode(db['JWT_SECRET'],validate=True)) >= 32)
    require(re.fullmatch('[A-Za-z0-9_]{1,32}',db['SPRING_DATASOURCE_USERNAME'])
            and db['SPRING_DATASOURCE_USERNAME'].lower() != 'root')
    private = {k:env[k] for k in runtime.PRIVATE - set(ROLES)}
    private.update(pair(raw, context['pins']))
    overlay, _ = policy.bindings(runtime,private,context['pins'],consent=context['consent'],
                                 manifest=context['manifest'],app_sha=app_sha,sender_sha=MAIL_SHA,
                                 approved_sender_sha=context['sender_sha256'])
    child = dict(PATH='/usr/bin:/bin',LANG='C.UTF-8',TZ='Asia/Seoul',**db,**overlay)
    argv = (str(JAVA),'-Xms256m','-Xmx2g','-Duser.timezone=Asia/Seoul',
            '-Dspring.config.location=classpath:/application.yml','-XX:-CreateCoredumpOnCrash',
            '-XX:ErrorFile=/dev/null','-XX:-HeapDumpOnOutOfMemoryError',
            *runtime.launch_args(context['bridge'],context['continuity']))
    return argv, child


def main():
    import resource
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    require(sys.platform == 'linux' and sys.flags.isolated and sys.flags.dont_write_bytecode
            and sys.flags.no_site and not sys.flags.optimize and sys.argv == [str(ROOT/'launch_052.py')])
    require(os.getuid() == os.geteuid() == UID and os.getgid() == os.getegid() == GID)
    require(Path.cwd() == JAR.parent and os.environ.get('SYSTEMD_EXEC_PID') == str(os.getpid()))
    require(Path('/proc/self/cgroup').read_bytes() == ('0::/system.slice/'+UNIT+'\n').encode())
    require(b'NoNewPrivs:\t1\n' in Path('/proc/self/status').read_bytes())
    protected_tree(ROOT)
    regular(Path(__file__).lstat())
    protected_tree(JAVA.parent)
    regular(JAVA.lstat())
    require(os.access(JAVA,os.X_OK))
    runtime = library('runtime.py')
    policy = library('policy_046.py')
    app_sha = trusted(JAR,100*1024*1024)
    context = json.loads(trusted(APPROVAL,2*1024*1024).decode('utf-8'),object_pairs_hook=unique)
    argv, child = configuration(os.environ,context,credential(),runtime,policy,app_sha)
    os.execve(str(JAVA),argv,child)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        sys.exit(78)
