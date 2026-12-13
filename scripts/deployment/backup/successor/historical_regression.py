"""Standalone diagnostic for the pinned December 4 package and four legacy tests."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


BACKUP = Path(__file__).resolve().parents[1]
REV = "0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81"
ORIGINAL = "d234459eea7e0eef5ab26bd10a0bf493baa7e1c920190a240c553e9365712237"


def main():
    sys.path[:0] = [str(BACKUP / "daily_native"), str(BACKUP)]
    import manage
    import release_bundle

    current = sha256(manage.package()).hexdigest()
    print("checkout", current, flush=True)
    if release_bundle.OLD_PACKAGE != ORIGINAL:
        raise RuntimeError("HISTORICAL_PIN_CHANGED")
    if current != ORIGINAL:
        try:
            release_bundle.package("candidate", b"{}")
        except ValueError as exc:
            if str(exc) != "ORIGINAL_BUNDLE_OR_ROLE":
                raise
            print("checkout rejected by original guard", flush=True)
        else:
            raise RuntimeError("UNEXPECTED_CHECKOUT_ACCEPTANCE")

    # Only this one versioned Python input goes to the temporary directory. All
    # other package inputs are unchanged. No package or private state is saved.
    with TemporaryDirectory(prefix="ats-wi021-history-") as folder:
        runtime = Path(folder) / "backup_runtime.py"
        raw = subprocess.run(["git", "show", REV + ":scripts/deployment/backup/backup_runtime.py"],
                             cwd=BACKUP, check=True, stdout=subprocess.PIPE, timeout=15).stdout
        runtime.write_bytes(raw)

        class HistoricalInputs:
            def __truediv__(self, name):
                return runtime if name == runtime.name else BACKUP / name

        with patch.object(manage, "BACKUP", HistoricalInputs()):
            frozen = sha256(manage.package()).hexdigest()
            print("historical input", sha256(raw).hexdigest(), "package", frozen, flush=True)
            if frozen != ORIGINAL:
                raise RuntimeError("ADDITIONAL_PACKAGE_DRIFT")
            sys.path.insert(0, folder)
            import backup_runtime
            import test_daily_release_rebind
            if Path(backup_runtime.__file__).resolve() != runtime.resolve():
                raise RuntimeError("WRONG_RUNTIME_IMPORT")
            suite = unittest.defaultTestLoader.loadTestsFromModule(test_daily_release_rebind)
            if suite.countTestCases() != 4 or not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
                raise RuntimeError("HISTORICAL_REGRESSION")
    if Path(folder).exists() or sha256(manage.package()).hexdigest() != current:
        raise RuntimeError("CLEANUP_OR_CHECKOUT_CHANGED")
    print("temporary input removed, checkout digest unchanged")


if __name__ == "__main__":
    main()
