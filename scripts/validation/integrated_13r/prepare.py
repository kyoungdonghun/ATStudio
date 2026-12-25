"""Build WI003 disposable guest from the independently verified integrated bundle."""
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import json,sys
if __name__!="__main__" or sys.argv[1:] or not sys.flags.isolated or not sys.dont_write_bytecode:
    raise SystemExit("Offline builder only. Use python -I -B prepare.py")
HERE=Path(__file__).resolve().parent
R=HERE.parents[2]
W=R/"build/WI-20261225-ATS-003"
ZIP_PIN="90d4188fba46651091e4e42ffb9f22b261cec1f38bf3d32d2d1a0be28cf0a275"
BASE=R/"scripts/sales_isolation"
sys.path[:0]=[str(BASE),str(R/"scripts/deployment")]
import pack, sales_integrated as si
from pack import require, checked, digest
bundle=W/"dist/40e6d829016c1d7edb95c38a0e0432c6d5c6aed23b94441aef60c3737a980e87"
pack.ordinary(W)
jar, = (W/"repair/libs").glob("*-sales-release.jar")
require(si.assemble(W/"dist",jar,W/"frontend/dist-sales-integrated")==bundle.name,
        "Different build. Preserve the original pin and review the new bundle separately.")
si.verify(bundle)
manifest=json.loads((bundle/"manifest.json").read_bytes())
files={"bundle/manifest.json":checked(bundle/"manifest.json",bundle.name)}
for name,pin in {"nginx.conf":manifest["proxy"],"app.jar":manifest["app"],**{"web/"+k:v for k,v in manifest["web"].items()}}.items():
    files["bundle/"+name]=checked(bundle/name,pin)
with ZipFile(BytesIO(files["bundle/app.jar"])) as jar:
    for name,pin in {**manifest["sql"],"seed.sql":pack.PINS["schema/seed.sql"]}.items():
        data=jar.read("BOOT-INF/classes/"+name)
        require(digest(data)==pin,"sql pin")
        files["schema/"+name]=data
    for name in jar.namelist():
        if name.startswith("BOOT-INF/classes/"):
            pack.scan(jar.read(name))
def base(name):
    return checked(BASE/name,pack.PINS[name],lf=True).decode()
def add(name,text):
    compile(text,name,"exec")
    files[name]=text.encode()
pre=base("preflight.py").replace("11C","13r")
pre=pre.replace(pack.PINS["bundle/manifest.json"],bundle.name).replace(pack.PINS["bundle/app.jar"],manifest["app"])
pre=pre.replace('"restricted", "schema"','"schema"').replace('"README.md"','"load.py"')
pre="".join(line for line in pre.splitlines(keepends=True) if "restricted" not in line)
add("preflight.py",pre)
# Git stores LF. The reviewed guest contains the original Windows CRLF bytes.
project_path=R/"scripts/sales_migration/project.py"
pack.ordinary(project_path)
project=project_path.read_bytes()
if digest(project)=="93a8787568defd7a8c075fc5158a10610d62cd3c9dbe580fa7702b05ef184905":
    project=project.replace(b"\n",b"\r\n")
require(digest(project)=="dad02e95d416b99d7ba7a11bd487efd818c958a50074a41cd698b0dc8c79a61f","unreviewed bytes: project.py")
add("project.py",project.decode().replace("ats-local-11c-20261220",si.ID))
fixture=base("fixture.py").replace(pack.PINS["bundle/app.jar"],manifest["app"])
fixture=fixture.replace("ats-local-11c-20261220",si.ID).replace("RESTRICTED","INTEGRATED").replace('ROOT/"restricted/nginx.conf"','ROOT/"bundle/nginx.conf"')
fixture=fixture.replace('(ROOT/"bundle/nginx.conf", NGINX)','(NGINX,)')
fixture=fixture.replace("sine=frequency=440:duration=2","anullsrc=r=44100:cl=mono:d=2")
fixture=fixture[:fixture.index("def smoke(")]+fixture[fixture.index("def rehearse("):]
fixture=fixture[:fixture.index('        cmd=[java')]+'''
        import load
        load.seed(root,sql)
        with managed(nginx,root) as proxy:
            wait_listener(proxy,18084)
            for boot in (1,0,2):
                check(sha256(JAR.read_bytes()).hexdigest()==JAR_PIN)
                cmd=[java,"-Xmx432m","-Djava.net.preferIPv4Stack=true","-Djava.io.tmpdir=/tmp","-jar",str(JAR)]
                if boot:
                    cmd.append("--integrated-local")
                start=time.monotonic()
                with managed(cmd,root,env if boot else None,expected_exit=(0,143)) as app:
                    wait_listener(app,18083)
                    def guard():
                        check(owned(server,int(port)) and owned(app,18083) and owned(proxy,18084))
                    guard()
                    print("TEST boot",boot,"listener seconds",round(time.monotonic()-start,3),flush=True)
                    if boot:
                        load.trial(root,login,sql,guard,True,boot)
                    else:
                        load.hold(True)
                    guard()
                check(not any(key.endswith(":46A3") for key,_ in listeners(Path("/proc"))))
    check(not list(listeners(Path("/proc"))))


'''+fixture[fixture.index("def interrupt("):]
add("fixture.py",fixture)
add("load.py",(HERE/"load.py").read_text(encoding="ascii"))
for key,data in files.items():
    if key!="bundle/app.jar":
        pack.scan(data)
payload=pack.encode(files)
require(digest(payload)==ZIP_PIN and len(payload)==72_321_127,"WI003 archive drift")
output=W/(ZIP_PIN+".zip")
pack.publish(output,payload)
with ZipFile(output) as archive:
    require(len(archive.namelist())==172 and archive.testzip() is None,"inventory mismatch")
print("Verified offline only", output.name)
