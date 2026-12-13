"""Offline WI031 reconstruction from sealed WI019 and WI007. No host runner."""
import copy
import hashlib
import io
import os
from pathlib import Path
import stat
import sys
import types
import zipfile

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"
OUT = BUILD / "WI-20261213-ATS-031"
TREE = OUT / "offline"
ARCHIVE = OUT / "lab.zip"
OLD_PACK = ROOT / "scripts/deployment/backup/b2_field_pack/pack.py"
PACK_SHA = "f1e95a24dcba9bc8e6850031d067748f556e9c292a6cff01a158e687d2bbe9f4"
LAB_019 = "3ca35a8138ee5fc190c2a284c2247ecb38d05584d26f905ac8df366ce660fe0f"
LAB_031 = "c60d7ecd68b6af7cf15be2212bc562974033c1a218c73ec462ffc20e5c432332"
MANIFEST_020 = "91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6"
MANIFEST_029 = "6c576385fe333a59d43a96a49856732e620c1b41d1fa0f596c06b0393fb661f1"
JAR_020 = "ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75"
JAR_029 = "bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2"
JAR = "backend/ATStudio-0.0.1-SNAPSHOT-b2-test.jar"
CHANGED = "BOOT-INF/classes/com/atstudio/atstudio/service/PlaylistService.class"
WORKER = "a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a"
FIXTURE = "build/WI-20261213-ATS-007/synthetic.zip"
BASE = "scripts/deployment/backup/"
HOST = BASE + "b2_field_host/"
SEAL = BASE + "b2_field_payload/seal.py"
DB = BASE + "b2_field_db/db_smoke.py"
ENVELOPE = HOST + "envelope.py"
PHASES = HOST + "phases.py"
SUCCESSORS = {
    FIXTURE: "cc690323a46add450835bcb6b85dc1554a4b0a2efb0d7358f86e6f057ad06c7e",
    SEAL: "29c8397cdb844c1c9961e1bc275aefd2d3597f0b62b510405c7899205008490e",
    DB: "9ca65d086ff0c8b6a42b338b6fcd3fd7d2999d17c4a2b2bd296f5d0bc1a133e6",
    ENVELOPE: "ebaf8fac553c7050c67425f2290f80fe4c1e3635ee361044881383ac417565e7",
    PHASES: "a94d7a3d6182c6effe5bc8c59b771049db1ae37f064a0c904bc246262582e290",
}


def require(ok):
    if not ok:
        raise ValueError("HOLD")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checked(data, pin):
    require(sha(data) == pin)
    return data


def local_only(event, _args):
    if event.startswith(("socket.", "subprocess.", "os.spawn", "os.exec")) or event == "os.system":
        raise PermissionError("offline only")


def directory(path):
    require(path.resolve(strict=True) == path and stat.S_ISDIR(path.lstat().st_mode)
            and not path.is_junction())


def reviewed_pack():
    info = OLD_PACK.lstat()
    require(OLD_PACK.resolve(strict=True) == OLD_PACK and stat.S_ISREG(info.st_mode)
            and info.st_nlink == 1 and 0 < info.st_size <= 65536)
    raw = checked(OLD_PACK.read_bytes(), PACK_SHA)
    pack = types.ModuleType("reviewed_wi019")
    pack.__file__ = str(OLD_PACK)
    exec(compile(raw, str(OLD_PACK), "exec"), vars(pack))
    require(pack.ROOT == ROOT and len(pack.PINS) == 14 and SUCCESSORS.keys() <= pack.PINS.keys())
    return pack


def inventory(tree, names):
    directory(tree)
    files = {tree / name for name in names}
    parents = {p for path in files for p in path.parents if tree in p.parents}
    require(set(tree.rglob("*")) == files | parents)
    for path in parents:
        directory(path)


def release(pack, folder, manifest, jar_pin):
    base = BUILD / folder
    tree = base / "candidate"
    rows = checked(pack.read(base / "SHA256SUMS"), manifest).decode("ascii").splitlines()
    pins = {row[66:]: row[:64] for row in rows}
    require(len(rows) == len(pins) == 153 and pins[JAR] == jar_pin)
    inventory(tree, pins)
    for name, pin in pins.items():
        if name != JAR:
            checked(pack.read(tree / name), pin)
    return pins, checked(pack.read(tree / JAR), jar_pin)


