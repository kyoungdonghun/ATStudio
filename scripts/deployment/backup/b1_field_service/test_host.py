"""Windows-safe owner checks with all native commands and network blocked."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[3] / "build/WI-20261213-ATS-036"
sys.path.insert(0, str(HERE))
import pack

PROGRAM = pack.pack()
HOST = types.ModuleType("packed_host")
exec(compile(PROGRAM, "owner", "exec"), vars(HOST))
h = HOST
h.p, h.a, h.e, h.owners, h.archive = h.unpack()
OBSERVED = h.observed
p = h.p
REVIEW = "1" * 64
PIN = "2" * 64


class TestOwner(unittest.TestCase):
    def substitute(self, target: object, name: str, **attrs: object) -> Mock:
        ctx = patch.object(target, name, **attrs)
        self.addCleanup(ctx.stop)
        return ctx.start()

    def setUp(self) -> None:
        for item, method in ((h.socket, "getaddrinfo"), (h.socket, "socket"),
                             (h.subprocess, "Popen")):
            self.substitute(item, method, side_effect=AssertionError("NATIVE"))
        self.now = self.substitute(h, "datetime")
        self.now.now.return_value.hour = 12
        self.now.now.return_value.minute = 0
        self.source = p.Source(121, 232, p.APPROVED_ROOT + "/state_dir",
                               p.APPROVED_ROOT + "/mailbox", p.LOCK,
                               ("127.0.0.53",), ("192.0.2.5",),
                               ("/etc/one", "/etc/two", "/etc/three"))
        self.binding = p.Binding(h.PYTHON, "3" * 64, p.ADAPTER, p.ENTRY)
        self.units = p.render(self.source, self.binding)
        self.report = dict(review_sha256=REVIEW, python_sha256=h.PYTHON,
                           dependencies_sha256=self.binding.dependencies,
                           unit_sha256=h.digest(self.units[p.WORKER]),
                           cache_unit_sha256=h.digest(self.units[p.CACHE]))
        self.observed = self.substitute(
            h, "observed", return_value=(self.source, self.binding, self.units, self.report, {}))

    def test_reproducible_and_closed(self) -> None:
        self.assertEqual(PROGRAM, pack.pack())
        self.assertEqual(len(h.archive), 22)
        self.assertEqual(h.digest(h.owners["entry.py"]), p.ENTRY)
        self.assertEqual(h.digest(h.owners["adapter.py"]), p.ADAPTER)
        self.assertTrue(p.APPROVED_ROOT.endswith("/aed2373137714335a41a3be0d6c607c7"))
        old = "/var/lib/atstudio-online-trial/c6c509b3d6ed48c09d772e48389a2667"
        for field in ("mailbox", "state"):
            with self.assertRaises(ValueError):
                p.render(replace(self.source, **{field: getattr(self.source, field).replace(
                    p.APPROVED_ROOT, old)}), self.binding)
        for i in range(4):
            bad = list(h.EMBEDDED)
            bad[i] = b"aGVsbG8="
            with patch.object(h, "EMBEDDED", tuple(bad)), self.assertRaises(h.zlib.error):
                h.unpack()

    def test_no_implicit_action(self) -> None:
        for args in ([], ["provision"], ["start", REVIEW], ["start", REVIEW, "0" * 64],
                     ["probe", REVIEW], ["seal", PIN], ["restart"], ["cleanup"]):
            with self.subTest(action=args), self.assertRaises((h.Hold, ValueError)):
                h.run(args)
        self.observed.assert_not_called()

    def test_probe_and_occupied(self) -> None:
        self.substitute(h, "absence", return_value=True)
        self.substitute(h, "properties", return_value=dict(
            LoadState="not-found", ActiveState="inactive", DropInPaths="", TriggeredBy=""))
        with patch.object(h, "create", side_effect=AssertionError("WRITE")):
            self.assertEqual(h.run(["probe"]), dict(status="REVIEW_REQUIRED", **self.report))
            with patch.object(h, "absence", return_value=False), self.assertRaises(h.Hold):
                h.run(["probe"])

    def test_quiet_period_blocks_before_contact(self) -> None:
        self.now.now.return_value.hour = 2
        for args in (["provision", REVIEW], ["start", REVIEW, PIN]):
            with self.assertRaises(h.Hold):
                h.run(args)
        self.observed.assert_not_called()

    def test_provision_requires_review_before_writes(self) -> None:
        self.substitute(h, "fresh")
        new = self.substitute(h, "new_dir")
        write = self.substitute(h, "create")
        cmd = self.substitute(h, "command")
        self.substitute(h, "check_code")
        self.substitute(h, "check_units")
        self.substitute(h, "absence", return_value=True)
        with self.assertRaises(h.Hold):
            h.run(["provision", PIN])
        new.assert_not_called()
        self.assertEqual(h.run(["provision", REVIEW])["status"], "STAGED_INACTIVE")
        self.assertEqual(cmd.call_count, 2)
        self.assertEqual(cmd.call_args_list[0].args[1], "verify")
        self.assertEqual(cmd.call_args_list[1].args, (h.CTL, "daemon-reload"))
        self.assertEqual(write.call_count, 26)

    def test_partial_stage_does_not_activate(self) -> None:
        self.substitute(h, "fresh")
        self.substitute(h, "new_dir")
        self.substitute(h, "absence", return_value=True)
        self.substitute(h, "create", side_effect=FileExistsError())
        cmd = self.substitute(h, "command")
        with self.assertRaises(FileExistsError):
            h.run(["provision", REVIEW])
        cmd.assert_not_called()

    def test_vendor_digest_requires_reviewed_distribution(self) -> None:
        data = b"content"
        md5 = hashlib.md5(data, usedforsecurity=False).hexdigest()
        def read(path: Path, limit: int) -> bytes:
            if path.suffix == ".md5sums":
                name = path.stem.removeprefix("python3-")
                rel = "six.py" if name == "six" else name + "/__init__.py"
                return (md5 + "  usr/lib/python3/dist-packages/" + rel).encode()
            return data

        self.substitute(h.e, "read", side_effect=read)
        files, digest = h.vendor()
        self.assertEqual(len(files), len(h.PACKAGES))
        self.assertEqual(digest, h.digest(h.encode(files)))
        data = b"replacement"
        with self.assertRaisesRegex(h.Hold, "VENDOR_DISTRIBUTION"):
            h.vendor()

    def test_current_source_and_egress_binding(self) -> None:
        py = b"pinned-python"
        cfg = dict(target_host="synthetic", lock_file=p.LOCK, state_dir=self.source.state,
                   password_file="/etc/two", aws_credentials_file="/etc/one",
                   mysql_defaults_file="/etc/three",
                   online=dict(machine_sha256=h.digest(b"host"), boot_sha256=h.digest(b"host"),
                               bridge_dir=self.source.mailbox),
                   recovery_gate=dict(python_sha256=h.digest(py), systemctl_sha256=h.digest(py)))
        original = h.encode(cfg)
        baseline = dict(app=dict(unit="atstudio.service", pid=121, invocation_id="abc"),
                        db=dict(unit="atstudio-db.service", pid=232, invocation_id="def"))
        daily = b"IPAddressAllow=127.0.0.53/32 192.0.2.5/32\n"
        data = {"capture.entered": h.encode(dict(run="d00f37964a464153aa98007f067dc009",
                                                config_sha256=h.digest(original))),
                "online-v2.json": original, h.DAILY: daily,
                "source-baseline.json": h.encode(dict(services=baseline)),
                "unit-pins.json": h.encode({h.DAILY: h.digest(daily)})}

        def props(name: str, *keys: str) -> dict:
            if name == h.DAILY:
                return dict(ActiveState="inactive", DropInPaths="", NeedDaemonReload="no")
            item, = [val for val in baseline.values() if val["unit"] == name]
            return dict(ActiveState="active", MainPID=str(item["pid"]),
                        InvocationID=item["invocation_id"])

        self.substitute(h, "properties", side_effect=props)
        self.substitute(h.e, "read", side_effect=lambda path, cap: data.get(path.name, py))
        self.substitute(Path, "glob", return_value=[Path("online-v2.json")])
        self.substitute(Path, "read_text", return_value="nameserver 127.0.0.53")
        self.substitute(Path, "read_bytes", return_value=b"host")
        self.substitute(h.socket, "gethostname", return_value="synthetic")
        self.substitute(h, "vendor", return_value=({}, self.binding.dependencies))
        h.socket.getaddrinfo.side_effect = None
        h.socket.getaddrinfo.return_value = [(2, 0, 0, "", ("192.0.2.5", 443))]
        with patch.object(h, "PYTHON", h.digest(py)):
            source, binding, units, report, files = OBSERVED()
            self.assertEqual(source, self.source)
            self.assertEqual(report["config_sha256"], h.digest(original))
            self.assertEqual(report["unit_sha256"], h.digest(units[p.WORKER]))
            self.assertNotIn("synthetic", json.dumps(report))
            h.socket.getaddrinfo.return_value = [(2, 0, 0, "", ("192.0.2.6", 443))]
            with self.assertRaisesRegex(h.Hold, "EGRESS"):
                OBSERVED()
            h.socket.gethostname.return_value = "changed"
            with self.assertRaisesRegex(h.Hold, "HOST"):
                OBSERVED()

    def test_manager_and_fragment_match(self) -> None:
        def props(name: str, *keys: str) -> dict:
            if "IPAddressDeny" in keys:
                return dict(IPAddressAllow="127.0.0.53/32 192.0.2.5/32",
                            IPAddressDeny="0.0.0.0/0 ::/0", RuntimeMaxUSec="30min")
            return dict(LoadState="loaded", ActiveState="inactive", NeedDaemonReload="no",
                        DropInPaths="", FragmentPath=str(h.UNITS / name), TriggeredBy="",
                        Restart="no", NoNewPrivileges="yes", KillMode="control-group",
                        ProtectControlGroups="yes", Delegate="no", MemorySwapMax="0")

        self.substitute(h, "properties", side_effect=props)
        self.substitute(h.e, "read", side_effect=lambda path, cap: self.units[path.name])
        h.check_units(self.source, self.binding, self.report)
        self.units[p.CACHE] += b"corrupt"
        with self.assertRaises(ValueError):
            h.check_units(self.source, self.binding, self.report)

    def test_prestart_boundary(self) -> None:
        self.substitute(h, "absence", return_value=True)
        job = self.substitute(h.a, "load").return_value
        terms = b"terms"
        auth = dict(self.report, approval_ref=h.SCOPE, custody_sha256=h.a.MANIFEST_SHA,
                    config_sha256="c" * 64,
                    baseline_sha256="a" * 64, historical_sha256="6" * 64,
                    terms_sha256=h.digest(terms), not_after="end")
        self.substitute(h.e, "read", return_value=terms)
        self.substitute(h.time, "time", return_value=0)
        job.record.side_effect = [auth, list(range(14)), auth, list(range(14)),
                                  dict(auth, approval_ref="unrelated")]
        job.timestamp.side_effect = [1725, 1724]
        h.prestart(PIN, auth)
        with self.assertRaisesRegex(h.Hold, "WINDOW"):
            h.prestart(PIN, auth)
        with self.assertRaisesRegex(h.Hold, "INPUT_DRIFT"):
            h.prestart(PIN, auth)
        job.run_once.assert_not_called()
        with patch.object(h, "absence", return_value=False), self.assertRaises(h.Hold):
            h.prestart(PIN, auth)

    def test_start_checks_all_then_dispatches_once(self) -> None:
        checks = [self.substitute(h, name) for name in ("check_code", "check_units", "prestart")]
        dispatch = self.substitute(h, "dispatch")
        with self.assertRaises(h.Hold):
            h.run(["start", PIN, PIN])
        for check in checks:
            check.side_effect = h.Hold("HOLD")
            with self.assertRaises(h.Hold):
                h.run(["start", REVIEW, PIN])
            check.side_effect = None
        dispatch.assert_not_called()
        h.run(["start", REVIEW, PIN])
        dispatch.assert_called_once_with(PIN, REVIEW)

    def test_interruption_keeps_claim_without_retry(self) -> None:
        BUILD.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=BUILD) as folder:
            claim = Path(folder) / "claim"
            approval = Path(folder) / "new" / "pin"
            self.substitute(h.e, "read", return_value=PIN.encode())
            self.substitute(h, "new_dir", side_effect=lambda path: path.mkdir())
            self.substitute(h, "create", side_effect=lambda path, data, *args:
                            self.write_exclusive(path, data))
            cmd = self.substitute(h, "command", side_effect=TimeoutError())
            with patch.object(h, "CLAIM", claim), patch.object(h.e, "APPROVAL", approval):
                with self.assertRaises(TimeoutError):
                    h.dispatch(PIN, REVIEW)
                self.assertEqual(json.loads(claim.read_bytes()),
                                 dict(authority_sha256=PIN, review_sha256=REVIEW))
                self.assertTrue(approval.exists())
                with self.assertRaises(FileExistsError):
                    h.dispatch(PIN, REVIEW)
                cmd.assert_called_once_with(h.CTL, "start", "--no-block", p.WORKER)

    @staticmethod
    def write_exclusive(path: Path, raw: bytes) -> None:
        with path.open("xb") as handle:
            handle.write(raw)

    def test_status_readonly_and_scoped_seal(self) -> None:
        self.substitute(h, "absence", return_value=False)
        props = self.substitute(h, "properties", return_value=dict(
            LoadState="loaded", ActiveState="active", Result="success", MainPID="4", ControlPID="0"))
        self.substitute(h, "sync")
        with patch.object(Path, "unlink", autospec=True) as unlink:
            self.assertEqual(h.run(["status"])["status"], "RECONCILE")
            with self.assertRaisesRegex(h.Hold, "UNRESOLVED"):
                h.run(["seal", REVIEW, PIN])
            unlink.assert_not_called()
            props.return_value.update(ActiveState="inactive", MainPID="0")
            auth = b"synthetic"
            pin = h.digest(auth)
            self.substitute(h.e, "read", side_effect=[
                h.encode(dict(authority_sha256=pin, review_sha256=REVIEW)), auth, pin.encode()])
            h.absence.side_effect = lambda path: bool(unlink.call_count)
            self.assertEqual(h.run(["seal", REVIEW, pin])["status"],
                             "PIN_WITHDRAWN_REVIEW_REQUIRED")
            unlink.assert_called_once_with(h.e.APPROVAL)

    def test_command_uses_bounded_timer(self) -> None:
        process = self.substitute(h.subprocess, "run")
        process.return_value.returncode = 0
        process.return_value.stdout = b"LoadState=loaded\nActiveState=inactive\n"
        self.assertEqual(h.properties(p.WORKER, "LoadState", "ActiveState")["ActiveState"],
                         "inactive")
        self.assertEqual(process.call_args.kwargs["timeout"], 15)
        process.return_value.stdout = b"LoadState=loaded\n"
        with self.assertRaises(h.Hold):
            h.properties(p.WORKER, "LoadState", "ActiveState")
        with self.assertRaisesRegex(h.Hold, "TIMEOUT_RECONCILE"):
            h.timeout(0, None)


if __name__ == "__main__":
    print("HOST", len(PROGRAM), h.digest(PROGRAM))
    unittest.main()
