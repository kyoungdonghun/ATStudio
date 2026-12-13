"""Windows-only, synthetic WI060 + published nonsecret WI046 assets. Never read operator configuration."""
import os
from pathlib import Path
import secrets
import shutil
import tempfile
import zipfile
import sys

HOME = Path(__file__).resolve().parents[3]
SCRATCH = HOME/'build/WI-20261213-ATS-058'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import local_058 as l
p=l.p
BINARY = HOME/'build/WI-20261204-ATS-002-tools/restic_0.19.1_windows_amd64.exe'


def inputs(tmp):
    assert os.name=='nt'
    folders={name:tmp/name for name in p.DIRS}
    for folder in folders.values():
        folder.mkdir(parents=True)
    src=HOME/'build/WI-20261213-ATS-060/capture'
    pins={'bindings.json':'9359740b2af41a618019e3cfd1b857c904c5218a52e079643a27308ea7fd0087',
          'counters.json':'318f9d3c64fc94951a2f9b280209d96f5e2d39012512123b3097f4d8c533ed4b',
          'database.sql':'780dafac9ce8cc4561fa7371242fe563cfaf0575e22740c3995a618fe8e6e004'}
    for name,pin in pins.items():
        data=p.bounded(src/'db'/name,32*1024**2)
        p.need(p.digest(data)==pin)
        (tmp/'db'/name).write_bytes(data)
    (tmp/'authority/exclusions.v1').write_bytes(p.bounded(src/'authority/exclusions.v1',256))
    for name,pin in p.DDL.items():
        if name=='original.sql':
            data=(HOME/'build/WI-20261121-ATS-005/gradle-build/resources/main/schema.sql').read_bytes().replace(b'\r\n',b'\n')
        else:
            data=(HOME/'scripts/database'/name).read_bytes()
        p.need(p.digest(data)==pin)
        (tmp/'ddl'/name).write_bytes(data)
    release=HOME/'build/WI-20261213-ATS-046/release.zip'
    p.need(p.inspect(release,lambda:None)[1]=='648bf06c3772ddadad7354595b8591d28dfee39c847bacebe43cd33dca0b70a0')
    with zipfile.ZipFile(release) as z:
        z.extractall(tmp/'release')
    (tmp/'media/private/.continuity-owner').write_bytes(
        b'/var/lib/atstudio-online-trial/'+b'a'*32+b'/continuity\n/srv/atstudio-b2/public\n/srv/atstudio-b2/private\n')
    (tmp/'media/public/합성 시험.mp3').write_bytes(b'only-fixture'*90500)
    (tmp/'media/private/empty').mkdir()
    (tmp/'media/private/sample.wav').write_bytes(b'fixture-only'*361700)
    (tmp/'media/private/zero').touch()
    password=tmp/'synthetic'
    password.write_text(secrets.token_hex(32),encoding='ascii')
    return folders,password


def session(tmp,password):
    work=tmp/'work'
    work.mkdir(parents=True)
    return l.Local(BINARY,l.WIN_SHA,password,work,lambda:True,300)


def export(target):
    out=SCRATCH/'readback'
    out.mkdir()
    for name in ('db','authority'):
        shutil.copytree(target/name,out/name)
    p.database(out/'db',out/'authority/exclusions.v1')


if __name__=='__main__':
    SCRATCH.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=SCRATCH) as wd:
        tmp=Path(wd)
        roots,password=inputs(tmp)
        local=session(tmp,password)
        proof=p.catalog(roots,local.tick)[2]
        rid,sid,index=local.pack(roots,proof)
        print('PACK',len(index),proof['plain_bytes'],l.inventory(index,sid),flush=True)
        repo=local.work/'receiver'
        for key in index:
            (repo/key).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(local.work/'sender'/key,repo/key)
        (repo/'locks').mkdir()
        target=local.unpack(dict(snapshot=sid,repository=rid,proof=proof),index)
        print('RESTORED',len(p.catalog({k:target/k for k in p.DIRS},local.tick)[0]))
        if sys.argv[1:]==['--handoff']:
            export(target)
