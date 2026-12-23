# Evidence Pack · WI-20261220-ATS-095

## Summary

Reconciled the independent stage 18 pricing review with the local release, member UI, renewal tests and isolated browser checker.

## Scope / DoD Check

- [x] Match the Java and web artifacts to the corrected decision contract and preserve the previous route set.
- [x] Compare the latest per-member choice against renewal, retry and pre-submission behavior.
- [x] Reconcile the MA's paired Chrome and MySQL outcomes and record remaining release gates.

## Reference Documents

The [handoff](WI-20261220-ATS-095-handoff.md) provides the re role context under `.claude/config/context-injection-rules.json`.

- Tier 0 covers `docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md`.
- Tier 1 covers `docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md`.
- Tier 2 covers `docs/index.md`, `docs/templates/eval-report-template.md` and `.agents/skills/react-best-practices/AGENTS.md`.

## Evidence Pointers

- [REQ-028](../user/REQ-20261220-ATS-028.md), [Korean summary](../user/WI-20261220-ATS-095-summary.md) and this evidence pack are the only WI-095 edits.
- [WI-091 baseline](WI-20261220-ATS-091-evidence-pack.md) documents the earlier build. Its artifact hashes and simultaneous submission results predate the version check.
- [WI-092 Java](WI-20261220-ATS-092-evidence-pack.md) records changes to the controller, agreement and order checks, focused commands, fixture tests and release identity.
- [WI-093 web](WI-20261220-ATS-093-evidence-pack.md) records changes to the pricing API, panel, subscription view and tests.
- [WI-094 integration](WI-20261220-ATS-094-evidence-pack.md) records the Chrome cases, synthetic date adjustments, database assertions and relay checks.

## Commands and Outputs

Windows on 2026-12-20 KST, main at `2076274` plus working files. WI-095 repeated the following read-only checks from the repository root with Python and `ATS_STOREFRONT_PRICING=18`.

1. Parse `TEST*.xml` in `build/sales-journey18-java/test-results/test` and `build/test-results/test` using ElementTree. The 16 release suites contain 164 tests. The candidate H2 suite grew from 56 to 64 with eight outbox checks. The final 228 tests passed with no skips.
2. Open `build/sales-journey18-java/libs/*-sales-release.jar` with zipfile. All 793 application classes under `BOOT-INF/classes/com/atstudio/` match `build/sales-journey18-java/classes/java/main/` byte for byte. The embedded release ID is `ats-local-18-20261220`.
3. Import [sales_storefront_relay](../../scripts/validation/sales_storefront_relay.py), call `routes()` and `assets()`, then compare the embedded pricing list with the local manifest after LF normalization. All 129 prior routes remain. Only `POST /api/user-subscriptions/me/price-changes/{changeId}/decision` was added. Inventory contains 58 pages and 154 web files. The web aggregate hashes the concatenation of each lowercase SHA-256 hex digest, two spaces, URL and LF in URL order.

| Artifact | SHA-256 |
| --- | --- |
| Initial corrected JAR | 6ac93e02ce82f76b4d573a8a47bdc330cfdcda9a9c75aac0851b9eddbdca88ec |
| Corrected JAR with outbox checks | 98f31dcac6efbce27ea677c12a1daef75b47a3b5174b4e9f81f28fd53ae770dd |
| Embedded pricing routes, LF | aa006f00a000839bdaceb382d2b0a206fde55ac62b9ef2fdb718eacc906cde56 |
| Web aggregate | 823fa95f76daec7eb0f92cccf6e262fe052ceaee2eccf573b3e1e5fb78888e5e |
| index.html | b607dbc135888224c20cc72410216bf9e03459b66a2ad29164d03d209b39fd5b |

## Tests

### Independent checks

