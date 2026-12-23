# Evidence Pack · WI-20261223-ATS-064

## Summary

2026-12-23 KST · cr · [REQ-20261223-ATS-010](../user/REQ-20261223-ATS-010.md) · [handoff](WI-20261223-ATS-064-handoff.md) · [user summary](../user/WI-20261223-ATS-064-summary.md)

Reviewed #32–33 and the separate status PUT independently of WI060. Fixed uncertain resubmission, stale editing after cancellation, unnecessary tag replacement and sales activation of unverified recordings. main at bf35a9a66899a2ac6bb9c134e3c814c7697a4565 had existing changes, including WI060. All results apply to local working sources.

## Scope and DoD

- [x] Ordinary administrator upload, failed conversion, retry, explicit activation, cancellation and reactivation. Anonymous and member denials are covered by TrackControllerTest. The pipeline tests cover duplicate retry and stale generations.
- [x] Compare persisted associations, history and media through reversible status changes, including a replacement already claimed by the worker. Keep selected listening tracks protected.
- [x] Separate ordinary playback from the integrated sales recording requirements. Preserve #32, #33 and #34 sales holds. No route or permission expansion, deployment, B2 setting, download policy, backup, scheduler or Git write.

## Injected references

The [handoff](WI-20261223-ATS-064-handoff.md) applies the cr review rules in `.claude/config/context-injection-rules.json` with Tier 0 and Tier 1 required.

