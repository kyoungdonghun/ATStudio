"""Offline WI051. Reproduce WI031 with the WI046 release JAR and WI035-v8 guards."""
import datetime as dt
import hashlib
import io
import os
from pathlib import Path
import signal
import sys
import types
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"
OUT = BUILD / "WI-20261213-ATS-051"
LAB = OUT / "lab.zip"
FIELD = OUT / "field_wi051.py"
ARCHIVE_PIN = "7e9834d140dcf884fe381a067d0d4c23bc2f416f7e6e5a7a5bbb3ac917a83128"
FIELD_PIN = "46cc5b8cc5d9cc80f7e56c12541fb3806243b80daaa27b42347ceca8d32a9fe8"
JAR_PIN = "39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876"
PREVIOUS = BUILD / "WI-20261213-ATS-035/field_v8.py"
PRIOR_PIN = "15771e0a07ddc0cd7ba84fcdb15f510ae122b69ab1b219eb5e9cde366222b870"
TESTS = ROOT / "scripts/deployment/backup/b2_field_run"


def require(ok):
    if not ok:
        raise ValueError("HOLD")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def module(data, path):
    obj = types.ModuleType(path.stem)
    obj.__file__ = str(path)
    exec(compile(data, str(path), "exec"), vars(obj))
    return obj


def prevent_external(event, args):
    if event.startswith(("socket.", "subprocess.", "os.spawn", "os.exec")) or event in {
            "os.system", "os.kill", "os.fork", "os.chown"}:
        raise PermissionError("OFFLINE")


def validate_release(lib, pack, original_jar):
    release = BUILD / "WI-20261213-ATS-046"
    archive = lib.checked(pack.read(release / "release.zip"),
        "648bf06c3772ddadad7354595b8591d28dfee39c847bacebe43cd33dca0b70a0")
    manifest = lib.checked(pack.read(release / "SHA256SUMS"),
        "a928560ea5e4c7d11dce0c8011b45011f6995ed8b434e29c05887e97cdfa686e")
    web = lib.checked(pack.read(BUILD / "WI-20261213-ATS-045/frontend.sha256"),
        "1d3bddfcd688872504ca4dc0bb492b9624d1043922940c604b6c969e3f387494")
    expected = {"frontend/" + line[66:]:line[:64] for line in web.decode("ascii").splitlines()}
    require(len(expected) == 152)
    expected["app.jar"] = JAR_PIN
    require(manifest == "".join(f"{expected[key]}  {key}\n" for key in sorted(expected)).encode("ascii"))
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        require(z.namelist() == sorted(expected))
        for key, digest in expected.items():
            lib.checked(z.read(key), digest)
        jar = z.read("app.jar")
    require(pack.read(BUILD/"WI-20261213-ATS-044/reg/libs"/Path(lib.JAR).name) == jar)
    with zipfile.ZipFile(io.BytesIO(original_jar)) as before, zipfile.ZipFile(io.BytesIO(jar)) as after:
        names = before.namelist()
        require(after.namelist() == names and len(names) == len(set(names)) == 1035)
        changed = {n for n in names if after.read(n) != before.read(n)}
        base = "BOOT-INF/classes/com/atstudio/atstudio/service/"
        require(changed == {base + "UserService.class"} | {base + "campaign/Campaign" + x + ".class"
                for x in ("Audience","Delivery","Service","Service$View","Service$Draft","Service$RecipientAudit")})
        require("BOOT-INF/classes/atstudio-b2-test" in names and not any("FixedTrack221" in n for n in names))
    return jar


def change(data, old, new, count=1):
    old, new = str(old).encode("ascii"), str(new).encode("ascii")
    require(data.count(old) == count)
    return data.replace(old,new)


