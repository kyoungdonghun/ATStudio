# Evidence Pack WI-20261220-ATS-018

## Summary and scope

On 2026-12-20 KST, qa-integ verified the REQ-20261220-ATS-006 old-backup recovery path on Windows, shared main 2076274 with local changes. WI015 was the prerequisite. No successors.

## Reference documents

See WI-20261220-ATS-018-handoff.md input pointers for the Tier 0 standards, Tier 1 security, quality and access policies and Tier 2 decision entry. The exercised code is the current Java fixture compiled offline with b2Test enabled.

## Evidence pointers

- scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py lines 97–145, 205–229 and 256 onward. SHA-256 BAE5AE0AA731C06BA73641D9B845880D82110D34217C5BF6352622752B9020B0.
- Existing b2_ledger_roundtrip.check_capture and verify_authority, windows_roundtrip.RESTIC_SHA and B2TrialErasureMysqlFixture remain unchanged by this WI.

## Commands and tests

- `python -B scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py --restic` exited 0. Pinned restic initialized a disposable repository, checked all data and restored the pre-withdrawal snapshot twice with verification. Each manifest matched the SQL dump and six files. Both SQL imports used recovered bytes.
- The harness rejected the stale ledger against the independent post-withdrawal head. The Java fixture exercised missing and damaged ledgers, replay and closure. After replay the remaining file hashes matched the withdrawn source and the independent witness was unchanged. The second restore followed closure.
- Fault and cutover checks passed. Counters were 1 0 1 0 0 0 0 0. Adding ten empty candidate tables preserved all 52 baseline row fingerprints. Repeat guards passed on new matching activity and the rollback copy. Disposal passed.
- `python -B scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py --restic dummy` exited 1 at argument validation as expected.
- `python -B scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py` exited 0 with the default copy flow. Both repeat checks and disposal passed.
- `git diff --check -- scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py` passed.

## Risks and rollback

One disposable loopback MySQL server hosts three schemas and a shared launch guard. The ledger witness and repository are local. This does not demonstrate independent host recovery, production ledger custody, populated sales data recovery, a packaged release, scheduling or provider behavior. The existing isolated WI012 Gradle output is reused. Avoid overlapping fixture runs. Omit --restic to retain the original copy path. To revert, remove only this WI's changes to the script.
