"""Build or verify local stdin artifacts. Never opens a remote connection."""
import base64
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SOURCE = ROOT / "build/WI-20261212-ATS-047/03"
OUT = ROOT / "build/WI-20261213-ATS-006"
sys.path.insert(0, str(HERE))
import stage


def inputs():
    files = {}
    for name in stage.PINS:
        source = SOURCE / name
        stage.require(source.resolve(strict=True) == source and source.stat().st_nlink == 1
                      and source.stat().st_size == stage.PINS[name][0])
        files[name] = source.read_bytes()
        stage.check(name, files[name])
    return files


def render(mode):
    stage.require(mode in ("observe", "stage"))
    payload = {name: base64.b64encode(data).decode("ascii") for name, data in inputs().items()
               if mode == "stage" or name == stage.PROBE}
    text = (HERE / "stage.py").read_text(encoding="ascii")
    stage.require(text.count('MODE = "UNBUILT"') == text.count("PAYLOAD = {}") == 1)
    text = text.replace('MODE = "UNBUILT"', f'MODE = "{mode}"')
    text = text.replace("PAYLOAD = {}", "PAYLOAD = " + repr(payload))
    compile(text, "<stdin>", "exec")
    return text.encode("ascii")


def main():
    stage.require(sys.argv[1:] in (["--build"], ["--check"]) and OUT.resolve() == OUT
                  and OUT.is_dir() and sys.flags.isolated and sys.dont_write_bytecode)
    for mode in ("observe", "stage"):
        data = render(mode)
        path = OUT / (mode + ".stdin")
        if sys.argv[1] == "--build":
            with path.open("xb") as handle:
                stage.require(handle.write(data) == len(data))
        stage.require(path.resolve() == path and path.stat().st_nlink == 1
                      and path.stat().st_size == len(data) and path.read_bytes() == data)
        print(mode, len(data), hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("FIELD_BUILD_HOLD")
        raise SystemExit(2)
