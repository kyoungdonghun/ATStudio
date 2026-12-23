# Evidence Pack — WI-20261220-ATS-113

## Summary and scope

Independent cr review on 2026-12-20 KST, Windows local, [REQ-031](../user/REQ-20261220-ATS-031.md), original steps 14, 15 and 17. Baseline main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus existing changes, including untracked projection scripts. No Git writes.

- [x] Reproduce and correct disagreement between SQL and Java payment comparisons before reservation.
- [x] Recheck rollback, owner isolation and the caller response for unconfirmed password reset mail.
- [x] Keep sales recovery routes and original step 18 on hold.

## Reference documents

[Handoff](WI-20261220-ATS-113-handoff.md) from MA per .claude/config/context-injection-rules.json, cr review. Tier 0 pointers in docs/standards are core-principles, development-standards, documentation-standards, glossary and frontend-standards. Tier 1 docs/policies pointers are quality-gates, security-policy, access-control-policy and versioning-policy. Tier 2 pointers are docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md. Direct evidence [WI-109](WI-20261220-ATS-109-evidence-pack.md), [WI-110](WI-20261220-ATS-110-evidence-pack.md), WI-102 and WI-103.

## Evidence pointers and changes

- [schema.sql](../../src/main/resources/schema.sql#L514) uses utf8mb4_unicode_ci, nullable order references and nullable transaction IDs. [PaymentCommandTransactionService](../../src/main/java/com/atstudio/atstudio/service/PaymentCommandTransactionService.java#L1386) requires nonblank, exactly equal provider IDs. [PaymentOrder.markDone](../../src/main/java/com/atstudio/atstudio/entity/PaymentOrder.java#L260) records confirmation and the subscription. Registration without charge creates no subscription payment at PaymentCommandTransactionService.java lines 726–728 and 947–970.
- **Before** the change, one isolated MySQL source used the setup of [test_payment_finalization](../../scripts/sales_migration/test_rehearse.py#L9) with one confirmed DONE SUBSCRIBE order and exactly one matching DONE payment except for local vs LOCAL transaction IDs. Refresh contents and generators and call transfer. The SQL null-safe comparison returned 1 and its binary equivalent 0. Transfer created both reserved and receipt. The no-reservation assertion failed.
- [project.py](../../scripts/sales_migration/project.py#L160) now rejects an unconfirmed charge, missing references, missing or whitespace-only IDs, byte differences, nonpositive charges, a charge on a zero-value registration and nonzero registration amounts. Terminal refunded evidence is still allowed. Nullable comparisons use null-safe equality. The source gate precedes reservation at line 243. No changes to target contents or rehearsal authority.
- [test_rehearse.py](../../scripts/sales_migration/test_rehearse.py#L9) refreshes review evidence for each of 23 rejected changes and verifies no reservation, receipt, target folders or launch. It also checks the positive finalized refund and zero-value registration fixture.
- [EmailService](../../src/main/java/com/atstudio/atstudio/service/EmailService.java#L130) unchanged. The sole caller [AuthController](../../src/main/java/com/atstudio/atstudio/controller/AuthController.java#L72) has no outer transaction. [PasswordResetConsumptionIntegrationTest](../../src/test/java/com/atstudio/atstudio/service/PasswordResetConsumptionIntegrationTest.java#L160) adds a standalone MockMvc check with the actual controller and Spring transactional service, H2, mocked sales mode and transports. Unknown account, failed submission and subsequently accepted submission returned identical nonempty HTTP 200 bodies. The original token remained after failure and disappeared after acceptance. Lines 134–157 verify ownership, rejection of the failed replacement and one-time use of the previous link.

## Commands and tests

From the repository root, on synthetic fixtures only.

- `.\gradlew.bat --offline --max-workers=2 -PsalesCandidate=true test --tests '*PasswordResetConsumptionIntegrationTest' --tests '*EmailServiceTest'` succeeded. build/test-results/test XML showed 7 and 18 tests, 25 passed, no failures, errors or skips.
- `python -B scripts/sales_migration/test_rehearse.py -v Rehearsal.test_payment_finalization Rehearsal.test_drift_and_success Rehearsal.test_rollback` passed 3/3 in 170.674 s. [isolated()](../../scripts/sales_migration/rehearse.py#L32) starts a separate temporary MySQL data directory on a loopback ephemeral port, verifies its path and shuts down on exit.
- Additional inline python -B check with isolated() and setup(). Insert a single payment_orders row with order_id open, user and plan 1, SUBSCRIBE, TOSS, MONTHLY, amount 100 and expires_at NOW(). For each status READY, IN_PROGRESS, PROCESSING, PROVIDER_SUCCEEDED and PENDING_PROVIDER_CONFIRMATION, refresh contents and generators and repeat the reject assertions from test_payment_finalization. Each of five yielded source pending without reservation, receipt, target folders or launch.

## Working tree identity

SHA-256 of files at verification, raw bytes unless stated.

| File | Digest |
|---|---|
| scripts/sales_migration/project.py | 098072f03065220ada7a955b1f0af415352fab162e3dece354e87394abf8599e |
| Same file normalized to LF | 4df644aa1ad5174d30b05ce8778b2a306124d49982868d4414fe2623f2fc3cfb |
| scripts/sales_migration/test_rehearse.py | 768b78bc077b1fcd65bc9366248f6772ce6a68d0d351317956fe6088664eea0c |
| EmailService.java unchanged | b3bb860f0a35c1086883d4acbc61a416ca9098488c09e43c758038bc1d9cc502 |
| PasswordResetConsumptionIntegrationTest.java | 6d8f33f04a35a8547a76bb51a08258bd258ce2ca0ec1d693a838967bf9ce6099 |

## Risks, rollback and follow-up

- Only a frozen, reviewed B2 fixture was projected. Closure, retirement and reconciliation are seeded. No proof of real closure, provider agreement, external settlement, full graph consistency or production migration. Older incomplete charge evidence now stops projection for review. Registration alone still need not have a payment. Approval to modify source records was neither requested nor exercised.
- MockMvc omits release filters and real delivery. No packaged marker, latency guarantee or MySQL reset transaction claim. An unacknowledged email might arrive with an unusable replacement link. The controller's generic wording is not proof of delivery. Keep recovery routes closed as in src/salesRelease/resources/*-routes.txt.
- Withdraw only the WI-113 payment check and test hunks and the MockMvc test plus imports. Leave WI-109/110 and unrelated work intact, and suspend projection. Historical scripts/sales_isolation/pack.py line 25 remains pinned to 287d3177… . WI-117 should review this snapshot independently before considering a new package.
