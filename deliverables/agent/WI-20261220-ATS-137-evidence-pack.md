# Evidence Pack · WI-20261220-ATS-137

## Summary and scope

Original ⑮. WI137 owns the order, consent, confirmation and single receipt binding. WI140 owns the separate PC application entry, member and SMTP policy. Local Windows se verification, 2026-12-20 KST, main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working changes. [Summary](../user/WI-20261220-ATS-137-summary.md).

## References

[Handoff](WI-20261220-ATS-137-handoff.md), [REQ](../user/REQ-20261220-ATS-031.md), WI-123/130/131/132/134 and WI-140 handoff. MA injection per .claude/config/context-injection-rules.json, se [0]. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md. No UI changes.

## Evidence and DoD

- [SalesPcOrders](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcOrders.java#L20) adds an explicit initializer hook. The PC entry supplies its verified Gmail selection, adult attestation and two merchant pins. Startup checks scheduler absence, merchant, callbacks and the actual advisor on the billing application service, evidence service and provider. No ordinary component registration. The sole successful completion invokes WI130 for its exact owner and order. Never dispatch a batch. A local exception after payment prints only a review marker. A claimed but unconfirmed relay result remains UNKNOWN. Neither permits a repeat confirmation.
- [SalesPcOrdersTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesPcOrdersTest.java#L53) exercises advisor registration and startup refusal on missing proxy or enabled scheduling. [WI134](WI-20261220-ATS-134-evidence-pack.md) covers actual order transactions. [WI130](WI-20261220-ATS-130-evidence-pack.md) covers the receipt proof. These are separate local tests. WI141 connects them inside the dedicated PC application.

## Commands and tests

Use the isolated build initializer in [WI134](WI-20261220-ATS-134-evidence-pack.md) from the repository root.

    $env:ATS_SALES_RELEASE_ID='ats-pc-15-20261220'
    .\gradlew.bat --offline --no-daemon --max-workers=2 --init-script build/wi134/final.gradle -PsalesRelease=true test --tests "*SalesTestConfirmationTest" --tests "*SalesPcOrdersTest" --tests "*SalesTestReceiptIntegrationTest"

Fresh compileJava and compileTestJava succeeded in the combined run. BUILD SUCCESSFUL in 51s. The existing SalesJourneyTest had an unchecked operations note. XML under build/wi134/final/test-results/test and build/wi134/combined.log show 23 confirmation, 2 registration and 18 receipt tests. All 43 passed with no failures, errors or skips. Counts overlap WI134 and receipt work.

## Limits, rollback and chain

No external key, verification, charge, email, deployment or live user data. The local completion and relay statuses require separate confirmation. Keep the PC entry closed to withdraw its order capability. Preserve order, claim and relay evidence. WI141 checks the combined synthetic application and WI139 retains the external boundary.