def derive():
    source = Path(__file__).with_name("verify_b2_wi031.py")
    raw = source.read_bytes()
    require(sha(raw) == "9fb1ef1d71451cd46bac6cfa9ba2743b78cc157939fcec521556e754043a0e23")
    lib = module(raw, source)
    pack = lib.reviewed_pack()
    outer = lib.checked(pack.read(lib.ARCHIVE),lib.LAB_031)
    entry = lib.checked(pack.read(PREVIOUS),PRIOR_PIN)
    prior = module(entry, PREVIOUS)
    with zipfile.ZipFile(io.BytesIO(outer)) as archive:
        pack.inventory(archive.namelist())
        old = {key:lib.checked(archive.read(key), pin) for key,pin in (pack.PINS | lib.SUCCESSORS).items()}
    with zipfile.ZipFile(io.BytesIO(old[lib.FIXTURE])) as archive:
        old_jar = lib.checked(archive.read("app.jar"),lib.JAR_029)
        lib.checked(archive.read("b2-daily.zip"),lib.WORKER)
        require(len(archive.namelist()) == len(set(archive.namelist())) == 9)
    jar = validate_release(lib,pack,old_jar)
    new = dict(old)
    new[lib.FIXTURE] = lib.repack(old[lib.FIXTURE], {"app.jar":jar})

    def swap(data, name):
        result = change(data, sha(old[name]), sha(new[name]))
        if len(old[name]) != len(new[name]):
            result = change(result, len(old[name]), len(new[name]))
        return result

    seal = swap(old[lib.SEAL], lib.FIXTURE)
    new[lib.SEAL] = change(change(seal,lib.JAR_029,JAR_PIN),len(old_jar),len(jar))
    new[lib.ENVELOPE] = swap(swap(old[lib.ENVELOPE],lib.SEAL),lib.FIXTURE)
    new[lib.DB] = swap(old[lib.DB],lib.SEAL)
    new[lib.PHASES] = swap(old[lib.PHASES],lib.DB)
    payload = lib.repack(outer,{k:new[k] for k in new if new[k] != old[k]})
    # Keep the effective v8 code and restrictive socket guard. Only seal references can change.
    expected = {name:prior.successor(name,old[name]) for name in old}
    post_db = swap(expected[lib.DB],lib.SEAL)
    post_phases = change(expected[lib.PHASES],sha(expected[lib.DB]),sha(post_db))
    entry = change(entry,sha(old[lib.DB]),sha(new[lib.DB]),2)
    entry = swap(entry,lib.PHASES)
    entry = change(entry,sha(expected[lib.DB]),sha(post_db),2)
    entry = change(entry,sha(expected[lib.PHASES]),sha(post_phases))
    entry = change(change(entry,lib.LAB_031,sha(payload)),len(outer),len(payload),4)
    entry = change(change(entry,lib.JAR_029,JAR_PIN),len(old_jar),len(jar))
    entry = change(change(entry,"atstudio-wi035","atstudio-wi051"),"WI035-v8","WI051-v1")
    entry = change(change(entry,"field_v8","field_wi051",2),"WI035.","WI051.")
    successor = module(entry,FIELD)
    expected.update({lib.FIXTURE:new[lib.FIXTURE],lib.SEAL:new[lib.SEAL],lib.ENVELOPE:new[lib.ENVELOPE],
                     lib.DB:post_db, lib.PHASES:post_phases})
    require(all(successor.successor(k,v)==expected[k] for k,v in new.items()))
    require(successor.ROOT == Path("/var/lib/atstudio-wi051") and successor.INPUT == prior.INPUT
            and successor.TOOLS == prior.TOOLS and successor.COMMANDS == prior.COMMANDS)
    with zipfile.ZipFile(io.BytesIO(old[lib.FIXTURE])) as a, zipfile.ZipFile(io.BytesIO(new[lib.FIXTURE])) as b:
        require(a.namelist()==b.namelist() and all(a.read(k)==b.read(k) for k in a.namelist() if k!="app.jar"))
        lib.checked(b.read("app.jar"),JAR_PIN)
    return lib,pack,payload,entry,new


def regress(entry):
    # Keep the original EACCES reproduction (test_v4) on v3. Redirect the current release fixtures only.
    sys.path.insert(0,str(TESTS))
    for name in ("test_field_run", "test_v3"):
        path = TESTS / (name+".py")
        source = change(path.read_bytes(),"WI-20261213-ATS-031/lab.zip","WI-20261213-ATS-051/lab.zip")
        sys.modules[name] = module(source,path)
    import test_v8
    test_v8.old.TEMP = OUT
    test_v8.old.f = module(entry,FIELD)
    tests = unittest.defaultTestLoader.loadTestsFromModule(test_v8)
    with patch.object(signal,"SIGKILL",9,create=True),patch.object(os,"WNOHANG",1,create=True):
        results = unittest.TextTestRunner(verbosity=1).run(tests)
    require(results.wasSuccessful() and results.testsRun == 58 and not results.skipped)


def main():
    require(os.name == "nt" and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and not sys.flags.optimize and sys.argv[1:] in (["--build"],["--check"],["--tests"]))
    sys.addaudithook(prevent_external)
    lib,pack,payload,entry,files = derive()
    require(sha(payload) == ARCHIVE_PIN and sha(entry) == FIELD_PIN)
    lib.directory(BUILD)
    build = sys.argv[1] == "--build"
    if build:
        OUT.mkdir()
    lib.directory(OUT)
    if build:
        lib.write_once(LAB,payload)
        lib.write_once(FIELD,entry)
    require(pack.read(LAB) == payload and pack.read(FIELD) == entry)
    if sys.argv[1] == "--tests":
        regress(entry)
        return
    lib.TREE = OUT / "offline"
    lib.JAR_029 = JAR_PIN
    lib.LAB_031 = ARCHIVE_PIN  # Bind the inherited truncation control to this archive.
    if build:
        lib.TREE.mkdir()
        for key,data in files.items():
            lib.write_once(lib.TREE/key,data)
    require(set(OUT.iterdir()) == {LAB,FIELD,lib.TREE})
    pins = {k:sha(v) for k,v in files.items()}
    inner = lib.render(pack,pins)
    require(lib.negatives(pack,pins,inner,payload) == 30)
    import phases
    probe = phases.o.PROBE
    for hour,minute,second,allowed in [(0,6,39,True),(0,6,40,False),(2,0,0,False),(4,0,0,True),
            (20,57,39,True),(20,57,40,False),(22,51,0,False),(23,35,0,False),(23,35,1,True)]:
        try:
            phases.e.interval(probe,dt.datetime(2026,12,13,hour,minute,second,tzinfo=probe.KST))
        except ValueError:
            require(not allowed)
        else:
            require(allowed)
    print("OFFLINE 14 FILES 9 FIXTURE 4 UNITS 30 REJECTIONS 9 WINDOW CHECKS")
    print("lab.zip",len(payload),sha(payload))
    print("field_wi051.py",len(entry),sha(entry))


if __name__ == "__main__":
    main()
