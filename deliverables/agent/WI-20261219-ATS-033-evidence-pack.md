# Evidence Pack: WI-20261219-ATS-033

## Summary (one-liner)
Local sales-candidate track proof records connect a member's stable license UUID to each paid order period actually used for download.

## Scope / DoD Check
- [x] WI-033 for REQ-20261219-ATS-012. Isolated checkout / receipt design 027, 030.
- [x] Lock user and subscription, join exactly one paid order with consent and matching period, count quota by KST day using the quoted allowance. Recheck date after digest.
- [x] Snapshot track generation, title, verified ISRC and SHA-256, plan, scope and versions, paid dates and member/track/license identity in the download transaction. Preserve older rows. No presumption about missing prior evidence.
- [x] Owner-filtered and admin-scoped detail reads expose periods. The ordinary license title and nickname remain current metadata. These records evidence issuance, not playback, completion of transfer or permission to publish a specific project.
- [x] No deployment, backup change, external payment, mail, secret or operating DB access.

## Reference Documents (Tier 0-2)
- Source: WI-20261219-ATS-033-handoff.md. Assignee se, backend implementation. Tier 0 standards core-principles, development-standards, documentation-standards, glossary. Tier 1 docs/index.md and docs/policies/security-policy.md.
- Tier 2: WI-20261219-ATS-027-summary.md section 5 and WI-20261219-ATS-030-summary.md. Terms paragraphs P025 and P282 require ISRC. WI-031 supplies quote, consent and paid period records.

## Evidence Pointers (required)
- Local main 2076274 plus worktree, 2026-12-19 KST. Shared Java package com.atstudio.atstudio.
- src/main/java: service/LicenseEvidence.java, service/DownloadService.java, service/LicenseService.java and dto/license/LicenseResponse.java. Optional evidence implementation. No B2 table dependency.
- src/salesCandidate/java: service/SalesLicenseEvidence.java. Requires candidate resource marker. Same owner, subscription, order amount/currency/cycle, active period and accepted terms required. Missing, ambiguous or conflicting evidence fails closed. No fallback from trial or unknown UUIDs.
- src/salesCandidate/resources/sales-license-evidence.sql adds two tables in a new isolated local schema only. Also load sales-order-evidence.sql. No automatic database initialization. An operator-verified recording mapping must exist before eligible paid issuance. No source keys, audio bytes or contact details in proof rows.
- src/salesCandidateTest/java: service/SalesLicenseEvidenceTest.java. Real candidate SQL in H2 MySQL mode and synthetic payment order rows. DownloadService calls use mocks for JPA repositories, identity and storage.

## Commands & Outputs (if any)
```powershell
.\gradlew.bat --offline -PsalesCandidate=true test --tests '*SalesLicenseEvidenceTest' --tests '*DownloadServiceTest' --tests '*LicenseServiceTest' --tests '*LicenseControllerTest' --tests '*SalesCandidateTest' --console=plain
```
Successful in 51s at 22:13 KST. Read transient build/test-results/test XML before subsequent builds.

## Tests (if any)
59 passed, 0 failures/errors/skips. SalesLicenseEvidenceTest 3, SalesCandidateTest 33, LicenseControllerTest 5, LicenseServiceTest 7, DownloadServiceTest 11. First/repeat/subsequent period, one quota event, immutable prior title, other owner, gap, missing/changed recording, unsupported old license, amount mismatch and overlapping periods. H2 test uses explicit injection, independent of the packaged resource marker. No end-to-end claim about real payment, concurrent production activity or transfer completion.

## Risks / Rollback
Remove only these changes in an isolated working copy and dispose of the disposable fixture. Preserve real evidence if deployed in future. Full-file digest adds a read under locks and does not pin the resource after HTTP handoff. Test large files and immutable delivery before enabling downloads. Current scope is initial purchase and repurchase with an eligible period. Automatic renewal/upgrades and refund correction require subsequent order bindings and effective-rights rules. Named project/channel records and retention rules require policy decisions. Keep originals disabled until verified mappings, storage, redaction and migration are ready.

## Follow-ups
No blocked successor WI in this REQ. Independent review remains separate.
