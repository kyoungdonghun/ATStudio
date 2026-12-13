"""WI063, offline deterministic Windows build. No Gradle, application edits or boot."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
DEPLOY = HERE.parents[1]
BUILD = DEPLOY.parents[1] / "build"
OUT = BUILD / "WI-20261213-ATS-063"
APP = BUILD / "WI-20261213-ATS-044/reg/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar"
SOURCE = {
    DEPLOY / "b2_enrollment/PilotMaintenance.java": "40bfaf434b05add0242d02c6efb6aabda4354f0b4a2f0f7df11148d0f8c7221c",
    DEPLOY / "b2_data_transition/PilotBridge.java": "a3fae90b96d8275120a1c01913f2a96137142ed28c4c5f9ba43821c58515958e",
    HERE.parent / "Admission.java": "b5da4885ff55a18490e21adde56ba1d7b7efc1f8100071f7b3c55003aece5e66",
    HERE / "Operator.java": "92e599753495834784730bf937c47f8a98753b102c86d2489b791518176c1529",
    HERE / "ReplayStorage.java": "c52424fd12e59c66616b0afeefd3fa008f08119c24346376f0d13670f61d826b",
}
CLASSES = {"config/Operator", "config/Operator$1", "service/storage/ReplayStorage",
           "service/PilotBridge", "service/PilotMaintenance", "service/PilotMaintenance$Outcome",
           "service/PilotMaintenance$Inputs", "service/Admission", "service/Admission$1"}


def check(ok):
    if not ok:
        raise ValueError("BUILD_HOLD")


def source(p, pin):
    check(p.resolve(strict=True) == p and p.is_file() and p.stat().st_nlink == 1)
    raw = p.read_bytes()
    check(sha256(raw).hexdigest()==pin)
    return raw


def build():
    check(os.name=="nt" and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
          and not sys.flags.optimize and len(sys.argv)==1)
    out = BytesIO()
    javac = Path(os.environ["ProgramFiles"]) / "Java/jdk-17/bin/javac.exe"
    OUT.mkdir(exist_ok=True)
    check(OUT.resolve(strict=True)==OUT)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        base = Path(tmp).resolve()
        check(base.parent==OUT)
        app = source(APP, "39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876")
        with ZipFile(BytesIO(app)) as zipfile:
            for name in zipfile.namelist():
                if name.startswith(("BOOT-INF/classes/", "BOOT-INF/lib/")):
                    zipfile.extract(name,base)
        dest = base/"bin"
        dest.mkdir()
        files = []
        for path, pin in SOURCE.items():
            (base/path.name).write_bytes(source(path,pin))
            files.append(path.name)
        env = dict(SystemRoot=os.environ["SystemRoot"],TEMP=tmp,TMP=tmp,USERPROFILE=tmp)
        subprocess.run([javac,"-encoding","UTF-8","--release","17","-g:none","-proc:none","-cp",
                        "BOOT-INF/classes;BOOT-INF/lib/*","-d","bin",*files],check=True,
                       cwd=base,env=env,timeout=60)
        actual = {p.relative_to(dest).as_posix():p for p in dest.rglob("*") if p.is_file()}
        check(set(actual)=={"com/atstudio/atstudio/"+k+".class" for k in CLASSES})
        with ZipFile(out,"w") as archive:
            for name in sorted(actual):
                info = ZipInfo(name)
                info.create_system = 3
                info.external_attr = 0o100444 << 16
                archive.writestr(info,actual[name].read_bytes())
    return out.getvalue()


if __name__=="__main__":
    data = build()
    check(build()==data)
    pin = sha256(data).hexdigest()
    target = OUT / ("helper-"+pin+".jar")
    if not target.exists():
        with target.open("xb") as stream:
            stream.write(data)
    check(source(target,pin)==data)
    print("TWO IDENTICAL BUILDS",len(CLASSES),len(data),pin)
