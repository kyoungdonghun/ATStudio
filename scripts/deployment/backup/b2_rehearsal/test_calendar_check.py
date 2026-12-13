"""WI033. Use the local WI031 bytes and disposable PC fixtures only."""
from contextlib import closing
from copy import deepcopy
from datetime import date, datetime, timedelta
from hashlib import sha256
import hmac
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import calendar_check as check


FIRST = "2026-12-29"


class CalendarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = check.preview(FIRST)

    def test_seven_days_and_shift(self) -> None:
        for first in ("2026-12-13", FIRST, "2028-02-26"):
            report = check.preview(first)
            days = [str(date.fromisoformat(first) + timedelta(days=i)) for i in range(7)]
            policy = "ats-pilot-" + first.replace("-", "")
            self.assertEqual(report["policy_id"], policy)
            self.assertEqual(report["archive_sha256"], check.ZIP_SHA)
            self.assertEqual(report["tables"], 52)
            self.assertEqual(report["limits"]["dump_bytes"], 16 * 2**20)
            self.assertFalse(report["armed"] or report["installed"] or report["runnable_timer"])
            self.assertFalse(report["pc_enrollment_created"] or report["historical_pc_direct_use"])
            self.assertTrue(report["requires_new_pc_adapter"])
            self.assertNotIn("atstudio-daily-backup.service", str(report))
            self.assertNotIn("ats-pilot-20261205", str(report))
            timer = report["timer_draft"]
            self.assertEqual(report["synthetic_unit_sha256"][check.TIMER], sha256(timer.encode()).hexdigest())
            self.assertIn("Unit=atstudio-b2-daily-backup.service\nPersistent=false", timer)
            self.assertIn(check.ARM, timer)
            self.assertNotIn("[Install]", timer)
            self.assertEqual(timer.count("OnCalendar="), 7)
            self.assertEqual(report["windows_draft"]["start"], first + "T03:35:00+09:00")
            self.assertEqual(report["probe"], f"ATSMON2 {policy}\n")
            self.assertEqual([r["day"] for r in report["dates"]], days)
            self.assertEqual(len({r["run_id"] for r in report["dates"]}), 7)
            self.assertEqual(len(report["proxy"]), 8)
            for i, name in enumerate(["probe", *(d + ".json" for d in days)]):
                link = report["proxy"][i]
                self.assertEqual(link["route"], f"/.well-known/atstudio-backup-pilot/{policy}/{name}")
                self.assertEqual(link["alias"], f"{check.SPOOL}/{policy}/{name}")
                self.assertIn(f"alias {link['alias']};", report["nginx_draft"])
                if i:
                    day = days[i - 1]
                    row = report["dates"][i - 1]
                    self.assertIn(f"OnCalendar={day} 03:00:00 Asia/Seoul", timer)
                    self.assertEqual((row["sequence"], row["receipt"]), (i, name))
                    self.assertEqual(row["start"], day + "T03:00:00+09:00")
                    self.assertEqual([row[k] for k in ("witness_from", "witness_before", "start_before",
                                                      "dispatch_before", "publish_by", "check_from")],
                                     ["02:51", "03:00", "03:01", "03:29", "03:30", "03:35"])

    def test_no_defaults_or_old_calendar(self) -> None:
        for first in ("20261213", "2026-12-05", "2026-12-12", "2027-02-29", "9999-12-26", ""):
            with self.subTest(first=first), self.assertRaises(ValueError):
                check.preview(first)
        result = self.cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("--first", result.stderr)

    def test_tampering_or_missing_inputs(self) -> None:
        raw = check._capsule(check.ARCHIVE)
        with TemporaryDirectory() as temp:
            path = Path(temp) / "bad.zip"
            with self.assertRaisesRegex(ValueError, "MISSING_WI031"):
                check._capsule(path)
            path.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
            with patch.object(check, "ZipFile", side_effect=AssertionError), self.assertRaisesRegex(
                    ValueError, "WI031_ARCHIVE"):
                check._capsule(path)
            with patch.object(check, "CUSTODY_SHA", "0" * 64), self.assertRaisesRegex(
                    ValueError, "WI031_CUSTODY"):
                check._capsule(check.ARCHIVE)
        self.assertFalse(Path(temp).exists())

    def test_regeneration_rejects_stale_or_edited_preview(self) -> None:
        check.verify(self.report, FIRST)
        with self.assertRaisesRegex(ValueError, "PREVIEW_DRIFT"):
            check.verify(self.report, "2026-12-30")
        for path, changed in [
            (("armed",), 0), (("archive_sha256",), "f" * 64), (("schema_sha256",), "e" * 64),
            (("tables",), 51), (("limits", "dump_bytes"), 64 * 2**20),
            (("dates", 2, "day"), "2026-12-13"), (("dates", 0, "sequence"), True),
            (("dates", 6, "check_from"), "03:34"), (("windows_draft", "enabled"), True),
            (("timer_draft",), self.report["timer_draft"].replace(check.WORKER, "atstudio-daily-backup.service")),
            (("proxy", 0, "alias"), "/other/probe"), (("probe",), "ATSMON1\n"),
        ]:
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "PREVIEW_DRIFT"):
                edited = deepcopy(self.report)
                item = edited
                for key in path[:-1]:
                    item = item[key]
                item[path[-1]] = changed
                check._compare(edited, self.report)

    def test_isolated_imports_and_cleanup(self) -> None:
        names = ("plan", "daily_receipt", "daily_windows", "b2_units", "online_capture")
        sentinels = {name: object() for name in names}
        original_path = list(sys.path)
        with TemporaryDirectory() as temp, patch.dict(sys.modules, sentinels), patch.dict(
                os.environ, {key: temp for key in ("TMP", "TEMP", "TMPDIR")}):
            self.assertEqual(check.preview(FIRST), self.report)
            self.assertEqual(list(Path(temp).iterdir()), [])
            self.assertEqual(sys.path, original_path)
            for name in names:
                self.assertIs(sys.modules[name], sentinels[name])
        self.assertFalse(Path(temp).exists())

    def test_proxy_rejects_stale_alias_or_relaxed_access(self) -> None:
        policy = self.report["policy_id"]
        routes = [item["route"] for item in self.report["proxy"]]
        names = [route.split("/")[-1] for route in routes]
        for old, new in (("deny all;", "allow all;"), (policy + ".passwd", "http.passwd"),
                         (policy + "/probe;", "ats-pilot-20261205/probe;")):
            draft = self.report["nginx_draft"].replace(old, new, 1)
            with self.subTest(old=old), self.assertRaisesRegex(ValueError, "PROXY_BINDING"):
                check._proxy(dict(routes=routes, nginx_draft=draft), policy, names)

    def cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-I", "-S", "-B", str(check.SCRIPT), *args],
                              capture_output=True, text=True, timeout=15)

    def test_cli_local_comparison(self) -> None:
        with TemporaryDirectory() as temp:
            path = Path(temp) / "preview.json"
            args = ("--first", FIRST, "--check", str(path))
            good = json.dumps(self.report)
            path.write_text(good, encoding="ascii")
            result = self.cli(*args)
            self.assertEqual((result.returncode, result.stdout.strip()), (0, "SYNTHETIC_CALENDAR_MATCH"))
            path.unlink()
            for raw in (None, "{}", '{"armed":true,' + good[1:], "x" * (check.MAX_PREVIEW + 1)):
                if raw is not None:
                    path.write_text(raw, encoding="ascii")
                result = self.cli(*args)
                self.assertEqual((result.returncode, result.stdout, result.stderr.strip()),
                                 (2, "", "CALENDAR_HOLD"))
        self.assertFalse(Path(temp).exists())

    def test_packaged_receipts_and_actual_pc_poller(self) -> None:
        child = subprocess.run([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), "--pc"],
                               capture_output=True, text=True, timeout=15)
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertEqual(child.stdout.strip(), "SEVEN_SYNTHETIC_PC_DATES")


