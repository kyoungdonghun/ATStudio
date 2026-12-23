# Evidence Pack · WI-20261223-ATS-065

## Summary and scope

2026-12-23 KST · qa-integ · Windows local working tree on main at `bf35a9a66899a2ac6bb9c134e3c814c7697a4565` with existing changes. Closed the independent local review in [REQ010](../user/REQ-20261223-ATS-010.md). No successor in this REQ. Stage ⑭ stays open.

- [x] Check the latest sources and retained results for seven workflows and the separate track status edit.
- [x] Preserve the original source matrix and earlier failed attempts. Test moved source references and wrong controls.
- [x] Confirm both trial exclusions locally. Leave the deployed pilot, download rules, backups and schedules untouched.

## Reference documents

[Handoff](WI-20261223-ATS-065-handoff.md) under `.claude/config/context-injection-rules.json` for qa-integ, tiers 0 and 1 required.

| Tier | Context and use |
| --- | --- |
| 0 | AGENTS.md and docs/standards/{core-principles,documentation-standards,development-standards,glossary}.md for scope and reporting |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md for test limits |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [operations](../../docs/current-operations.md#sales-and-maintenance), [roadmap](../user/REQ-20261220-ATS-031.md), [REQ009](../user/REQ-20261223-ATS-009.md), REQ010, [WI057](WI-20261223-ATS-057-evidence-pack.md), WI058–060 and [WI061](WI-20261223-ATS-061-evidence-pack.md) for counts and prerequisites |
| 2 | [Inventory](../../scripts/validation/sales_held_operations.psv), [WI043 matrix](WI-20261223-ATS-043-evidence-pack.md#ordinary-source-matrix) and WI062–064 below. React guidance and frontend standards apply to the originating reviews. |

## Evidence and test results

Ordinary Chrome to Spring and H2 used local synthetic fixtures. The 12 workflows in WI048 and ten in WI057 plus 2, 10–12, 24, 32–33 give 29 of 37 across runs. Draft 23 already counted. The status-only PUT in `src/salesRelease/resources/integrated-routes.txt` is separate. Conditional 3, 20, 22, 26 and held 1, 15, 27, 34 remain. Both pricing and PC still exclude all 37.

| Owner and reproduction steps | Ordinary JUnit | Other JUnit | Vitest |
| --- | ---: | --- | ---: |
| [WI062](WI-20261223-ATS-062-evidence-pack.md) · member change and ADMIN correction | 146 | 11 candidate service | 139 |
| [WI063](WI-20261223-ATS-063-evidence-pack.md) · ADMIN policy publication | 15 | 1 candidate and 1 release resource marker | 33 |
| [WI064](WI-20261223-ATS-064-evidence-pack.md) · ADMIN upload, retry and status | 67 | 20 catalog and 24 release source | 112 |

Independently counted `testcase` elements against suite totals under `build/<run>/test-results/test/TEST-*.xml` for wi062-ordinary, wi062-sales-final, wi063-ordinary, wi063-candidate, wi063-release, wi064-browser-01, wi064-catalog-01 and wi064-sales-02. Zero failures, errors or skips. The 228 ordinary executions include two pairs of matching display names. SubscriptionUpgradeCommandIntegrationTest.java at 304 and 352 has two distinct methods parameterized on differentTarget. Count both methods. Read `build/wi062-ui/final.log`, `build/wi063/frontend-all-final.log` and `build/wi064-independent-01/vitest-all.log` for 284 passing executions. Exclude earlier attempts. MA separately reported frontend `npm run typecheck` exit 0 and 99/99 Vitest passes in four files at 22:47:17 KST covering adminSubscriberGaps, domain APIs and PC/pricing. Exclude those 99 from the sum due to overlap. WI065 did not repeat Gradle or Chrome.

- [Sales repair check](../../src/main/java/com/atstudio/atstudio/service/AdminSubscriptionCorrectionService.java#L391) and [paid evidence](../../src/salesCandidate/java/com/atstudio/atstudio/service/SalesOrderEvidence.java#L126) restrict repairs to the verified current paid plan, cycle and expiry. Preserve status, pending choice, agreement, grant and payment history. A zero upgrade alone does not prove a paid repair target. Hold uncertain outcomes. Handle refunds and post-refund correction separately. WI062 checked paid restoration in a wired H2 service test. Its ordinary browser runs checked both displayed prices and conditional notice queuing.
- [Campaign editor](../../frontend/src/pages/admin/MailCampaignsPage.tsx#L270) clears unsaved content across advertising and policy switches. WI063 checked repeat publication, cohort changes and one simulated delivery for each of three policy kinds. Operators still review wording and affected recipients. The marker tests used ordinary classes with separate resources.
- [Sales recording](../../src/salesRelease/java/com/atstudio/atstudio/service/SalesRecordingController.java#L52) and [track status](../../src/main/java/com/atstudio/atstudio/service/TrackService.java#L545) require a verified READY recording for integrated reactivation. WI064 preserved six associations or history rows, original and stream through ordinary status changes. Cancelling a pending replacement leaves integrated reactivation blocked even with a playable prior stream. No approved trial recovery path exists for CANCELLED. Do not edit registration evidence, replay the cancelled operation or delete the track.

## Changes and commands

- `python -B scripts/validation/sales_held_workflows.py` first failed HTTP 2. WI043 line 1555 also pointed at cancellation while the generic control check still accepted a click. Updated LINE_MOVES for the member page, correction modal, userSubscriptions, AdminSubscriptionCorrectionService, campaign page, upload page and TrackService including deletion 34. Kept controller 46 and service 135 for row 2. Required the actual plan-change and upload submission handlers. Final pass for 37 source rows, 36 UI calls, one standalone API and 37 service markers.
- `python -B scripts/validation/test_sales_held_workflows.py` passed four test methods including five additional shifted sources and two same-page wrong actions. All counterexamples are in memory.
- `python -B scripts/validation/sales_held_check.py` passed 171 relay comparisons, 132 pricing entries, 37 holds, two separate exclusions, 12 PC routes, 58 router declarations and 21 admin routes. Inventory only, without the optional full JUnit input.
- `python -B -m unittest discover -s scripts/validation -p 'test_sales_*relay.py'` passed 41 stubbed cases.
- Updated stage ⑭ in docs/current-operations.md, REQ010 decision and completion, this evidence and the [summary](../user/WI-20261223-ATS-065-summary.md).

## Risks and rollback

No release deployment or integrated sales browser run. Actual scheduling, provider delivery and receipt, real payment, production MySQL behavior, rights per track and release readiness remain unverified. The offline checks cover source and test fixtures only. For rollback, revert the matching source-line mappings and regression cases with their respective WI062–064 changes. Restore the previous decision wording if superseded, preserve all evidence and both trial holds. No data or runtime rollback.
