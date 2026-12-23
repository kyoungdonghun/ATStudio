# Evidence Pack · WI-20261220-ATS-034

## Summary and scope

CR, 2026-12-20 KST, Windows local main 2076274 plus uncommitted changes. [REQ](../user/REQ-20261220-ATS-012.md) · [Handoff](WI-20261220-ATS-034-handoff.md) · [Summary](../user/WI-20261220-ATS-034-summary.md).

- [x] Independently traced the local release boot, Spring MVC restrictions, recording identity, purchase preparation and confirmation, annual preview, and playback.
- [x] Repaired mismatched launch, overbroad request admission, permissive scalar conversions, duplicate recording data and original-file playback. Rebuilt a separate local JAR with no deployment or operational access.

## Injected references

Routing per .claude/config/context-injection-rules.json. Tier 0 core-principles, development-standards, documentation-standards, glossary. Tier 1 security-policy, quality-gates and access-control-policy. Tier 2 docs/index.md, WI024 design, WI031-033 implementation evidence. Separate checks on projection and browser are owned by WI035-037.

## Evidence pointers and findings

- [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L106). The previous digest-only check accepted the reservation itself as proof after an interrupted database commit. Require distinct real files named reserved and receipt, matching lowercase bytes, launch ID, actual database name and server UUID, and exactly the two expected live verified fixture principals. Reject trial or pending storage work. Re-evaluate before serving each admitted call. Standard HOLD remains the no-argument entry.
- [Request restriction](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L218). Reject HEAD, queries, noncanonical path IDs and unused operations such as refresh and batch hydration. Restrict deserialization to avoid silently truncating a fractional generation or treating a string as affirmative consent. Order consent still checks five explicit confirmations and renewal acceptance, owner, quote and expiry. Preview is admin-only. Confirmation, refund execution, original downloads and schedulers stay off.
- [Recording checks](../../src/salesRelease/java/com/atstudio/atstudio/service/SalesRecordingController.java#L48). The shared Track.listeningAudioFile fallback can select the original. Validate distinct MP3 bytes against all originals after launch checks on the frozen local copy. Require a stable separate file, track binding and generation for subsequent ranges. Reject registration ambiguity even if one generation appears to match. Do not require an ISRC for playback. Never read every original for each seek. Purchase preparation and consent still check current source hashes.
- [RestrictedSalesTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/RestrictedSalesTest.java) and [SalesRecordingTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesRecordingTest.java). Use mock MVC requests, H2, synthetic byte arrays and owned temporary files. Missing stream on initialization fails, matching original bytes and cross-track aliasing are blocked, changed metadata blocks subsequent access, and repeated reads do not reload the originals.

## Commands and results

Child PowerShell environment ATS_SALES_RELEASE_ID=ats-local-11c-20261220. Run from the repository root.

- Initial version using per-request catalog hashing passed 27 cases. Replaced that check with a startup snapshot. First post-change run failed one H2 case because the test table lacked audio_generation. Added that fixture column and ran the individual SalesRecordingTest.streamRequiresDistinctPlaybackFileAcrossCatalog successfully.
- Final `gradlew.bat --offline -PsalesRelease=true prepareSalesRelease test --tests '*SalesReleaseTest' --tests '*RestrictedSalesTest' --tests '*SalesRecordingTest'` passed. Local build/sales-release/test-results/test XML showed 10 + 16 + 2 tests, zero failures, errors or skips. JAR SHA-256 18fb4c035b5cf13a6eaadca7adf6308e29fe5372cadb99f178d4e7a0f062c98d. WI037 owns separate assembled fixture results.

## Risks and rollback

This is for a frozen disposable catalog and two synthetic principals only. The file snapshot uses identity, timestamps and size for repeat access. It assumes exclusive writes and does not detect arbitrary tampering preserving all metadata. Registration and consent still hash the active catalog synchronously in this small test. Shared application, B2 and ordinary preview code are unchanged. No verified external custody, live cutover, provider, production key management, large catalog or restore to a different MySQL instance. A new instance requires separately verified rebinding. Stop the test process and use default HOLD with its matching bundle. Never reuse an older control schema to resume a partial projection.
