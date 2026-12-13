"""Derive the separate v6 app-only, read-only passwd mapping from the reviewed v5."""
import io
from pathlib import Path
import sys
import types
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_v3 import BUILD, DB, LAB, PHASES, edit, require, sha

HERE = Path(__file__).resolve().parent
OUT = BUILD / "WI-20261213-ATS-035/field_v6.py"
BASE = "c14619242240d986b91f4715cfcab4c76a2a707b5497dd73a481b8c45bbda93c"


def verify_account_mapping():
    import pwd
    passwd = Path("/etc/passwd")
    readonly(passwd)
    uid, gid = os.getuid(), os.getgid()
    require(uid == os.geteuid() == WORK.stat().st_uid and gid == os.getegid() == WORK.stat().st_gid
            and 61184 <= uid <= 65519 and 61184 <= gid <= 65519)
    record = pwd.getpwuid(uid)
    require(re.fullmatch("atsa[a-f0-9]{8}", record.pw_name)
            and (record.pw_uid, record.pw_gid) == (uid, gid))
    expected = "root:x:0:0:root:/root:/bin/false\n" + (
        f"{record.pw_name}:!:{uid}:{gid}:offline:/work:/usr/sbin/nologin\n")
    require(passwd.read_bytes() == expected.encode("ascii"))
    identity_probe()
    require(JAVA["identity"] == 1)


def derive():
    import inspect
    original = OUT.with_name("field_v5.py").read_bytes()
    lab = (BUILD / "WI-20261213-ATS-031/lab.zip").read_bytes()
    require(sha(original) == BASE and sha(lab) == LAB)
    v5 = types.ModuleType("field_v5")
    exec(compile(original, "field_v5.py", "exec"), vars(v5))
    with zipfile.ZipFile(io.BytesIO(lab)) as archive:
        db, phases = archive.read(DB), archive.read(PHASES)
    db5, phases5 = v5.successor(DB, db), v5.successor(PHASES, phases)
    db_additions = [
        (b'        identity_probe()\n        boot(', b'        verify_account_mapping()\n        boot('),
        (b'if __name__ == "__main__":',
         inspect.getsource(verify_account_mapping).encode() + b'\n\nif __name__ == "__main__":'),
    ]
    db6 = edit(db5, db_additions)
    added = [
        (f'SCRIPT: ({len(db5)}, "{sha(db5)}")'.encode(), f'SCRIPT: ({len(db6)}, "{sha(db6)}")'.encode()),
        (b'        ro["FixtureSockets.class"] = "/opt/lab/FixtureSockets.class"',
         b'        ro["FixtureSockets.class"] = "/opt/lab/FixtureSockets.class"\n'
         b'        ro["app-passwd"] = "/etc/passwd"'),
        (b'def populate(host, packages):', (HERE / "account_v6.py").read_bytes() + b'\n\ndef populate(host, packages):'),
        (b'    (root / "usr/bin/java").symlink_to(EXES[2])',
         b'    (root / "usr/bin/java").symlink_to(EXES[2])\n'
         b'    host.passwd_pin = o.write_new(base / "app-passwd", ROOT_RECORD, 0o600)'),
        (b'                self.assign(pid)', b'                if self.role == "app":\n'
         b'                    assign_account(self, pid, peer)\n                self.assign(pid)'),
        (b'        self.pid, self.net = pid, net', b'        self.pid, self.net = pid, net\n'
         b'        verify_view(self, pid)'),
    ]
    phases6 = edit(phases5, added)
    compile(db6, "db_smoke.py", "exec")
    compile(phases6, "phases.py", "exec")
    deltas = {**v5.DELTAS,
              DB: (sha(db), sha(db6), v5.DELTAS[DB][2] + db_additions),
              PHASES: (sha(phases), sha(phases6), v5.DELTAS[PHASES][2] + added)}
    program = edit(original, [
        (repr(v5.DELTAS).encode(), repr(deltas).encode()),
        (b'wi="WI035-v5"', b'wi="WI035-v6"'),
        (b'"<stdin>", "field_v5", "owner"', b'"<stdin>", "field_v6", "owner"'),
        (b'{"<stdin>", "field_v5"}', b'{"<stdin>", "field_v6"}'),
    ])
    compile(program, "field_v6.py", "exec")
    print("db_smoke.py", len(db6), sha(db6))
    print("phases.py", len(phases6), sha(phases6))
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
