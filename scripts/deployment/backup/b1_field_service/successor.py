"""Reproduce WI036/03, preserving the initial and intermediate sealed sets."""
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import stat
import sys
from zipfile import ZipFile, ZipInfo
import zlib

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
TRANSITION = HERE.parent / "b1_transition"
ORIGINAL = BUILD / "WI-20261212-ATS-045/b1-final.zip"
OUT = BUILD / "WI-20261213-ATS-036/03"
OLD = "c27c4d2a90c55b4618f60484d16116e59db8569020cedbdc4fae6276e09d428d"
MANIFEST = "56f66dd84d148f8aae80d782de270110c650f382637ca588b6738bfcc5345c10"
ADAPTER = "585b5c2d774a6ffd38ce3fae4a2e75a68fe98cb244034f804c366d5a3a3a56f4"
ENTRY = "50ef8c30a913953920f0b2fe2b88f83cf65c50c7dd1bde41d2f7d5512fae40d6"
PLAN = "b966a915276539802eb5c43a55f7af7f81112aa12b98c6e752e40b3fac5cae8d"
HOST = "71e467c1c806541ba38a260f9eba965cb1d67382818428bf369b1e94f4bf1185"
INPUTS = "8fc5f0cd4e9eed10914a1cbc927fdd717a1fb6b7005d8c5decc17ff1d266643a"
RELEASE = {
    "b1-final.zip": "8514f824feffd8bd776ee000051982ffea2de4a4bd43653041a18ba4e4103ac2",
    "host.py": "b5c2b077ad599010936c1986d4159cba63d6ba247cdab252c7a2942ed0fef085",
    "inputs.py": "02b0269df766f28fc022589b3616a8819f43789f312f007831a62767484bebca",
}


def sha(data: bytes) -> str:
    return sha256(data).hexdigest()


def check(path: Path, directory: bool = False) -> None:
    info = path.lstat()
    kind = stat.S_ISDIR(info.st_mode) if directory else (
        stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    if not kind or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("PATH")


def pinned(path: Path, pin: str) -> bytes:
    check(path.parent, True)
    check(path)
    data = path.read_bytes()
    if sha(data) != pin:
        raise ValueError("INPUT")
    return data


def once(data: bytes, old: str, new: str) -> bytes:
    if data.count(old.encode()) != 1:
        raise ValueError("ANCHOR")
    return data.replace(old.encode(), new.encode())


def capsule() -> tuple[bytes, str]:
    with ZipFile(BytesIO(pinned(ORIGINAL, OLD))) as source:
        files = {name: source.read(name) for name in source.namelist()}
    if sha(files.pop("custody.json")) != MANIFEST:
        raise ValueError("CUSTODY")
    files["final_job.py"] = once(files["final_job.py"], "    now = time.time()\n",
                                 "    now = timestamp(inputs.stamp(time.time()))\n")
    pins = {name: sha(data) for name, data in files.items()}
    files["custody.json"] = json.dumps(pins, sort_keys=True, separators=(",", ":")).encode()
    output = BytesIO()
    with ZipFile(output, "w") as bundle:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, (2026, 12, 13, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name == "online_capture.py" else 0o100644) << 16
            bundle.writestr(info, data)
    return output.getvalue(), sha(files["custody.json"])


def diagnostics(raw: bytes) -> bytes:
    """Emit a bounded module and line trace without paths, values or messages."""
    return once(raw, "    except (Exception, SystemExit):\n",
                """    except (Exception, SystemExit) as exc:
        names = {"entry", "adapter", "final_job", "final_policy", "final_scope",
                 "daily_watch", "daily_observe", "live_service_capture", "scope_cache",
                 "online_capture", "backup_protocol", "backup_runtime", "outer_recovery",
                 "pilot_capture_inputs", "scheduled_dispatch", "b1_cutover"}
        frame = exc.__traceback__
        locations = []
        while frame and len(locations) < 32:
            name = Path(frame.tb_frame.f_code.co_filename).stem
            if name in names:
                locations.append(name + ":" + str(frame.tb_lineno))
            frame = frame.tb_next
        print("B1_HOLD", *locations[-4:], file=sys.stderr, flush=True)
""")


def bundle() -> dict[str, bytes]:
    archive, manifest = capsule()
    adapter = pinned(TRANSITION / "adapter.py", ADAPTER)
    adapter = once(once(adapter, OLD, sha(archive)), MANIFEST, manifest)
    adapter = once(adapter, "SIZE = 343486", f"SIZE = {len(archive)}")
    adapter = diagnostics(adapter)
    entry = once(pinned(TRANSITION / "entry.py", ENTRY), "need(digest(source) == adapter)",
                 f'need(digest(source) == adapter == "{sha(adapter)}")')
    entry = diagnostics(entry)
    plan = once(pinned(TRANSITION / "unit_plan.py", PLAN), "c6c509b3d6ed48c09d772e48389a2667",
                "aed2373137714335a41a3be0d6c607c7")
    inputs = once(pinned(HERE.parent / "b1_field_inputs/inputs.py", INPUTS), MANIFEST, manifest)
    for previous, raw in ((ENTRY, entry), (ADAPTER, adapter)):
        plan = once(plan, previous, sha(raw))
        inputs = once(inputs, previous, sha(raw))
    host = once(pinned(HERE / "host.py", HOST),
                "566daff5d99bec83e5b685615ec627858e10a92be3c02d53e474faa5353de826", sha(plan))
    embedded = tuple(b64encode(zlib.compress(raw, 9)) for raw in (plan, adapter, entry, archive))
    host = once(host, "EMBEDDED = ()", "EMBEDDED = " + repr(embedded))
    result = {"b1-final.zip": archive, "host.py": host, "inputs.py": inputs}
    if {name: sha(raw) for name, raw in result.items()} != RELEASE:
        raise ValueError("RELEASE")
    scope = {"__name__": "offline_build"}
    exec(compile(host, "host.py", "exec"), scope)
    scope["unpack"]()
    compile(inputs, "inputs.py", "exec")
    return result


def verify(create: bool = False) -> None:
    data = bundle()
    check(BUILD, True)
    if create:
        OUT.parent.mkdir(exist_ok=True)
    check(OUT.parent, True)
    if create:
        OUT.mkdir()
        for name, raw in data.items():
            with (OUT / name).open("xb") as stream:
                stream.write(raw)
    check(OUT, True)
    if {path.name for path in OUT.iterdir()} != set(RELEASE):
        raise ValueError("MEMBERS")
    for name, pin in RELEASE.items():
        if pinned(OUT / name, pin) != data[name]:
            raise ValueError("READBACK")
        print(name, len(data[name]), pin)


if __name__ == "__main__":
    if sys.argv[1:] not in (["--create"], ["--check"]) or not (
            sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit(2)
    verify(sys.argv[1] == "--create")
