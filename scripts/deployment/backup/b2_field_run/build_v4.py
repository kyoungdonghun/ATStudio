"""Derive the separate WI035-v4 entry offline from the archived v3 entry and WI031."""
import io
from pathlib import Path
import stat
import sys
import types
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v3 import BUILD, DB, LAB, PHASES, edit, require, sha

OUT = BUILD / "WI-20261213-ATS-035/field_v4.py"
BASE = "b946e19ca6567c785b596a3ace35e6a09242e672d721c0f9c3616af747e3025f"


def protected_home():
    import errno
    home = Path("/root")
    info = home.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == info.st_gid == 0 and stat.S_IMODE(info.st_mode) == 0)
    require(all(not os.access(home, bit) for bit in (os.R_OK, os.W_OK, os.X_OK)))
    rows = [line.split(" - ", 1)[0].split()
            for line in Path("/proc/self/mountinfo").read_text().splitlines()]
    mounts = [row for row in rows if row[4] == "/root" or row[4].startswith("/root/")]
    require(len(mounts) == 1 and mounts[0][4] == "/root")
    require(len(set(mounts[0][5].split(",")) & {"ro", "rw"}) == 1)
    try:
        (home / ".ssh").lstat()
    except PermissionError as denied:
        require(denied.errno == errno.EACCES)
        return True
    raise ValueError("UNMASKED_HOME")


def underlying_home(base):
    home = base / "rootfs/root"
    info = home.lstat()
    need(o.directory(home) and info.st_dev == base.stat().st_dev and info.st_gid == 0
         and stat.S_IMODE(info.st_mode) == 0o755 and not home.is_mount() and not any(home.iterdir()))


def derive():
    import inspect
    original = OUT.with_name("field_v3.py").read_bytes()
    lab = (BUILD / "WI-20261213-ATS-031/lab.zip").read_bytes()
    require(sha(original) == BASE and sha(lab) == LAB)
    v3 = types.ModuleType("field_v3")
    exec(compile(original, "field_v3.py", "exec"), vars(v3))
    with zipfile.ZipFile(io.BytesIO(lab)) as archive:
        db, phases = archive.read(DB), archive.read(PHASES)
    db3, phases3 = v3.successor(DB, db), v3.successor(PHASES, phases)
    db_additions = [
        (b'require(not any(p.exists() or p.is_symlink() for p in map(',
         b'require(protected_home() and not any(p.exists() or p.is_symlink() for p in map('),
        (b'"/root/.ssh", "/run/docker.sock"', b'"/run/docker.sock"'),
        (b'if __name__ == "__main__":',
         inspect.getsource(protected_home).encode() + b'\n\nif __name__ == "__main__":'),
    ]
    db4 = edit(db3, db_additions)
    added = [
        (f'SCRIPT: ({len(db3)}, "{sha(db3)}")'.encode(), f'SCRIPT: ({len(db4)}, "{sha(db4)}")'.encode()),
        (b'class Role:', inspect.getsource(underlying_home).encode() + b'\n\nclass Role:'),
        (b'        tick()\n        self.started = True',
         b'        underlying_home(self.base)\n        tick()\n        self.started = True'),
    ]
    phases4 = edit(phases3, added)
    compile(db4, "db_smoke.py", "exec")
    compile(phases4, "phases.py", "exec")
    deltas = {**v3.DELTAS,
              DB: (sha(db), sha(db4), v3.DELTAS[DB][2] + db_additions),
              PHASES: (sha(phases), sha(phases4), v3.DELTAS[PHASES][2] + added)}
    program = edit(original, [
        (repr(v3.DELTAS).encode(), repr(deltas).encode()),
        (b'wi="WI035-v3"', b'wi="WI035-v4"'),
        (b'"<stdin>", "field_v3", "owner"', b'"<stdin>", "field_v4", "owner"'),
        (b'{"<stdin>", "field_v3"}', b'{"<stdin>", "field_v4"}'),
    ])
    compile(program, "field_v4.py", "exec")
    print("db_smoke.py", len(db4), sha(db4))
    print("phases.py", len(phases4), sha(phases4))
    return program


if __name__ == "__main__":
    result = derive()
    if sys.argv[1:] == ["--build"]:
        with OUT.open("xb") as fp:
            require(fp.write(result) == len(result))
    else:
        require(sys.argv[1:] == ["--check"])
    require(OUT.read_bytes() == result)
    print(OUT.name, len(result), sha(result))
