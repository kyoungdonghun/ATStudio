"""WI043. Deterministic offline rehearsal ZIP. No discovery, secrets or target actions."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import stat
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[2]
RELEASE = "ats-local-11c-20261220"
OUTPUT = ROOT / "build/sales-isolation" / (RELEASE + "-12c1.zip")
# WI-20261220-ATS-046 records the immutable rehearsal. Current migrations
# require their own release and must never be substituted into this archive.
ARCHIVE_SHA = "fbe1bfd9975872fd37fa3281f7323314ff4fda8df27e45cd21d3bf85f564150f"
PROJECT_SNAPSHOT = ROOT / "scripts/sales_isolation/project.py.12c1"
LF_SOURCES = {"fixture.py", "preflight.py", "README.md"}
PINS = {
    "bundle/app.jar": "18fb4c035b5cf13a6eaadca7adf6308e29fe5372cadb99f178d4e7a0f062c98d",
    "bundle/manifest.json": "2098e4ddfb17524637d255159f4df8d55cc4affc91f0ae7f6fe22ca3a91ef8e8",
    "bundle/nginx.conf": "c6543e8d059f858590f7b9f4951b366526e85812bf53573200dbbb71464bc414",
    "restricted/manifest.json": "1dc33ff20e69a4f430affbd1ae1ce4c47a6302719509fca2ab560441268b5281",
    "restricted/nginx.conf": "02030b53a06be347b64b9a95dff970674510e1141ef977591dc11bf1e271de8a",
    "schema/seed.sql": "c848e0da6b9b35eb26563d6af3666b67fc119430c1afd888ea7b0246800a579a",
    "project.py": "287d3177cb71cf3f25d97cb54d09214b24e5af4a4ee4e83159726dde9e1260f0",
    "fixture.py": "e94f13a2c005a74f4658745ff53ea7910af1be86a4b6b8016f929ebdb109a914",
    "preflight.py": "af6019bc2c88bbad098faa91203d44e9eb9bd4c9df8e7f248f72571d6b5466c1",
    "README.md": "68cb19bfe1682b29434b7b24e13c320f7dea4ccc21a63c157c39d5c57c161775",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def ordinary(path):
    require(not path.is_symlink() and path.resolve() == path, "indirect path")
    if path.exists():
        info = path.lstat()
        require(not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                "reparse point")
        if not stat.S_ISDIR(info.st_mode):
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "unexpected file type")


def checked(path, expected, *, lf=False):
    ordinary(path)
    raw = path.read_bytes()
    if lf:
        # Git normalizes these local helper files at checkout. Never rewrite release bytes.
        raw = raw.replace(b"\r\n", b"\n")
        require(b"\r" not in raw, "bare CR in helper")
    require(digest(raw) == expected, "unreviewed bytes: " + path.name)
    return raw


def exact_tree(folder, files, dirs):
    ordinary(folder)
    observed = set()
    # rglob can silently omit unreadable directories, including logs.
    pending = [folder]
    while pending:
        for item in pending.pop().iterdir():
            ordinary(item)
            key = item.relative_to(folder).as_posix()
            if item.is_dir():
                require(key in dirs, "unexpected bundle directory")
                pending.append(item)
            else:
                require(item.is_file() and key in files, "unexpected bundle member")
            observed.add(key)
    require(observed == files | dirs, "incomplete bundle")


def scan(data):
    require(not re.search(rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|(?:live|test)_sk_[A-Za-z0-9]{16,}"
                          rb"|AKIA[0-9A-Z]{16}|gh[pousr]_[a-zA-Z0-9]{32,}", data), "credential marker")


def collect():
    base = ROOT / "build/sales-bundles"
    hold = base / RELEASE
    restricted = base / "restricted-local" / RELEASE
    manifest = json.loads(checked(hold / "manifest.json", PINS["bundle/manifest.json"]))
    exact_tree(hold, {"app.jar", "manifest.json", "nginx.conf"} |
               {"web/" + n for n in manifest["web"]}, {"logs", "web", "web/assets"})
    exact_tree(restricted, {"manifest.json", "nginx.conf"}, set())
    files = {}
    for name, expected in PINS.items():
        if name.startswith("bundle/"):
            source = hold / name[7:]
        elif name.startswith("restricted/"):
            source = restricted / name[11:]
        elif name == "schema/seed.sql":
            source = ROOT / "src/main/resources/seed.sql"
        elif name == "project.py":
            source = PROJECT_SNAPSHOT
        else:
            source = ROOT / "scripts/sales_isolation" / name
        files[name] = checked(source, expected, lf=name in LF_SOURCES)
    for name, expected in manifest["web"].items():
        files["bundle/web/" + name] = checked(hold / "web" / name, expected)
    with ZipFile(BytesIO(files["bundle/app.jar"])) as jar:
        for name, expected in {**manifest["sql"], "seed.sql": PINS["schema/seed.sql"]}.items():
            raw = jar.read("BOOT-INF/classes/" + name)
            require(digest(raw) == expected, "incorrect embedded SQL")
            files["schema/" + name] = raw
        for name in jar.namelist():
            if name.startswith("BOOT-INF/classes/"):
                scan(jar.read(name))
    for key in files:
        if key != "bundle/app.jar":
            scan(files[key])
    return files


def encode(files):
    # ZipInfo folds backslashes on Windows and truncates at NUL. Reject aliases
    # before generating either the inventory or archive, including generated paths.
    claimed = {"sha256sums", "bundle/logs"}
    folders = {"bundle"}
    for name in files:
        parts = name.casefold().split("/")
        require(re.fullmatch(r"[a-zA-Z0-9_./-]+", name) and
                all(p and not p.endswith(".") and
                    not re.fullmatch(r"con|prn|aux|nul|(?:com|lpt)[0-9]", p.split(".")[0])
                    for p in parts), "invalid archive path")
        key = name.casefold()
        parents = {"/".join(parts[:n]) for n in range(1, len(parts))}
        require(key not in claimed and key not in folders and not parents.intersection(claimed),
                "archive name collision")
        claimed.add(key)
        folders.update(parents)
    payload = dict(files)
    payload["SHA256SUMS"] = "".join(
        f"{digest(data)}  {name}\n" for name, data in sorted(files.items())).encode("ascii")
    payload["bundle/logs/"] = b""
    output = BytesIO()
    with ZipFile(output, "w") as archive:
        for name, data in sorted(payload.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = (0o40700 << 16 | 16) if entry.is_dir() else 0o100600 << 16
            archive.writestr(entry, data)
    return output.getvalue()


def verify(path, expected):
    ordinary(path)
    require(path.stat().st_size == len(expected), "archive size drift")
    require(path.read_bytes() == expected, "archive byte drift")
    with ZipFile(path) as archive:
        require(archive.testzip() is None, "CRC error")
    return digest(expected)


def publish(path, data):
    ordinary(path.parent)
    path.parent.mkdir(exist_ok=True)
    ordinary(path)
    if not path.exists():
        with TemporaryDirectory(dir=path.parent) as scratch:
            stage = Path(scratch) / "review.zip"
            stage.write_bytes(data)
            verify(stage, data)
            os.link(stage, path)  # Atomic create only. Existing artifacts are immutable.
    return verify(path, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("assemble", "verify"))
    action = parser.parse_args().action
    expected = encode(collect())
    require(digest(expected) == ARCHIVE_SHA, "12c1 archive drift")
    print(OUTPUT.name, (publish if action == "assemble" else verify)(OUTPUT, expected))
