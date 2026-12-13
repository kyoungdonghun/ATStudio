"""Offline WI035-v3 derivation from exact v2 and WI031. No service access."""
import hashlib
import io
from pathlib import Path
import sys
import types
import zipfile

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
OUT = BUILD / "WI-20261213-ATS-035/field_v3.py"
BASE = "3a134852d34dd01ee2c2832111eeed90f859683bce1f8cc12259b616d7e43940"
LAB = "c60d7ecd68b6af7cf15be2212bc562974033c1a218c73ec462ffc20e5c432332"
DB = "scripts/deployment/backup/b2_field_db/db_smoke.py"
DB_PIN = "9ca65d086ff0c8b6a42b338b6fcd3fd7d2999d17c4a2b2bd296f5d0bc1a133e6"
PHASES = "scripts/deployment/backup/b2_field_host/phases.py"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok):
    if not ok:
        raise ValueError("HOLD")


def edit(raw, changes):
    for source, target in changes:
        require(raw.count(source) == 1)
        raw = raw.replace(source, target)
    return raw


def capture(roles):
    for unit in roles:
        if not unit.started or not unit.invocation:
            continue
        try:
            unit.owned()
            unit.check_unit(unit.worker)
            need(o.fields(unit.worker, "InvocationID") == {"InvocationID": unit.invocation})
            data = unit.output()
            if unit.role == "db":
                data = data.removeprefix(DB_READY)
            if re.fullmatch(rb"HOLD\|[CTOVRX]{1,3}\|[0-9]{1,3}(?:,[0-9]{1,3}){0,6}\|-?[0-9]{1,3}"
                            rb"\|[0-9]{1,4}\|[0-9]{1,6}(?:,[0-9]{1,6}){0,2}\|[0-9]{1,4}\|[0-9]{1,2}\n", data):
                DIAGNOSTICS[unit.role] = data.strip().decode("ascii")
            elif data and data != FINAL[unit.role]:
                DIAGNOSTICS[unit.role] = "UNCLASSIFIED"
        except Exception:
            DIAGNOSTICS[unit.role] = "UNAVAILABLE"


def derive():
    import inspect
    original = OUT.with_name("field_v2.py").read_bytes()
    lab = (BUILD / "WI-20261213-ATS-031/lab.zip").read_bytes()
    require(sha(original) == BASE and sha(lab) == LAB)
    v2 = types.ModuleType("field_v2")
    exec(compile(original, "field_v2.py", "exec"), vars(v2))
    with zipfile.ZipFile(io.BytesIO(lab)) as archive:
        db, phases = archive.read(DB), archive.read(PHASES)
    require(sha(db) == DB_PIN)
    helper = (HERE / "diagnostic_v3.py").read_bytes()
    db_edits = [
        (b'init + ["--initialize-insecure"]', b'init + ["--initialize-insecure", "--secure-file-priv=NULL"]'),
        (b'def linux_db(password):', b'def linux_db(password, errlog):'),
        (b'stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)', b'stderr=errlog, stdout=subprocess.DEVNULL)'),
        (b'        linux_db(password)', b'        with tempfile.TemporaryFile(dir=WORK) as errlog:\n'
         b'            try:\n                linux_db(password, errlog)\n            except Exception:\n'
         b'                sample_log(errlog)\n                raise'),
        (b'        require(proc.returncode == 0)', b'        DIAG["rc"] = proc.returncode\n'
         b'        require(proc.returncode == 0)'),
        (b'            require(proc.returncode in', b'            DIAG["rc"] = proc.returncode\n'
         b'            require(proc.returncode in'),
        (b'if __name__ == "__main__":', helper + b'\n\nif __name__ == "__main__":'),
        (b'    except Exception:\n        print("HOLD")',
         b'    except Exception as problem:\n        try:\n'
         b'            if sys.argv[1:] == ["app"]:\n'
         b'                log = WORK / "app.log"\n'
         b'                if log.is_file() and not log.is_symlink() and log.lstat().st_nlink == 1:\n'
         b'                    with log.open("rb") as stream:\n                        sample_log(stream)\n'
         b'            print(failed_details(problem), flush=True)\n'
         b'        except Exception:\n            print("HOLD", flush=True)'),
    ]
    db3 = edit(db, db_edits)
    compile(db3, "db_smoke.py", "exec")
    added = [
        (f'SCRIPT: ({len(db)}, "{DB_PIN}")'.encode(), f'SCRIPT: ({len(db3)}, "{sha(db3)}")'.encode()),
        (b'            if self.user is None and f["SubState"]',
         b'            if f["SubState"] == "failed":\n'
         b'                need(self.invocation and f["InvocationID"] == self.invocation)\n'
         b'                raise RuntimeError("ROLE_FAILED")\n'
         b'            if self.user is None and f["SubState"]'),
        (b'def cleanup(roles):', b'DIAGNOSTICS = {}\n\n\n' + inspect.getsource(capture).encode()
         + b'\n\ndef cleanup(roles):'),
        (b'        smoke(*roles, tick)\n    finally:', b'        smoke(*roles, tick)\n'
         b'    except BaseException:\n        capture(staged)\n        raise\n    finally:'),
    ]
    old, old2, prior = v2.DELTAS[PHASES]
    require(sha(phases) == old and sha(edit(phases, prior)) == old2)
    phases3 = edit(phases, prior + added)
    compile(phases3, "phases.py", "exec")
    deltas = {**v2.DELTAS, DB: (DB_PIN, sha(db3), db_edits), PHASES: (old, sha(phases3), prior + added)}
    program = edit(original, [
        (repr(v2.DELTAS).encode(), repr(deltas).encode()),
        (b'            status["reset_failed"] =', b'            status["diagnostics"] = dict(phases.DIAGNOSTICS)\n'
         b'            status["reset_failed"] ='),
        (b'wi="WI035-v2"', b'wi="WI035-v3"'),
        (b'"<stdin>", "field_v2", "owner"', b'"<stdin>", "field_v3", "owner"'),
        (b'{"<stdin>", "field_v2"}', b'{"<stdin>", "field_v3"}'),
    ])
    compile(program, "field_v3.py", "exec")
    print("db_smoke.py", len(db3), sha(db3))
    print("phases.py", len(phases3), sha(phases3))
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
