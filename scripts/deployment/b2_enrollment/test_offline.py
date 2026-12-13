"""Build and run the isolated in-memory SQL rehearsal using only the reviewed release."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile
import os

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'build/WI-20261213-ATS-014'
JAR = ROOT / 'build/WI-20261212-ATS-020/candidate/backend/ATStudio-0.0.1-SNAPSHOT-b2-test.jar'
H2 = Path.home() / '.gradle/caches/modules-2/files-2.1/com.h2database/h2/2.4.240'


def pin(path, expected):
    if path.resolve(strict=True) != path or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise RuntimeError('INPUT_DRIFT')


def run():
    pin(JAR, 'ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75')
    schema = ROOT / 'scripts/database/manual-wi20261212-011-b2-trial.sql'
    pin(schema, '8058db7b43f0e5f2003aadea116bcbdf286d2bfbd56623c7c96b8b529ffbdd72')
    h2, = H2.glob('*/h2-2.4.240.jar')
    pin(h2, '29b70e427cc1c40cdc376283adbb0cc62853073797bb5fe5761f81fe73d57ce0')
    OUT.mkdir(exist_ok=True)
    if OUT.resolve(strict=True) != OUT:
        raise RuntimeError('OUTPUT_PATH')
    env = {k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','PATH','JAVA_HOME')}
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        base = Path(tmp)
        classes = base / 'BOOT-INF/classes'
        with ZipFile(JAR) as archive:
            for member in archive.namelist():
                if member.startswith(('BOOT-INF/lib/', 'BOOT-INF/classes/')):
                    archive.extract(member, base)
        cp = os.pathsep.join(map(str, (base, classes, base / 'BOOT-INF/lib/*', h2)))
        opts = dict(cwd=base, env=env, check=True, timeout=45)
        subprocess.run(['javac', '--release', '17', '-proc:none', '-encoding', 'UTF-8',
                        '-cp', cp, '-d', str(base), str(HERE / 'PilotMaintenance.java'),
                        str(HERE / 'Rehearsal.java')], **opts)
        subprocess.run(['java', '-Xmx256m', '-Duser.timezone=UTC', '-Djava.io.tmpdir=' + tmp,
                        '-cp', cp, 'com.atstudio.atstudio.service.Rehearsal',
                        str(schema)], **opts)


if __name__ == '__main__':
    run()
