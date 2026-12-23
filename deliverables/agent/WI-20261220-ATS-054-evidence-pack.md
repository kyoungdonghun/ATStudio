# Evidence Pack WI-20261220-ATS-054

## Summary

Independent Java review of the integrated local sales release. Windows, 2026-12-20 KST, pg, main 2076274 with working files. [Request](../user/REQ-20261220-ATS-018.md) and [handoff](WI-20261220-ATS-054-handoff.md).

## Scope / DoD Check

- [x] Trace effective method, role, multipart binding and stream handling beyond the route inventory.
- [x] Keep the 125 integrated routes and prior restricted and HOLD behavior. Review ID ats-local-13r-20261220.
- [x] Rebuild and test using only local fixtures. Delegate aggregate replay reporting to WI-057.

## Reference Documents (Tier 0-2)

Inputs per .claude/config/context-injection-rules.json and the pg handoff.

| Tier | References | Purpose |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md, frontend-standards.md | Scope, implementation and evidence |
| 1 | docs/policies/quality-gates.md, security-policy.md, access-control-policy.md, versioning-policy.md | Permissions, quality and isolation |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, WI-050 through WI-053 | Existing contract and previous evidence |

## Evidence Pointers

- [SecurityConfig](../../src/main/java/com/atstudio/atstudio/config/SecurityConfig.java) retains role checks. The allowlist does not override method or ownership checks. [TrackController](../../src/main/java/com/atstudio/atstudio/controller/TrackController.java) binds an optional audioFile on a metadata PUT. TrackService could enqueue a replacement or retire the current audio. [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java) rejects audio parts and unresolved multipart edits in integrated mode. Metadata and thumbnail edits remain eligible.
- [SalesRecordingController](../../src/salesRelease/java/com/atstudio/atstudio/service/SalesRecordingController.java) includes inactive READY rows during integrated playback verification. At request time, the active state, distinct original, verified file stamp, generation and READY checks still apply. Restricted startup preserves the old selection.
- [IntegratedAttachmentPolicy](../../src/salesRelease/java/com/atstudio/atstudio/config/IntegratedAttachmentPolicy.java) checks bound files before question and notice service writes. The prior handlers relied on client limits and broader servlet defaults. One process serializes notice updates through transaction completion so concurrent edits count retained rows. Duplicate or unrelated deletion IDs do not free extra slots. These limits apply only to the integrated fixture.
- [IntegratedRoutes](../../src/salesRelease/java/com/atstudio/atstudio/config/IntegratedRoutes.java) and [build.gradle](../../build.gradle) agree on the revised ID. The early filter sets X-ATStudio-App-Mode and rejects supplied mismatched or repeated markers with 409. Direct local requests need no marker. WI-056 covers the proxy write requirement.

## Commands & Outputs

PowerShell in the repository root, Gradle offline.

    $env:ATS_SALES_RELEASE_ID='ats-local-13r-20261220'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*IntegratedRoutesTest.metadataAndArtworkStayEditableWithoutAudioIngestion'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar test --tests '*IntegratedRoutesTest' --tests '*SalesRecordingTest'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*SalesRecordingTest' --tests '*IntegratedRoutesTest' --tests '*IntegratedAttachmentPolicyTest'

build/sales-integrated-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar SHA-256 4d3b78c7774673d3e3c42a15613d3edd2f32eb67ea9af99bd02da4690bd87715.

## Tests

The initial audio replacement regression failed as expected because the previous guard admitted the file. The focused replay then passed. Final Gradle XML reports 16 restricted, 10 release, 2 recording, 5 integrated route and 2 attachment tests passed, no skips or failures. These include header presence on denial, ID drift, metadata edits, artwork, activation and attachment boundaries.

MA reported a direct packaged synthetic replay. Previously inactive playback returned 403 after activation on the earlier build. Revised playback changed from 403 to 206 after successful activation. Audio replacement returned 403 and both audio hashes remained unchanged. Member edit returned 403. Retained one plus five new attachments returned 413 and one plus four returned 200. Six question attachments or a file one byte over 20 MiB returned 413. A 13 MiB attachment returned 201. No unfinished storage mutations. See WI-057 for combined evidence.

## Risks / Rollback

The serialized edit check assumes one rehearsal process. It does not establish a distributed storage or live operating policy. No claim of native proxy startup, complete role permutations, real payments or mail. No server or backup operations. To roll back stop the local fixture and use the previous isolated restricted package, keeping app, proxy and SPA versions together.
