"""No existing schedule, files, network or service required."""
import unittest

from sales_watch import GateError, MINUTE, SLOTS, Watch, digest, encoded, fixture


def send(watch, slot, records):
    return watch.tick(slot + 40 * MINUTE, encoded(records))


def rebind(records):
    state = records["worker"]["state"]
    state["receipt_sha256"] = digest(encoded(state["last_good"]))
    for key in ("inventory", "release", "observer"):
        records[key]["receipt_sha256"] = state["receipt_sha256"]


def replace_artifact(records, field, value):
    """Make all views agree, including the receipt, to exercise semantic checks."""
    state = records["worker"]["state"]
    state[field] = state["last_good"][field] = value
    for key in ("inventory", "release", "observer"):
        records[key][field] = value
    rebind(records)


class SalesWatchTest(unittest.TestCase):
    def setUp(self):
        self.watch = Watch()
        self.slot = SLOTS[0]
        self.records = fixture(self.slot)

    def reject(self, reason):
        self.assertEqual(send(self.watch, self.slot, self.records), reason)
        self.assertTrue(self.watch.summary()["hold"])
        self.assertEqual(self.watch.summary()["alerts"], {"2000-01-01": reason})

    def reject_final_night(self, records, reason):
        watch = Watch()
        for slot in SLOTS[:-1]:
            self.assertEqual(send(watch, slot, fixture(slot)), "VERIFIED")
        self.assertEqual(send(watch, SLOTS[-1], records), reason)
        self.assertEqual(watch.summary(), dict(verified=6, hold=True, synthetic=True,
                                               restore_verified=False, alerts={"2000-01-07": reason}))

    def test_week(self):
        for slot in SLOTS:
            self.assertTrue(self.watch.summary()["hold"])
            self.assertEqual(send(self.watch, slot, fixture(slot)), "VERIFIED")
        self.assertEqual(self.watch.summary(), dict(verified=7, hold=False, synthetic=True,
                                                    restore_verified=False, alerts={}))
        with self.assertRaisesRegex(GateError, "EXHAUSTED"):
            send(self.watch, self.slot, self.records)

    def test_silence_and_no_retry(self):
        self.assertEqual(self.watch.tick(self.slot + 40 * MINUTE, None), "NO_REPORT")
        with self.assertRaisesRegex(GateError, "UNEXPECTED_TICK"):
            send(self.watch, self.slot, self.records)
        for slot in SLOTS[1:]:
            send(self.watch, slot, fixture(slot))
        self.assertEqual(self.watch.summary()["verified"], 6)
        self.assertEqual(self.watch.summary()["alerts"], {"2000-01-01": "NO_REPORT"})
        self.assertTrue(self.watch.summary()["hold"])

    def test_missed_watcher(self):
        self.assertEqual(send(self.watch, SLOTS[1], fixture(SLOTS[1])), "VERIFIED")
        self.assertEqual(self.watch.summary()["alerts"], {"2000-01-01": "MISSED_TICK"})

    def test_missing_final_ticks(self):
        for slot in SLOTS[:-2]:
            send(self.watch, slot, fixture(slot))
        self.assertEqual(self.watch.summary()["alerts"], {})
        self.assertTrue(self.watch.summary()["hold"])
        closed = self.watch.finish()
        self.assertEqual(closed["alerts"], {"2000-01-06": "MISSED_TICK", "2000-01-07": "MISSED_TICK"})
        self.assertTrue(closed["hold"])
        self.assertEqual(closed, self.watch.finish())
        with self.assertRaisesRegex(GateError, "EXHAUSTED"):
            send(self.watch, SLOTS[-1], fixture(SLOTS[-1]))

    def test_missing_each_record(self):
        for key in self.records:
            with self.subTest(key=key):
                data = self.records.copy()
                del data[key]
                self.assertEqual(send(Watch(), self.slot, data), "MISSING_OR_EXTRA")

    def test_stale_worker(self):
        self.records["worker"]["state"]["last_good"]["captured_at"] = (self.slot - MINUTE).isoformat()
        rebind(self.records)
        self.reject("STALE_CAPTURE")

    def test_future_receipt(self):
        self.records["observer"]["at"] = (self.slot + 41 * MINUTE).isoformat()
        self.reject("STALE_OBSERVER")

    def test_submicrosecond_overrun(self):
        data = fixture(SLOTS[-1])
        data["observer"]["at"] = "2000-01-07T23:40:00.0000009+09:00"
        self.reject_final_night(data, "INVALID_TIME")

    def test_malformed_clock_fields(self):
        state = self.records["worker"]["state"]
        good = state["last_good"]
        for target, field in ((good, "captured_at"), (good, "verified_at"), (state, "updated_at"),
                              (self.records["release"], "at"), (self.records["inventory"], "at"),
                              (self.records["observer"], "at")):
            original = target[field]
            for invalid in (original.replace("T", "?"), original.replace("+09:00", "+08:60")):
                with self.subTest(field=field, time=invalid):
                    target[field] = invalid
                    rebind(self.records)
                    self.assertEqual(send(Watch(), self.slot, self.records), "INVALID_TIME")
            target[field] = original
            rebind(self.records)

    def test_valid_time_boundaries(self):
        self.records["worker"]["state"]["last_good"]["captured_at"] = "2000-01-01T14:00:00Z"
        self.records["inventory"]["at"] = "2000-01-01T23:29:59.999999+09:00"
        self.records["release"]["at"] = "2000-01-01T14:30:00.000+00:00"
        self.records["observer"]["at"] = "2000-01-01T23:40:00+09:00"
        rebind(self.records)
        self.assertEqual(send(self.watch, self.slot, self.records), "VERIFIED")

    def test_invalid_time_order(self):
        state = self.records["worker"]["state"]
        state["last_good"]["verified_at"] = (self.slot + 11 * MINUTE).isoformat()
        rebind(self.records)
        self.reject("ONLINE_TIME_ORDER")

    def test_premature_evidence(self):
        for source, minutes, reason in (("inventory", 9, "STALE_EVIDENCE"),
                                        ("release", 9, "STALE_EVIDENCE"),
                                        ("observer", 34, "STALE_OBSERVER")):
            with self.subTest(source=source):
                data = fixture(self.slot)
                data[source]["at"] = (self.slot + minutes * MINUTE).isoformat()
                self.assertEqual(send(Watch(), self.slot, data), reason)

    def test_failed_release(self):
        self.records["release"]["status"] = "FAILED"
        self.reject("RELEASE_MISMATCH")

    def test_inventory_conflict(self):
        self.records["inventory"]["dump_sha256"] = "a" * 64
        self.reject("INVENTORY_MISMATCH")

    def test_wrong_receipt(self):
        self.records["observer"]["receipt_sha256"] = "b" * 64
        self.reject("OBSERVER_MISMATCH")

    def test_b2_policy_everywhere(self):
        for record in self.records.values():
            record["policy"] = "b2"
        self.reject("SALES_SCOPE")

    def test_b2_repository(self):
        self.records["worker"]["state"]["last_good"]["repository_id"] = digest(b"b2")
        rebind(self.records)
        self.reject("WRONG_SOURCE")

    def test_duplicate_snapshot_with_new_dates_and_ids(self):
        send(self.watch, self.slot, self.records)
        data = fixture(SLOTS[1])
        replace_artifact(data, "snapshot_id", self.records["inventory"]["snapshot_id"])
        self.assertEqual(send(self.watch, SLOTS[1], data), "POINT_REPLAY")

    def test_replayed_content_manifest_on_new_point(self):
        data = fixture(SLOTS[-1])
        field = "content_manifest_sha256"
        replace_artifact(data, field, self.records["inventory"][field])
        self.reject_final_night(data, "CONTENT_MANIFEST_REPLAY")

    def test_unchanged_dump_and_reference_list_allowed(self):
        for slot in SLOTS:
            data = fixture(slot)
            for field in ("dump_sha256", "manifest_sha256"):
                replace_artifact(data, field, self.records["inventory"][field])
            self.assertEqual(send(self.watch, slot, data), "VERIFIED")
        self.assertFalse(self.watch.summary()["hold"])

    def test_zero_placeholders(self):
        for field in ("snapshot_id", "manifest_sha256", "dump_sha256", "content_manifest_sha256"):
            with self.subTest(field=field):
                data = fixture(SLOTS[-1])
                replace_artifact(data, field, "0" * 64)
                self.reject_final_night(data, "PLACEHOLDER_ID")

    def test_inconsistent_artifact_roles(self):
        fields = ("snapshot_id", "manifest_sha256", "dump_sha256", "content_manifest_sha256")
        for index, field in enumerate(fields):
            for copied in fields[index + 1:]:
                with self.subTest(field=field, copied=copied):
                    data = fixture(SLOTS[-1])
                    replace_artifact(data, field, data["inventory"][copied])
                    self.reject_final_night(data, "ARTIFACT_ALIAS")

    def test_version_requires_integer(self):
        for nested in (False, True):
            for value in (True, 1.0):
                with self.subTest(nested=nested, version=value):
                    data = fixture(SLOTS[-1])
                    state = data["worker"]["state"]
                    target = state["last_good"] if nested else state
                    target["version"] = value
                    rebind(data)
                    self.reject_final_night(data, "INVALID_VERSION")

    def test_invalid_packet_is_journaled(self):
        packet = b'{"worker":{},"worker":{}}'
        self.assertEqual(self.watch.tick(self.slot + 40 * MINUTE, packet), "DUPLICATE_FIELD")
        self.assertEqual(self.watch.summary()["alerts"], {"2000-01-01": "DUPLICATE_FIELD"})
        self.assertTrue(self.watch.summary()["hold"])

    def test_false_restore_claim(self):
        self.records["worker"]["state"]["last_good"]["restore_verified"] = True
        rebind(self.records)
        self.reject("ONLINE_VERIFIED_RECEIPT_REQUIRED")

    def test_bad_shape(self):
        self.records["worker"]["state"] = None
        self.reject("ONLINE_RELEASE_REQUIRED")

    def test_missing_timestamp(self):
        del self.records["observer"]["at"]
        self.reject("MALFORMED")

    def test_late_release(self):
        self.records["release"]["at"] = (self.slot + 31 * MINUTE).isoformat()
        self.reject("STALE_EVIDENCE")


if __name__ == "__main__":
    unittest.main()
