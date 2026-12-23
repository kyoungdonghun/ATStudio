"""Operator-only, one-shot PC trial. No activation on import or in the fingerprint command."""
from contextlib import contextmanager
import ctypes
from datetime import datetime, timedelta
import getpass
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from secrets import compare_digest
import shutil
import stat
import subprocess
import sys
from threading import Thread
import time
from types import SimpleNamespace
import warnings


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REVIEW = HERE/'reviewed.sha256'
ARCHIVE = 'build/sales-pc-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar'
JAR = 'b35f382bb6c80d701e4d940a58000717f529a48ce1a533fae5f401437ddcbdaa'
FILES = [
    ARCHIVE,
    *('scripts/validation/sales_pc/'+name for name in (
        'pc_operator.py','pc_database.py','pc_mail.py','rehearse.py','edge.py','browser.cjs')),
    'scripts/sales_migration/rehearse.py','scripts/sales_migration/project.py',
    'src/main/resources/schema.sql','src/main/resources/seed.sql',
    *('src/salesCandidate/resources/'+name for name in
      ('sales-order-evidence.sql','sales-license-evidence.sql','sales-refund.sql')),
    'deploy/single-vps/restricted-mail/relay.py',
    'scripts/validation/feature-trial/SensTrialSubmit.java',
    'scripts/validation/feature-trial/SalesMailSubmit.java',
    *('frontend/dist-sales-pc-test/'+name for name in (
        'release-id.txt','index.html','assets/index-CoA85gVy.js',
        'assets/main-BLadB73D.css','assets/main-D3L--9WI.js')),
]
PORTS = (19125, 19412, 19413)


def require(ok):
    if not ok:
        raise RuntimeError('PC trial held')


