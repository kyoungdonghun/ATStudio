"""Build the separate WI035 successor offline. Never change archived scripts or lab.zip."""
import hashlib
import io
from pathlib import Path
import sys
import zipfile


HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build"
OUT = BUILD / "WI-20261213-ATS-035/field_v2.py"
HOST = "scripts/deployment/backup/b2_field_host/"
LAB = "c60d7ecd68b6af7cf15be2212bc562974033c1a218c73ec462ffc20e5c432332"
BASE = "c6726ce8851c08e985d80e364d18d05f041b5bf281e45e2bdad1345f200ac88e"
PINS = {"owner.py": "f216cb7378c52a18aa145d6dbfa930289555b73c8194c4c9684abb889861c1d8",
        "phases.py": "a94d7a3d6182c6effe5bc8c59b771049db1ae37f064a0c904bc246262582e290"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok):
    if not ok:
        raise ValueError("HOLD")


def successor(name, data):
    if name not in DELTAS:
        return data
    old, new, changes = DELTAS[name]
    require(sha(data) == old)
    for source, target in changes:
        require(data.count(source) == 1)
        data = data.replace(source, target)
    require(sha(data) == new)
    return data


def failure(error):
    # Preserve nested cleanup errors without exception text, file paths or subprocess output.
    chain, seen = [], set()
    while error is not None and id(error) not in seen and len(chain) < 8:
        seen.add(id(error))
        frame, marks = error.__traceback__, []
        while frame is not None:
            stem = Path(frame.tb_frame.f_code.co_filename).stem
            if stem in {"<stdin>", "field_v2", "owner", "phases", "envelope", "workspace",
                        "control", "native_ops", "evening_host_check", "seal"}:
                name = "entry" if stem in {"<stdin>", "field_v2"} else stem
                role = ""
                if stem in {"owner", "phases"}:
                    local = frame.tb_frame.f_locals
                    unit = local.get("unit", local.get("self"))
                    candidate = getattr(unit, "role", None)
                    if candidate in ("db", "app"):
                        role = "-" + candidate
                marks.append(name + role + "-" + str(frame.tb_lineno))
            frame = frame.tb_next
        kind = type(error).__name__
        code = getattr(error, "errno", None) if isinstance(error, OSError) else getattr(error, "returncode", None)
        chain.append((kind[:32] if kind.isidentifier() else "Exception")
                     + ("-" + str(code) if type(code) is int and abs(code) < 100000 else "")
                     + "_" + "_".join(marks[-9:]))
        error = error.__cause__ or error.__context__
    return "<-".join(chain)


def derive():
    import inspect
    lab = (BUILD / "WI-20261213-ATS-031/lab.zip").read_bytes()
    base = (HERE / "field.py").read_bytes()
    require(sha(lab) == LAB and sha(base) == BASE)
    extra = (HERE / "host_v2.py").read_bytes()
    edits = {
        "owner.py": [
            (b"self.user = self.process(pid)", b"self.user = ready_process(self, pid, True, limit)"),
            (b'if self.user and f["SubState"] == "running":\n                return True',
             b'if self.user and f["SubState"] == "running":\n'
             b'                main_pid = int(fields(self.worker, "MainPID")["MainPID"])\n'
             b'                need(ready_process(self, main_pid, False, limit) == self.user)\n'
             b'                return True'),
            (b'        command("systemctl", "stop", name, timeout=25)',
             b'        if name == self.worker:\n            stop_worker(self, 25)\n'
             b'        else:\n            command("systemctl", "stop", name, timeout=25)'),
            (b"def supervise_files():", extra + b"\n\ndef supervise_files():"),
        ],
        "phases.py": [
            (b"self.user = self.process(pid)", b"self.user = o.ready_process(self, pid, True, until)"),
            (b'if self.user and f["SubState"] == "running":\n                self.running()',
             b'if self.user and f["SubState"] == "running":\n'
             b'                main_pid = int(o.fields(self.worker, "MainPID")["MainPID"])\n'
             b'                need(o.ready_process(self, main_pid, False, until) == self.user)\n'
             b'                self.running()'),
            (b'            o.command("systemctl", "stop", self.worker, timeout=27)',
             b'            o.stop_worker(self, 27)'),
        ],
    }
    deltas = {}
    with zipfile.ZipFile(io.BytesIO(lab)) as archive:
        for name, changes in edits.items():
            original = archive.read(HOST + name)
            require(sha(original) == PINS[name])
            data = original
            for source, target in changes:
                require(data.count(source) == 1)
                data = data.replace(source, target)
            compile(data, name, "exec")
            deltas[HOST + name] = (PINS[name], sha(data), changes)
            print(name, sha(data))
    program = base.decode()
    prefix = ("DELTAS = " + repr(deltas) + "\n\n\n" + inspect.getsource(successor)
              + "\n\n" + inspect.getsource(failure) + "\n\n")
    program = program[:program.index("def failure(")] + prefix + program[program.index("def attempt("):]
    replacements = [
        ("scratch.put(scratch.tree / name, archive.read(info))",
         "scratch.put(scratch.tree / name, successor(name, archive.read(info)))"),
        ("            check_after(phases, original, status)",
         '            status["reset_failed"] = list(phases.o.RESETS)\n'
         '            check_after(phases, original, status)'),
        ('wi="WI035"', 'wi="WI035-v2"'),
        ('len(data) <= 2048', 'len(data) <= 3584'),
        ('os.read(read_fd, 2049)', 'os.read(read_fd, 3585)'),
    ]
    for source, target in replacements:
        require(program.count(source) == 1)
        program = program.replace(source, target)
    compile(program, "field_v2.py", "exec")
    return program.encode()


if __name__ == "__main__":
    data = derive()
    if sys.argv[1:] == ["--build"]:
        with OUT.open("xb") as output:
            require(output.write(data) == len(data))
    else:
        require(sys.argv[1:] == ["--check"])
    require(OUT.read_bytes() == data)
    print(OUT.name, len(data), sha(data))
