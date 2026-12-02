import contextlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import types
import unittest
from unittest.mock import patch

import billing_notice_trial as trial


@unittest.skipUnless(os.name == "nt", "PowerShell console entry point")
class WindowsLauncherTest(unittest.TestCase):
    def test_mail_only_entry_invokes_one_python_runner_with_no_toss_prompt(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            launcher = root / "Invoke-BillingNoticeAcceptance.ps1"
            shutil.copyfile(trial.HERE / launcher.name, launcher)
            candidate = root / "synthetic.jar"
            candidate.touch()
            (root / "billing_notice_trial.py").write_text(
                'import sys\nprint("ISOLATED_MODE=" + sys.argv[1])\nsys.exit(int(sys.argv[1] != "sens-dry"))\n',
                encoding="utf8")
            result = subprocess.run([shutil.which("pwsh"), "-NoProfile", "-NonInteractive", "-File", str(launcher),
                                     "-CandidateJar", str(candidate), "-JarSha256", "a"*64,
                                     "-ReviewSha256", "b"*64, "-UsageDate", "2026-12-01", "-MonthUsed", "10",
                                     "-MailOnly", "-DryRun"], capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout.strip(), b"ISOLATED_MODE=sens-dry")


class BillingNoticeTrialTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.state = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        for stream in ("stdin", "stdout"):
            self.stack.enter_context(patch.object(getattr(trial.sys, stream), "isatty", return_value=True))
        self.inputs = self.stack.enter_context(patch.object(trial, "private_inputs", return_value=("to", "service", "contact")))
        self.secrets = self.stack.enter_context(patch.object(trial, "sender_keys", return_value=("access", "secret")))
        rows = {s: ("subject", "html", "event") for s in trial.STAGES}
        self.stack.enter_context(patch.object(trial, "render", return_value=rows))
        self.calls = []
        self.stack.enter_context(patch.object(trial, "worker", side_effect=self.worker))
        self.fail = None
        fixed = trial.dt.datetime(2026, 12, 1, 10, tzinfo=trial.KST)
        clock = self.stack.enter_context(patch.object(trial.dt, "datetime"))
        clock.now.return_value = fixed
        self.args = types.SimpleNamespace(mode="sens-send", usage_date=fixed.date().isoformat(), month_used=10)

    def worker(self, cmd, mode, kind, row, to, credentials):
        if mode == "operator":
            self.calls.append(kind)
            if kind == self.fail:
                raise trial.Hold("uncertain result")

    def test_cap_and_replay(self):
        trial.mail_trial(self.args, [], self.state)
        trial.mail_trial(self.args, [], self.state)
        self.assertEqual(self.calls, list(trial.SEND_STAGES))
        self.assertEqual(len(list(self.state.glob("*.claim"))), 6)

    def test_uncertain_blocks_continuation_after_restart(self):
        self.fail = "RENEWAL_REMINDER"
        with self.assertRaises(trial.Hold):
            trial.mail_trial(self.args, [], self.state)
        self.fail = None
        with self.assertRaises(trial.Hold):
            trial.mail_trial(self.args, [], self.state)
        self.assertEqual(len(self.calls), 3)
        self.assertFalse((self.state / "RENEWAL_REMINDER.accepted").exists())
        self.assertTrue((self.state / "RENEWAL_REMINDER.claim").exists())

    def test_cost_or_wrong_date_checked_before_credentials(self):
        self.args.month_used = 995
        with self.assertRaises(trial.Hold):
            trial.mail_trial(self.args, [], self.state)
        self.args.month_used = 10
        self.args.usage_date = "2026-11-30"
        with self.assertRaises(trial.Hold):
            trial.mail_trial(self.args, [], self.state)
        self.inputs.assert_not_called()
        self.secrets.assert_not_called()

    def test_noninteractive_denied_and_dry_zero(self):
        with patch.object(trial.sys.stdin, "isatty", return_value=False), self.assertRaises(trial.Hold):
            trial.mail_trial(self.args, [], self.state)
        self.args.mode = "sens-dry"
        trial.mail_trial(self.args, [], self.state)
        self.inputs.assert_not_called()
        self.secrets.assert_not_called()
        self.assertFalse(self.calls)

    def test_toss_rejected_key_never_reaches_a_write(self):
        with patch.object(trial.getpass, "getpass", return_value="test_sk_synthetic"), \
                patch.object(trial, "toss_read", return_value=(401, "UNAUTHORIZED_KEY")), \
                patch.object(trial.subprocess, "run") as process, self.assertRaises(trial.Hold):
            trial.toss_trial("toss-test", [], self.state)
        process.assert_not_called()
        self.assertFalse((self.state / "order.claim").exists())

    def test_existing_toss_claim_checks_both_orders_without_writes(self):
        order = "ATS-WI009-" + "a" * 32
        trial.record(self.state / "order.claim", order)
        trial.record(self.state / "observed.txt", "\n".join(trial.TOSS_RECEIPTS))
        with patch.object(trial.getpass, "getpass", return_value="test_sk_synthetic"), \
                patch.object(trial, "toss_read", side_effect=[(200, "CANCELED"), (404, "NOT_FOUND_PAYMENT")]) as lookup, \
                patch.object(trial.subprocess, "run") as process:
            trial.toss_trial("toss-test", [], self.state)
        self.assertEqual([call.args[1] for call in lookup.call_args_list], [order, order + "-fail"])
        process.assert_not_called()

    def test_existing_toss_claim_without_complete_evidence_remains_unconfirmed(self):
        trial.record(self.state / "order.claim", "ATS-WI009-" + "a" * 32)
        with patch.object(trial.getpass, "getpass", return_value="test_sk_synthetic"), \
                patch.object(trial, "toss_read", return_value=(401, "UNAUTHORIZED_KEY")), \
                patch.object(trial.subprocess, "run") as process, self.assertRaises(trial.Hold):
            trial.toss_trial("toss-test", [], self.state)
        process.assert_not_called()


if __name__ == "__main__":
    unittest.main()
