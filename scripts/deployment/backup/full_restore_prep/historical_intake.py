"""WI004. Read one archival snapshot into a private, separately mounted clone filesystem."""
import configparser
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tarfile
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan

OLD = Path("/var/lib/atstudio-backup/wi009-pilot-20261203")
CAPTURE = PurePosixPath("/var/lib/atstudio-backup/wi010-retained/completed") / plan.RUN
RELEASE = PurePosixPath("/opt/atstudio/releases/20261123-b1-library")
RECOVERY = "4da4619a-7c83-4c0c-8ca2-e058fa61c010"
META_MAX = 16 * 1024**2
BLOCK = 1024**2


class Refused(Exception):
    """Only fixed codes from this module may be placed in operator logs."""


def require(ok, code):
    if not ok:
        raise Refused(code)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def read_file(path, limit, *, private=False):
    item = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISREG(item.st_mode)
            and item.st_size <= limit, "METADATA_PATH_OR_SIZE")
    if private:
        for entry in (path, *path.parents):
            info = entry.stat()
            require(info.st_uid == 0 and not info.st_mode & 0o022, "PRIVATE_OWNER")
        require(not item.st_mode & 0o077, "PRIVATE_MODE")
    with path.open("rb") as handle:
        data = handle.read(limit + 1)
    require(len(data) == item.st_size, "METADATA_DRIFT")
    return data


def write_new(path, data, mode):
    with path.open("xb") as handle:
        handle.write(data)
    path.chmod(mode)


def prepare(base):
    """Read historical evidence locally. Only read-only inputs enter the separate reader."""
    capture = Path(CAPTURE)
    marker = json.loads(read_file(OLD / "capture.entered", 65536))
    require(marker["run"] == plan.RUN, "CAPTURE_RUN")
    matches = [p for p in OLD.glob("inputs-*/online-v2.json")
               if plan.sha(read_file(p, META_MAX, private=True)) == marker["config_sha256"]]
    require(len(matches) == 1, "CAPTURE_CONFIG")
    cfg_bytes = read_file(matches[0], META_MAX, private=True)
    cfg = json.loads(cfg_bytes)
    ledger = Path(cfg["state_dir"]) / "live-service-ledger"
    claim = json.loads(read_file(ledger / ("attempt-" + plan.RUN) / "claim.json", META_MAX))
    require(claim["online_config_sha256"] == marker["config_sha256"], "CONFIG_CLAIM")
    recovery = ledger / "recovery" / RECOVERY
    receipt = read_file(capture / "verified-receipt.json", META_MAX)
    require(plan.sha(receipt) == plan.RECEIPT, "PINNED_RECEIPT")
    capture_bridge = Path(cfg["online"]["bridge_dir"]) / "captures" / json.loads(receipt)["capture_id"]
    proof = [receipt, read_file(recovery / "disposition.json", META_MAX),
             read_file(recovery / "after" / "manifest.json", META_MAX),
             read_file(capture_bridge / "release.json", 65536),
             read_file(recovery / "after" / "online-state.raw", META_MAX),
             read_file(capture / "manifest.json", META_MAX)]
    plan.check_source(plan.SNAPSHOT, cfg["repository_id"], *proof)
    schema, tables = plan.captured_schema(cfg_bytes, proof[-1])
    require(cfg["release_root"] == str(RELEASE), "RELEASE_ROOT")
    endpoint = urlsplit(cfg["repository"][3:])
    require(cfg["repository"].startswith("s3:https://") and endpoint.netloc == "kridc.object.iwinv.kr"
            and re.fullmatch("/[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", endpoint.path)
            and not endpoint.query and not endpoint.fragment and cfg["s3_bucket_lookup"] == "path"
            and re.fullmatch(r"[A-Za-z0-9-]+", cfg["region"]), "INTERNAL_REPOSITORY")
    info = {k: cfg[k] for k in ("public_root", "private_root", "repository", "repository_id", "region", "restic_sha256")}
    info.update(schema=schema, tables=tables, manifest_sha256=plan.sha(proof[-1]), snapshot_id=plan.SNAPSHOT)
    target = base / "reader-input"
    target.mkdir(mode=0o700)
    write_new(target / "history.json", canonical(info), 0o400)
    write_new(target / "receipt.json", receipt, 0o400)
    write_new(target / "manifest.json", proof[-1], 0o400)
    binary = read_file(Path(cfg["restic_binary"]), 128 * BLOCK)
    require(plan.sha(binary) == cfg["restic_sha256"] and binary.startswith(b"\x7fELF"), "RESTIC_BINARY")
    write_new(target / "restic", binary, 0o555)
    write_new(target / "repo-pass", read_file(Path(cfg["password_file"]), 65536, private=True), 0o400)
    credentials = configparser.RawConfigParser()
    credentials.read_string(read_file(Path(cfg["aws_credentials_file"]), 65536, private=True).decode("utf-8-sig"))
    profile = credentials["default"]
    names = ["aws_access_key_id", "aws_secret_access_key"]
    if profile.get("aws_session_token"):
        names.append("aws_session_token")
    require(all(0 < len(profile[k]) <= 8192 and all(32 < ord(c) <= 126 for c in profile[k])
                for k in names), "S3_CREDENTIAL_FIELDS")
    write_new(target / "s3-profile", ("[default]\n" + "".join(k + "=" + profile[k] + "\n" for k in names)).encode(), 0o400)
    return {"status": "HISTORICAL_INPUT_READY"}


