"""WI046. Reproducible B2 TEST package. Local build only, no remote operations."""
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from types import ModuleType
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[2] / 'build'
OUT = BUILD / 'WI-20261213-ATS-046'
PRIOR = BUILD / 'WI-20261213-ATS-033'
EVENING = HERE.parent / 'backup/b2_evening'
UI = BUILD / 'WI-20261213-ATS-045'
APP = BUILD / 'WI-20261213-ATS-044/reg/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar'
JAR_SHA = '39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876'
FRONTEND_SHA = '1d3bddfcd688872504ca4dc0bb492b9624d1043922940c604b6c969e3f387494'
DAILY = 'b2-daily.zip'
SIGNER = 'b2-witness.zip'
PROBE = 'evening_host_check.py'
NGINX = 'render_with_policy_v2.py'
PINS = {
    APP: JAR_SHA,
    UI / 'frontend.sha256': FRONTEND_SHA,
    PRIOR / DAILY: 'cc63d83eb7a86b4d42e869f83500802a2d0ee67a743e9dad97c3c24672216032',
    PRIOR / SIGNER: '8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb',
    PRIOR / PROBE: '3c97c4bfa0008385b064c3406a48e633684c71f553f75829152e46ad86706985',
    EVENING / 'package.py': '9404ec1de4f7a22d70beeae0bfc620eb07ecb4c19e7ed84349965c68033fb1c7',
    HERE / 'assemble.py': '094ecbfbdec229d9327163ad0164c66be780c278a080e7587fb2d55624e48e6a',
    HERE / 'runtime.py': 'dd987f3f4acbe15b6dc8e2dd0d292a86a7789fb395cee6f63852f4a7d7fe50e0',
    HERE / 'public_routes.py': 'c96cf36291bb65fe11f5ad2548913af22d86aaddaeda7297694a05bb75ade13e',
    HERE / 'policy_046.py': '7f426ffe94578bda9c28c5037c1feb08adbefff692b3790271701a2cdbf7f562',
    HERE / 'mail-vault.conf': 'e4cd2d975e618eb34cd469e32631c1868c5ba62f3a5a8980562a26708adb795e',
}


def need(ok, reason='WI046_HOLD'):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked(path, pin):
    info = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
         and not getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    raw = path.read_bytes()
    need(sha(raw) == pin, 'INPUT_DRIFT_' + path.name)
    return raw


def read(path):
    return checked(path, PINS[path])


def load(path):
    module = ModuleType(path.stem)
    module.__file__ = str(path)
    exec(compile(read(path), str(path), 'exec'), module.__dict__)
    return module


def delta(a, b):
    with ZipFile(BytesIO(a)) as old, ZipFile(BytesIO(b)) as new:
        need(old.namelist() == new.namelist() and len(set(new.namelist())) == len(new.namelist()))
        return {n for n in old.namelist() if old.read(n) != new.read(n)}


def web(baseline):
    old = baseline.web_release()
    jar = read(APP)
    prefix = 'BOOT-INF/classes/com/atstudio/atstudio/service/'
    expected = {prefix + 'campaign/Campaign' + x + '.class' for x in (
        'Service', 'Service$View', 'Service$Draft', 'Service$RecipientAudit', 'Audience', 'Delivery')}
    need(delta(old['app.jar'], jar) == expected | {prefix + 'UserService.class'}, 'CLASS_DELTA')
    with ZipFile(BytesIO(jar)) as package:
        need(b'companyPhoneForWrite' in package.read(prefix + 'UserService.class')
             and b'blockedInTrial' in package.read(prefix + 'campaign/CampaignService.class'))
    rows = read(UI / 'frontend.sha256').decode('ascii').splitlines()
    pins = {name: digest for digest, name in (line.split('  ') for line in rows)}
    need(len(pins) == len(rows) == 152)
    baseline.load(baseline.VERIFIER, baseline.pinned(baseline.VERIFIER)).inventory(UI / 'frontend', set(pins))
    files = {'app.jar': jar, **{'frontend/' + name: checked(UI / 'frontend' / name, pin)
                               for name, pin in pins.items()}}
    names = lambda table: Counter(re.sub(r'-[A-Za-z0-9_-]{8}\.', '.', n) for n in table)
    need(names(files) == names(old), 'FRONTEND_ENTRY_DELTA')
    for page in ('SignupPage', 'ProfilePage', 'SocialCompleteProfilePage'):
        body, = [data for k, data in files.items() if k.startswith(f'frontend/assets/{page}-') and k.endswith('.js')]
        need('회사 연락처'.encode() not in body, 'UNAUTHORIZED_PHONE')
    need(any(b'/trial/terms#business' in data and b'/trial/privacy' in data
             for k, data in files.items() if k.startswith('frontend/assets/index-') and k.endswith('.js')))
    print('delta', len(expected)+1, 'classes', sum(old.get(k) != v for k,v in files.items() if k.startswith('frontend/')),
          'asset paths or bytes')
    return files


