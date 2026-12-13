"""Emit the reviewed B1 service program on stdout, without an operator approval."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import sys
import zlib

HERE = Path(__file__).resolve().parent
TRANSITION = HERE.parent / "b1_transition"
ARCHIVE = HERE.parents[3] / "build/WI-20261212-ATS-045/b1-final.zip"


def pack() -> bytes:
    """Bind the four immutable inputs and the WI001 root correction."""
    plan = (TRANSITION / "unit_plan.py").read_bytes()
    if sha256(plan).hexdigest() != "b966a915276539802eb5c43a55f7af7f81112aa12b98c6e752e40b3fac5cae8d":
        raise ValueError("PLAN")
    source = (HERE / "host.py").read_bytes()
    items = (
        plan.replace(b'c6c509b3d6ed48c09d772e48389a2667',
                     b'aed2373137714335a41a3be0d6c607c7'),
        (TRANSITION / "adapter.py").read_bytes(),
        (TRANSITION / "entry.py").read_bytes(),
        ARCHIVE.read_bytes(),
    )
    embedded = tuple(b64encode(zlib.compress(raw, 9)) for raw in items)
    if source.count(b"EMBEDDED = ()") != 1:
        raise ValueError("SOURCE")
    result = source.replace(b"EMBEDDED = ()", b"EMBEDDED = " + repr(embedded).encode())
    scope = {"__name__": "offline_pack"}
    exec(compile(result, "host.py", "exec"), scope)
    scope["unpack"]()
    return result


if __name__ == "__main__":
    if len(sys.argv) != 1 or not sys.flags.isolated or not sys.flags.no_site:
        raise SystemExit(2)
    sys.stdout.buffer.write(pack())