def safe_path(name):
    require(isinstance(name, str) and name.startswith("/") and not name.startswith("//")
            and len(name.encode()) <= 4096 and not any(ord(c) < 32 or c == "\\" for c in name),
            "MEMBER_NAME")
    p = PurePosixPath(name)
    require(str(p) == name and ".." not in p.parts, "MEMBER_PATH")
    return p


def expected_files(raw):
    rows = {name: item for name, item in json.loads(raw)["members"].items() if item["type"] == "file"}
    require(str(CAPTURE / "manifest.json") not in rows, "SELF_MEMBER")
    rows[str(CAPTURE / "manifest.json")] = {"size": len(raw), "sha256": plan.sha(raw)}
    return rows


def ancestors(rows):
    return {str(parent) for name in rows for parent in safe_path(name).parents}


def check_listing(data, snapshot, files):
    parents = ancestors(files)
    seen = set()
    first = True
    for line in data.splitlines():
        node = json.loads(line)
        kind = node.get("message_type", node.get("struct_type"))
        if first:
            require(kind == "snapshot" and node["id"] == snapshot, "SNAPSHOT_ID")
            first = False
            continue
        require(kind == "node", "LIST_TYPE")
        path = str(safe_path(node["path"]))
        require(path not in seen, "LIST_DUPLICATE")
        seen.add(path)
        if node["type"] == "dir":
            require(path in parents, "LIST_DIRECTORY")
        else:
            require(node["type"] == "file" and path in files and node.get("size", 0) == files[path]["size"]
                    and not node.get("linktarget") and node.get("links", 1) <= 1, "LIST_FILE")
    require(not first and files.keys() <= seen, "LIST_INCOMPLETE")


def archive_path(name):
    if name in (".", "./", "/"):
        return "/"
    if name.startswith("./"):
        name = name[2:]
    if name.endswith("/"):
        name = name[:-1]
    return str(safe_path(name if name.startswith("/") else "/" + name))


def transfer(src, dst, size, digest):
    count = 0
    hasher = hashlib.sha256()
    while chunk := src.read(BLOCK):
        count += len(chunk)
        require(count <= size, "CONTENT_LENGTH")
        hasher.update(chunk)
        if dst is not None:
            dst.write(chunk)
    require(count == size and hasher.hexdigest() == digest, "CONTENT_CHECKSUM")


def receive(stream, quarantine, files):
    """Never apply archive paths, attributes, ACLs, ownership or links through tar.extract."""
    quarantine.mkdir(mode=0o700)
    allowed_dirs = ancestors(files)
    seen_files, seen_dirs = set(), set()
    with tarfile.open(fileobj=stream, mode="r|", bufsize=256 * 1024) as archive:
        for node in archive:
            key = archive_path(node.name)
            if node.isdir():
                require(key in allowed_dirs and key not in seen_dirs, "ARCHIVE_DIRECTORY")
                seen_dirs.add(key)
                continue
            require(node.type in (tarfile.REGTYPE, tarfile.AREGTYPE) and not node.linkname
                    and not node.sparse and key in files and key not in seen_files, "ARCHIVE_MEMBER")
            row = files[key]
            require(node.size == row["size"], "ARCHIVE_SIZE")
            out = quarantine.joinpath(*PurePosixPath(key).parts[1:])
            out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with archive.extractfile(node) as src, out.open("xb") as dst:
                transfer(src, dst, row["size"], row["sha256"])
            out.chmod(0o400)
            seen_files.add(key)
    require(seen_files == files.keys(), "ARCHIVE_INCOMPLETE")


