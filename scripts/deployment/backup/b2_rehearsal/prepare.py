"""Reproduce the local WI034 inspection bundle and separate synthetic calendar."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BUILD = ROOT / "build"
OUT = BUILD / "WI-20261212-ATS-034"
RELEASE = BUILD / "WI-20261212-ATS-020"
WORKER = BUILD / "WI-20261212-ATS-031/b2-daily.zip"
VERIFY = ROOT / "scripts/validation/verify_b2_wi020.py"
PACKAGE = HERE.parent / "b2_native/package.py"
HOST = HERE / "host_check.py"
CALENDAR = HERE / "calendar_check.py"
FIRST = "2026-12-13"
BUNDLE = "b2-inspection.zip"
EXAMPLE = "calendar-example.json"
RELEASE_SHA = "91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6"
EXAMPLE_SHA = "4290c2bfce88b8ae6ef7b7808394be5cbd537c507c40950ce6b9e1acc2229d21"
PINS = {
    WORKER: "4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b",
    HOST: "e3b5ab55978a539dbd0edce137b4a8912a88fc93e16d0fe0fada8b9c62748634",
    CALENDAR: "bda5ef0666a61f20861a5dce72ab9167c06bf45ee575c4018d8f0c50f0aa57ee",
    PACKAGE: "b624b46dbbc7e0f675a85e44a36ed7af97008524462a4ce48dbc69756afe57ab",
    VERIFY: "dee672eebd9b668c4736553bd9f4145952d85370bc86aaff203dbe627a700931",
}


def require(ok: bool) -> None:
    if not ok:
        raise ValueError("PREPARATION_HOLD")


def inspect(path: Path, *, directory: bool = False) -> int:
    info = path.lstat()
    require(not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    require(stat.S_ISDIR(info.st_mode) if directory else
            stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    return info.st_size


def pinned(path: Path, digest: str) -> bytes:
    require(inspect(path) <= 512 * 1024)
    with path.open("rb") as stream:
        data = stream.read(512 * 1024 + 1)
    require(sha256(data).hexdigest() == digest)
    return data


def run(script: Path, *args: str) -> bytes:
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-B", str(script), *args], cwd=ROOT,
        stdin=subprocess.DEVNULL, capture_output=True, timeout=30, check=True,
    )
    require(not result.stderr and len(result.stdout) <= 65536)
    return result.stdout


def check_release() -> None:
    """Reject extra entries or links before handing the candidate to the WI020 verifier."""
    inspect(RELEASE, directory=True)
    manifest = pinned(RELEASE / "SHA256SUMS", RELEASE_SHA)
    candidate = RELEASE / "candidate"
    names = {line.split("  ", 1)[1] for line in manifest.decode().splitlines()}
    layout = {"", "backend", "frontend", "frontend/assets"}
    total = 0
    for folder in sorted(layout):
        directory = candidate / folder
        inspect(directory, directory=True)
        for item in directory.iterdir():
            name = item.relative_to(candidate).as_posix()
            if name not in layout:
                require(name in names)
                names.remove(name)
                total += inspect(item)
    require(not names and total == 71_866_195)
    expected = "Verified 153 files, 751 classes, 151 asset matches. SHA256SUMS digest "
    require(run(VERIFY).decode().strip() == expected + RELEASE_SHA)


def bundle(worker: bytes, host: bytes) -> bytes:
    """Only the two authenticated files and their digest inventory may travel."""
    files = {WORKER.name: worker, HOST.name: host}
    files["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())
    ).encode()
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, (2026, 12, 12, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return stream.getvalue()


def reproduce() -> dict[str, bytes]:
    """Check local sources and evidence before creating any persistent output."""
    for folder in (BUILD, WORKER.parent, HERE, PACKAGE.parent, VERIFY.parent):
        inspect(folder, directory=True)
    inputs = {path: pinned(path, digest) for path, digest in PINS.items()}
    check_release()
    with TemporaryDirectory(prefix="ats-wi034-") as temp:
        copy = Path(temp) / WORKER.name
        run(PACKAGE, str(copy))
        require(pinned(copy, PINS[WORKER]) == inputs[WORKER])
    report = json.loads(run(CALENDAR, "--first", FIRST))
    example = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    require(sha256(example).hexdigest() == EXAMPLE_SHA)
    return {BUNDLE: bundle(inputs[WORKER], inputs[HOST]), EXAMPLE: example}


def verify(out: Path, files: dict[str, bytes]) -> None:
    inspect(out, directory=True)
    require({p.name for p in out.iterdir()} == set(files) == {BUNDLE, EXAMPLE})
    for name, data in files.items():
        require(pinned(out / name, sha256(data).hexdigest()) == data)


def publish(out: Path, files: dict[str, bytes]) -> None:
    """Refuse even identical existing destinations. Preserve partial writes for review."""
    out.mkdir()
    for name in (EXAMPLE, BUNDLE):
        with (out / name).open("xb") as stream:
            stream.write(files[name])
    verify(out, files)


def main() -> int:
    try:
        args = sys.argv[1:]
        require(args in ([], ["--check"]) and sys.flags.isolated and sys.flags.no_site
                and sys.dont_write_bytecode and not sys.flags.optimize)
        if not args and OUT.exists():
            raise FileExistsError
        files = reproduce()
        if args:
            verify(OUT, files)
        else:
            publish(OUT, files)
        print("LOCAL_SYNTHETIC_ONLY", sha256(files[BUNDLE]).hexdigest())
        return 0
    except FileExistsError:
        print("OUTPUT_COLLISION", file=sys.stderr)
    except Exception:
        print("PREPARATION_HOLD", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
