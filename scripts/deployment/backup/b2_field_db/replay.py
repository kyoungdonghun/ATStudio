"""Windows only. Use local synthetic WI007 bytes and disposable loopback MySQL."""
import os
from pathlib import Path
import secrets
import sys
import tempfile
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LAB = ROOT / "scripts/validation/synthetic-full-restore"
ARCHIVE = ROOT / "build/WI-20261213-ATS-007/synthetic.zip"
OUT = ROOT / "build/WI-20261213-ATS-010"
sys.path[:0] = [str(HERE), str(HERE.parent / "b2_field_payload")]
import db_smoke as s
import seal


def run():
    s.require(os.name == "nt" and len(sys.argv) == 1 and sys.flags.isolated and sys.flags.no_site
              and sys.dont_write_bytecode and not sys.flags.optimize and OUT.resolve(strict=True) == OUT)
    s.require(seal.sha(LAB / "windows_roundtrip.py") ==
              "dac12f056b3b014c16dc35fe45ddc5d308485b5161f30f3f77bbd9f1aee1c455")
    sys.path.insert(0, str(LAB))
    import windows_roundtrip as lab
    s.require(seal.sha(OUT / "FixtureSockets.class") == s.GUARD)
    s.require(seal.sha(Path(seal.__file__)) == s.SEAL)
    with tempfile.TemporaryDirectory(dir=OUT) as temp:
        work = Path(temp).resolve()
        s.require(work.parent == OUT)
        tree = work / "restored"
        seal.inspect_zip(ARCHIVE, tree)
        env = lab.env_for(work)
        dump = (tree / "database.sql").read_bytes()
        password = secrets.token_hex(24)
        with lab.database(work, "ephemeral", env) as (client, db, ini):
            query = s.load(client, work, env, dump, password)
            s.verify_account(work, env, db, password, lab.MYSQL / "mysql.exe")
            tables = [name.decode() for name in query(b"SHOW TABLES FROM atstudio_restore;").splitlines()]
            def census():
                s.inspect_rows(dump, query)
                proof = lab.compare_sql(dump, lab.dump(ini, work, env), s.SCHEMA, tables)
                s.require(proof["tables"] == 52 and sum(proof["rows"].values()) == 8)
            census()
            print("FRESH_IMPORT_52_8", flush=True)
            app = work / "app"
            app.mkdir()
            marker = tree / "private/.continuity-owner"
            marker.write_bytes(f"{app / 'state'}\n{tree / 'public'}\n{tree / 'private'}\n".encode())
            result = s.boot(app, env, tree, db, password, lab.free_port(), lab.JAVA, OUT)
            s.require(len(result["ranges_206"]) == 3 and len(result["denials"]) == 9)
            census()
            s.require(all(seal.sha(tree / k) == v[1] for k, v in seal.FILES.items()))
            print("POST_JAVA_52_8_STREAM_200_206x3_416_DENIALS_9_HASHES_9")
    s.require(not work.exists())
    print("WINDOWS_CLEANUP_OK")


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        print("HOLD", type(exc).__name__, [(Path(f.filename).name, f.lineno)
                                           for f in traceback.extract_tb(exc.__traceback__)])
        raise SystemExit(2)
