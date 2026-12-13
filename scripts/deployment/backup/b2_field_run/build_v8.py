"""Separate terminal receipt for explicitly blocked Tomcat self-wakeup. Guard unchanged."""
import io
from pathlib import Path
import sys
import types
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v3 import BUILD, DB, LAB, PHASES, edit, require, sha
from build_v7 import GUARD_NAME, NEW_GUARD

HERE = Path(__file__).resolve().parent
OUT = BUILD / "WI-20261213-ATS-035/field_v8.py"
BASE = "b51004c814e1d394a9ada3202e9e7d371bd9d20cd52b117958f0530c50034d29"


def derive():
    original = OUT.with_name("field_v7.py").read_bytes()
    lab = (BUILD / "WI-20261213-ATS-031/lab.zip").read_bytes()
    require(sha(original) == BASE and sha(lab) == LAB)
    v7 = types.ModuleType("field_v7")
    exec(compile(original, "field_v7.py", "exec"), vars(v7))
    with zipfile.ZipFile(io.BytesIO(lab)) as archive:
        db, phases = archive.read(DB), archive.read(PHASES)
        require(sha(v7.successor(GUARD_NAME, archive.read(GUARD_NAME))) == NEW_GUARD)
    db7, phases7 = v7.successor(DB, db), v7.successor(PHASES, phases)
    detail = (HERE / "shutdown_v8.py").read_bytes()
    db_additions = [
        (b'    require(b"FIXTURE_SOCKET_DENIAL" not in raw and b" ERROR " not in raw\n'
         b'            and b"SQL Error:" not in raw and ledger.read_bytes() == LEDGER)',
         b'    check_shutdown(raw, boundary, clean, proc.returncode)'),
        (b'    print("SYNTHETIC_DB_STOPPED_52_8" if role == "db" else "SYNTHETIC_B2_AUDIO_200_206_416")',
         b'    print("SYNTHETIC_DB_STOPPED_52_8" if role == "db" else "SYNTHETIC_B2_AUDIO_200_206_416")\n'
         b'    if role == "app":\n        print(wake_receipt())'),
        (b'if __name__ == "__main__":', detail + b'\n\nif __name__ == "__main__":'),
        (b'                print(java_failure(problem), flush=True)',
         b'                print(BLOCK_DETAIL[0] if BLOCK_DETAIL else java_failure(problem), flush=True)'),
    ]
    db8 = edit(db7, db_additions)
    added = [
        (f'SCRIPT: ({len(db7)}, "{sha(db7)}")'.encode(), f'SCRIPT: ({len(db8)}, "{sha(db8)}")'.encode()),
        (b'and self.output() == FINAL[self.role])', b'and confirmed_output(self.role, self.output()))'),
        (b'DIAGNOSTICS = {}', detail[:detail.index(b'BLOCK_DETAIL = []')] + b'DIAGNOSTICS = {}'),
        (b'            elif data.startswith(b"HOLDJ|"):',
         b'            elif data.startswith(b"HOLDK|"):\n'
         b'                DIAGNOSTICS[unit.role] = decode_blocks(data)\n                continue\n'
         b'            elif data.startswith(b"HOLDJ|"):'),
    ]
    phases8 = edit(phases7, added)
    compile(db8, "db_smoke.py", "exec")
    compile(phases8, "phases.py", "exec")
    deltas = {**v7.DELTAS,
              DB: (sha(db), sha(db8), v7.DELTAS[DB][2] + db_additions),
              PHASES: (sha(phases), sha(phases8), v7.DELTAS[PHASES][2] + added)}
    program = edit(original, [
        (repr(v7.DELTAS).encode(), repr(deltas).encode()),
        (b'            status["diagnostics"] = dict(phases.DIAGNOSTICS)',
         b'            status["blocked_wakes"] = dict(phases.BLOCKED_WAKES)\n'
         b'            status["diagnostics"] = dict(phases.DIAGNOSTICS)'),
        (b'wi="WI035-v7"', b'wi="WI035-v8"'),
        (b'"<stdin>", "field_v7", "owner"', b'"<stdin>", "field_v8", "owner"'),
        (b'{"<stdin>", "field_v7"}', b'{"<stdin>", "field_v8"}'),
    ])
    compile(program, "field_v8.py", "exec")
    print("db_smoke.py", len(db8), sha(db8))
    print("phases.py", len(phases8), sha(phases8))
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
