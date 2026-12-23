# Evidence Pack WI-20261220-ATS-035

2026-12-20 KST · CR · Windows local main 2076274 with uncommitted changes. [REQ](../user/REQ-20261220-ATS-012.md) · [Handoff](WI-20261220-ATS-035-handoff.md) · [Summary](../user/WI-20261220-ATS-035-summary.md)

## Review and DoD

- [x] Independent review of the [transfer design](WI-20261220-ATS-026-evidence-pack.md) and [prior synthetic acceptance](WI-20261220-ATS-032-evidence-pack.md). Reproduced stale ID allocation, omitted linked recordings, unresolved billing authority and unexpected side effects.
- [x] Corrected local projection and recovery gates. Rehearsed on fresh synthetic MySQL with real generated audio.
- [x] Preserved the integration fixture API. Release `ats-local-11c-20261220` adds an instance UUID to the test-only control table. Integration belongs to WI037.

## References

Injection per .claude/config/context-injection-rules.json, CR. Full paths in the handoff.

| Tier | Inputs | Reason |
|---|---|---|
| 0 | Core, development, documentation and frontend standards, glossary | Scope, review and evidence |
| 1 | Security, quality, access control and versioning policies | Isolated testing and controlled restart |
| 2 | Decision index, evaluation template, React guidelines, WI024–033 | Prior claims and interfaces |

## Findings and evidence

1. The original MySQL reader cached AUTO_INCREMENT. In one disposable instance query information_schema.tables for the sole administrator, insert and delete synthetic user 937 and query again. The old result remained 2 while setting SESSION information_schema_stats_expiry to zero returned 938. Transfer previously produced 2. [project.py](../../scripts/sales_migration/project.py) now uses fresh sequence reads for approval and rechecks after commit. The [test](../../scripts/sales_migration/test_rehearse.py) inserts a new member without specifying an ID and observes 938. An old approval is rejected.
2. The same initial experiment included an active synthetic billing agreement despite the retirement flag, a linked track 999 missing from the source and a target trigger adding a second tag on counter update. All passed the former gates. Projection now checks the relevant order, billing, refund, settlement, entitlement, mail and whitelist states, verifies linked and listening-only IDs and refuses triggers, events and unexpected engines. The control schema has its own fingerprint. Unreviewed settings and price changes require separate review.
3. The transfer reserves its digest before changing destination sequences or staging files. Checking a fresh destination and locking the closure and initial control rows inside the transaction prevent stale launch. The test changes the erasure head immediately before the transaction, observes rejection and zero target tracks and launch records. The fixture checks the original server UUID, reservation, receipt and DB row. After a commit without a receipt, no replay is permitted.
4. References are compared against the actual file tree, including name case and extras. Source and target hashes are rechecked before receipt issuance. [rehearse.py](../../scripts/sales_migration/rehearse.py) generates a two-second sine WAV and a 128 kbps MP3, a JPEG and a small private notice. Both projected audio files decode with FFmpeg. On an unverified startup the harness terminates only its own child process. SQL shutdown requires prior datadir confirmation.
5. Cross-layer follow-up. The restricted app can only serve a separate MP3. Local transfer now refuses an inactive linked track and requires every active track to have a supported MP3 even when stream_required is zero. FFmpeg must decode the candidate. Its SHA-256 must differ from those of all catalog originals, including inactive originals. The check runs before reserving the transfer and never edits or disables a song. Reviewed listening-only tracks can lack an ISRC if unlinked and playback-safe.

## Commands and results

- `python -B scripts/sales_migration/rehearse.py` passed with six plans, one track and two accounts after fixture-only member insertion.
- `python -B scripts/sales_migration/test_rehearse.py -v` passed 4/4 in 90.011 seconds. Includes 19 initial rejection variants plus separate tests for pending work, aliases, trigger drift, high water, revised closure, rollback and interruption. The source counters 77 and 88 survived, target counters initialized to zero, like counts matched surviving pairs and repeat initialization failed after new traffic.
- Follow-up after stream guard. Reran the initial four tests (4/4, 120.114 seconds) and separately ran `python -B scripts/sales_migration/test_rehearse.py -v Rehearsal.test_restricted_playback_preconditions` (1/1, 28.503 seconds). Six independently re-reviewed synthetic states were rejected before reservation or launch. Covered inactive linked track, missing optional stream, unsupported suffix, invalid audio, matching own original and matching a different inactive original. FFmpeg decoding is a bounded synthetic precondition. It does not establish rights or measure full-library runtime.

## Limits and rollback

The fixture assumes an already closed, reviewed and exclusively frozen source. A local generated proof and same-host journal exercise the protocol. No independent external custody, live source erasure, real provider retirement, durable recovery, production capacity or transfer approval is established. A restored instance requires a separately controlled identity check. Keep the target closed on any mismatch. Never repeat a claimed transfer to repair an ambiguous commit. Only temporary data directories were removed. No server access, schedule changes, cost, commit or deployment.
