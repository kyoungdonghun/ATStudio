"""Start only pinned, already-staged full restore units under the host watchdog."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_driver

if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1]!="run": raise SystemExit("expected run TRIAL")
    native_driver.run(sys.argv[2],full=True)
