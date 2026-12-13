# Evidence Pack · WI-20261212-ATS-024

CR · 2026-12-12 KST · Windows · main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with shared, uncommitted changes. [Handoff](WI-20261212-ATS-024-handoff.md) · [Approved scope](../user/REQ-20261212-ATS-004.md) · [Summary](../user/WI-20261212-ATS-024-summary.md)

## Summary and scope

- [x] Review the seven-date offline plan, server publication and PC receipt checks. Reproduce the repository mismatch, have its owner fix the signer and independently retest rejection.
- [x] Cross-check the pinned candidate and the two MySQL recovery records. Review the independent withdrawal witness, pending work, file manifests, cleanup and negative controls.
- [x] Review playback on a restored JAR, synthetic freeze recovery and the separate capture with a verified release. Distinguish the database import from the additional snapshot readback.

## Reference documents

Handoff pointers under .claude/config/context-injection-rules.json for CR, review, required tiers 0 and 1 plus the task references.

| Tier | Inputs and purpose |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for evidence, Python tests, document references and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md for custody, masking, review and rollback |
| 2 | docs/index.md current decision entry, [WI001](WI-20261212-ATS-001-evidence-pack.md), [original schedule](WI-20261204-ATS-001-evidence-pack.md), WI-20261212-ATS-011/012/014/016 and [WI020](WI-20261212-ATS-020-evidence-pack.md) for the completed pilot, B2 identity, erasure, prior acceptance and release hold. REQ004 and WI021–023 for the present scope. scripts/deployment/{backup,b2_nginx.py}, scripts/validation/synthetic-full-restore and src/main/resources/schema.sql for implementation. |

## Evidence pointers and review findings

WI024 owns this pack, the linked summary and the completion entry in REQ004. WI021 and WI023 owners corrected their respective tools. All owner logs below are local, ignored files. CR repeated the focused tests and independently checked local byte identities and structured receipts. CR did not start a second copy of the full database or application rehearsals.

### Identity and scheduled results

1. Recomputed SHA-256 for the [WI020 inventory](../../build/WI-20261212-ATS-020/SHA256SUMS) and each of its 153 relative paths, also requiring exact candidate file membership. The inventory digest was `91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6`. The JAR digest was `ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75`. ZIP inspection found the B2 marker and exact byte equality for all 751 main classes in the WI022 output. The packaged schema matched the checkout SHA-256 `582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca` and 52 distinct table names.
2. [WI021](WI-20261212-ATS-021-evidence-pack.md) uses a synthetic backend, temporary claims, an in-memory transport and SQLite, and a stub alert sender. Its [preview](../../build/WI-20261212-ATS-021/preview.json) parsed identically to Plan().report(). The seven KST dates, 12 decimal GB per attempt, 14 initial synthetic points, eight exact new paths and inactive PC specification are bounded rehearsal inputs. The existing Linux fixture still models B1 services. The separate B2 preflight checks declarations.
3. **Corrected finding.** CR wrapped backup_runtime.atomic_json only inside a synthetic OfflineCycle. Replacing last_good.repository_id with a different valid digest and recomputing the receipt digest originally produced VERIFIED. The projected PC packet omits the repository ID. [check_release](../../scripts/deployment/backup/successor/plan.py) now binds the full server state to the repository ID in the claim-bound configuration before signing. Repeating the same fault produced REPOSITORY_MISMATCH, no publication and MISSING_RECEIPT on the PC. [Before](../../build/WI-20261212-ATS-021/repository-before.log) · [After](../../build/WI-20261212-ATS-021/repository-after.log).
4. **Historical guard remains active.** The controller's broader daily run reported four ORIGINAL_BUNDLE_OR_ROLE failures on this checkout. CR repeated [historical_regression.py](../../scripts/deployment/backup/successor/historical_regression.py). The checkout package `5e178cdbaa9dd6ed4a6a1bcb382a57fe18a64dfd5e31c77f1e6aa20f82e17e91` was rejected. Reading only backup_runtime.py from the above Git revision into a temporary directory reproduced the pinned package `d234459eea7e0eef5ab26bd10a0bf493baa7e1c920190a240c553e9365712237`. All four handover cases passed in that historical context. The temporary input was removed and the checkout digest stayed unchanged. The four checkout failures remain recorded.

### Database recovery and erasure

CR checked [WI022](WI-20261212-ATS-022-evidence-pack.md) script and log hashes, decoded each final JSON receipt and compared table names with the packaged schema. The row-count and row-hash maps each had the exact 52 keys. Both SQL file hashes matched their original dump digests. The two disposable snapshot IDs differed. The raw re-dumps are compared by executable structure and row multiset, with the narrow charset rule in [online_restore.py](../../scripts/deployment/backup/online_restore.py).

| Owner record | Verified scope |
|---|---|
| [Withdrawal](../../build/WI-20261212-ATS-022/run-01.log) | 46 rows across 33 populated tables, four public and two private files. The later witness is outside the snapshot. The old head is rejected. WI012 replay removes the withdrawn account and three exclusive files, retaining the three shared or protected files. |
| [Populated](../../build/WI-20261212-ATS-022/populated-01.log) | 65 rows across all 52 tables, 104 FK columns checked on both sides, four public and four private files. The pending cleanup row and file travel together. No worker was started against these records. |

