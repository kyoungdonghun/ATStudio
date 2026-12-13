"""Run the pinned disposable Windows rehearsal with WI047/03 protocol modules."""
import contextlib
import hashlib
import io
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
OUTPUT = ROOT / "build/WI-20261213-ATS-006"
FIXTURE = ROOT / "scripts/validation/synthetic-full-restore"
WORKER = ROOT / "build/WI-20261212-ATS-047/03/b2-daily.zip"


def main():
    if (sys.platform != "win32" or not sys.flags.isolated or not sys.flags.no_site
            or not sys.dont_write_bytecode or sys.flags.optimize or sys.argv[1:]
            or OUTPUT.resolve() != OUTPUT or not OUTPUT.is_dir()):
        raise ValueError
    for source, expected in (
        (WORKER, "a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a"),
        (FIXTURE / "b2_media_roundtrip.py", "97bd78406c0ba80b43f449577d7bf9a7538816306c7fa06f423cceb958c531d6"),
        (FIXTURE / "windows_roundtrip.py", "dac12f056b3b014c16dc35fe45ddc5d308485b5161f30f3f77bbd9f1aee1c455"),
    ):
        if source.resolve() != source or hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError
    sys.path[:0] = [str(WORKER), str(FIXTURE)]
    import online_restore
    import online_capture
    import backup_protocol
    import b2_media_roundtrip as fixture
    for module in (online_restore, online_capture, backup_protocol):
        if Path(module.__file__).parent != WORKER:
            raise ValueError
    if (fixture.lab.compare_sql is not online_restore.compare_sql
            or fixture.Mailbox is not online_capture.Mailbox
            or fixture.backup_snapshot is not backup_protocol.backup_snapshot):
        raise ValueError
    fixture.OUTPUT = OUTPUT
    stream = io.StringIO()
    try:
        with contextlib.redirect_stdout(stream):
            fixture.main()
    finally:
        for line in stream.getvalue().splitlines():
            if line in {"SOURCE_DB_STOPPED", "MYSQL_VERIFIED 52 TABLES 8 ROWS",
                        "HTTP_DB_MEDIA_VERIFIED frozen", "HTTP_DB_MEDIA_VERIFIED cold",
                        "CAPTURE FROZEN DUMP_52 REFERENCES_6 PINNED", "RESTORED_DB_STOPPED"}:
                print(line)
    print("SYNTHETIC_MEDIA_RESTORE_VERIFIED")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("SYNTHETIC_RESTORE_HOLD", type(exc).__name__)
        raise SystemExit(2)