def verify_quarantine(root, files):
    observed = set()
    for parent, folders, names in os.walk(root, followlinks=False, onerror=raise_walk_error):
        for name in folders:
            require(stat.S_ISDIR((Path(parent) / name).lstat().st_mode), "QUARANTINE_DIRECTORY")
        for name in names:
            path = Path(parent) / name
            row = path.lstat()
            key = "/" + path.relative_to(root).as_posix()
            require(key in files and stat.S_ISREG(row.st_mode) and row.st_nlink == 1, "QUARANTINE_MEMBER")
            with path.open("rb") as src:
                transfer(src, None, files[key]["size"], files[key]["sha256"])
            observed.add(key)
    require(observed == files.keys(), "QUARANTINE_INCOMPLETE")


def raise_walk_error(error):
    raise Refused("QUARANTINE_READ") from error


def project(base, quarantine, info, files):
    public, private = (safe_path(info[k]) for k in ("public_root", "private_root"))
    require(all(p != PurePosixPath("/") for p in (public, private))
            and not public.is_relative_to(private) and not private.is_relative_to(public)
            and all(not p.is_relative_to(RELEASE) and not RELEASE.is_relative_to(p)
                    for p in (public, private)), "SERVING_ROOT")
    serving = base / "serving"
    serving.mkdir(mode=0o700)
    for section in ("public", "private"):
        (serving / section).mkdir(mode=0o700)
    refs_name = str(CAPTURE / "references.json")
    refpath = quarantine.joinpath(*PurePosixPath(refs_name).parts[1:])
    refdata = read_file(refpath, META_MAX)
    require(plan.sha(refdata) == json.loads((base/"reader-input"/"manifest.json").read_bytes())["manifest_sha256"],
            "RESTORED_REFERENCES")
    refs = json.loads(refdata)["refs"]
    keys, present = set(), set()
    for ref in refs:
        require(ref["root"] in ("PUBLIC", "PRIVATE") and type(ref["present"]) is bool
                and type(ref["required"]) is bool and (ref["present"] or not ref["required"]), "REFERENCE_SHAPE")
        relative = ref["key"]
        require(isinstance(relative, str) and relative and not relative.startswith("/"), "REFERENCE_KEY")
        root = public if ref["root"] == "PUBLIC" else private
        key = str(safe_path(str(root) + "/" + relative))
        require(key not in keys and (key in files) == ref["present"], "REFERENCE_MATCH")
        keys.add(key)
        if ref["present"]:
            present.add(key)
    written = set()
    copied_bytes = 0
    for name, row in files.items():
        member = safe_path(name)
        if member.is_relative_to(public) or member.is_relative_to(private):
            require(name in present, "UNREFERENCED_MEDIA")
            is_public = member.is_relative_to(public)
            target = serving / ("public" if is_public else "private") / member.relative_to(public if is_public else private)
        elif member == RELEASE / "app.jar":
            target = serving / "app.jar"
        elif member == CAPTURE / "database.sql":
            target = base / "restored.sql"
        else:
            continue  # Verified archive material stays in private quarantine.
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        origin = quarantine.joinpath(*member.parts[1:])
        with origin.open("rb") as src, target.open("xb") as dst:
            transfer(src, dst, row["size"], row["sha256"])
        target.chmod(0o444)
        with target.open("rb") as dst:
            transfer(dst, None, row["size"], row["sha256"])
        written.add(name)
        copied_bytes += row["size"]
    require(written == present | {str(RELEASE / "app.jar"), str(CAPTURE / "database.sql")}, "PROJECTION_INCOMPLETE")
    for parent, _, _ in os.walk(serving, topdown=False):
        Path(parent).chmod(0o555)
    data = {k: info[k] for k in ("schema", "tables", "manifest_sha256", "snapshot_id")}
    data["dump_sha256"] = files[str(CAPTURE / "database.sql")]["sha256"]
    write_new(base / "restored-input.json", canonical(data), 0o400)
    return {"restored_files": len(files), "restored_bytes": sum(row["size"] for row in files.values()),
            "projection_files": len(written), "projection_bytes": copied_bytes}


