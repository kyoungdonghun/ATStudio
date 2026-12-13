"""Repeat the file-only algorithm against the sealed bytes on Windows."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import roundtrip as trial
from seal import require, sha

BUILD = HERE.parents[3] / "build"
RESTIC = BUILD / "WI-20261204-ATS-002-tools/restic_0.19.1_windows_amd64.exe"
OUT = BUILD / "WI-20261213-ATS-007"


def main():
    require(sys.platform == "win32" and sys.flags.isolated and sys.flags.no_site
            and sys.dont_write_bytecode and not sys.flags.optimize and len(sys.argv) == 1)
    require(OUT.resolve(strict=True) == OUT and RESTIC.resolve(strict=True) == RESTIC)
    require(sha(RESTIC) == "b0dd1fd21eea5d8fe1325f55f7118213c21f36de8a261e04c0624a5ab9fd7830")
    run = subprocess.run
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp).resolve()
        require(work.parent == OUT)

        def windows_run(argv, **kwargs):
            require(argv[0] == RESTIC)
            kwargs["env"].update(SystemRoot=os.environ["SystemRoot"], TEMP=tmp, TMP=tmp,
                                 TMPDIR=tmp, USERPROFILE=tmp, LOCALAPPDATA=tmp, APPDATA=tmp)
            return run(argv, **kwargs)

        with (patch.object(trial, "WORK", work), patch.object(trial, "RESTIC", RESTIC),
              patch.object(trial, "INPUT", OUT / "synthetic.zip"),
              patch.object(subprocess, "run", windows_run)):
            trial.exercise()
    require(not work.exists())
    print("WINDOWS_SYNTHETIC_FILES_VERIFIED_9")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("HOLD", type(exc).__name__)
        raise SystemExit(2)
