"""Offline WI035-v5 app diagnosis using static JVM tokens and an isolated identity comparison."""
import base64
import io
from pathlib import Path
import sys
import types
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v3 import BUILD, DB, LAB, PHASES, edit, require, sha

HERE = Path(__file__).resolve().parent
OUT = BUILD / "WI-20261213-ATS-035/field_v5.py"
BASE = "eb7d3d01a88a629a35353a6ecc1dfb709a626421a65e784b4a486b5646aace99"
PROBE = "b92f1c4f35ed4875d106cd5440d3af212bae0c5a8cbf052e2aede0066f077c6c"


def derive():
    original = OUT.with_name("field_v4.py").read_bytes()
    lab = (BUILD / "WI-20261213-ATS-031/lab.zip").read_bytes()
    probe = OUT.with_name("FixtureIdentity.class").read_bytes()
    require(sha(original) == BASE and sha(lab) == LAB and sha(probe) == PROBE)
    v4 = types.ModuleType("field_v4")
    exec(compile(original, "field_v4.py", "exec"), vars(v4))
    with zipfile.ZipFile(io.BytesIO(lab)) as archive:
        db, phases = archive.read(DB), archive.read(PHASES)
    db4, phases4 = v4.successor(DB, db), v4.successor(PHASES, phases)
    java = (HERE / "java_v5.py").read_bytes()
    constants = (f'PROBE_HASH = "{PROBE}"\nPROBE_BYTES = '.encode()
                 + repr(base64.b64encode(probe)).encode() + b"\n\n")
    db_additions = [
        (b'        boot(WORK, ENV, DEST, DB, password, WEB, "/usr/bin/java", LAB)',
         b'        identity_probe()\n        boot(WORK, ENV, DEST, DB, password, WEB, "/usr/bin/java", LAB)'),
        (b'if __name__ == "__main__":', constants + java + b'\n\nif __name__ == "__main__":'),
        (b'                        sample_log(stream)\n            print(failed_details(problem), flush=True)',
         b'                        stream.seek(max(0, os.fstat(stream.fileno()).st_size - 65536))\n'
         b'                        classify_java(stream.read(65536))\n'
         b'                print(java_failure(problem), flush=True)\n'
         b'            else:\n                print(failed_details(problem), flush=True)'),
    ]
    db5 = edit(db4, db_additions)
    added = [
        (f'SCRIPT: ({len(db4)}, "{sha(db4)}")'.encode(), f'SCRIPT: ({len(db5)}, "{sha(db5)}")'.encode()),
        (b'DIAGNOSTICS = {}', java[:java.index(b'JAVA = {')] + b'DIAGNOSTICS = {}'),
        (b'                data = data.removeprefix(DB_READY)',
         b'                data = data.removeprefix(DB_READY)\n'
         b'            elif data.startswith(b"HOLDJ|"):\n'
         b'                DIAGNOSTICS[unit.role] = decode_java(data)\n                continue'),
    ]
    phases5 = edit(phases4, added)
    compile(db5, "db_smoke.py", "exec")
    compile(phases5, "phases.py", "exec")
    deltas = {**v4.DELTAS,
              DB: (sha(db), sha(db5), v4.DELTAS[DB][2] + db_additions),
              PHASES: (sha(phases), sha(phases5), v4.DELTAS[PHASES][2] + added)}
    program = edit(original, [
        (repr(v4.DELTAS).encode(), repr(deltas).encode()),
        (b'wi="WI035-v4"', b'wi="WI035-v5"'),
        (b'"<stdin>", "field_v4", "owner"', b'"<stdin>", "field_v5", "owner"'),
        (b'{"<stdin>", "field_v4"}', b'{"<stdin>", "field_v5"}'),
    ])
    compile(program, "field_v5.py", "exec")
    print("db_smoke.py", len(db5), sha(db5))
    print("phases.py", len(phases5), sha(phases5))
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
