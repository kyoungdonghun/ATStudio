"""WI020 offline inspection. Run with python -I -B from repository root."""
import hashlib, re, sys, zipfile
from pathlib import Path
base = Path("build/WI-20261212-ATS-020")
web = Path("build/WI-20261212-ATS-013/b2-verified")
jar = Path("build/WI-20261212-ATS-011/out/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar")
out = base / "candidate"
def check(ok):
    if not ok:
        raise SystemExit("Inventory mismatch. Hold candidate.")
def sha(data):
    return hashlib.sha256(data).hexdigest()
def files(root):
    return {p.relative_to(root).as_posix(): p for p in sorted(root.rglob("*")) if p.is_file()}
def inventory(entries):
    return "".join(f"{sha(p.read_bytes())}  {name}\n" for name,p in sorted(entries.items())).encode()
def inspect(j, assets):
    check(sha(j.read_bytes()) == "ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75")
    check(len(assets)==152 and sha(inventory(assets))=="6042410106bcc10330e475669315b9291acdc5abdbe07d16eec15d261ab0c903")
    with zipfile.ZipFile(j) as z:
        prefix="BOOT-INF/classes/"
        names=z.namelist()
        check(z.testzip() is None and prefix+"atstudio-b2-test" in names)
        check(not any("/FixedTrack221" in n or n.endswith((".key",".env",".p12",".map",".log",".pem",".jks")) for n in names))
        check(sum(n.startswith(prefix) and n.endswith(".class") for n in names)==751)
        for name in ("application.yml","application-acceptance.yml","schema.sql","seed.sql"):
            check(z.read(prefix+name)==(Path("src/main/resources")/name).read_bytes())
    check(all(n=="index.html" or re.fullmatch(r"assets/[^/]+\.(css|js)",n) for n in assets))
    check(all(b"sourceMappingURL=data:" not in p.read_bytes() for p in assets.values()))
if sys.argv[1:]==["--prepare"]:
    assets=files(web)
    inspect(jar,assets)
    out.mkdir()
    source={"backend/"+jar.name:jar, **{"frontend/"+k:v for k,v in assets.items()}}
    for k,v in source.items():
        p=out/k
        p.parent.mkdir(exist_ok=True,parents=True)
        with p.open("xb") as f:
            f.write(v.read_bytes())
    with (base/"SHA256SUMS").open("xb") as f:
        f.write(inventory(source))
entries=files(out)
check(len(entries)==153 and inventory(entries)==(base/"SHA256SUMS").read_bytes())
inspect(out/"backend"/jar.name,files(out/"frontend"))
sys.path.insert(0,str(Path("scripts/deployment").resolve()))
from test_b2_nginx import B2Contract
B2Contract.setUpClass()
contract=B2Contract()
check(all(len(contract.matches("/"+k))==1 for k in files(out/"frontend") if k.startswith("assets/")))
print("Verified 153 files, 751 classes, 151 asset matches. SHA256SUMS digest",sha(inventory(entries)))