def backup():
    old = read(PRIOR / DAILY)
    package = load(EVENING / 'package.py')
    with ZipFile(BytesIO(old)) as archive:
        custody = json.loads(archive.read('custody.json'))
        sources = {name: archive.read(name).decode() for name in custody}
    need(len(sources) == 22 and package.pack(sources) == old)
    sources['b2_observe.py'] = package.once(sources['b2_observe.py'], {
        '\nJAR_SHA = "bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2"\n':
            f'\nJAR_SHA = "{JAR_SHA}"\n',
        '\nFRONTEND_SHA = "6042410106bcc10330e475669315b9291acdc5abdbe07d16eec15d261ab0c903"\n':
            f'\nFRONTEND_SHA = "{FRONTEND_SHA}"\n',
    })
    worker = package.pack(sources)
    need(len(worker) == len(old) and delta(old,worker) == {'b2_observe.py','custody.json'})
    checker = package.once(read(PRIOR / PROBE).decode(), {
        f'\nARCHIVE_SHA256 = "{sha(old)}"\n': f'\nARCHIVE_SHA256 = "{sha(worker)}"\n'})
    compile(checker, PROBE, 'exec')
    return {DAILY:worker, SIGNER:read(PRIOR / SIGNER), PROBE:checker.encode()}


def sender(baseline, jar):
    """Protect the B2 cap, reject type 25 in Python and in the native entry point."""
    once = load(EVENING / 'package.py').once
    relay = once(baseline.pinned(baseline.MAIL / 'relay.py').decode().replace('\r\n','\n'), {
        '                and len(recipient) <= 254 and (self.policy["recipientPolicy"] == "application"':
            '''                and recipient.rpartition("@")[2].casefold().rstrip(".").rsplit(".",1)[-1] != "invalid"
                and len(recipient) <= 254 and (self.policy["recipientPolicy"] == "application"''',
        '        require(kind < 18 or self.policy.get("operationalNotices") is True, "TYPE_REFUSED")':
            '        require(kind != 25 and (kind < 18 or self.policy.get("operationalNotices") is True), "TYPE_REFUSED")',
        '    require(data["recipientDailyLimit"] <= data["monthlyLimit"], "SALES_LIMIT_INVALID")':
            '''    require(data["recipientDailyLimit"] == 15 and data["monthlyLimit"] == 500
            and data["minimumIntervalSeconds"] == 5 and data["recipientPolicy"] == "application"
            and data.get("operationalNotices") is True, "SALES_LIMIT_INVALID")''',
        '        elif sys.argv[1:] == ["serve"]:\n            serve()':
            '        elif sys.argv[1:] == ["serve"]:\n            raise Refusal("B2_SALES_REQUIRED")',
    })
    compile(relay, 'relay.py', 'exec')
    native = once(baseline.pinned(baseline.JAVA / 'SalesMailSubmit.java').decode(), {
        '    public static void main(String[] args) {':
            '    public static void main(String[] args) {\n        if (args.length == 2 && args[1].equals("25")) System.exit(1);'})
    javac = shutil.which('javac')
    need(javac and subprocess.check_output([javac,'-version']).startswith(b'javac 17.'))
    with tempfile.TemporaryDirectory(dir=OUT) as work:
        tmp = Path(work)
        (tmp / 'SalesMailSubmit.java').write_bytes(native.encode())
        (tmp / 'SensTrialSubmit.java').write_bytes(baseline.pinned(baseline.JAVA / 'SensTrialSubmit.java'))
        (tmp / 'app.jar').write_bytes(jar)
        subprocess.run([javac,'--release','17','-encoding','UTF-8','-proc:none','-d','classes',
                        'SalesMailSubmit.java','SensTrialSubmit.java'],check=True,cwd=tmp,timeout=30)
        baseline.dry_sender(str(Path(javac).with_name('java'+Path(javac).suffix)),tmp)
        classes = {p.relative_to(tmp).as_posix():p.read_bytes() for p in (tmp/'classes').iterdir()}
    need(set(classes) == {'classes/SalesMailSubmit.class','classes/SensTrialSubmit.class'})
    digests = {name:sha(data) for name,data in classes.items()}
    digests['app.jar'] = sha(jar)
    need(digests['classes/SensTrialSubmit.class'] ==
         '909698dc2136905918ea06b0aa42c85141eee8427533e7e1809e9df8093b5f4f')
    return {**classes,'relay.py':relay.encode(),
            'sales-artifacts.json':(json.dumps(digests,sort_keys=True)+'\n').encode(),
            'operational.conf':baseline.pinned(baseline.MAIL/'operational-service-dropin.conf.example').replace(b'\r\n',b'\n'),
            'mail-vault.conf':read(HERE/'mail-vault.conf')}


def build():
    baseline = load(HERE/'assemble.py')
    files = web(baseline)
    inventory = ''.join(f'{sha(files[k])}  {k}\n' for k in sorted(files)).encode()
    render = load(HERE/'public_routes.py').extend(baseline.renderer())
    need(sha(render)=='9b305894340397fb970aaa9dbfc5be118a0807b6a8a1b5ba222d20ddb5a5464a')
    mail = sender(baseline,files['app.jar'])
    return {'release.zip':baseline.zip_bytes(files), 'mail.zip':baseline.zip_bytes(mail),
            NGINX:render, 'SHA256SUMS':inventory, 'runtime.py':read(HERE/'runtime.py'),
            'policy_046.py':read(HERE/'policy_046.py'), **backup()}


def main():
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize
         and sys.argv[1:] in ([],['--check']))
    need(BUILD.resolve(strict=True) == BUILD and OUT.resolve() == OUT)
    if not sys.argv[1:]:
        OUT.mkdir(exist_ok=True)
    need(OUT.resolve(strict=True) == OUT and OUT.is_dir())
    outputs = build()
    for name,data in outputs.items():
        target = OUT/name
        if sys.argv[1:] or target.exists():
            checked(target,sha(data))
    for name,data in outputs.items():
        target = OUT/name
        if not sys.argv[1:] and not target.exists():
            with target.open('xb') as file:
                file.write(data)
        checked(target,sha(data))
        print(name,len(data),sha(data))


if __name__ == '__main__':
    main()
