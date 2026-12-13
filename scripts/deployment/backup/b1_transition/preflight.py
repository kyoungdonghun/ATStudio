"""Read only. Check a fixed local release chain without importing its jobs."""
import ast
import io
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
sys.path.insert(0, str(HERE))
import adapter


def bridge(raw, expected):
    adapter.need(adapter.digest(raw) == expected)
    with zipfile.ZipFile(io.BytesIO(raw)) as source:
        adapter.need(source.namelist().count("b1_cutover.py") == 1)
        tree = ast.parse(source.read("b1_cutover.py"))
    methods = ("_claim", "original", "approved", "inventory")
    selected = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in methods]
    adapter.need(tuple(node.name for node in selected) == methods)
    return [ast.dump(node) for node in selected]


def check():
    b1 = adapter.regular(BUILD / "WI-20261212-ATS-045/b1-final.zip", adapter.SIZE)
    contents = adapter.members(b1)
    old = adapter.regular(BUILD / "WI-20261212-ATS-036/b2-daily.zip", 385271)
    current = adapter.regular(BUILD / "WI-20261212-ATS-047/03/b2-daily.zip", 387216)
    adapter.need(bridge(old, "4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4")
                 == bridge(b1, adapter.ZIP_SHA)
                 == bridge(current, "a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a"))
    return len(contents)


if __name__ == "__main__":
    try:
        adapter.need(len(sys.argv) == 1 and sys.flags.isolated and sys.flags.no_site
                     and sys.dont_write_bytecode and not sys.flags.optimize)
        print("OFFLINE_ARCHIVES_MATCH", check(), "MEMBERS", "NATIVE_HOLD")
    except Exception:
        print("HOLD")
        raise SystemExit(2)
