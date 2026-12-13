"""WI019 Windows-only local input pack. Never installs or invokes a service."""
import hashlib
import io
import os
from pathlib import Path
import stat
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "build/WI-20261213-ATS-019"
PACK = OUT / "lab.zip"
TREE = OUT / "offline"
BASE = "scripts/deployment/backup/"
HOST = BASE + "b2_field_host/"
PINS = {
    HOST + "control.py": "3a6b65c1552df6be351908c9a86182f4499ee4c74461ac7b8c23304c01a53854",
    HOST + "workspace.py": "8974ddbb7ae93bb7d06d1a1e7f17a071ddee468fe52c9b22f0b548024a1be075",
    HOST + "envelope.py": "19c63e1f8f2f5787569feec0693abd2168fed7d277fe4a6c9b1b9a0f25132e0b",
    HOST + "wait_work.py": "5c0173792df1d2eeb36566db09589afbee3b053f9bad3424eb1459dd2c3b79df",
    HOST + "owner.py": "f216cb7378c52a18aa145d6dbfa930289555b73c8194c4c9684abb889861c1d8",
    HOST + "phases.py": "e328b95114fd37f1b7d5a8e34aa185ef989401f1ccf6150a5642f0a065b8ef18",
    BASE + "b2_field_db/db_smoke.py": "674b94fd7d839feeb859bd115f66158d6e3b8390ad529ce4c6ca479e61be8c8b",
    BASE + "b2_field_payload/seal.py": "fdb93d57aa02e56a977fdb49cf30d258b7c88d802b7c0d7d944552c5e79f939c",
    BASE + "b2_field_payload/roundtrip.py": "b848728227933f1a24f5838be17eeeba0d1397e7382e85556e171de1ba02a454",
    BASE + "full_restore_prep/plan.py": "03a1ef7ce8b1b9f6c96162bb5845da8d3b43f38f1e7f373fa68752f8caa3a033",
    BASE + "full_restore_prep/native_ops.py": "066b472394668d034c6af2be526eac04e590a1246d6b6c731170a43b23aaae64",
    "build/WI-20261212-ATS-047/03/evening_host_check.py": "cf9a5ddd9fd49136ba574e9fd984797e3101e2135974d19977fe5da2cb123459",
    "build/WI-20261213-ATS-007/synthetic.zip": "4d0ed79adc25f7bc9397d36ea81021d5a857630265a85865de8335f9eb86a92d",
    "build/WI-20261213-ATS-010/FixtureSockets.class": "ff3823f7b4493f95be4064fc62c91dc56413917f90d809fa3eac6c13c838eadd",
}


def require(ok):
    if not ok:
        raise ValueError("HOLD")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    before = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISREG(before.st_mode)
            and before.st_nlink == 1 and 0 < before.st_size < 72_000_000)
    with path.open("rb") as stream:
        require(os.path.samestat(os.fstat(stream.fileno()), before))
        data = stream.read(before.st_size + 1)
    after = path.lstat()
    require(os.path.samestat(after, before) and after.st_nlink == 1
            and len(data) == after.st_size == before.st_size and before.st_mtime_ns == after.st_mtime_ns)
    return data


def check(name, data):
    require(name in PINS and sha(data) == PINS[name])
    if name.endswith(".py"):
        compile(data, name, "exec")


def encode():
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", allowZip64=False) as archive:
        for name in sorted(PINS):
            raw = read(ROOT / name)
            check(name, raw)
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100400 << 16
            archive.writestr(info, raw)
    return out.getvalue()


def inventory(names):
    require(len(names) == 14 and names == sorted(PINS))


def verify_tree():
    expected = {TREE / name for name in PINS}
    parents = {p for path in expected for p in path.parents if TREE in p.parents}
    require(set(TREE.rglob("*")) == expected | parents)
    for path in parents | {TREE}:
        require(path.resolve(strict=True) == path and stat.S_ISDIR(path.lstat().st_mode))
    for name in PINS:
        check(name, read(TREE / name))


def render():
    sys.path.insert(0, str(TREE / HOST))
    import phases
    for mod in (phases, phases.o, phases.c, phases.e, phases.o.workspace):
        require(Path(mod.__file__) == TREE / HOST / (mod.__name__ + ".py"))
    for path, pin in phases.WORKLOAD.items():
        require(pin[1] == PINS[path.relative_to(TREE).as_posix()])
        phases.e.checked(path, pin)
    trial = "d" * 32
    _, files, _, base_units = phases.o.workspace.layout(trial)
    units = phases.o.definitions(trial)
    require(set(units) == set(base_units) and len(units) == 2 and "synthetic.zip" in files)
    for role in ("db", "app"):
        name, data = phases.definition(trial, role, phases.SHARED + phases.TOOLS[role])
        require(name not in units and b"PrivateNetwork=yes" in data and b"Restart=no" in data)
        units[name] = data
    require(len(units) == 4)


def main():
    require(os.name == "nt" and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and not sys.flags.optimize and sys.argv[1:] in (["--build"], ["--check"])
            and OUT.parent.resolve(strict=True) == OUT.parent)
    create = sys.argv[1:] == ["--build"]
    raw = encode()
    if create:
        OUT.mkdir()
        with PACK.open("xb") as stream:
            require(stream.write(raw) == len(raw))
    data = read(PACK)
    require(raw == data)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        inventory(archive.namelist())
        if create:
            TREE.mkdir()
        for name in sorted(PINS):
            content = archive.read(name)
            check(name, content)
            if create:
                target = TREE / name
                target.parent.mkdir(parents=True, exist_ok=True)
                require(target.parent.resolve(strict=True) == target.parent)
                with target.open("xb") as stream:
                    require(stream.write(content) == len(content))
    require(set(OUT.iterdir()) == {PACK, TREE})
    verify_tree()
    render()
    verify_tree()
    print("OFFLINE_ONLY", "FILES", len(PINS), "UNITS_RENDERED", 4, "BYTES", len(raw), "SHA256", sha(raw))


if __name__ == "__main__":
    main()
