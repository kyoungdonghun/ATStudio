"""Build the read-only WI037 derivative from two independently pinned local inputs."""
import hashlib
import os
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
BASE = HERE.parent / "b2_rehearsal/host_check.py"
ARCHIVE = BUILD / "WI-20261212-ATS-036/b2-daily.zip"
OUTPUT = BUILD / "WI-20261212-ATS-037/host_check.py"
BASE_SHA = "e3b5ab55978a539dbd0edce137b4a8912a88fc93e16d0fe0fada8b9c62748634"
OLD_SHA = "4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b"
NEW_SHA = "4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4"
NEW_SIZE = 385271
RESTIC = "/opt/atstudio-backup/bin/restic-0.19.1-wi069"
RESTIC_SHA = "20d4142678d0d95ec11a4759def1b73fd9190abc9ca19e4b62d067c0b387e639"

PINNED_TOOL = '''
def pinned_restic() -> bool:
    path = Path(RESTIC)
    if not trusted(path, executable=True):
        return False
    first = path.lstat()
    if not stat.S_ISREG(first.st_mode) or first.st_nlink != 1:
        return False
    with path.open("rb") as stream:
        if not os.path.samestat(first, os.fstat(stream.fileno())):
            return False
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
        last = os.fstat(stream.fileno())
    return (actual == RESTIC_SHA and last.st_nlink == 1 and os.path.samestat(last, path.lstat())
            and first.st_ctime_ns == last.st_ctime_ns and trusted(path, executable=True))

'''


def read_regular(path: Path, size: int | None = None) -> bytes:
    """Reject links and Windows reparse points before reading the known local artifact."""
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or (size is not None and info.st_size != size)):
        raise ValueError("INPUT_METADATA")
    with path.open("rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise ValueError("INPUT_REPLACED")
        return stream.read()


def render() -> bytes:
    """Preserve the existing mandatory archive check and all independent host gates."""
    source = read_regular(BASE)
    if hashlib.sha256(source).hexdigest() != BASE_SHA:
        raise ValueError("WI032_DRIFT")
    if hashlib.sha256(read_regular(ARCHIVE, NEW_SIZE)).hexdigest() != NEW_SHA:
        raise ValueError("WI036_DRIFT")
    text = source.decode("utf-8")
    changes = [
        ("Never arms WI031.", "Never arms WI036."),
        (OLD_SHA, NEW_SHA),
        ("ARCHIVE_SIZE = 377926", f"ARCHIVE_SIZE = {NEW_SIZE}"),
        ("def tools() -> bool:", f'RESTIC = "{RESTIC}"\nRESTIC_SHA = "{RESTIC_SHA}"\n'
         + PINNED_TOOL + "\ndef tools() -> bool:"),
        ('    restic = (Path("/usr/bin/restic"), Path("/usr/local/bin/restic"))\n', ""),
        ("any(not absent(p) and trusted(p, executable=True) for p in restic)", "pinned_restic()"),
    ]
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError("SOURCE_ANCHOR")
        text = text.replace(old, new)
    compile(text, "host_check.py", "exec")
    return text.encode("utf-8")


def main() -> int:
    if sys.argv[1:] not in ([], ["--check"]):
        return 2
    content = render()
    if len(sys.argv) == 1:
        OUTPUT.parent.mkdir(exist_ok=True)
        for directory in (BUILD, OUTPUT.parent):
            info = directory.lstat()
            if (not stat.S_ISDIR(info.st_mode) or
                    getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                raise ValueError("OUTPUT_DIRECTORY")
        with OUTPUT.open("xb") as stream:
            stream.write(content)
    if read_regular(OUTPUT, len(content)) != content:
        raise ValueError("OUTPUT_DRIFT")
    print(len(content), hashlib.sha256(content).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