def validate_jars(old, new):
    with zipfile.ZipFile(io.BytesIO(old)) as before, zipfile.ZipFile(io.BytesIO(new)) as after:
        names = before.namelist()
        require(len(names) == len(set(names)) == 1035 and names == after.namelist())
        require([n for n in names if before.read(n) != after.read(n)] == [CHANGED])
        require("BOOT-INF/classes/atstudio-b2-test" in names)


def repack(original, replacements):
    target = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(original)) as src, zipfile.ZipFile(target, "w", allowZip64=False) as dest:
        require(replacements.keys() <= set(src.namelist()))
        for entry in src.infolist():
            name = entry.filename
            require(entry.orig_filename == name and entry.compress_type == zipfile.ZIP_STORED)
            dest.writestr(copy.copy(entry), replacements[name] if name in replacements else src.read(entry))
    return target.getvalue()


def line(raw, number, before, after):
    rows = raw.splitlines(keepends=True)
    item = rows[number - 1]
    require(item.rstrip(b"\r\n") == before.encode("ascii"))
    rows[number - 1] = after.encode("ascii") + item[len(before):]
    return b"".join(rows)


def successor(outer, original, pins, old, new):
    fixture = checked(repack(original, {"app.jar": new}), SUCCESSORS[FIXTURE])
    with zipfile.ZipFile(io.BytesIO(original)) as a, zipfile.ZipFile(io.BytesIO(fixture)) as b:
        require(len(set(a.namelist())) == len(a.namelist()) == 9 and a.namelist() == b.namelist())
        require(a.read("app.jar") == old and b.read("app.jar") == new)
        require(all(a.read(n) == b.read(n) for n in a.namelist() if n != "app.jar"))
        checked(b.read("b2-daily.zip"), WORKER)
    with zipfile.ZipFile(io.BytesIO(outer)) as archive:
        require(archive.read(FIXTURE) == original)
        seal = line(archive.read(SEAL), 8, f'SHA256 = "{pins[FIXTURE]}"', f'SHA256 = "{SUCCESSORS[FIXTURE]}"')
        seal = line(seal, 9, f"SIZE = {len(original)}", f"SIZE = {len(fixture)}")
        seal = line(seal, 11, f'    "app.jar": ({len(old)}, "{JAR_020}"),',
                    f'    "app.jar": ({len(new)}, "{JAR_029}"),')
        envelope = line(archive.read(ENVELOPE), 19, f'    SRC / "seal.py": (3603, "{pins[SEAL]}"),',
                        f'    SRC / "seal.py": (3603, "{SUCCESSORS[SEAL]}"),')
        envelope = line(envelope, 23, f'    ZIP: ({len(original)}, "{pins[FIXTURE]}"),',
                        f'    ZIP: ({len(fixture)}, "{SUCCESSORS[FIXTURE]}"),')
        db = line(archive.read(DB), 31, f'SEAL = "{pins[SEAL]}"', f'SEAL = "{SUCCESSORS[SEAL]}"')
        phases = line(archive.read(PHASES), 20, f'    SCRIPT: (19154, "{pins[DB]}"),',
                      f'    SCRIPT: (19154, "{SUCCESSORS[DB]}"),')
    delta = {FIXTURE: fixture, SEAL: seal, ENVELOPE: envelope, DB: db, PHASES: phases}
    for name, raw in delta.items():
        checked(raw, SUCCESSORS[name])
    return checked(repack(outer, delta), LAB_031)


def write_once(target, data):
    target.parent.mkdir(parents=True, exist_ok=True)
    directory(target.parent)
    with target.open("xb") as stream:
        require(stream.write(data) == len(data))