| Tier | Inputs and use |
|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` for terminology, layering and traceability |
| 1 | `docs/policies/{security-policy,quality-gates}.md` and `docs/architecture/system-design.md` for boundaries and evidence |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [operating limits](../../docs/current-operations.md), REQ-20261220-ATS-031, REQ-20261223-ATS-009/010, WI057–061 and [WI060 evidence](WI-20261223-ATS-060-evidence-pack.md), its summary and `build/wi060/test-results/test` |
| 2 | React best practices in `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md`, [held inventory](../../scripts/validation/sales_held_operations.psv) and [fixture](../../scripts/validation/held-track/fixture.gradle) |

## Evidence pointers

- [TrackUploadPage](../../frontend/src/pages/creator/TrackUploadPage.tsx) and its test distinguish definite rejections from uncertain outcomes. Ordinary batches skip accepted and uncertain entries. The latter stay visible and link to the management list. [Upload styles](../../frontend/src/pages/creator/TrackUploadPage.module.css) reset fieldset dimensions. This protects the current form, with no persistent deduplication across tabs or newly selected files.
- [TrackEditPage](../../frontend/src/pages/creator/TrackEditPage.tsx) and its test send only edited metadata, replace tags only on an intentional change and restore canonical fields after a non-READY response. An ambiguous save requires checking the management list. The integrated editor prevents activation when processing is missing or incomplete and reports a failed registration check. Existing coverage in `frontend/src/test/coverage/{publicAuthShell,shellCatalogRouterGaps}.coverage.test.tsx` now distinguishes refused and ambiguous writes and exercises separate status submission.
- [TrackService](../../src/main/java/com/atstudio/atstudio/service/TrackService.java#L545) runs the same status logic in both locked update paths. [SalesRecordingController](../../src/salesRelease/java/com/atstudio/atstudio/service/SalesRecordingController.java#L98) contributes a sales-only check for inactive-to-active transitions. It reuses the stream verification, requires READY, a distinct unchanged stream, the matching generation and original digest, a unique recording for this track and a unique valid ISRC. Only this target's original is hashed. The global purchase check remains unchanged.
- [SalesTrackActivationTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesTrackActivationTest.java) exercises the Spring-injected policy with synthetic file bytes and H2. Missing, duplicate, wrong-generation, wrong-hash and cancelled recordings are rejected. A valid record survives a status cycle, and an unrelated missing registration still prevents global catalog readiness without blocking this target. [ListeningDatabaseCatalogTest](../../src/test/java/com/atstudio/atstudio/service/ListeningDatabaseCatalogTest.java#L278) rejects selected edits and stale preparation, then checks unselected cancellation and reactivation without changing publication.
- [Browser driver](../../scripts/validation/held-track/screens.cjs) and [Spring fixture](../../scripts/validation/held-track/HeldTrackTest.java) retain the same editor through cancellation and restoration. The test claims a pending replacement and writes a title change through the service after the editor loads. A repeated inactive request does not advance the generation again. After restoration the actual local encoder produces a late result. The transaction rejects it and releases the obsolete claim. JDBC compares every column in six synthetic rows for likes, playlist entries, album entries, tags, licenses and download events. The source and stream bytes stay equal to their snapshots.

## Reproduction and results

Run from the root with cached dependencies, local Chrome and the [WI060 PowerShell prerequisites](WI-20261223-ATS-060-evidence-pack.md#reproduction-and-results) for `PLAYWRIGHT_MODULE`, `HELD_FFMPEG` and the `Local\ATStudioHeldBrowser` mutex. Keep Gradle runs serialized. Each run used a temporary init script under its own `build/wi064-*/isolated.gradle`. For a fresh run copy the relevant script and change its output directory to a new direct child of `build`. The last init script sets `root.layout.buildDirectory` after project evaluation and supplies the matching `HELD_TRACK_BUILD_DIR`. Sales and catalog test workers inherit only OS paths. Use the fixture's environment allowlist for Chrome. Preserve prior output directories.

```powershell
.\gradlew.bat --offline --max-workers=1 --console=plain -I scripts/validation/held-track/fixture.gradle -I $browserInit test
.\gradlew.bat --offline --max-workers=1 --console=plain -I $catalogInit test --tests '*.ListeningDatabaseCatalogTest' --tests '*.ListeningPreparationTest.preparationPausedStagingAllowsReadAndConcurrentPublicationRejectsFinalAttach'
$env:ATS_SALES_RELEASE_ID='ats-local-13r-20261220'
.\gradlew.bat --offline --max-workers=1 --console=plain -PsalesRelease=true -I $salesInit test --tests '*.SalesTrackActivationTest' --tests '*.SalesRecordingTest' --tests '*.IntegratedRoutesTest' --tests '*.RestrictedSalesTest'
Set-Location frontend
.\node_modules\.bin\vitest.cmd run --maxWorkers=1 src/pages/creator/TrackEditPage.test.tsx src/pages/creator/TrackUploadPage.test.tsx src/components/track/AudioProcessingStatus.test.tsx src/test/coverage/publicAuthShell.coverage.test.tsx src/test/coverage/shellCatalogRouterGaps.coverage.test.tsx
.\node_modules\.bin\tsc.cmd --noEmit
```

| Evidence under build | Result |
|---|---|
| `wi064-independent-01/vitest-red.log` | Initial filter had five failures and two passes. It exposed unrelated metadata sent on title edit, stale fields in two modes, retry of an uncertain upload and one obsolete mixed-edit expectation. |
| `wi064-independent-01/vitest-focus.log`, `vitest-all.log`, `tsc.log` | Eight focused cases passed, then 112 passed across five files with zero skips. TypeScript passed. ESLint with zero warnings passed for six TSX files. Initial Prettier warnings were corrected. Final check passed for those six files and the CSS. |
| `wi064-browser-01/trial.log`, `test-results/test` | 67 passed with zero skips. Controller 36, audio pipeline 20 including ten FFmpeg cases, audio processing service nine, replacement rollback one and browser one. Chrome 159.0.8154.108 on loopback, upload 201, retry 202, three status-only PUTs and one replacement PUT 200. Decoded two seconds, then 404, then two seconds. Six checkpoints passed, no unexpected writes, blocked requests or page errors. |
| `wi064-catalog-01/test-results/test` | 20 passed with zero skips, including the alternate update path and concurrent catalog publication. |
| `wi064-sales-02/test-results/test` | 24 passed with zero skips, including activation one, recording two, routes five and restricted policy 16. The earlier sales-01 result predates the target-only refinement and is excluded from totals. |

## Risks and rollback

Ordinary playback can reuse the original stream after cancellation. Sales activation stays blocked on CANCELLED even if that file exists. There is no approved repair flow in the trial for that case. Do not fabricate READY, replay a cancelled replacement, alter registration evidence or use deletion. Existing controller compatibility permits explicit metadata updates. The distinct-field protection is in the editor and does not arbitrate two deliberate edits of the same field.

Integrated UI evidence is component-level. The sales service and policy were checked separately on synthetic data without a packaged server. No live MySQL, distribution rights verification, commercial music, customer download, real mail, payment or provider calls. Verify rights for every real track before use.

Roll back only these WI064 hunks and the new sales test if necessary. Preserve WI060 edits and evidence, all previous trial records and active holds. There is no migration or runtime configuration rollback. WI065 owns the aggregate review.
