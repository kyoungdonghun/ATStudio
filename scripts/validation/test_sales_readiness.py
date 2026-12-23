"""Bounded, local rehearsal. No caller-supplied inputs."""
import json
import sqlite3
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sales_readiness import (GateError, SLOTS, TICKS, WEEK, check, dispatch, encoded,
                             evaluate, evidence, exercise, review, trial)
from sales_watch_delivery import rehearse


def altered(mutate):
    last = json.loads(WEEK[-1][1])
    mutate(last)
    return WEEK[:-1] + ((TICKS[-1], encoded(last)),)


class WatchDrill(unittest.TestCase):
    def test_alerts_and_identity_match_original_delivery(self):
        history = WEEK[1:-1] + ((TICKS[-1], None),)
        with TemporaryDirectory() as folder, exercise() as paths:
            legacy = rehearse(folder, history)
            dispatch(paths, history)
            result = review(paths, history)
            self.assertEqual(result["alerts"], legacy["alerts"])
            self.assertEqual((result["claimed"], result["received"]), (2, 2))
            with closing(sqlite3.connect(Path(folder) / "synthetic.sqlite")) as db:
                self.assertEqual(db.execute("SELECT day,event FROM observer ORDER BY day").fetchall(),
                                 sorted(evaluate(history)[2].items()))
            self.assertTrue(result["hold"])

    def test_sender_file_loss_after_claim_reply_loss_or_ack(self):
        for fault, count in (("first_claim", 0), ("lost_reply", 1), (None, 7)):
            with self.subTest(fault=fault), exercise() as paths:
                dispatch(paths, (), fault=fault)
                self.assertEqual(review(paths, ())["replies"], "COMPLETE" if fault is None else "UNKNOWN")
                paths[0].unlink()
                for replay in ((), WEEK[:-1], WEEK):
                    with self.assertRaisesRegex(GateError, "NO_FRESH_AUTHORITY"):
                        dispatch(paths, replay)
                self.assertFalse(paths[0].exists())
                result = review(paths, ())
                self.assertEqual((result["claimed"], result["received"], result["replies"]),
                                 (7, count, "UNKNOWN"))
                self.assertTrue(result["hold"])
                with self.assertRaisesRegex(GateError, "WEEK_CHANGED"):
                    review(paths, WEEK)

    def test_missing_authority_never_reprovisions(self):
        with exercise() as paths:
            dispatch(paths, ())
            for path in paths:
                path.unlink()
            for fn in (dispatch, review):
                with self.assertRaisesRegex(GateError, "AUTHORITY_UNAVAILABLE"):
                    fn(paths, ())
                self.assertFalse(any(path.exists() for path in paths))

    def test_sender_ack_cannot_replace_a_lost_receipt(self):
        with exercise() as paths:
            dispatch(paths, ())
            with closing(sqlite3.connect(paths[1])) as db, db:
                db.execute("DELETE FROM receipt WHERE day='2000-01-07'")
            result = review(paths, ())
            self.assertTrue(result["hold"])
            self.assertEqual((result["claimed"], result["received"], result["replies"]),
                             (7, 6, "UNKNOWN"))
            with self.assertRaisesRegex(GateError, "NO_FRESH_AUTHORITY"):
                dispatch(paths, ())
            self.assertEqual(review(paths, ()), result)

    def test_edited_external_state_prevents_replay(self):
        for sql, reason in (("DELETE FROM week", "WEEK_CHANGED"), ("DELETE FROM claim", "CLAIM_CHANGED"),
                            ("UPDATE receipt SET event='wrong'", "RECEIPT_CHANGED")):
            with self.subTest(sql=sql), exercise() as paths:
                dispatch(paths, WEEK[:-1])
                paths[0].unlink()
                with closing(sqlite3.connect(paths[1])) as db, db:
                    db.execute(sql)
                with self.assertRaisesRegex(GateError, reason):
                    review(paths, WEEK[:-1])
                with self.assertRaisesRegex(GateError, "NO_FRESH_AUTHORITY"):
                    dispatch(paths, WEEK[:-1])

    def test_two_senders_only_one_reserves(self):
        with exercise() as paths, ThreadPoolExecutor(max_workers=2) as pool:
            results = [pool.submit(dispatch, paths, ()) for _ in range(2)]
            self.assertCountEqual([str(f.exception()) for f in results], ["None", "NO_FRESH_AUTHORITY"])
            self.assertEqual(review(paths, ())["received"], 7)

    def test_late_missing_failure_and_disagreement(self):
        for history, reason in (
            (WEEK[:-1], "MISSED_TICK"),
            (WEEK[:-1] + ((TICKS[-1], None),), "NO_REPORT"),
            (altered(lambda p: p["worker"]["state"].update(updated_at="2000-01-07T23:30:01+09:00")), "STALE_CAPTURE"),
            (altered(lambda p: p["inventory"].update(at="2000-01-07T23:30:01+09:00")), "STALE_EVIDENCE"),
            (altered(lambda p: p["release"].update(at="2000-01-07T23:09:59+09:00")), "STALE_EVIDENCE"),
            (altered(lambda p: p["observer"].update(at="2000-01-07T23:34:59+09:00")), "STALE_OBSERVER"),
            (altered(lambda p: p["observer"].update(at="2000-01-07T23:40:01+09:00")), "STALE_OBSERVER"),
            (altered(lambda p: p["worker"]["state"].update(stage="FAILED")), "ONLINE_RELEASE_REQUIRED"),
            (altered(lambda p: p["inventory"].update(snapshot_id="a"*64)), "INVENTORY_MISMATCH"),
            (altered(lambda p: p["observer"].update(receipt_sha256="b"*64)), "OBSERVER_MISMATCH"),
        ):
            with self.subTest(reason=reason), exercise() as paths:
                dispatch(paths, history)
                self.assertEqual(review(paths, history)["alerts"], {"2000-01-07": reason})
                with self.assertRaisesRegex(GateError, "NO_FRESH_AUTHORITY"):
                    dispatch(paths, WEEK)
                with self.assertRaisesRegex(GateError, "WEEK_CHANGED"):
                    review(paths, WEEK)
                for phase in ("before_close", "before_rollback"):
                    with self.assertRaisesRegex(GateError, "WEEK_UNRESOLVED"):
                        check(paths, dict(evidence(phase), week=history), phase)