def _pc_test() -> None:
    """No live enrollment, HTTP or mail. Exercise the original poller with a local adapter."""
    def block(event: str, _args: tuple) -> None:
        if event.startswith(("socket.", "subprocess.", "os.system")):
            raise AssertionError(event)

    sys.addaudithook(block)
    report = check._child(date.fromisoformat(FIRST))
    import b2_receipt as publisher
    import daily_receipt as receipt
    import daily_windows as pc
    import test_daily_windows as fixture

    t = unittest.TestCase()
    t.assertEqual(pc.POLICY, "ats-pilot-20261205")
    t.assertNotEqual(pc.POLICY, report["policy_id"])
    pc.POLICY = receipt.POLICY = report["policy_id"]
    pc.DAYS = receipt.DAYS = tuple(date.fromisoformat(row["day"]) for row in report["dates"])
    pc.PREFIX = report["proxy"][0]["route"].removesuffix("probe")
    receipt.FIRST = pc.DAYS[0]
    probe = report["probe"].encode()

    class Adapter(fixture.Reader):
        def get(self, name: str) -> tuple[int, bytes]:
            t.assertIn(pc.PREFIX + name, [route["route"] for route in report["proxy"]])
            response = super().get(name)
            if name != "probe":
                return response
            if response == (200, f"ATSMON2 {pc.POLICY}\n".encode()):
                return 200, b"ATSMON1\n"
            return 0, b""

    for bad in (fixture.Reader({"probe": (200, probe)}),
                Adapter({"probe": (200, b"ATSMON2 ats-pilot-20261205\n")}),
                Adapter({"probe": (200, b"ATSMON1\n")})):
        with closing(sqlite3.connect(":memory:")) as db:
            start = datetime.fromisoformat(report["windows_draft"]["start"]).timestamp()
            results = pc.poll(db, bad, fixture.KEY, start, lambda *_: None)
            t.assertEqual(results, [(FIRST, "TRANSPORT_UNKNOWN")])
            t.assertEqual(bad.calls, ["probe"])
    reader = Adapter({"probe": (200, probe)})
    seen = set()
    with closing(sqlite3.connect(":memory:")) as db:
        for row, day in zip(report["dates"], pc.DAYS, strict=True):
            t.assertEqual(receipt.run_id(day), row["run_id"])
            due = datetime.fromisoformat(row["day"] + "T" + row["check_from"] + ":00+09:00").timestamp()
            # Reuse only synthetic state from the old fixture, before its signing step.
            with patch.object(fixture, "daily_packet", lambda **fields: fields):
                fields = fixture.fixture(day)
            state = fields["state"]
            start, _ = receipt.window(day)
            record = dict(state_sha256=fields["attached"]["state_sha256"],
                          config_sha256=fields["claim"]["config_sha256"])
            payload = publisher._payload(
                dict(repository_id="a" * 64), dict(policy_id=pc.POLICY), row["sequence"],
                row["run_id"], start, fields["exported_at"], record, state, seen, start)
            seen.add(state["snapshot_id"])
            mac = hmac.digest(fixture.KEY, publisher.encoded(payload), "sha256").hex()
            reader.answers[row["receipt"]] = (200, publisher.encoded(dict(payload=payload, mac=mac)))
            t.assertEqual(pc.poll(db, reader, fixture.KEY, due - 1, t.fail), [])
            t.assertEqual(pc.poll(db, reader, fixture.KEY, due, t.fail), [(str(day), "VERIFIED")])
            t.assertEqual(reader.calls[-2:], ["probe", row["receipt"]])
            t.assertEqual(pc.finished(db), day == pc.DAYS[-1])
        t.assertEqual(db.execute("SELECT COUNT(*) FROM receipts").fetchone(), (7,))
    with t.assertRaises(sqlite3.ProgrammingError):
        db.execute("SELECT 1")
    print("SEVEN_SYNTHETIC_PC_DATES")


if __name__ == "__main__":
    if sys.argv[1:] == ["--pc"]:
        _pc_test()
    else:
        unittest.main()