def intake(base, action):
    inp = base / "reader-input"
    info = json.loads(read_file(inp / "history.json", META_MAX))
    raw = read_file(inp / "manifest.json", META_MAX)
    receipt_raw = read_file(inp / "receipt.json", META_MAX)
    receipt = json.loads(receipt_raw)
    require(plan.sha(receipt_raw) == plan.RECEIPT and info["snapshot_id"] == plan.SNAPSHOT == receipt["snapshot_id"]
            and info["repository_id"] == receipt["repository_id"]
            and plan.sha(raw) == info["manifest_sha256"] == receipt["content_manifest_sha256"], "READER_HISTORY")
    files = expected_files(raw)
    require(len(files) == plan.FILE_COUNT and sum(r["size"] for r in files.values()) == plan.LOGICAL,
            "READER_TOTAL")
    quarantine = base / "quarantine"
    if action == "resume-local":
        require(read_file(base / "intake-archive-complete", 128) == plan.SNAPSHOT.encode()
                and not any(os.path.lexists(base/p) for p in ("serving", "restored.sql", "restored-input.json")),
                "LOCAL_RESUME_STATE")
        verify_quarantine(quarantine, files)
        return dict(status="FULL_INTAKE_VERIFIED", **project(base, quarantine, info, files))
    with (inp / "restic").open("rb") as handle:
        require(hashlib.file_digest(handle, "sha256").hexdigest() == info["restic_sha256"], "READER_BINARY")
    cache, tmp = base / "reader-cache", base / "reader-tmp"
    for directory in (cache, tmp):
        directory.mkdir(mode=0o700, exist_ok=True)
        require(directory.resolve() == directory, "READER_DIR")
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp), "TMPDIR": str(tmp), "LANG": "C.UTF-8",
           "GOMAXPROCS": "2", "RESTIC_REPOSITORY": info["repository"], "RESTIC_PASSWORD_FILE": str(inp/"repo-pass"),
           "AWS_SHARED_CREDENTIALS_FILE": str(inp/"s3-profile"), "AWS_DEFAULT_REGION": info["region"],
           "AWS_EC2_METADATA_DISABLED": "true"}
    argv = [str(inp/"restic"), "--no-lock", "--cache-dir", str(cache), "--limit-download", "32768",
            "-o", "s3.bucket-lookup=path", "-o", "s3.connections=2", "-o", "s3.region="+info["region"]]
    def metadata(args, code):
        with subprocess.Popen(argv + args, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as proc:
            try:
                result = proc.stdout.read(META_MAX + 1)
                require(len(result) <= META_MAX and proc.wait(timeout=60) == 0, code)
                return result
            finally:
                if proc.poll() is None:
                    proc.kill()
    identity = json.loads(metadata(["cat", "config"], "REPOSITORY_CONFIG_READ"))
    require(identity["id"] == info["repository_id"] and identity["version"] == 2, "REPOSITORY_ID")
    check_listing(metadata(["ls", "--json", plan.SNAPSHOT], "PINNED_SNAPSHOT_LIST"), plan.SNAPSHOT, files)
    if action == "precheck":
        return {"status": "PINNED_METADATA_VERIFIED", "files": len(files)}
    require(not any(os.path.lexists(base / p) for p in ("quarantine", "serving", "restored.sql", "restored-input.json")),
            "NONEMPTY_RESTORE_TARGET")
    write_new(base / "intake-transfer-started", plan.SNAPSHOT.encode(), 0o400)
    with subprocess.Popen(argv + ["dump", "--archive", "tar", plan.SNAPSHOT, "/"], env=env,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        try:
            receive(proc.stdout, quarantine, files)
            # An archive may have legal final zero padding. Drain the pipe before wait().
            trailing = proc.stdout.read(BLOCK + 1)
            require(len(trailing) <= BLOCK and not any(trailing) and proc.wait(timeout=60) == 0, "ARCHIVE_PROCESS")
        finally:
            if proc.poll() is None:
                proc.kill()
    write_new(base / "intake-archive-complete", plan.SNAPSHOT.encode(), 0o400)
    verify_quarantine(quarantine, files)
    result = project(base, quarantine, info, files)
    return dict(status="FULL_INTAKE_VERIFIED", **result)


def main():
    require(len(sys.argv) == 3 and sys.argv[1] in ("prepare", "precheck", "read", "resume-local")
            and re.fullmatch("[0-9a-f]{32}", sys.argv[2]), "ARGUMENTS")
    require(os.geteuid() == 0, "PRIVILEGED_RUNNER")
    os.umask(0o077)
    base = Path(plan.ROOT) / sys.argv[2]
    require(base.resolve(strict=True) == base and base.is_mount() and stat.S_IMODE(base.stat().st_mode) == 0o700
            and base.stat().st_uid == 0, "PRIVATE_MOUNT")
    if sys.argv[1] == "prepare":
        result = prepare(base)
    else:
        result = intake(base, sys.argv[1])
    print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Never echo filesystem paths, restic output, private config or manifest records.
        print(json.dumps({"status": "INTAKE_HOLD", "reason": str(exc) if isinstance(exc, Refused) else type(exc).__name__,
                          "line": __import__("traceback").extract_tb(exc.__traceback__)[-1].lineno}), flush=True)
        sys.exit(1)
