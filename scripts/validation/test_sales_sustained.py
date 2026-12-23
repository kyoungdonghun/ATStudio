"""Offline regressions for the WI046 local workload and restart checks."""
from collections import Counter
from contextlib import ExitStack, nullcontext, redirect_stdout
import io
from pathlib import Path
import time
import unittest
from unittest.mock import MagicMock, Mock, patch

import sales_sustained as run


class Sustained(unittest.TestCase):
    """Exercise both the admission envelope and fail-closed paths."""

    def test_schedule(self) -> None:
        waves = run.plan()
        self.assertEqual(len(waves), 144)
        self.assertAlmostEqual(waves[-1][0], 154.22)
        self.assertEqual({len(cases) for _, cases in waves}, {4, 6, 8})
        self.assertEqual({round(b[0] - a[0], 2) for a, b in zip(waves, waves[1:])},
                         {.86, 1.30})
        counts = Counter(c for _, cases in waves for c in cases)
        self.assertEqual(len(counts), 9)
        self.assertEqual(Counter(c[2] for c in counts.elements()), {200: 480, 206: 288, 403: 96})
        self.assertEqual({c[3] for c in counts if c[2] == 206},
                         {(0, 15999), (24000, 31999), (8000, 15999)})
        ranges = [c[3] for c in counts.elements() if c[3]]
        self.assertEqual(sum(hi - lo + 1 for lo, hi in ranges), 3_072_000)
        self.assertEqual(counts['subscriptions/admin', 'USER', 403, None], 96)
        self.assertEqual(counts['subscriptions/admin', 'ADMIN', 200, None], 96)

    def test_limits(self) -> None:
        for bad in ((0, 6, 8, 6), (4, 6, 9, 5), (4, 6, 8, 5)):
            with patch.object(run, 'SIZES', bad), self.assertRaises(RuntimeError):
                run.plan()
        with patch.object(run.base, 'MAX_BODY', 66000), self.assertRaisesRegex(
                RuntimeError, 'budget'):
            run.plan()
        with patch.object(run, 'BOOTS', (1, 2, 3)), self.assertRaisesRegex(RuntimeError, 'budget'):
            run.plan()

    def test_db_checks(self) -> None:
        db = 'ats11b_sales\t51234\t127.0.0.1\tOFF'
        fixture = {'PORT': '51234', 'sql': Mock()}
        for values, reason in [
            ([db.replace('51234', '51235')], 'isolation'),
            ([db.replace('127.0.0.1', '*')], 'isolation'),
            ([db.replace('OFF', 'ON')], 'isolation'),
            ([db, '0'], 'launch'),
            ([db, '1', '1'], 'records'),
        ]:
            fixture['sql'].side_effect = values
            with self.assertRaisesRegex(RuntimeError, reason):
                run.snapshot(fixture, Path('synthetic'))
        with patch.object(run.base, 'digest', return_value=run.j.SHA):
            fixture['sql'].side_effect = [db, '1', '0', 'a', db, '1', '0', 'b']
            root = Path('synthetic')
            self.assertNotEqual(run.snapshot(fixture, root), run.snapshot(fixture, root))

    def exercise_failure(self, reason: str, offset: float = 0) -> int:
        """Fail before or during the first single-worker wave. Never admit a second."""
        waves = [(offset, (run.CASES[0],)), (offset, (run.CASES[1],))]
        now = time.monotonic()
        with patch.object(run.base, 'resource_sample'), redirect_stdout(io.StringIO()), \
                patch.object(run.load, 'request', side_effect=[(2, 40)] * 11 +
                             [RuntimeError('bad response')]) as send, \
                self.assertRaisesRegex(RuntimeError, reason):
            run.exercise(Mock(), {'LOGIN': 'synthetic'}, b'', waves, now + 10, now)
        return send.call_count

    def test_no_retry_or_catch_up(self) -> None:
        with patch.object(run.base, 'owned', return_value=True):
            self.assertEqual(self.exercise_failure('bad response'), 12)
            self.assertEqual(self.exercise_failure('overrun', -1), 11)
            self.assertEqual(self.exercise_failure('deadline', 20), 11)

    def test_listener_failure(self) -> None:
        with patch.object(run.base, 'owned', return_value=False):
            self.assertEqual(self.exercise_failure('login listener'), 0)
        with patch.object(run.base, 'owned', side_effect=[True] * 12 + [False]):
            self.assertEqual(self.exercise_failure('wave listener'), 11)

    def test_restart_guard(self) -> None:
        """A changed DB, orphan listener or surviving child must prevent another boot."""
        for state, alive, occupied, reason in [
            (['initial', 'changed'], False, False, 'fixture changed'),
            (['initial'], True, False, 'child exit'),
            (['initial'], False, True, 'child exit'),
        ]:
            with self.subTest(reason=reason, alive=alive), ExitStack() as stack:
                stack.enter_context(redirect_stdout(io.StringIO()))
                stack.enter_context(patch.object(run, 'os')).name = 'nt'
                stack.enter_context(patch.object(run.j, 'listeners', side_effect=[[], occupied]))
                root = MagicMock()
                (root / 'build/sales-journey18-java/libs').glob.return_value = [Mock()]
                stack.enter_context(patch.object(run.j, 'ROOT', root))
                stack.enter_context(patch.object(run.base, 'digest', return_value=run.PIN))
                stack.enter_context(patch.object(run.j.r, 'fixture',
                                                 return_value=nullcontext({'RECEIPT': 'r'})))
                stack.enter_context(patch.object(run, 'snapshot', side_effect=state))
                stack.enter_context(patch.object(Path, 'read_bytes', return_value=bytes(33061)))
                stack.enter_context(patch.object(run, 'exercise', return_value=([], [], 154)))
                proc = Mock()
                proc.poll.return_value = None if alive else 0
                launch = stack.enter_context(patch.object(run.base, 'launch',
                                                         return_value=nullcontext(proc)))
                original = run.j.r.p.RELEASE
                with self.assertRaisesRegex(RuntimeError, reason):
                    run.run()
                launch.assert_called_once()
                self.assertEqual(run.j.r.p.RELEASE, original)

    def test_nearest_rank(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            run.report('reads', [(i, 10) for i in reversed(range(1, 101))])
        self.assertEqual(output.getvalue().strip(),
                         'reads 100 body_bytes 1000 p50_p95_p99_max_ms 50 95 99 100')