- WI-092 reproduced three failures. A suspended agreement and a changed renewal date each left an actionable offer. A change to the saved price version after claim still permitted submission authorization. The corrected code rechecks eligibility and the original renewal evidence. Switching Gradle variants removed the release class output during comparison. Rebuilding the classes restored the byte comparison above.
- One simultaneous request now succeeds per observed version. An older acceptance after withdrawal adds no decision or confirmation.
- A follow-up review found that an outbox request could still be selected after the due date changed, before the subscription started or with an inactive plan. Those three cases failed in the first run. The [dispatch eligibility test](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java#L606) checks each of those states, suspension, acceptance, refusal and withdrawal. All seven stale cases were suppressed at claim time after the correction. A valid case could be claimed once.
- WI-093 observed 13 failures in the first 23 checks using the expanded contract against the prior panel. The corrected panel passed 27 focused tests, included in 717 passing tests across 20 files. TypeScript, ESLint, Prettier and the sales storefront build passed. These counts come from WI-093. WI-095 matched the index, main and pricing subscription chunks to its recorded hashes.
- WI-094 passed syntax checks and the same 30 guard cases in each of the default, legacy 15 and pricing 18 modes.

### Renewal behavior

- [Monthly service tests](../../src/test/java/com/atstudio/atstudio/service/RecurringRenewalCommandIntegrationTest.java#L155) call `processDueRenewals` directly with a synthetic due date. An increase from KRW 9,900 to 12,000 resulted in one simulated charge for the accepting member. The silent and declining members were skipped, their agreements suspended and their paid expiry preserved. Withdrawal after claim and before provider submission cancelled the pending order with zero calls. A separate [failed renewal](../../src/test/java/com/atstudio/atstudio/service/RecurringRenewalCommandIntegrationTest.java#L238) had no further attempt after withdrawal.
- [Annual order tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java#L665) call `claimRenewal` directly for KRW 999,000 rising to 1,050,000. Acceptance produced the new order amount. Silence, refusal and withdrawal each yielded zero renewal orders and a suspended agreement. Existing expiry was preserved in all four cases. An earlier approval could not authorize the next revision. [Withdrawal during retry](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java#L546) blocked the next claim or cancelled the claimed order before submission.
- These Java tests cover renewal decisions and provider boundaries. The browser checks below exercise member actions in MySQL. The isolated browser fixture does not run a recurring job.

### Paired local runtime

With the initial correction in JAR `6ac93e02…`, the MA ran the following command from the repository root using the pricing override and synthetic MySQL and provider fixtures.

    python -B -u scripts/validation/sales_storefront_browser.py monthly-decision annual-decision monthly-revision annual-revision monthly-retry annual-retry

All six Chrome cases passed with exit 0. The decision cases persisted refusal, acceptance and withdrawal through reload. The revision cases retained a prior approval while selecting a second, separately dated offer. Retry cases shifted synthetic dates into the period after paid expiry, allowed withdrawal only and preserved zero downloads and licenses. The date and historic approval fixtures use SQL. A confirmation in the outbox is evidence of queueing only.

The MA also tested simultaneous HTTP requests after registration, an annual synthetic purchase and one download in disposable MySQL. With the same member, change and initial `decisionVersion=0`, ACCEPT succeeded and DECLINE returned 400. Exactly one decision and one CHANGE_CONFIRMED row persisted. After withdrawal, the earlier approval version failed on resubmission. The original download hash and single simulated charge remained unchanged. The winning request in this run does not establish an ordering guarantee. No test listeners remained on ports 18083 or 18084. The MA recorded a clean `git diff --check`.

The MA repeated all six Chrome cases after the outbox correction. Each case reported the same final JAR identity `98f31d…70dd` and the combined run exited 0. The verification counts six distinct cases.

The final JAR repeated the concurrent MySQL trial with ACCEPT 200 and DECLINE 400. One decision and one pending confirmation persisted before withdrawal. Replaying the stale acceptance failed. The final decision remained WITHDRAW, the redownload digest matched and the simulated charge count remained one. The trial exited 0. The MA observed zero listeners left on ports 18083 and 18084 and exit 0 for the following check.

    git diff --check -- build.gradle frontend/src frontend/vite.config.ts src/main src/salesRelease src/salesReleaseTest src/salesCandidate src/salesCandidateTest scripts/validation

## Risks and Rollback

The three-day retry interval grants no extra paid usage. This review covers withdrawal before submission authorization. A later withdrawal cannot recall an already authorized provider request. The UI uses the browser clock for the Korean date. A clock mismatch can result in refusal.

Keep release on HOLD. Live scheduling, provider authorization, financial settlement, email delivery, actual announcements and deployment remain outside these tests. Production, its download restriction and the backup schedule were untouched. To revert the isolated run, stop the fixture, clear the pricing override and restore the earlier matching Java, web and relay together.
