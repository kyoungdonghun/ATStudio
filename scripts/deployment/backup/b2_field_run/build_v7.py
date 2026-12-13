"""V7 observes unchanged rejections, including their position relative to SIGTERM."""
import base64
import io
from pathlib import Path
import sys
import types
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v3 import BUILD, DB, LAB, PHASES, edit, require, sha
from guard_v7 import BASE as FOLDER, GUARD, sources

OUT = FOLDER / "field_v7.py"
BASE = "c87103d77b32972fa1fa943ae4b197347c5f8bb923e8e8e2cd9b152f290e51d6"
NEW_GUARD = "33cf87342fc6f1c83e4fbd2e1f580b935503400a3b9c84243adb33d7556bae6f"
GUARD_NAME = "build/WI-20261213-ATS-010/FixtureSockets.class"
TAGS = ("BEFORE_SIGNAL", "AFTER_SIGNAL", "NO_BOUNDARY", "MIXED", "MALFORMED",
        "TOMCAT_PAUSE", "TOMCAT_WAKE", "SELF_OTHER", "CONNECT", "ACCEPT", "LOOKUP",
        "POLICY", "LISTEN", "EXEC", "MULTICAST", "CLEAN_OTHERWISE", "OTHER_ERROR")


def socket_report(raw, boundary, clean):
    marker = b"FIXTURE_SOCKET_DENIAL"
    total = raw.count(marker)
    if not total:
        return []
    import re
    marks = list(re.finditer(rb"(?m)^FIXTURE_SOCKET_DENIAL ([a-z_]+)\r?$", raw))
    if len(marks) != total:
        return ["MALFORMED"]
    codes = {match[1].decode().upper() for match in marks}
    if not codes.issubset(set(SOCKET_TAGS[5:15])):
        return ["MALFORMED"]
    when = "NO_BOUNDARY"
    if type(boundary) is int and 0 < boundary <= len(raw):
        when = "AFTER_SIGNAL" if all(m.start() >= boundary for m in marks) else "BEFORE_SIGNAL"
    return [when, next(iter(codes)) if len(codes) == 1 else "MIXED",
            "CLEAN_OTHERWISE" if clean else "OTHER_ERROR"]


def derive():
    import inspect
    original = OUT.with_name("field_v6.py").read_bytes()
    lab = (BUILD / "WI-20261213-ATS-031/lab.zip").read_bytes()
    new = (FOLDER / "guard_v7/FixtureSockets.class").read_bytes()
    require(sha(original) == BASE and sha(lab) == LAB and sha(new) == NEW_GUARD)
    require((FOLDER / "guard_v7/FixtureSockets.java").read_bytes() == sources()[1])
    require(sha((FOLDER / "guard_original/FixtureSockets.class").read_bytes()) == GUARD)
    v6 = types.ModuleType("field_v6")
    exec(compile(original, "field_v6.py", "exec"), vars(v6))
    with zipfile.ZipFile(io.BytesIO(lab)) as archive:
        db, phases = archive.read(DB), archive.read(PHASES)
        require(sha(archive.read(GUARD_NAME)) == GUARD)
    db6, phases6 = v6.successor(DB, db), v6.successor(PHASES, phases)
    additions = (b'SOCKET_TAGS = ' + repr(TAGS).encode()
                 + b'\nISSUES += tuple((name, None) for name in SOCKET_TAGS)\nSOCKET_TRACE = []\n\n\n')
    db_additions = [
        (GUARD.encode(), NEW_GUARD.encode()),
        (b'    log = work / "app.log"', b'    boundary = None\n    log = work / "app.log"'),
        (b'                proc.terminate()\n                proc.wait(timeout=14)',
         b'                proc.terminate()\n                boundary = log.stat().st_size\n'
         b'                proc.wait(timeout=14)'),
        (b'    require(b"FIXTURE_SOCKET_DENIAL" not in raw',
         b'    clean = b" ERROR " not in raw and b"SQL Error:" not in raw and ledger.read_bytes() == LEDGER\n'
         b'    SOCKET_TRACE[:] = socket_report(raw, boundary, clean)\n'
         b'    require(b"FIXTURE_SOCKET_DENIAL" not in raw'),
        (b'def decode_java(data):', additions + inspect.getsource(socket_report).encode()
         + b'\n\ndef decode_java(data):'),
        (b'    for index, (_, token) in enumerate(ISSUES):\n        if index and token in raw:',
         b'    codes = SOCKET_TRACE or socket_report(raw, None, False)\n'
         b'    issues.extend(ISSUES.index((name, None)) for name in codes)\n'
         b'    for index, (_, token) in enumerate(ISSUES):\n        if index and token and token in raw:'),
    ]
    db7 = edit(db6, db_additions)
    added = [
        (f'SCRIPT: ({len(db6)}, "{sha(db6)}")'.encode(), f'SCRIPT: ({len(db7)}, "{sha(db7)}")'.encode()),
        (f'GUARD: (2262, "{GUARD}")'.encode(), f'GUARD: ({len(new)}, "{NEW_GUARD}")'.encode()),
        (b'def decode_java(data):', additions + b'def decode_java(data):'),
    ]
    phases7 = edit(phases6, added)
    compile(db7, "db_smoke.py", "exec")
    compile(phases7, "phases.py", "exec")
    deltas = {**v6.DELTAS,
              DB: (sha(db), sha(db7), v6.DELTAS[DB][2] + db_additions),
              PHASES: (sha(phases), sha(phases7), v6.DELTAS[PHASES][2] + added)}
    branch = (f'    if name == "{GUARD_NAME}":\n        import base64\n'
              f'        require(sha(data) == "{GUARD}")\n'
              f'        new = base64.b64decode({base64.b64encode(new)!r}, validate=True)\n'
              f'        require(sha(new) == "{NEW_GUARD}")\n        return new\n')
    program = edit(original, [
        (repr(v6.DELTAS).encode(), repr(deltas).encode()),
        (b'    if name not in DELTAS:', branch.encode() + b'    if name not in DELTAS:'),
        (b'wi="WI035-v6"', b'wi="WI035-v7"'),
        (b'"<stdin>", "field_v6", "owner"', b'"<stdin>", "field_v7", "owner"'),
        (b'{"<stdin>", "field_v6"}', b'{"<stdin>", "field_v7"}'),
    ])
    compile(program, "field_v7.py", "exec")
    print("db_smoke.py", len(db7), sha(db7))
    print("phases.py", len(phases7), sha(phases7))
    return program


if __name__ == "__main__":
    result = derive()
    if sys.argv[1:] == ["--build"]:
        with OUT.open("xb") as fp:
            require(fp.write(result) == len(result))
    else:
        require(sys.argv[1:] == ["--check"])
    require(OUT.read_bytes() == result)
    print(OUT.name, len(result), sha(result))