def render(pack, pins):
    inventory(TREE, pins)
    for name, pin in pins.items():
        checked(pack.read(TREE / name), pin)
    sys.path.insert(0, str(TREE / HOST))
    import phases
    for module in (phases, phases.o, phases.c, phases.e, phases.o.workspace):
        require(Path(module.__file__) == TREE / HOST / (module.__name__ + ".py"))
    for path, pin in (phases.WORKLOAD | phases.e.PINS).items():
        require(pin[1] == pins[path.relative_to(TREE).as_posix()])
        phases.e.checked(path, pin)
    require(len(phases.e.inputs()) == 4)
    fixture_pins = phases.e.module(TREE / SEAL).FILES
    require(len(fixture_pins) == 9 and fixture_pins["app.jar"][1] == JAR_029
            and fixture_pins["b2-daily.zip"][1] == WORKER)
    trial = "d" * 32
    _, files, _, unit_names = phases.o.workspace.layout(trial)
    units = phases.o.definitions(trial)
    require(len(units) == 2 and set(units) == set(unit_names) and "synthetic.zip" in files)
    for role in ("db", "app"):
        name, data = phases.definition(trial, role, phases.SHARED + phases.TOOLS[role])
        require(name not in units and b"PrivateNetwork=yes" in data and b"Restart=no" in data)
        units[name] = data
    require(len(units) == 4)
    inventory(TREE, pins)
    for name, pin in pins.items():
        checked(pack.read(TREE / name), pin)
    return fixture_pins


def rejected(function, *args):
    try:
        function(*args)
    except (ValueError, zipfile.BadZipFile):
        return 1
    raise AssertionError("invalid input accepted")


def negatives(pack, pins, fixture_pins, data):
    names = sorted(pins)
    count = sum(rejected(pack.inventory, altered) for altered in (
        names[1:], [names[1]] + names[1:], names + ["extra"], ["../unexpected"] + names[1:]))
    count += rejected(repack, b"malformed", {})
    count += rejected(checked, data[:-1], LAB_031)
    count += rejected(checked, data, LAB_019)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name, pin in pins.items():
            count += rejected(checked, archive.read(name) + b"!", pin)
        with zipfile.ZipFile(io.BytesIO(archive.read(FIXTURE))) as inner:
            for name, (size, pin) in fixture_pins.items():
                member = checked(inner.read(name), pin)
                require(len(member) == size)
                count += rejected(checked, member + b"!", pin)
    return count


def main():
    require(os.name == "nt" and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and not sys.flags.optimize and sys.argv[1:] in (["--build"], ["--check"]))
    sys.addaudithook(local_only)
    directory(BUILD)
    pack = reviewed_pack()
    outer = checked(pack.read(pack.PACK), LAB_019)
    require(pack.encode() == outer)
    original = checked(pack.read(ROOT / FIXTURE), pack.PINS[FIXTURE])
    prior, old = release(pack, "WI-20261212-ATS-020", MANIFEST_020, JAR_020)
    current, new = release(pack, "WI-20261213-ATS-029", MANIFEST_029, JAR_029)
    require(current == prior | {JAR: JAR_029})
    validate_jars(old, new)
    data = successor(outer, original, pack.PINS, old, new)
    pins = pack.PINS | SUCCESSORS
    create = sys.argv[1:] == ["--build"]
    if create:
        OUT.mkdir()
        write_once(ARCHIVE, data)
        TREE.mkdir()
    directory(OUT)
    require(set(OUT.iterdir()) == {ARCHIVE, TREE} and pack.read(ARCHIVE) == data)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        pack.inventory(archive.namelist())
        for name, pin in pins.items():
            raw = checked(archive.read(name), pin)
            if name.endswith(".py"):
                compile(raw, name, "exec")
            if create:
                write_once(TREE / name, raw)
    fixture_pins = render(pack, pins)
    rejected_cases = negatives(pack, pins, fixture_pins, data)
    require(rejected_cases == 30)
    print("OFFLINE_ONLY FILES 14 FIXTURE 9 UNITS_RENDERED 4 REJECTED", rejected_cases,
          "BYTES", len(data), "SHA256", sha(data))


if __name__ == "__main__":
    main()