def regular(path):
    info = path.lstat()
    require(path.is_absolute() and path.resolve(strict=True) == path
            and not getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            and stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    return path


def digest(value):
    return sha256(value.encode('utf-8')).hexdigest()


def fingerprint():
    pins = {name:sha256(regular(ROOT/name).read_bytes()).hexdigest() for name in sorted(FILES)}
    require(pins[ARCHIVE] == JAR)
    return digest(json.dumps(pins, sort_keys=True, separators=(',', ':')))


def reviewed():
    expected = regular(REVIEW).read_text('ascii').strip()
    require(re.fullmatch('[a-f0-9]{64}',expected) and compare_digest(expected, fingerprint()))


def modules():
    # The isolated interpreter has no ambient checkout on sys.path. Load only after review.
    sys.path.insert(0, str(ROOT))
    from scripts.validation.sales_pc import edge, pc_database, pc_mail, rehearse
    return SimpleNamespace(db=pc_database, mail=pc_mail, app=rehearse, edge=edge)


def tty():
    require(os.name == 'nt' and sys.flags.isolated and sys.dont_write_bytecode
            and sys.stdin is sys.__stdin__ and sys.stdout is sys.__stdout__
            and sys.stderr is sys.__stderr__ and all(f.isatty() for f in (sys.stdin,sys.stdout,sys.stderr)))
    warnings.simplefilter('error', getpass.GetPassWarning)


def private_root():
    return Path(os.environ['LOCALAPPDATA'])/'ATStudio/Private'


def run_state():
    return private_root()/'pc15-20261220'


def status(state):
    if not os.path.lexists(state):
        return 'UNUSED'
    require(state.resolve(strict=True) == state and state.is_dir())
    if not os.path.lexists(state/'database') and (state/'complete').is_file():
        require(regular(state/'complete').read_bytes() == b'1')
        return 'MATCHED_LOCAL_CLEANUP_COMPLETE'
    return 'CONSUMED_REVIEW_REQUIRED'


def check_pin(root, name, value):
    expected = regular(root/'routing-pins'/(name+'.sha256')).read_text('ascii').strip().lower()
    require(re.fullmatch('[a-f0-9]{64}', expected) and compare_digest(expected, digest(value)))
    return expected


def contacts(root):
    raw = regular(root/'billing-mail-wi009-routing.json').read_text('utf-8-sig')
    cfg = json.loads(raw)
    require(cfg.get('MaximumTrialDeliveries') == 6 and cfg.get('MaximumIncrementalCostKrw') == 0)
    gmail, service = cfg['TrialRecipient'].strip().lower(), cfg['ServiceId'].strip()
    require(re.fullmatch(r'[a-z0-9._%+-]{1,64}@gmail\.com', gmail) and service)
    check_pin(root,'contact',cfg['OperatorMailbox'].strip().lower())
    check_pin(root,'recipient',gmail)
    check_pin(root,'service',service)
    return gmail, service


def merchant(root):
    env = {}
    for tag, prefix in (('client','ck'), ('secret','sk')):
        value = getpass.getpass('기존 지정 상점의 Toss TEST '+tag+' 키 입력 (표시 안 함) > ')
        require(re.fullmatch('test_'+prefix+'_[A-Za-z0-9_-]+',value)
                and not value.endswith(('_local_inert','_offline_stub')))
        pin = check_pin(root, 'toss-test-'+tag, value)
        env['ATS_PC_'+tag.upper()+'_KEY'] = value
        env['ATS_PC_'+tag.upper()+'_SHA256'] = pin
    return env


def supervise_children():
    # A hard exit of this dedicated console must not leave the TEST app or MySQL running.
    class Limits(ctypes.Structure):
        _fields_ = [('times',ctypes.c_int64*2), ('flags',ctypes.c_uint32),
                    ('working_set',ctypes.c_size_t*2), ('active',ctypes.c_uint32),
                    ('affinity',ctypes.c_size_t), ('priority',ctypes.c_uint32*2),
                    ('io',ctypes.c_uint64*6), ('memory',ctypes.c_size_t*4)]
    api = ctypes.WinDLL('kernel32',use_last_error=True)
    api.CreateJobObjectW.restype = ctypes.c_void_p
    job = ctypes.c_void_p(api.CreateJobObjectW(None,None))
    limits = Limits(flags=0x2000)  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    require(job.value and api.SetInformationJobObject(job,9,ctypes.byref(limits),ctypes.sizeof(limits))
            and api.AssignProcessToJobObject(job,ctypes.c_void_p(-1)))
    # Only this process owns the non-inheritable handle. Windows closes it on exit.


def reserve(state, db):
    require(state == run_state() and status(state) == 'UNUSED')
    state.mkdir()  # Atomic, persistent across exits. No runner ever reopens an existing trial.
    db.regular(state)
    script = """
$ErrorActionPreference='Stop'
$path=$env:ATS_PC_FOLDER
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User
$acl=[Security.AccessControl.DirectorySecurity]::new()
$acl.SetOwner($sid)
$acl.SetAccessRuleProtection($true,$false)
$acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
    $sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
Set-Acl -LiteralPath $path -AclObject $acl
"""
    system = {k:os.environ[k] for k in ('SystemRoot','TEMP','TMP')}
    result = subprocess.run([db.PW,'-NoProfile','-NonInteractive','-Command',script],capture_output=True,
                            timeout=15,env=dict(system,ATS_PC_FOLDER=str(state)))
    require(result.returncode == 0 and not any(state.iterdir()))
    db.owner(state)
    db.write(state/'consumed',b'1')


def owns(app, port, pid):
    return app._listeners(port) == [('127.0.0.1:'+str(port),str(pid))]


@contextmanager
def application(app, fx, secret, gmail, keys, jar, database, usage_date):
    require(not app._listeners(19412))
    local = database/'pc.jar'
    with jar.open('rb') as src, local.open('xb') as dst:
        shutil.copyfileobj(src,dst)
    require(sha256(regular(local).read_bytes()).hexdigest() == JAR)
    env = dict(SystemRoot=os.environ['SystemRoot'],TEMP=str(database),TMP=str(database),
               ATS_PC_GMAIL=gmail,ATS_PC_ADULT_ATTESTED='1',ATS_PC_SMTP_PASSWORD=secret,
               ATS_PC_USAGE_DATE=usage_date,
               **app.db_env(fx),**keys)
    command = [app.JDK/'java.exe','-Xmx448m','-Djava.net.preferIPv4Stack=true',
               '-Djava.io.tmpdir='+str(database),'-Dfile.encoding=UTF-8','-XX:-CreateCoredumpOnCrash',
               '-jar',str(local),'--pc-test']
    with subprocess.Popen(command, cwd=database, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as child:
        env.clear()
        try:
            for _ in range(180):
                require(child.poll() is None)
                if owns(app,19412,child.pid):
                    break
                time.sleep(.5)
            require(child.poll() is None and owns(app,19412,child.pid))
            yield child
        finally:
            if child.poll() is None:
                child.terminate()
            child.wait(20)
    require(not app._listeners(19412))


@contextmanager
def gateway(mod, client_pin, recipient_pin):
    with mod.edge.make_edge(client_sha256=client_pin,recipient_sha256=recipient_pin) as edge:
        edge.daemon_threads = False  # Drain in-flight requests before stopping the app.
        thread = Thread(target=edge.serve_forever)
        thread.start()
        try:
            require(owns(mod.app,19413,os.getpid()))
            yield
        finally:
            edge.shutdown()
            thread.join()


def instructions(kst, usage_date):
    import msvcrt
    now = datetime.now(kst)
    require(now.date().isoformat() == usage_date)
    midnight = now.replace(hour=0,minute=0,second=0,microsecond=0) + timedelta(days=1)
    deadline = time.monotonic() + min(1800, (midnight-now).total_seconds())
    print('새 Chrome 게스트 창에서 작업 PC의 127.0.0.1 포트 19413을 여세요.')
    print('지정 계정으로 가입 후 인증 링크도 같은 창에서 여세요. 시험 비밀번호만 사용하세요.')
    print('로그인 후 개인 STANDARD 월간 TEST 9,900원 한 건만 확인하세요. 갱신·다운로드는 없습니다.')
    print('결과가 불분명하면 다시 요청하지 마세요. 창을 닫은 뒤 이 콘솔에서 중단하세요.')
    print('승인 화면과 두 메일을 확인하고 모든 게스트 창을 닫아 주세요.')
    print('30분 또는 한국 시간 자정 중 먼저 도달하는 시점에 시험을 닫습니다.')
    print('두 메일 확인 후 안내 메일의 시험 주문번호 입력 (표시 안 함, 중단은 빈칸) > ',flush=True)
    # Keep the browser lifetime bounded even if the operator leaves the keyboard.
    order = ''
    while time.monotonic() < deadline and datetime.now(kst) < midnight:
        if not msvcrt.kbhit():
            time.sleep(.1)
            continue
        char = msvcrt.getwch()
        if char == '\r':
            return order
        if char == '\b':
            order = order[:-1]
        else:
            require(len(order)<26 and re.fullmatch('[A-Z0-9-]',char))
            order += char
    raise TimeoutError()


def compare_receipt(mod, state, gmail, fx, received):
    # No writes to the ledger. Match an operator-reported receipt with the sole approved order.
    require(re.fullmatch(r'ATS-BILL-[0-9]{8}-[A-F0-9]{8}', received))
    require(compare_digest(mod.app.verify_ledger(fx['sql'],gmail), received))
    for kind in ('verification','receipt'):
        for suffix in ('claim','accepted'):
            require(regular(state/'mail'/(kind+'.'+suffix)).read_bytes() == b'1')
    require(input('가입 인증·승인 안내를 모두 수신하고 게스트 창을 닫았다면 MATCHED 2 입력 > ') == 'MATCHED 2')


def trial(mod, state, jar, gmail, service, keys, usage_date, month_used):
    db = state/'database'
    require(regular(state/'consumed').read_bytes() == b'1')
    with mod.db.trial_database(db) as fx:
        with mod.mail.operator_mail(gmail=gmail,service=service,usage_date=usage_date,month_used=month_used,
                                    state=state/'mail',jar=jar,jar_sha256=JAR,sql=fx['sql']) as secret:
            require(owns(mod.app,19125,os.getpid()))
            with application(mod.app,fx,secret,gmail,keys,jar,db,usage_date) as child:
                with gateway(mod,keys['ATS_PC_CLIENT_SHA256'],digest(gmail)):
                    received = instructions(mod.mail.KST,usage_date)
                    require(child.poll() is None and owns(mod.app,19412,child.pid))
        require(not any(mod.app._listeners(port) for port in PORTS))
        compare_receipt(mod,state,gmail,fx,received)
    # Only after the DB stopped and its retained snapshot was written.
    mod.db.write(state/'matched',mod.db.MATCH)
    mod.db.cleanup_database(db)
    mod.db.write(state/'complete',b'1')
    print('PC 시험 결과를 대조하고 새로 만든 로컬 시험 자료를 정리했습니다.')
    print('제공자 측 기록과 청구키는 조회하거나 삭제하지 않았습니다.')


def run():
    tty()
    reviewed()
    mod = modules()
    jar, actual = mod.app.package()
    require(jar == ROOT/ARCHIVE and actual == JAR and mod.edge.assets())
    state = run_state()
    require(status(state) == 'UNUSED' and not any(mod.app._listeners(port) for port in PORTS))
    require(state.parent.resolve(strict=True) == state.parent)
    mod.db.regular(state.parent)
    print('작업 PC 전용입니다. 지정 성인 한 명, TEST 9,900원 한 건, 메일 두 건만 허용합니다.')
    print('미확정 결과는 새로 시도하지 않고 대조용 자료를 보존합니다.')
    require(input('참여자의 성인 여부와 동의, 시험 범위를 확인했다면 TEST 9900 ONCE 입력 > ') == 'TEST 9900 ONCE')
    usage_date = datetime.now(mod.mail.KST).date().isoformat()
    month_used = int(input('오늘 확인한 이번 달 메일 사용 건수 > '))
    mod.mail.check_budget(usage_date,month_used)
    gmail, service = contacts(state.parent)
    keys = merchant(state.parent)
    try:
        reviewed()
        mod.mail.check_budget(usage_date,month_used)
        supervise_children()
        reserve(state,mod.db)
        trial(mod,state,jar,gmail,service,keys,usage_date,month_used)
    finally:
        keys.clear()


def main():
    args = sys.argv[1:]
    if args == ['--fingerprint']:
        print(fingerprint())
    elif args == ['--status']:
        tty()
        print(status(run_state()))
    elif args == ['--run']:
        run()
    else:
        print('PC15 HOLD')
        return 2
    return 0


if __name__ == '__main__':
    try:
        result = main()
    except BaseException:
        # Never include child diagnostics, exception text or private input.
        print('PC15 HOLD. 추가 요청 없이 결과 대조가 필요합니다.')
        result = 1
    sys.exit(result)
