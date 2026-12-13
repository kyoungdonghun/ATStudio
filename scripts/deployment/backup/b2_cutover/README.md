# Unarmed B1 to B2 cutover worker

WI036 preserves the [WI031 native contract](../b2_native/README.md), with the
following changes to the archive and commission records. This local package has
no installer, credential, arm, approval, B1 backup command or schedule activation.

## Reproduce on Windows

From the repository root, keep the reviewed WI031 input in
`build/WI-20261212-ATS-031/b2-daily.zip`. The [builder](package.py) checks
the original ZIP and custody against pinned hashes before transforming four
modules and adding [b1_cutover.py](b1_cutover.py). The output is fixed at
`build/WI-20261212-ATS-036/b2-daily.zip`. Existing different bytes cause a hold.

```powershell
python -I -S -B scripts/deployment/backup/b2_cutover/package.py
python -I -S -B scripts/deployment/backup/b2_cutover/test_cutover.py
```

The tests use synthetic files, a simulated Java mailbox, local process and DB
fixtures, and an in-memory storage simulator. No network or private input is
needed. Preserve the original [test harness](../b2_native/test_b2_job.py).
The older rehearsal and inspection tools keep their original WI031 pins.

## Future evidence requirements

Use the [WI031 seven commission inputs](../b2_native/README.md#approval-inputs)
with the two amendments below. Keep the complete B1 evidence separately.
Independently check the B1 source release, one-off authorization, original
configuration, service identity, owner and claim chain, verify a clean release,
and reconcile the repository before issuing any B2 authority. A digest alone
cannot establish that these observations happened.

1. Extend `authority.json` with `historical_observed_at` (timezone-aware),
   `historical_sha256` and `b1_result_sha256`. The inventory observation must
   be on or after December 12, 2026 KST and no later than the B1 capture.
   Issue the approval only after B1 completion and before day one. The
   historical digest is SHA-256 over the ASCII compact JSON array of all 14
   sorted lowercase full snapshot IDs, with no spaces or final newline.
   Use the independently reviewed digest of the exact canonical attachment
   result for `b1_result_sha256`. Keep `predecessor_sha256` pinned to the
   final canonical B1 online state. REQ008 and WI036–039 cannot arm this worker.
2. The only fields of canonical `storage-baseline.json` are
   `original_snapshots` (14 historical full IDs, then one distinct B1 ID),
   `prior_snapshot_id` (the 15th ID) and `b1`. Its four fields are parsed
   records, each taken from the same successful one-off
   [V2 attachment](../live_service_capture.py). Keep other private records and
   all credentials out of this file.

| Field in b1 | Source |
| --- | --- |
| state | Byte-preserved COMPLETE online-state.json with its VERIFIED last_good receipt |
| claim | Original live-service-ledger/attempt-{run_id}/claim.json |
| result | Corresponding result.json, service identity unchanged, restore_verified false |
| release | Matching Java mailbox captures/{capture_id}/release.json |

Verify the Java verified-receipt.json bytes against the state and release marker.
Seed the new, otherwise empty B2 state area with the same byte-identical B1
online-state.json. Never reuse B1 ledgers. All B2 authority and custody checks
remain required, including separate independent erasure evidence.

## Daily checks

Day one begins with exactly 15 snapshots. Day seven begins with exactly 21.
The full live listing, retained ACL and inventory, prior read, state, previous
private records, signed packets and sealed history must agree. A successful
seventh capture results in 22 distinct IDs in the verified chain. The next
inventory observation remains separate. No eighth opportunity exists.
Preserve all artifacts and stop on a mismatch, uncertain outcome or consumed
opportunity. The time and byte budgets are unchanged. Recheck actual timing,
costs, target, restore behavior and PC monitoring independently.
