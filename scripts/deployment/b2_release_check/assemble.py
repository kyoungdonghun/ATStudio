"""WI041. Local-only assembly of pinned WI029, WI033 and the sales mail worker."""
import ast
import hashlib
from io import BytesIO
import json
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
from types import ModuleType
from zipfile import ZipFile, ZipInfo


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BUILD = ROOT / 'build'
OUT = BUILD / 'WI-20261213-ATS-041'
MAIL = ROOT / 'deploy/single-vps/restricted-mail'
JAVA = ROOT / 'scripts/validation/feature-trial'
TEMPLATES = ROOT / 'deploy/single-vps/nginx'
WORKER = BUILD / 'WI-20261213-ATS-033/b2-daily.zip'
VERIFIER = HERE.parent / 'backup/b2_evening/release_029.py'
PINS = {
    WORKER: 'cc63d83eb7a86b4d42e869f83500802a2d0ee67a743e9dad97c3c24672216032',
    VERIFIER: '59f9d681a2a5486b0cc958c9c2745c41fad580adc85142fecbe2018a648446a1',
    HERE.parent / 'b2_nginx.py': '5fac4ef7993f945fc9c0ad0f53c54dd1a514a8491ddd63e23bed5e139d3518a0',
    HERE.parent / 'frontend_cache.py': 'ca3984907efe25c605d49c7324316341f6caa64141a427af4f9746cb6157302d',
    TEMPLATES / 'listening-authenticated-admin-https.conf.template':
        '85985d762d4e497a8f295fa6403304783f667837c704812da2721d62a9293715',
    TEMPLATES / 'www-alias.conf.template': '36e47c9625ba1e20066f3f80101cc30355d5c959b8fe3b1b6a5be03196453264',
    TEMPLATES / 'https.conf.template': 'b41dd080c0cf194c8a5dab4406de43f2ab619777e0463d12a7d73e45514e2769',
    JAVA / 'SalesMailSubmit.java': '2b25545fc7157ba1a1db0b16581d1d2c9b3d8bc45b929a636f3851dbd058273f',
    JAVA / 'SensTrialSubmit.java': 'b74015034f6cea7ec197049392e4c96f7c0c198e9c98efcb64b7618089c07fcb',
    MAIL / 'relay.py': '312a757eb4f4a115bbf5504c2383c0a671ac06da83ff4fdc4f134a6ac3706918',
    MAIL / 'operational-service-dropin.conf.example':
        '829bd3949be5dcd76428ea598edd8045b415b7b5ea474712a497a0000b955171',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, code='WI041_HOLD'):
    if not ok:
        raise ValueError(code)


def pinned(path):
    info = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    data = path.read_bytes()
    require(sha(data) == PINS[path], 'SOURCE_DRIFT')
    return data


def load(path, data):
    module = ModuleType(path.stem)
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    return module


def constants(tree, keys):
    result = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
              if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
              and n.targets[0].id in keys}
    require(set(result) == set(keys))
    return result


def renderer():
    """Embed the public templates. Keep all three field byte checks intact."""
    source = pinned(HERE.parent / 'b2_nginx.py').decode().replace('\r\n', '\n')
    cache = constants(ast.parse(pinned(HERE.parent / 'frontend_cache.py')), ('MAPS', 'SECURITY_HEADERS'))
    templates = {p.name.split('.')[0]: pinned(p).decode().replace('\r\n', '\n')
                 for p in PINS if p.parent == TEMPLATES}
    replacements = {
        'from frontend_cache import MAPS, SECURITY_HEADERS':
            '\n'.join(f'{name} = {value!r}' for name, value in cache.items()),
        'TEMPLATES = Path(__file__).resolve().parents[2] / "deploy/single-vps/nginx"':
            f'TEMPLATES = {templates!r}',
        'return (TEMPLATES / (name + ".conf.template")).read_text(encoding="utf8")':
            'return TEMPLATES[name]',
    }
    for old, new in replacements.items():
        require(source.count(old) == 1)
        source = source.replace(old, new)
    compile(source, 'render_v2.py', 'exec')
    return source.encode()


def worker_contract():
    with ZipFile(BytesIO(pinned(WORKER))) as archive:
        tree = ast.parse(archive.read('b2_observe.py'))
    contract = constants(tree, ('JAR_SHA', 'FRONTEND_SHA', 'SCHEMA_SHA', 'B2_MODE'))
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'mode_properties']
    require(len(functions) == 1)
    namespace = dict(B2_MODE=contract['B2_MODE'], require=require)
    exec(compile(ast.Module(body=functions, type_ignores=[]), 'wi033', 'exec'), namespace)
    return contract, namespace['mode_properties']


