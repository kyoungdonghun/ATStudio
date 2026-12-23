"""Replay immutable synthetic observations into fresh Watch objects. No scheduler."""
import unittest

from sales_watch import GateError, SLOTS, TICKS, Watch, encoded, fixture
from test_sales_watch import replace_artifact


WEEK = tuple((tick, encoded(fixture(slot))) for tick, slot in zip(TICKS, SLOTS))


def restart(history):
    watch = Watch()
    for tick, packet in history:
        watch.tick(tick, packet)
    return watch


class RestartTest(unittest.TestCase):
    def test_restart_at_every_boundary(self):
        for index in range(8):
            with self.subTest(index=index):
                watch = restart(WEEK[:index])
                for tick, packet in WEEK[index:]:
                    self.assertEqual(watch.tick(tick, packet), "VERIFIED")
                self.assertEqual(watch.finish(), dict(synthetic=True, verified=7,
                                                      hold=False, alerts={}, restore_verified=False))

    def test_silence_before_and_after_restart(self):
        history = WEEK[:1] + WEEK[2:4] + ((TICKS[4], None),)
        watch = restart(history)
        watch.tick(*WEEK[5])
        self.assertEqual(watch.finish(), dict(synthetic=True, verified=4, hold=True,
            restore_verified=False, alerts={"2000-01-02": "MISSED_TICK",
                                            "2000-01-05": "NO_REPORT",
                                            "2000-01-07": "MISSED_TICK"}))
        with self.assertRaisesRegex(GateError, "EXHAUSTED"):
            watch.tick(*WEEK[-1])

    def test_lost_prefix_or_terminal_silence(self):
        for count in range(1, len(WEEK)+1):
            for history, missing in ((WEEK[count:], SLOTS[:count]), (WEEK[:-count], SLOTS[-count:])):
                with self.subTest(count=count, first=missing[0]):
                    result = restart(history).finish()
                    self.assertEqual(result, dict(synthetic=True, verified=len(WEEK)-count,
                        hold=True, restore_verified=False,
                        alerts={slot.date().isoformat(): "MISSED_TICK" for slot in missing}))

    def test_repeat_and_reorder(self):
        for index in (0, 3):
            with self.assertRaisesRegex(GateError, "UNEXPECTED_TICK"):
                restart(WEEK[:4] + (WEEK[index],))

    def test_corrupt_history(self):
        records = fixture(SLOTS[3])
        records["worker"]["state"]["receipt_sha256"] = "f"*64
        for invalid in (b"{", encoded(records)):
            result = restart(WEEK[:3] + ((TICKS[3], invalid),) + WEEK[4:]).finish()
            self.assertTrue(result["hold"])
            self.assertFalse(result["restore_verified"])
            self.assertEqual(result["verified"], 6)
            self.assertEqual(list(result["alerts"]), ["2000-01-04"])

    def test_replay_after_restart(self):
        for field, reason in (("snapshot_id", "POINT_REPLAY"),
                              ("content_manifest_sha256", "CONTENT_MANIFEST_REPLAY")):
            records = fixture(SLOTS[-1])
            replace_artifact(records, field, fixture(SLOTS[0])["inventory"][field])
            watch = restart(WEEK[:-1])
            self.assertEqual(watch.tick(TICKS[-1], encoded(records)), reason)
            self.assertTrue(watch.finish()["hold"])


if __name__ == "__main__":
    unittest.main()
