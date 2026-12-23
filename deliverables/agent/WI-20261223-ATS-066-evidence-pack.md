# WI-20261223-ATS-066 · Sales reactivation

## Summary and scope

2026-12-23 KST, se, local Windows working tree at bf35a9a with WI064 changes. [Approved request](../user/REQ-20261223-ATS-011.md), [handoff](WI-20261223-ATS-066-handoff.md), [prior limitation](WI-20261223-ATS-065-evidence-pack.md). Tier 0 project standards, AGENTS.md, Tier 1 quality gates and Tier 2 docs/current-operations.md apply.

## Evidence

- TrackEditPage sends a standalone active flag. TrackService checks the locked Track in both update paths. The optional sales policy verifies the original READY snapshot, stream stamp and digest, registered source hash, ISRC and all license periods. Track.restoreCancelledRecording requires an inactive cancelled row with no pending file, claim or retained worker file. The final normal activation check runs after flush in the same transaction. A conflict rolls the change back. No new route, database migration, license edit or file replacement.
- SalesTrackActivationTest uses H2, real transaction boundaries, synthetic registration and license rows, mock storage with a temporary playback file. It covers a retained claim, changed stream with matching timestamp and size, changed original and rollback, conflicting license generation, mixed edits, successful restoration and unchanged records, missing snapshot and initial cancellation. It checks the old claim predicate even when a later job reuses the number with a distinct token. No real encoder race was staged.

## Commands and results

Local build directory build/wi066-sales-01, isolated.gradle copied from WI064 with output redirected. The first attempt to edit the test failed on local encoding. The unchanged test then lacked a sales_license_period fixture and one test failed (trial.log). Added the fixture, passed retest.log and expanded mixed-edit and initial cancellation coverage. Final command with ATS_SALES_RELEASE_ID=ats-local-13r-20261220:

    .\gradlew.bat --offline --max-workers=1 --console=plain -PsalesRelease=true -I build/wi066-sales-01/isolated.gradle test --tests '*.SalesTrackActivationTest' --tests '*.SalesRecordingTest' --tests '*.IntegratedRoutesTest' --tests '*.RestrictedSalesTest'

final.log and test-results/test XML show 1+2+5+16 passed, zero failures, errors or skips. From frontend, vitest run --maxWorkers=1 src/pages/creator/TrackEditPage.test.tsx src/components/track/AudioProcessingStatus.test.tsx passed 48 tests (ui.log). ESLint --max-warnings 0 and Prettier --check passed for both TrackEditPage TSX files, npm run typecheck exited 0. python -B scripts/validation/sales_held_workflows.py passed 37 holds.

## Risks and rollback

Restoration requires a retained READY snapshot. A restart while cancelled loses that evidence and activation stays blocked. Generation returns to the registered version. Claim validity also requires current state and matching token. No live MySQL, operating service, backup, payment, download or packaged browser verification. Roll back only WI066 hunks in Track, TrackService, SalesRecordingController, SalesTrackActivationTest, TrackEditPage and its test, and the current-operations sentence. Preserve WI064 and prior evidence. No successor within this request.
