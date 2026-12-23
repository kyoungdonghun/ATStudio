"""WI049. Verify the synthetic fault assertions without listeners or credentials."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

SALES = Path(__file__).resolve().parents[1] / "validation/sales_pc"
HAS_TRIAL = all((SALES / name).is_file() for name in ("edge.py", "rehearse.py"))
if HAS_TRIAL:
    import trial_faults as faults


@unittest.skipUnless(HAS_TRIAL, "Requires the separate sales_pc fixtures")
class FaultEvidence(unittest.TestCase):
    def test_deadline_counts_worker_but_excludes_initial_signup(self):
        capture = Mock(delayed_data_at=100)
        with redirect_stdout(StringIO()):
            faults.delayed_window(capture, 145, 51)
        for finished, elapsed in [(143, 51), (145, 40), (145, 110)]:
            with self.assertRaises(RuntimeError):
                faults.delayed_window(capture, finished, elapsed)
        capture.delayed_data_at = None
        with self.assertRaises(RuntimeError):
            faults.delayed_window(capture, 145, 51)

    def test_edge_rejection_does_not_prove_app_denial(self):
        edge = faults.edge
        original = edge.HTTPConnection
        preflight = (200, edge.MARKER)
        denial = (403, edge.MARKER)

        def check(replies):
            class FakeConnection:
                def __init__(self, host, port, timeout):
                    self.replies = iter([denial] if port == 19413 else replies)

                def request(self, *args, **kwargs):
                    upstream = edge.HTTPConnection("synthetic", 19412, timeout=1)
                    for _ in replies:
                        upstream.getresponse()

                def getresponse(self):
                    status, marker = next(self.replies)
                    return Mock(status=status, getheader={edge.REPLY: marker}.get)

                def close(self):
                    pass

            with patch.object(faults, "HTTPConnection", FakeConnection):
                faults.blocked_link("synthetic")

        check([preflight, denial])
        for replies in ([], [preflight], [preflight, preflight], [preflight, (403, None)],
                        [preflight, denial, denial]):
            with self.assertRaises(RuntimeError):
                check(replies)
            self.assertIs(edge.HTTPConnection, original)
