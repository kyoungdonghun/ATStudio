# Evidence Pack · WI-20261220-ATS-096

## Summary

SE verified settlement after a price increase in the existing local candidate service. Only the H2 integration tests and tracking documents changed. Windows main 2076274 with working files, 2026-12-20 KST.

## Scope / DoD Check

- [x] Service-level renewal for monthly and yearly subscriptions, including a simulated decline followed by approval.
- [x] Repeat finalization, repeat worker invocation, pending notices, license evidence, annual refund basis and no-consent cases.

## Reference Documents

Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
REQ/Context: deliverables/user/REQ-20261220-ATS-029.md and WI-20261220-ATS-057 through 095 evidence
Files: scripts/sales_isolation, scripts/sales_migration, scripts/deployment, src, frontend, related records

[REQ](../user/REQ-20261220-ATS-029.md) · [Handoff](WI-20261220-ATS-096-handoff.md)

## Evidence Pointers

[SalesOrderEvidenceIntegrationTest](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java) lines 427–562. The fixture uses a paid subscription, schedules the change and records decisions via PricingConsentService. It shifts synthetic subscription and entitlement dates, price effective date and choice timestamps into the due or retry period. The original payment snapshot comparison starts after this shift. This fixture does not reconstruct every initial quote timestamp. The calendar itself remains unchanged.

## Commands and Outputs

    ./gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest.acceptedIncrease*' --console=plain
    ./gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest.*Increase*' --console=plain
    ./gradlew.bat --offline -PsalesCandidate=true --max-workers=3 test --tests '*SalesOrderEvidenceIntegrationTest' --console=plain

JUnit XML in build/test-results/test/TEST-com.atstudio.atstudio.service.SalesOrderEvidenceIntegrationTest.xml. The last result supersedes earlier runs.

## Tests

The first focused run failed 3/4. Two fixtures attempted new consent after expiry and one submitted a future refund receipt. Moving the timeline after acceptance and separating current refund preview from a projected amount produced 4/4. The first broader run passed 73/74. A new annual retry test failed at SalesRefundPolicy.annual when the license delivery and receipt times overlapped. The corrected test previews before license use and separately verifies rejection at the exact last delivery timestamp. The final focused run passed 10/10. The full class passed 74/74 with zero errors, failures or skips. Focused cases are included.

- Six combinations of monthly/yearly and silence, decline or withdrawal resulted in suspended agreements, zero renewal orders, no extra charge, preserved paid end and a single claimable stop notice.
- Four approvals at 109,900 or 1,050,000 KRW, direct or following a failed attempt, kept the original payment period row and produced one active entitlement from approval to the next anchored renewal date. Repeated finalization and a second scan added no charge. One success notice was claimable and an obsolete failure notice was suppressed. A synthetic recording and license recorded twice under the same grant yielded one history period.
- Annual preview retained the 99,900 KRW monthly list price after a catalog edit. The separate three-month calculation yielded 750,300 KRW with no extras or prior refunds.

## Risks / Rollback

H2 in MySQL mode, test provider, direct renewal service calls, no real scheduler or external transport. License evidence uses in-memory bytes and exercises no HTTP delivery. No real charges, refunds, mail, production, backup, or Git writes. Revert only the new fixture helpers and cases in the indicated range, preserving the prior yearly dueOn setup and all other working changes. Release remains on hold pending independent review.