def web_release():
    verifier = load(VERIFIER, pinned(VERIFIER))
    verifier.verify_release()
    contract, _ = worker_contract()
    manifest = verifier.regular(verifier.RELEASE / 'SHA256SUMS', verifier.MANIFEST)
    files = {}
    for row in manifest.decode('ascii').splitlines():
        digest, name = row.split('  ')
        dst = 'app.jar' if name == verifier.JAR else name
        files[dst] = verifier.regular(verifier.RELEASE / 'candidate' / name, digest)
    require(len(files) == 153 and sha(files['app.jar']) == contract['JAR_SHA'])
    with ZipFile(BytesIO(files['app.jar'])) as jar:
        require('BOOT-INF/classes/atstudio-b2-test' in jar.namelist())
        require(sha(jar.read('BOOT-INF/classes/schema.sql')) == contract['SCHEMA_SHA'])
    rows = ''.join(f'{sha(files[k])}  {k[9:]}\n' for k in sorted(files) if k.startswith('frontend/'))
    require(sha(rows.encode()) == contract['FRONTEND_SHA'], 'WI033_FRONTEND')
    return files


def zip_bytes(files):
    data = BytesIO()
    with ZipFile(data, 'w') as archive:
        for name, content in sorted(files.items()):
            entry = ZipInfo(name, (2026, 12, 13, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, content)
    result = data.getvalue()
    with ZipFile(BytesIO(result)) as archive:
        require(archive.namelist() == sorted(files))
        require(all(archive.read(k) == v for k, v in files.items()))
    return result


def dry_sender(jdk, tmp):
    """Dry Java template validation. Never use the sender's operator mode."""
    title = '관리자 결제 점검 요청'
    html = f'<div><h2>{title}</h2><p>관리자 결제 점검 화면에서 이슈 1번을 확인해 주세요.</p></div>'
    for body, expected in ((html, 0), (html + 'x', 1)):
        fields = ['sender@example.invalid', '[AT.M] ' + title, body, 'a' * 64,
                  'fixture', 'fixture', 'ncp:mail:kr:fixture:atstudio-mail']
        payload = b''.join(struct.pack('>I', len(v.encode())) + v.encode() for v in fields)
        run = subprocess.run([jdk, '-Xmx96m', '-Dloader.path=classes', '-Dloader.main=SalesMailSubmit',
                              '-cp', 'app.jar', 'org.springframework.boot.loader.launch.PropertiesLauncher',
                              'dry', '17'], input=payload, cwd=tmp, capture_output=True, timeout=35)
        require(run.returncode == expected, 'MAIL_DRY')


def sender(jar):
    """Share the release app.jar by digest. The relay needs its own regular copy."""
    compiler = shutil.which('javac')
    require(compiler and subprocess.check_output([compiler, '-version']).startswith(b'javac 17.'), 'JAVA17')
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        tmp = Path(folder)
        for name in ('SalesMailSubmit.java', 'SensTrialSubmit.java'):
            (tmp / name).write_bytes(pinned(JAVA / name))
        subprocess.run([compiler, '--release', '17', '-encoding', 'UTF-8', '-proc:none', '-d', 'classes',
                        'SalesMailSubmit.java', 'SensTrialSubmit.java'], check=True, cwd=tmp, timeout=30)
        classes = {p.relative_to(tmp).as_posix(): p.read_bytes() for p in (tmp / 'classes').iterdir()}
        require(set(classes) == {'classes/SalesMailSubmit.class', 'classes/SensTrialSubmit.class'})
        (tmp / 'app.jar').write_bytes(jar)
        dry_sender(str(Path(compiler).with_name('java' + Path(compiler).suffix)), tmp)
    digests = {name: sha(raw) for name, raw in classes.items()}
    digests['app.jar'] = sha(jar)
    return {**classes, 'relay.py': pinned(MAIL / 'relay.py'),
            'sales-artifacts.json': (json.dumps(digests, sort_keys=True) + '\n').encode(),
            'operational.conf': pinned(MAIL / 'operational-service-dropin.conf.example').replace(b'\r\n', b'\n')}


def main():
    require(sys.argv[1:] in ([], ['--check']) and sys.flags.isolated and sys.flags.no_site
            and sys.dont_write_bytecode and not sys.flags.optimize)
    require(BUILD.resolve(strict=True) == BUILD and OUT.resolve() == OUT)
    if not sys.argv[1:]:
        OUT.mkdir(exist_ok=True)
    require(OUT.resolve(strict=True) == OUT and OUT.is_dir())
    web = web_release()
    mail = sender(web['app.jar'])
    outputs = {'release.zip': zip_bytes(web), 'mail.zip': zip_bytes(mail), 'render_v2.py': renderer()}
    for name, data in outputs.items():
        target = OUT / name
        if not sys.argv[1:] and not target.exists():
            with target.open('xb') as file:
                file.write(data)
        require(target.resolve(strict=True) == target and target.lstat().st_nlink == 1
                and target.is_file() and target.read_bytes() == data, 'OUTPUT_DRIFT')
        print(name, len(data), sha(data))
    print('mail artifacts', mail['sales-artifacts.json'].decode().strip())


if __name__ == '__main__':
    main()
