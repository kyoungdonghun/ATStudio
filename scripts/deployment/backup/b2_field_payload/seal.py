"""WI007 fixed synthetic input. Trust this source independently of the ZIP."""
import hashlib
from pathlib import Path
import shutil
import stat
import zipfile

SHA256 = "4d0ed79adc25f7bc9397d36ea81021d5a857630265a85865de8335f9eb86a92d"
SIZE = 71527398
FILES = {
    "app.jar": (70622459, "ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75"),
    "database.sql": (97355, "c6a6972dbc0c42f133642730a38bc01afb5d2a4e64bdca25776ad5580c49b007"),
    "public/tracks/audio/fixture.mp3": (33061, "cc3b94a282f972819043d418f812d92be06ab47ef5cd23321fbae465771a26ef"),
    "public/tracks/audio/original.wav": (176478, "81fd3fb74688f7a9d9cd5392d1e4dfa68354ced183bb074c8d263eecb7089128"),
    "public/tracks/audio/disabled.wav": (176478, "12b2f2c940568e755764c5525f3ea58681086d14fcb7257baa240b10da111e47"),
    "public/tracks/audio/disabled.mp3": (33061, "a2234fbcb3b74251d970715cc470d8946ea2f282a4fbf500bc50e23cd05f4417"),
    "public/tracks/thumbnail/fixture.png": (97, "d5992497451b060cb181c2f8bf21384b30c62e7027eb26bfd6c30fc912fef6fd"),
    "private/questions/private.txt": (43, "880c852ff16ab40d2e5bbb78456765fc58a908bea547b7a4991d2446872309e3"),
    "b2-daily.zip": (387216, "a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a"),
}


def require(ok):
    if not ok:
        raise ValueError("HOLD")


def regular(path, size):
    info = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
            and info.st_nlink == 1 and info.st_size == size)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(root):
    expected = set(FILES)
    for name in FILES:
        expected.update(p.as_posix() for p in Path(name).parents if p != Path("."))
    actual = set()
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        require(name in expected and path.resolve(strict=True) == path)
        if name in FILES:
            size, pin = FILES[name]
            regular(path, size)
            require(sha(path) == pin)
        else:
            require(stat.S_ISDIR(path.lstat().st_mode))
        actual.add(name)
    require(actual == expected)


def inspect_zip(path, destination=None):
    regular(path, SIZE)
    with path.open("rb") as source:
        require(hashlib.file_digest(source, "sha256").hexdigest() == SHA256)
        source.seek(0)
        with zipfile.ZipFile(source) as archive:
            require(archive.namelist() == list(FILES))
            if destination is not None:
                require(destination.resolve() == destination)
                destination.mkdir(mode=0o700)
            for info in archive.infolist():
                size, pin = FILES[info.filename]
                require(info.orig_filename == info.filename and info.file_size == info.compress_size == size
                        and info.compress_type == zipfile.ZIP_STORED and info.flag_bits == 0
                        and info.external_attr >> 16 == 0o600)
                with archive.open(info) as member:
                    if destination is None:
                        require(hashlib.file_digest(member, "sha256").hexdigest() == pin)
                    else:
                        target = destination / info.filename
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with target.open("xb") as out:
                            shutil.copyfileobj(member, out)
    if destination is not None:
        inventory(destination)


def verify(path):
    inspect_zip(path)