Each fixture starts an empty database after its source stops. The helper checks the temporary datadir and the tests check different server UUIDs. No run or all-table sandbox directories remained under WI022. The separately transferred witness shared this PC with the snapshots. Physical independence and protection against joint rollback remain open.

**Pending deletion boundary.** The 65-row fixture explicitly copied the entire synthetic tree, including the pending private file. [StorageCaptureReferences.snapshot](../../src/main/java/com/atstudio/atstudio/service/storage/StorageCaptureReferences.java#L32) does not require a file referenced only by b2_trial_file_cleanup. [B2TrialWorkGate.verifyStartup](../../src/main/java/com/atstudio/atstudio/service/B2TrialWorkGate.java#L52) blocks startup with any remaining cleanup row. Reconcile the latest ledger and pending files offline, verify zero remaining cleanup rows and recheck the head and membership before reopening. WI023 starts with an empty queue.

### Application and media

[WI023](WI-20261212-ATS-023-evidence-pack.md) used another 52-table database with eight rows, separate media and an empty trial history. It did not serve the withdrawal or populated-payment fixtures. The first SELECT-only cold start failed. The ordinary startup recovery path performs a locking read. The cold fixture adds LOCK TABLES to SELECT, with an empty recovery queue. The frozen restart keeps SELECT alone. The roles deny INSERT, UPDATE and DELETE. These privileges describe the test fixtures only.

**Readiness correction.** CR identified that StorageIntegrityStartupGuard runs before the ApplicationReadyEvent recovery listener. The owner added scoped ApplicationAvailabilityBean diagnostics. CR checked two ACCEPTING_TRAFFIC markers with seven audited references before their respective mailbox checks in the [final trial](../../build/WI-20261212-ATS-023/trial5.log), SHA-256 `fe9f2fbaa65b88bf1a99e5640b60e753e0717cd662ba5486f8b238481d9b28a9`. No temporary test directories remained. The frozen reader ended before the next periodic recovery pass.

CR checked the two restored manifests, distinct snapshot IDs, JAR, matching media hashes, receipt references to the second snapshot, SQL, references and content manifest digests, both process diagnostics and the final HTTP report. The frozen case exercised ABORT and EMPTY. The cold case progressed through FREEZE, a fresh 52-table dump, six references, SEAL, PINNED, local restic restore with verification, RELEASE and EMPTY. The second dump was read back without a second database import. Its release receipt retains restore_verified=false. A simulated readback error stopped before publication and release.

Both roles produced identical HTTP outcomes. Anonymous list, detail, tags and cover checks passed. The entire 33,061-byte MP3 and three 256-byte ranges matched the pre-backup source. An out-of-bounds range returned 416. Nine anonymous disabled, direct or private requests returned 401 or 404. This establishes decoded local media and HTTP content checks. Browser playback, audio hardware and authenticated downloads were outside this trial.

## Commands and tests

CR ran these from the checkout root using the test skill's focused reporting for the existing Python unittest suites. The JDK guard probe calls permission checks without making a connection. Earlier overlapping runs are excluded from counts.

```powershell
python -I -B -m unittest discover -s scripts/deployment/backup/successor -p 'test_successor.py' -v
python -I -B -m unittest discover -s scripts/validation/synthetic-full-restore -p 'test_b2_*roundtrip.py' -v
python -I -B scripts/deployment/backup/successor/historical_regression.py
```

| Suite | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Successor | 16 | 0 | 0 |
| B2 ledger and media | 10 | 0 | 0 |
| Historical package only | 4 | 0 | 0 |

The controller also reported 36 guarded-backup and eight B2 proxy tests passing. No code from the original worker was overwritten. This review used no provider, VPS, real account, installed task or Git mutation.

## Limits, follow-up and rollback

- [WI001](WI-20261212-ATS-001-evidence-pack.md) recorded the elapsed December 5–11 pilot and disabled observer. No future run is established here. The early HOLD handling and repository check belong to the offline successor. A native B2 worker still needs both protections, its own release bindings, actual inventory, dated authority and cost checks, authenticated nginx routes, scheduled task, monitor receipt and alert delivery. Preserve historical IDs, approvals, claims and evidence.
- WI021 allows a 64 MiB dump. The SQL comparison helper limits each input to 16 MiB and one million tokens. Check both actual dump sizes and parser limits before relying on this process for larger data. The small synthetic trials provide no capacity estimate.
- Before opening any real restore, keep ingress and outward jobs closed, verify the newest independent erasure authority, reconcile pending data and access denial, and repeat the checks on the actual B2 recovery point. No production or sales approval follows from this review.
- To withdraw the preparation, withhold the successor draft and synthetic tools. Keep the evidence and the old pins. There is no installed change to roll back. WI024 blocks no other WI in this REQ.
