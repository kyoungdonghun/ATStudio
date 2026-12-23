"""Produce byte-stable, offline Windows PC and paired VPS review archives."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DIST = ROOT / "build/WI-20261222-ATS-010/dist"
OUTPUT = ROOT / "build/WI-20261223-ATS-045"
MAIL = "scripts/nhn_mail/"
COMMON = {
    MAIL + "package_runner.py": "0e805d47a13d7a9862a9fc11eaab1e61d19ac73043ba46e77298b40780ee4702",
    MAIL + "nhn_bridge.py": "28b31f61679b330cb5f5626eff5cdf7007de9456d8faf1b9abeeab13e4aa0ec0",
    MAIL + "offline_bridge.py": "1eaec7fcc6da34918eb3c1c7b4e37bf048cc346ea50179abdd4f159fed58c5b1",
    MAIL + "test/OfflineBridge.java": "ac9e362631c6f75a26f177acee753b9a0ce788054be01fda0176a1f21d83ef37",
    MAIL + "vps_smtp.py": "2c84e13692f115211a6e4420abd84c50f0972e60a6a7e07d2b1c551b14eedaf4",
}
FILES = {
    "PC": {
        MAIL + "pc_candidate.py": "72e1a7db35af3ff8af9d8697070bdf4dce8345d3c3002b906942f2ab2d0854d4",
        "scripts/deployment/b2_evening_live/pc_monitor.py": "744f9541f8ee5f938b66beb24468288c2e6d3a53475271dd5acdb92e3d3d5e58",
        "scripts/validation/sales_pc/pc_mail.py": "5f52ad64dcecd7cba59eb91f4a5cef5472b35a392fa537e4b9daefeb44a68367",
        "scripts/validation/vps-selling-web/operator.py": "e476c567da9c335121f86a28f3641942b933394d1e20871c0ed34d88b63a2d1f",
    },
    "VPS": {
        MAIL + "vps.py": "d6694bd0661f12c0c9aaa3c7f25884f643409b647d4ed8d68e01be4a71c67d7d",
        MAIL + "vps_backup.py": "9a079aa45c74130e617c69ff8967b9fdce1ae8e6467220fce60f8df096846761",
        "scripts/deployment/backup/alert_delivery.py": "95de91de9771294375166803d94e478559eaba404840c8657500b4d345615fe6",
        "scripts/deployment/backup/backup_protocol.py": "4e7990ba8232f7871d9c3890149c63cd8611b0593e1ec60bf6a9255fd1eaa807",
        MAIL + "test_vps.py": "afc92d564ab2a1d04b81e39c3090d0fedacbafe5d4fa5a6719a05b3a0a8c48c7",
    },
}


def pinned(source: Path, expected: str) -> bytes:
    if source.is_symlink() or not source.is_file():
        raise ValueError("MISSING")
    data = source.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError("PIN_MISMATCH")
    return data


def kit(host: str) -> bytes:
    items = {name: pinned(ROOT / name, digest) for name, digest in (COMMON | FILES[host]).items()}
    # 입력 모듈을 실행하지 않고 저장된 해시만 읽는다.
    import ast
    tree = ast.parse(items[MAIL + "nhn_bridge.py"])
    jars = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                and node.targets[0].id == "_JARS")
    for name, digest in jars.items():
        items[MAIL + "dist/" + name] = pinned(DIST / name, digest)
    items[MAIL + "host"] = host.encode()
    if host == "VPS":
        items[MAIL + "MAIL_SMTP_TIMEOUT"] = b"45000"
    manifest = {key: sha256(value).hexdigest() for key, value in items.items()}
    items["offline-manifest.json"] = json.dumps(manifest, sort_keys=True, indent=2).encode()
    buf = BytesIO()
    with ZipFile(buf, "w") as archive:
        for name, data in sorted(items.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            archive.writestr(info, data)
    return buf.getvalue()


def publish(output: Path) -> None:
    artifacts = {host: kit(host) for host in FILES}
    output.mkdir(parents=True, exist_ok=True)
    for host, data in artifacts.items():
        path = output / (host + ".zip")
        if path.is_symlink():
            raise ValueError("UNSAFE_OUTPUT")
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)
        digest = sha256(data).hexdigest()
        pinned(path, digest)
        print(path.name, digest)


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit(2)
    publish(OUTPUT)
