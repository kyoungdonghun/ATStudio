"""Closed tests for the WI036/04 stage continuation. No package, unit or network use."""
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import resume
import test_host as prior

h = types.ModuleType("resume_owner")
payload = resume.render()
if (resume.OLD.parent.parent / "04/host.py").read_bytes() != payload:
    raise ValueError("HOST_DRIFT")
exec(compile(payload, "host.py", "exec"), vars(h))
h.p, h.a, h.e, h.owners, h.archive = h.unpack()
prior.h = h
prior.p = h.p
prior.OBSERVED = h.observed
prior.PROGRAM = payload
OLD = prior.REVIEW
PIN = prior.PIN


class Continued(unittest.TestCase):
    substitute = prior.TestOwner.substitute
    test_status = prior.TestOwner.test_status_readonly_and_scoped_seal
    test_interrupted_dispatch = prior.TestOwner.test_interruption_keeps_claim_without_retry
    test_service_drift = prior.TestOwner.test_manager_and_fragment_match
    test_cost_time = prior.TestOwner.test_prestart_boundary
    test_args = prior.TestOwner.test_no_implicit_action
    test_bounded = prior.TestOwner.test_command_uses_bounded_timer

    def setUp(self) -> None:
        prior.TestOwner.setUp(self)
        self.write_exclusive = prior.TestOwner.write_exclusive
        self.original = {f"boto3/{n}.py": "a" * 64 for n in range(1857)}
        self.extra = {f"requests/{n}.py": "b" * 64 for n in range(82)}
        self.vendor = self.substitute(h, "vendor", return_value=(self.extra, "unused"))
        self.old = h.p.Binding(h.PYTHON, h.digest(h.encode(self.original)), h.p.ADAPTER, h.p.ENTRY)
        self.enterContext(patch.object(h, "VENDOR_PIN", h.digest(h.encode(self.original | self.extra))))
        self.observed.return_value = (self.source, self.old, {}, self.report, self.original)
        self.current, self.rows, self.new_report, _ = h.amended(
            self.source, self.old, self.report, self.original)
        self.new = self.new_report["review_sha256"]

    def test_historical_actions_unreachable(self) -> None:
        for args in (["probe"], ["provision", OLD], ["continue", OLD], ["reconcile"]):
            with self.assertRaises(h.Hold):
                h.run(args)
        self.assertFalse(hasattr(h, "provision"))
        self.observed.assert_not_called()

    def test_reconcile_without_writes(self) -> None:
        partial = self.substitute(h, "partial")
        stage = self.substitute(h, "finish_stage")
        self.assertEqual(h.run(["reconcile", OLD]), dict(status="REVIEW_REQUIRED", **self.new_report))
        partial.assert_called_once_with(self.old, self.current)
        self.assertNotEqual(OLD, self.new)
        self.vendor.assert_called_with(("certifi", "chardet", "idna", "requests"))
        with self.assertRaisesRegex(h.Hold, "PRIOR_REVIEW"):
            h.run(["reconcile", self.new])
        with self.assertRaisesRegex(h.Hold, "REVIEW"):
            h.run(["continue", OLD, OLD])
        stage.assert_not_called()

    def test_unchanged_and_supplementary_source_drift(self) -> None:
        stage = self.substitute(h, "finish_stage")
        with patch.dict(self.original, {"boto3/0.py": "c" * 64}), self.assertRaisesRegex(
                h.Hold, "PRIOR_DEPENDENCIES"):
            h.run(["continue", OLD, self.new])
        with patch.dict(self.extra, {"requests/1.py": "d" * 64}), self.assertRaisesRegex(
                h.Hold, "VENDOR_SET"):
            h.run(["continue", OLD, self.new])
        stage.assert_not_called()

    def test_partial_payload_and_surplus_rejection(self) -> None:
        owner, root, previous = h.destinations(self.old)
        fixture = {h.BASE: [h.BASE / k for k in h.RUNTIME], owner: [owner / k for k in h.owners]}
        self.substitute(h, "exact_dir")
        self.substitute(Path, "iterdir", autospec=True, side_effect=lambda p: iter(fixture.get(p, ())))
        self.substitute(Path, "stat", return_value=types.SimpleNamespace(st_mode=0o100644))
        self.substitute(h.e, "read", side_effect=lambda p, limit: h.owners[p.name])
        tree = self.substitute(h.a, "checked_tree")
        packages = self.substitute(h.e, "packages")
        absent = self.substitute(h, "absence", return_value=True)
        props = self.substitute(h, "properties", return_value=dict(
            LoadState="not-found", ActiveState="inactive", DropInPaths="", TriggeredBy=""))
        h.partial(self.old, self.current)
        packages.assert_called_once_with(previous, self.old.dependencies)
        tree.assert_called_once_with(root)
        targets = [h.BASE / "attempt", h.BASE / "start-request.json", owner / "foreign",
                   h.BASE / h.RUNTIME[0] / "other"]
        for path in targets:
            with patch.dict(fixture, {path.parent: fixture.get(path.parent, []) + [path]}):
                with self.assertRaises(h.Hold):
                    h.partial(self.old, self.current)
        for obj in (tree, packages):
            obj.side_effect = ValueError()
            with self.assertRaises(ValueError):
                h.partial(self.old, self.current)
            obj.side_effect = None
        for occupied in (h.AUTH.parent, h.e.APPROVAL.parent, h.UNITS / h.p.CACHE,
                         h.destinations(self.current)[2]):
            absent.side_effect = lambda path: path != occupied
            with self.assertRaises(h.Hold):
                h.partial(self.old, self.current)
        absent.side_effect = None
        props.return_value["ActiveState"] = "active"
        with self.assertRaises(h.Hold):
            h.partial(self.old, self.current)

    def test_exclusive_new_target_then_syntax_and_reload_only(self) -> None:
        dirs = self.substitute(h, "new_dir")
        self.substitute(h.e, "read", return_value=b"sample")
        create = self.substitute(h, "create")
        check = self.substitute(h, "check_code")
        cmd = self.substitute(h, "command")
        files = {"requests/__init__.py": h.digest(b"sample")}
        h.finish_stage(self.current, self.rows, files)
        new_dir = h.destinations(self.current)[2]
        self.assertEqual(dirs.call_args_list[0].args[0], new_dir)
        check.assert_called_once_with(self.current)
        self.assertEqual([v.args[0] for v in create.call_args_list],
                         [new_dir / "requests/__init__.py", *(h.UNITS / n for n in self.rows)])
        self.assertEqual([v.args[1] for v in cmd.call_args_list], ["verify", "daemon-reload"])
        dirs.side_effect = FileExistsError()
        with self.assertRaises(FileExistsError):
            h.finish_stage(self.current, self.rows, files)
        self.assertEqual(create.call_count, 3)

    def test_finish_then_start_and_hold(self) -> None:
        partial = self.substitute(h, "partial")
        stage = self.substitute(h, "finish_stage")
        self.substitute(h, "check_code")
        self.substitute(h, "check_units")
        self.substitute(h, "prestart")
        dispatch = self.substitute(h, "dispatch")
        self.assertEqual(h.run(["continue", OLD, self.new])["status"], "STAGED_INACTIVE")
        stage.assert_called_once()
        partial.side_effect = h.Hold("OCCUPIED")
        with self.assertRaises(h.Hold):
            h.run(["continue", OLD, self.new])
        with self.assertRaises(h.Hold):
            h.run(["start", OLD, PIN])
        dispatch.assert_not_called()
        h.run(["start", self.new, PIN])
        dispatch.assert_called_once_with(PIN, self.new)

    def test_now_in_quiet_window(self) -> None:
        self.now.now.return_value.hour = 2
        with self.assertRaises(h.Hold):
            h.run(["continue", OLD, self.new])
        self.observed.assert_not_called()


if __name__ == "__main__":
    print("HOST", len(payload), h.digest(payload))
    unittest.main()
