"""Rehearse on Windows loopback with the verified WI003 archive. No proxy or outside services."""
import os, sys, time, secrets, subprocess, shutil
from hashlib import sha256
from zipfile import ZipFile
from pathlib import Path
if (__name__!="__main__" or sys.argv[1:]!=["--rehearse"] or os.name!="nt"
        or not sys.flags.isolated or not sys.flags.dont_write_bytecode or sys.flags.optimize):
    raise SystemExit("Offline Windows only. Use python -I -B windows.py --rehearse")

R=Path(__file__).resolve().parents[3]
W=R/"build/WI-20261225-ATS-003"
ZIP_PIN="90d4188fba46651091e4e42ffb9f22b261cec1f38bf3d32d2d1a0be28cf0a275"
archive=W/(ZIP_PIN+".zip")
assert archive.resolve()==archive and sha256(archive.read_bytes()).hexdigest()==ZIP_PIN
sys.path[:0]=[str(archive),str(R/"scripts/validation")]
import sales_read_restart as r, fixture as f, load
j=r.j
m=j.r
p=m.p
p.RELEASE=load.ID
APP=W/"dist/40e6d829016c1d7edb95c38a0e0432c6d5c6aed23b94441aef60c3737a980e87/app.jar"
PIN="65f4de7840b6956e7173df53111813de219f275e8287ed69aa85d21b4cd74805"
assert not j.listeners() and r.digest(APP)==PIN and os.name=="nt" and p.FFMPEG.is_file()
with m.isolated() as (sql,root,port):
    secret="At!"+secrets.token_hex(9)
    secret_hash=m.hashed(secret,root)
    shutil.copytree(APP.parent/"web",root/"web")
    schema=root/"schema"
    schema.mkdir()
    with ZipFile(archive) as z:
        for name in (*f.SQL, "seed.sql"):
            (schema/name).write_bytes(z.read("schema/"+name))
    env=f.provision(sql,root,secret_hash,p,schema,port)
    env.update({k:os.environ[k] for k in ("SystemRoot","TEMP","TMP")})
    load.seed(root,sql)
    print("TEST projection")
    for boot in (1,0,2):
        assert not j.listeners() and r.digest(APP)==PIN
        started=time.monotonic()
        cmd=["C:/Program Files/Java/jdk-17/bin/java.exe","-Xmx432m","-Djava.net.preferIPv4Stack=true","-Djava.io.tmpdir="+str(root.parent),"-jar",str(APP)]
        if boot: cmd.append("--integrated-local")
        app=subprocess.Popen(cmd,cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
        try:
            def guard():
                assert r.owned(app)
            while not r.owned(app):
                assert app.poll() is None and time.monotonic()-started<65
                time.sleep(.3)
            print("TEST boot",boot,round(time.monotonic()-started,3))
            if boot: load.trial(root,secret,sql,guard,False,boot)
            else: load.hold(False)
            guard()
        finally:
            if app.poll() is None: app.terminate()
            app.wait(10)
            assert not j.listeners()
assert not root.exists()
print("TEST Windows direct CLEAN")
