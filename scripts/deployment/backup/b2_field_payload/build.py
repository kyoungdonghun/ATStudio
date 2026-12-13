"""Generate and re-import one WI023 synthetic snapshot locally, under WI047/03."""
import contextlib
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "build/WI-20261213-ATS-007"
ARCHIVE = OUT / "synthetic.zip"
WORKER = ROOT / "build/WI-20261212-ATS-047/03/b2-daily.zip"
FIXTURE = ROOT / "scripts/validation/synthetic-full-restore"
JAR = ROOT / "build/WI-20261212-ATS-020/candidate/backend/ATStudio-0.0.1-SNAPSHOT-b2-test.jar"
PINS = {
    WORKER: "a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a",
    JAR: "ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75",
    FIXTURE / "b2_media_roundtrip.py": "97bd78406c0ba80b43f449577d7bf9a7538816306c7fa06f423cceb958c531d6",
    FIXTURE / "windows_roundtrip.py": "dac12f056b3b014c16dc35fe45ddc5d308485b5161f30f3f77bbd9f1aee1c455",
}
MEDIA = ("public/tracks/audio/fixture.mp3", "public/tracks/audio/original.wav",
         "public/tracks/audio/disabled.wav", "public/tracks/audio/disabled.mp3",
         "public/tracks/thumbnail/fixture.png", "private/questions/private.txt")


def require(value):
    if not value:
        raise ValueError


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    require(sys.platform == "win32" and sys.flags.isolated and sys.flags.no_site
            and sys.dont_write_bytecode and not sys.flags.optimize and len(sys.argv) == 1)
    for path, pin in PINS.items():
        require(path.resolve(strict=True) == path and path.is_file() and sha(path) == pin)
    require(OUT.resolve() == OUT)
    OUT.mkdir()
    sys.path[:0] = [str(WORKER), str(FIXTURE)]
    import online_restore
    import backup_protocol
    import b2_media_roundtrip as fixture
    lab = fixture.lab
    require(all(Path(module.__file__).parent == WORKER for module in (online_restore, backup_protocol))
            and lab.compare_sql is online_restore.compare_sql
            and fixture.backup_snapshot is backup_protocol.backup_snapshot and fixture.JAR == JAR)
    schema, tables = fixture.fixture_schema()
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp).resolve()
        require(work.parent == OUT)
        env = lab.env_for(work)
        source = work / "source"
        fixture.generate_media(work, env, source)
        with lab.database(work, "source-db", env) as (client, _, ini):
            lab.run(client, work, env, b"CREATE DATABASE atstudio_restore CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
            lab.run([*client, fixture.SCHEMA], work, env, schema)
            lab.run([*client, fixture.SCHEMA], work, env, fixture.SEED.encode())
            dump = lab.dump(ini, work, env)
            fixture.check_db(lab.compare_sql(dump, dump, fixture.SCHEMA, tables))
            (source / "database.sql").write_bytes(dump)
        names = ("app.jar", "database.sql", *MEDIA, "b2-daily.zip")
        with zipfile.ZipFile(ARCHIVE, "x") as archive:
            for name in names:
                path = WORKER if name == "b2-daily.zip" else source / name
                require(path.resolve(strict=True) == path and path.is_file())
                archive.writestr(zipfile.ZipInfo(name), path.read_bytes())
        staged = work / "staged"
        with zipfile.ZipFile(ARCHIVE) as archive:
            require(tuple(archive.namelist()) == names)
            for name in names:
                target = staged / name
                target.parent.mkdir(exist_ok=True, parents=True)
                with target.open("xb") as fp:
                    fp.write(archive.read(name))
                expected = PINS[WORKER] if name == "b2-daily.zip" else sha(source / name)
                require(sha(target) == expected)
        restored = work / "restored"
        with contextlib.redirect_stdout(io.StringIO()):
            fixture.roundtrip(work, env, staged, restored)
        restored_sql = (restored / "database.sql").read_bytes()
        require(restored_sql == dump)
        with lab.database(work, "restored-db", env) as (client, _, ini):
            lab.run(client, work, env, restored_sql)
            fixture.check_db(lab.compare_sql(dump, lab.dump(ini, work, env), fixture.SCHEMA, tables))
    require(not work.exists())
    print("SYNTHETIC_LOCAL_RESTORE_OK TABLES_52 ROWS_8 FILES_9", sha(ARCHIVE))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("HOLD", type(exc).__name__, exc.__traceback__.tb_lineno)
        raise SystemExit(2)
