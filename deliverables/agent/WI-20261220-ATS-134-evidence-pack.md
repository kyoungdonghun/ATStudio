# Evidence Pack · WI-20261220-ATS-134

## Summary and scope

Original ⑮, Windows local se verification on 2026-12-20 KST, main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working changes. The sales-only advisor reuses the existing confirmation transaction and limits one isolated order to one issued-key attempt and at most one paid attempt. No default registration, schema, dependencies or ordinary application changes. [Summary](../user/WI-20261220-ATS-134-summary.md).

## References

[Handoff](WI-20261220-ATS-134-handoff.md), [REQ](../user/REQ-20261220-ATS-031.md), WI-100, WI-123, WI-130, WI-131 and WI-132 scope. MA context per .claude/config/context-injection-rules.json, se [0]. Tier 0 docs/standards/{core-principles,documentation-standards,development-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md. The merchant pin format follows scripts/validation/feature-trial/hosted_toss_trial.py lines 108–120. Only the algorithm and input contract were consulted.

## Evidence and DoD

- [SalesTestConfirmation](../../src/salesRelease/java/com/atstudio/atstudio/service/SalesTestConfirmation.java#L58) requires an independent adult attestation, verified Gmail owner and two independent TEST key fingerprints. The customer ID comes from the authenticated and stored account. PC callbacks are fixed to 127.0.0.1 port 19413. Each provider operation requires scheduling off, the official issue and charge URLs and exactly one recurring provider.
- Lines 87–177 limit prepare and consent, recheck owner, exact plan ID 1, individual STANDARD monthly KRW 9,900 now and next, customer, checkout ID, canonical quote, accepted terms and prior attempt. The sales evidence checks still run. The existing PaymentCommandTransactionService.claimBillingConfirm locks the agreement and order, stores the provider attempt and commits REQUIRES_NEW before calling Toss. The single-order database check deliberately refuses multiple orders. A new database is a new scope and cannot recover a failed or unknown trial.
- Lines 178–256 require current committed PROCESSING and first provider idempotency key before issue and charge. The synchronous scope is cleared on every exit. Email and name are omitted from the charge. Automatic cleanup attempts stop at the connector, including the storage failure and declined charge branches. Review any retained key separately. No provider lookup, refund or automatic retry.
- [SalesTestConfirmationTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesTestConfirmationTest.java#L96) runs actual JPA, quote, prepare, confirmation and settlement code on disposable H2 in MySQL mode. A test-only provider overrides every HTTP operation. Tests cover a simultaneous duplicate while issue is in flight, stale persisted attempts, failures, altered evidence, merchant change after issue, direct connector refusal and single completion.

## Commands and tests

PowerShell from the repository root. The ignored Gradle initializer directs output to build/wi134/final.

    $env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
    New-Item -ItemType Directory -Path build/wi134 -Force
    Set-Content build/wi134/final.gradle "allprojects { afterEvaluate { layout.buildDirectory.set(layout.projectDirectory.dir('build/wi134/final')) } }"
    .\gradlew.bat --offline --no-daemon --max-workers=2 --init-script build/wi134/final.gradle -PsalesRelease=true test --tests "*SalesTestConfirmationTest"

Initial compile passed. The first run failed 22/23 during repeated H2 fixture reset because sales_entitlement_decision still referenced sales_entitlement. The child now drops first. Direct connector and concurrent duplicate retests passed 2/2. A subsequent compile saw the concurrently edited WI140 entry before SalesPcTest was present. The prior corrected class output was used once with -x compileJava -x compileTestJava for the full 23/23, zero errors or skips. See build/wi134/{first,focus,all,frozen}.log and build/wi134/guard.xml. WI137 owns the combined source recompile.

## Limits, rollback and chain

No live or external TEST, email, account, production, receipt, scheduler, browser, Git writes or deployment. The retained-attempt cases preload database evidence rather than restarting an actual process. The scope assumes one isolated empty order ledger, a verified operator decision and trusted merchant pins. HOLD on unknown evidence. Withdraw the PC registration before removing only the new advisor and its tests. Retain all claim records. WI137 binds the approved PC entry and WI130 receipt. WI133 aggregates review.
