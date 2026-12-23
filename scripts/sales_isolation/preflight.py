"""Read-only host checks for the extracted 11C synthetic Linux rehearsal."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
GIB = 1024**3
TOOLS = {
    "/usr/bin/java": (["-XX:-UsePerfData", "-version"], r'version "17[.]'),
    "/usr/bin/mysql": (["--no-defaults", "--version"], r"\bVer 8[.]0[.]"),
    "/usr/sbin/mysqld": (["--no-defaults", "--version"], r"\bVer 8[.]0[.]"),
    "/usr/bin/ffmpeg": (["-version"], r"^ffmpeg version "),
    "/usr/sbin/nginx": (["-v"], r"nginx/1[.](?:[2-9]\d)[.]"),
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1048576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inventory(root, folder):
    # rglob may silently skip directories it cannot read.
    for file in folder.iterdir():
        require(not file.is_symlink(), "linked member")
        key = file.relative_to(root).as_posix()
        if file.is_dir():
            require(key in {"bundle", "bundle/web", "bundle/web/assets", "bundle/logs",
                            "restricted", "schema"}, "unexpected directory")
            yield from inventory(root, file)
            continue
        require(file.is_file() and file.stat().st_nlink == 1, "non-private member")
        if key != "SHA256SUMS":
            require(re.fullmatch(r"[a-zA-Z0-9_./-]+", key), "unexpected filename")
            yield key, sha(file)


def verify_files(root):
    require(root.is_dir() and not root.is_symlink(), "extraction root")
    files = dict(inventory(root, root))
    rows = [f"{files[k]}  {k}\n" for k in sorted(files)]
    require(rows and "".join(rows).encode() == (root/"SHA256SUMS").read_bytes(), "bundle contents")
    expected = {
        "bundle/manifest.json": "2098e4ddfb17524637d255159f4df8d55cc4affc91f0ae7f6fe22ca3a91ef8e8",
        "restricted/manifest.json": "1dc33ff20e69a4f430affbd1ae1ce4c47a6302719509fca2ab560441268b5281",
        "bundle/app.jar": "18fb4c035b5cf13a6eaadca7adf6308e29fe5372cadb99f178d4e7a0f062c98d",
        "schema/seed.sql": "c848e0da6b9b35eb26563d6af3666b67fc119430c1afd888ea7b0246800a579a",
    }
    require(all(files.get(k) == digest for k, digest in expected.items()), "unexpected 11C release")
    hold = json.loads((root/"bundle/manifest.json").read_bytes())
    restricted = json.loads((root/"restricted/manifest.json").read_bytes())
    expected["bundle/nginx.conf"] = hold["proxy"]
    expected["restricted/nginx.conf"] = restricted["config"]
    expected.update({"bundle/web/"+name: digest for name, digest in hold["web"].items()})
    expected.update({"schema/"+name: digest for name, digest in hold["sql"].items()})
    require(set(files) == set(expected) | {"preflight.py", "project.py", "fixture.py", "README.md"},
            "package members")
    require(all(files[k] == digest for k, digest in expected.items()), "release asset drift")
    require(not any((root/"bundle/logs").iterdir()), "previous logs")


def check_isolation(status, interfaces, flags):
    for cap in ("CapEff", "CapPrm", "CapAmb"):
        require(re.search(rf"^{cap}:\s+0+$", status, re.M), "unexpected capabilities")
    require([name for _, name in interfaces] == ["lo"], "network must be loopback only")
    require(int(flags, 16) & 0x9 == 0x9, "loopback down or invalid")


def check_tcp(table):
    lines = table.splitlines()
    require(lines and lines[0].split()[:4] in (["sl","local_address","rem_address","st"],
            ["sl","local_address","remote_address","st"]), "TCP state unavailable")
    for line in lines[1:]:
        fields = line.split()
        require(len(fields) >= 4 and re.fullmatch(r"(?:[A-F0-9]{8}|[A-F0-9]{32}):[A-F0-9]{4}", fields[1])
                and re.fullmatch("0[1-9A-C]", fields[3]), "unreadable TCP state")
        require(fields[3] != "0A", "listener already present")
        require(int(fields[1].split(":")[-1], 16) not in (18083, 18084), "rehearsal port occupied")


def capacity(meminfo, disk, limits):
    found = re.search(r"^MemAvailable:\s+(\d+) kB$", meminfo, re.M)
    require(found, "memory unknown")
    available = int(found.group(1))*1024
    for limit, used in limits:
        require(used.isdecimal() and (limit == "max" or limit.isdecimal()), "invalid cgroup counters")
        if limit != "max":
            available = min(available, int(limit)-int(used))
    require(available >= 2*GIB, "memory headroom")
    require(disk >= 3*GIB, "temporary disk headroom")
    return available


def cgroup_limits(root, line):
    require(re.fullmatch(r"0::/[^\n]*", line), "unified cgroup v2 required")
    parts = line[4:].split("/") if line[4:] else []
    require(not any(p in {"", ".", ".."} or "\\" in p or ":" in p for p in parts), "invalid cgroup path")
    leaf = root.joinpath(*parts)
    require(leaf.resolve() == leaf and leaf.is_dir(), "cgroup visibility")
    while leaf != root or (root/"memory.max").exists():
        used = (leaf/"memory.current").read_text().strip()
        for counter in ("memory.max", "memory.high"):
            yield (leaf/counter).read_text().strip(), used
        if leaf == root:
            break
        leaf = leaf.parent


def disk_backing(mountinfo, mount_id):
    # A tmpfs can pass the free-space floor by consuming the same memory as the JVM.
    rows = [row.partition(" - ")[2].split() for row in mountinfo.splitlines()
            if row.startswith(mount_id+" ")]
    require(len(rows) == 1 and rows[0] and rows[0][0] in {"ext4","xfs","btrfs","overlay"},
            "temporary disk backing")


def scratch_space():
    require(Path("/tmp").resolve(strict=True) == Path("/tmp")
            and os.access("/tmp", os.W_OK | os.X_OK), "temporary path")
    fd = os.open("/tmp", os.O_DIRECTORY | os.O_RDONLY)
    try:
        info = Path(f"/proc/self/fdinfo/{fd}").read_text()
        match = re.search(r"^mnt_id:\s*(\d+)$", info, re.M)
        require(match, "temporary mount unknown")
        disk_backing(Path("/proc/self/mountinfo").read_text(), match.group(1))
        return shutil.disk_usage(fd).free
    finally:
        os.close(fd)


def check_tool(binary, args, pattern):
    path = Path(binary).resolve(strict=True)
    require(path.is_file() and path.stat().st_uid == 0 and not path.stat().st_mode & 0o022, "tool ownership")
    result = subprocess.run([binary, *args], capture_output=True, timeout=10, stdin=subprocess.DEVNULL,
                            env={"PATH":"/usr/bin:/usr/sbin:/bin","HOME":"/nonexistent","LC_ALL":"C"})
    output = (result.stdout+result.stderr).decode(errors="replace")
    require(result.returncode == 0 and re.search(pattern, output), "tool version " + path.name)


def bind_identity(info, uid, marker, mountinfo):
    require(58000 <= uid <= 58999 and uid == info.st_uid
            and info.st_mode & 0o7777 == 0o700, "private database owner")
    require(marker == f"{info.st_dev}:{info.st_ino}", "database mount mismatch")
    rows = [row.split() for row in mountinfo.splitlines()
            if len(row.split()) > 5 and row.split()[4] == "/var/lib/mysql"]
    require(len(rows) == 1 and rows[0][3] != "/" and "rw" in rows[0][5].split(","),
            "database scratch bind")
    disk_backing(mountinfo,rows[0][0])


def database_root():
    root = Path("/var/lib/mysql")
    require(root.resolve(strict=True)==root and root.is_dir(), "database scratch path")
    bind_identity(root.stat(), os.geteuid(), os.getenv("ATS_C_TRIAL_MOUNT"),
                  Path("/proc/self/mountinfo").read_text())
    require(not any(root.iterdir()) and shutil.disk_usage(root).free >= 3*GIB,
            "database scratch not fresh")
    return root


def main():
    try:
        require(sys.platform == "linux" and sys.version_info >= (3,10), "Linux and Python 3.10+ required")
        require(sys.flags.isolated and sys.dont_write_bytecode, "use python3 -I -B")
        require(os.geteuid() != 0 and ROOT.stat().st_uid == os.geteuid()
                and ROOT.stat().st_mode & 0o077 == 0, "private unprivileged extraction required")
        check_isolation(Path("/proc/self/status").read_text(), socket.if_nameindex(),
                        Path("/sys/class/net/lo/flags").read_text())
        for family in ("tcp","tcp6"):
            check_tcp((Path("/proc/net")/family).read_text())
        disk = scratch_space()
        database_root()
        limits = cgroup_limits(Path("/sys/fs/cgroup"), Path("/proc/self/cgroup").read_text().rstrip("\n"))
        mem = capacity(Path("/proc/meminfo").read_text(), disk, limits)
        verify_files(ROOT)
        for binary, (args, pattern) in TOOLS.items():
            check_tool(binary, args, pattern)
        check_tool("/usr/bin/java", ["-XX:-UsePerfData", "--list-modules"], r"(?m)^jdk\.compiler@17[.]")
        check_tool("/usr/bin/ffmpeg", ["-hide_banner", "-encoders"], r"\bA\S{5}\s+libmp3lame\b")
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        print("HOLD", str(error) if type(error) is ValueError else type(error).__name__)
        return 1
    print(f"LOCAL PREREQUISITES ONLY memory={mem//1048576}MiB tmp={disk//1048576}MiB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