class DecisionDrill(unittest.TestCase):
    def setUp(self):
        self.paths = self.enterContext(exercise())
        dispatch(self.paths, WEEK)

    def test_clean_week_does_not_certify_restore(self):
        result = review(self.paths, WEEK)
        self.assertEqual(result["verified"], 7)
        self.assertFalse(result["restore_verified"])
        for phase in ("before_close", "before_rollback"):
            self.assertEqual(check(self.paths, evidence(phase), phase), "SYNTHETIC_COMPARISON_ONLY")

    def test_missing_sender_even_for_clean_week(self):
        self.paths[0].unlink()
        self.reject(lambda p: None, "WEEK_UNRESOLVED")

    def test_absent_evidence_cannot_be_replaced_by_attestation(self):
        for key in evidence("before_close"):
            self.reject(lambda p: p.pop(key), "INCOMPLETE_EVIDENCE")
        self.reject(lambda p: p.update(reconciled=True), "INCOMPLETE_EVIDENCE")
        self.reject(lambda p: p["snapshots"].__setitem__(-1, True), "DAMAGED_SNAPSHOT")

    def test_unreadable_week_is_a_controlled_hold(self):
        for week in (None, (None,), ((TICKS[0], False),)):
            self.reject(lambda p: p.update(week=week), "WEEK_UNRESOLVED")

    def test_consistent_rewritten_evidence_cannot_change_reviewed_week(self):
        history = altered(lambda p: p["observer"].update(at="2000-01-07T23:38:00+09:00"))
        with exercise() as paths:
            dispatch(paths, history)
            self.assertEqual(review(paths, history)["verified"], 7)
            with self.assertRaisesRegex(GateError, "WEEK_UNRESOLVED"):
                check(paths, dict(evidence("before_close"), week=history), "before_close")

    def reject(self, change, reason):
        for phase in ("before_close", "before_rollback"):
            with self.subTest(phase=phase, reason=reason):
                proof = evidence(phase)
                change(proof)
                with self.assertRaisesRegex(GateError, reason):
                    check(self.paths, proof, phase)

    def test_missing_and_damaged_bytes_at_each_slot(self):
        self.reject(lambda p: p["snapshots"].pop(), "INCOMPLETE_WEEK")
        for index in range(len(SLOTS)):
            for part in ("dump", "source", "stream", "capture"):
                with self.subTest(day=index, part=part):
                    self.reject(lambda p: p["snapshots"][index].update({part: b"altered"}), "DAMAGED_SNAPSHOT")
        self.reject(lambda p: p["snapshots"][-1].pop("source"), "DAMAGED_SNAPSHOT")

    def test_late_orders_and_erasure_even_if_both_views_change(self):
        for key, peer, value, reason in (("orders", "provider", ["late", 7, "KRW", 300, "DONE"], "PROVIDER_DRIFT"),
                                         ("erasures", "independent_log", 93, "ERASURE_DRIFT")):
            self.reject(lambda p: p["source"][key].append(value), "SOURCE_DRIFT")
            self.reject(lambda p: p[peer].append(value), reason)
            self.reject(lambda p: (p["source"][key].append(value), p[peer].append(value)), reason)

    def test_unresolved_claim_inquiry_or_rights_change(self):
        for key in ("claims", "inquiries", "attachments", "rights"):
            self.reject(lambda p: p["source"][key].append("pending"), "SOURCE_DRIFT")
        self.reject(lambda p: p["media"].update(source=b"replacement"), "MEDIA_DRIFT")
        self.reject(lambda p: p["provider"][0].__setitem__(4, "PENDING"), "PROVIDER_DRIFT")
        self.reject(lambda p: p["target"].update(orders=["new-sale"]), "TARGET_DRIFT")

    def test_rollback_refuses_resurrection_or_missing_exclusions(self):
        phase = "before_rollback"
        for changes in (dict(source=trial()), dict(independent_log=[]), dict(target=trial())):
            with self.assertRaises(GateError):
                check(self.paths, dict(evidence(phase), **changes), phase)

    def test_check_both_media_inventories_against_snapshot(self):
        for part in ("source", "stream"):
            self.reject(lambda p: p["media"].pop(part), "MEDIA_DRIFT")
            self.reject(lambda p: p["media"].update({part: b"other"}), "MEDIA_DRIFT")
            self.reject(lambda p: p["media"].update({part: bytearray(p["media"][part])}), "MEDIA_DRIFT")
        self.reject(lambda p: p.update(target_media={"residual": b"removed-member"}), "TARGET_MEDIA_DRIFT")
        phase = "before_rollback"
        for change in ({}, {"source": b"source"}, {"source": b"x", "stream": b"stream"},
                       {"source": b"source", "stream": b"x"}):
            with self.subTest(keys=list(change)), self.assertRaisesRegex(GateError, "TARGET_MEDIA_DRIFT"):
                check(self.paths, dict(evidence(phase), target_media=change), phase)

    def test_matching_drift_of_both_media_views_does_not_replace_snapshot(self):
        phase = "before_rollback"
        proof = evidence(phase)
        for key in ("media", "target_media"):
            proof[key]["stream"] = b"changed"
        with self.assertRaisesRegex(GateError, "MEDIA_DRIFT"):
            check(self.paths, proof, phase)


if __name__ == "__main__":
    unittest.main()
