# Evidence Pack · WI-20261223-ATS-067

## Summary

Independent server review found two gaps in the cancelled recording recovery path. The final local regression run passed 29 tests on 2026-12-23 KST, Windows working tree on main at bf35a9a with prior local changes.

## Scope / DoD Check

- [x] Missing source and missing playback resources leave the track inactive with a conflict.
- [x] An existing license must match a recorded sales period by ID, user, track and exact code. A track with no license issued remains eligible. Period history remains checked even when the account no longer holds a license.
- [x] Registration and file mismatch, mixed edits, worker completion, stale claims, activation rollback, initial cancellation and lost snapshot exercised on synthetic inputs.
- [x] No permissions, DDL, deployments, downloads, backups, real users, external calls or Git writes changed.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261223-ATS-067-handoff.md) · [approved request](../user/REQ-20261223-ATS-012.md). Role cr from .claude/config/context-injection-rules.json.

| Tier | Sources and use |
| --- | --- |
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md and glossary.md for scope and traceability |
| 1 | AGENTS.md, docs/policies/quality-gates.md for verification and delegation |
| 2 | docs/index.md, docs/current-operations.md, REQ-20261220-ATS-031, WI064–066 evidence and [WI066 limits](WI-20261223-ATS-066-evidence-pack.md) for the controlled sales fixture |

## Evidence Pointers

- [SalesRecordingController](../../src/salesRelease/java/com/atstudio/atstudio/service/SalesRecordingController.java#L105) handles the existing file adapter's IO error only during recovery. Unrelated technical errors propagate. TrackService throws a conflict when the policy returns false. The surrounding transaction rolls back even if the earlier version was flushed before checking its source.
- [Surviving licenses](../../src/salesRelease/java/com/atstudio/atstudio/service/SalesRecordingController.java#L135) are checked against their period rows before the existing restoration and registration checks. A period-only scan missed licenses with no period. No record is repaired or synthesized by the policy.
- [New contract tests](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesRecoveryContractTest.java#L82) apply the order, refund and license SQL resources to H2 in MySQL mode. LocalStorageService reads temporary synthetic bytes. A fixture stages replacement state, the real transaction service claims it and the admin update cancels it. Replaying the old completion with a reused generation and distinct token cannot publish or release the newer claim. No encoder or live concurrency is simulated by the callback ordering.
- [Existing activation test](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesTrackActivationTest.java#L97) now includes license identity columns in its reduced fixture. Its historical period without a surviving license is still compared and preserved.

## Commands & Outputs

Used the WI066 Gradle init with its build output name changed from wi066-sales-01 to wi067-sales. For the final run from the repository root:

    $env:ATS_SALES_RELEASE_ID='ats-local-13r-20261220'
    .\gradlew.bat --offline --max-workers=1 --console=plain -PsalesRelease=true -I build/wi067-sales/isolated.gradle test --tests '*.SalesRecoveryContractTest' --tests '*.SalesTrackActivationTest' --tests '*.SalesRecordingTest' --tests '*.IntegratedRoutesTest' --tests '*.RestrictedSalesTest'

## Tests

- build/wi067-sales/red.log shows 3 failures in 4 initial tests. Both missing files produced TechnicException instead of a conflict. A surviving license with no period incorrectly allowed activation. The late worker case already passed.
- focused.log passed 4 after correction. final.log and test-results/test XML show SalesRecoveryContractTest 5, SalesTrackActivationTest 1, SalesRecordingTest 2, IntegratedRoutesTest 5, RestrictedSalesTest 16. Total 29 passed, zero skips, failures or errors. The final run includes incorrect user, code and registration cases. No duplicate runs added to that count.

## Risks / Rollback

[RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L354) intentionally rejects replacement uploads and runs no conversion worker. The test establishes service behavior for staged data. It does not demonstrate an end-to-end replacement from the sales browser. The snapshot remains memory-only. Restart during cancellation blocks activation. This run did not exercise MySQL locking, a production build or real media. Revert only WI067 hunks in the two existing Java files and remove the new contract test if needed. Keep WI066, historical results and the existing restrictions. WI069 follows WI067 and WI068.
