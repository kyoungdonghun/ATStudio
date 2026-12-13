"""Offline only. Reproduce the unarmed WI047/03 evening candidate for the WI029 JAR."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import stat
import sys
from types import ModuleType
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / 'build'
PRIOR = BUILD / 'WI-20261212-ATS-047/03'
RELEASE = BUILD / 'WI-20261213-ATS-029'
OUT = BUILD / 'WI-20261213-ATS-033'
WORKER, SIGNER, HOST = 'b2-daily.zip', 'b2-witness.zip', 'evening_host_check.py'
BASE = {
    WORKER: (387216, 'a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a'),
    SIGNER: (28853, '8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb'),
    HOST: (10280, 'cf9a5ddd9fd49136ba574e9fd984797e3101e2135974d19977fe5da2cb123459'),
}
MANIFEST = '6c576385fe333a59d43a96a49856732e620c1b41d1fa0f596c06b0393fb661f1'
NEW = 'bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2'
OLD = 'ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75'
JAR = 'backend/ATStudio-0.0.1-SNAPSHOT-b2-test.jar'
BUILDER = '9404ec1de4f7a22d70beeae0bfc620eb07ecb4c19e7ed84349965c68033fb1c7'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(ok):
    if not ok:
        raise ValueError('WI033_HOLD')


def regular(path, pin, size=None):
    info = path.lstat()
    check(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
          and (size is None or info.st_size == size))
    data = path.read_bytes()
    check(sha(data) == pin)
    return data


def inventory(root, expected):
    """Compare exact case-sensitive relative names including directories, with no links."""
    directories = {p.as_posix() for name in expected for p in Path(name).parents if p != Path('.')}
    pending, files, visited = [root], set(), set()
    while pending:
        directory = pending.pop()
        info = directory.lstat()
        check(stat.S_ISDIR(info.st_mode) and directory.resolve(strict=True) == directory
              and not getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        for item in directory.iterdir():
            name = item.relative_to(root).as_posix()
            if name in directories:
                visited.add(name)
                pending.append(item)
            else:
                info = item.lstat()
                check(name in expected and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                      and not getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
                files.add(name)
    check(files == expected and visited == directories)


def verify_release():
    rows = regular(RELEASE / 'SHA256SUMS', MANIFEST).decode('ascii').splitlines()
    check(len(rows) == 153 and rows[0] == NEW + '  ' + JAR)
    expected = {line.split('  ')[1] for line in rows}
    check(len(expected) == len(rows))
    inventory(RELEASE / 'candidate', expected)
    for line in rows:
        pin, name = line.split('  ')
        regular(RELEASE / 'candidate' / name, pin, 70622475 if name == JAR else None)


def artifacts():
    verify_release()
    src = {name: regular(PRIOR / name, pin, size) for name, (size, pin) in BASE.items()}
    builder = ModuleType('wi041')
    tool = HERE / 'package.py'
    builder.__file__ = str(tool)
    exec(compile(regular(tool, BUILDER), str(tool), 'exec'), builder.__dict__)
    with ZipFile(BytesIO(src[WORKER])) as archive:
        hashes = json.loads(archive.read('custody.json'))
        check(len(hashes) == 22 and archive.namelist() == sorted([*hashes, 'custody.json']))
        files = {k: archive.read(k).decode('utf-8') for k in hashes}
    check(builder.pack(files) == src[WORKER])
    files['b2_observe.py'] = builder.once(files['b2_observe.py'], {
        f'\nJAR_SHA = "{OLD}"\n': f'\nJAR_SHA = "{NEW}"\n',
    })
    worker = builder.pack(files)
    check(len(worker) == BASE[WORKER][0])
    probe = builder.once(src[HOST].decode('utf-8'), {
        f'\nARCHIVE_SHA256 = "{BASE[WORKER][1]}"\n': f'\nARCHIVE_SHA256 = "{sha(worker)}"\n',
    })
    compile(probe, HOST, 'exec')
    return {WORKER: worker, SIGNER: src[SIGNER], HOST: probe.encode('utf-8')}


def publish(files, verify_only):
    check(BUILD.resolve(strict=True) == BUILD and OUT.resolve() == OUT)
    if not verify_only:
        OUT.mkdir(exist_ok=True)
    check(OUT.resolve(strict=True) == OUT and OUT.is_dir())
    for name, data in files.items():
        path = OUT / name
        if path.exists() or verify_only:
            regular(path, sha(data), len(data))
    for name, data in files.items():
        path = OUT / name
        if not verify_only and not path.exists():
            with path.open('xb') as stream:
                stream.write(data)
        regular(path, sha(data), len(data))


if __name__ == '__main__':
    check(sys.argv[1:] in ([], ['--check']) and sys.flags.isolated and sys.flags.no_site
          and sys.dont_write_bytecode and not sys.flags.optimize)
    outputs = artifacts()
    publish(outputs, len(sys.argv) == 2)
    for name, data in outputs.items():
        print(name, len(data), sha(data))
        if name.endswith('.zip'):
            with ZipFile(BytesIO(data)) as archive:
                print('custody', sha(archive.read('custody.json')))

