# Evidence Pack WI-20261220-ATS-140

## Summary and scope

2026-12-20 KST, se, Windows, main 207627434fa350a8908f9d4eb02d1115a9ce9496 with concurrent changes. Original ⑮, following WI131 and WI133. The opt-in PC branch is implemented and covered in isolation. Keep ⑱ on HOLD.

## Evidence

- [SalesRelease](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesRelease.java#L16) dispatches the exact --pc-test argument. [Gradle](../../build.gradle#L193) isolates ats-pc-15-20261220 output at build/sales-pc-java. No arguments keep HOLD. [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java) only exposes three package-local validation helpers.
- [SalesPcTest](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcTest.java#L33) supplies Korean terms, privacy, marketing, hash-bound signup and exact TEST properties to the existing app. Read only the six ATS_11B fixture inputs and ATS_PC_GMAIL, ATS_PC_ADULT_ATTESTED=1, ATS_PC_CLIENT_KEY, ATS_PC_SECRET_KEY, ATS_PC_CLIENT_SHA256, ATS_PC_SECRET_SHA256 and ATS_PC_SMTP_PASSWORD. Require independent lower-case SHA-256 pins. The designated contact is the sole test inbox. No scheduled jobs. Register WI137 SalesPcOrders once. Signup uses AuthenticatedBillingRelay to require successful SMTP authentication before sending.
- [SalesPcAccess](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesPcAccess.java#L40) checks fixture receipt, DB control record and UUID, synthetic catalog, current users, exact routes, mode, host, origin, consent and verified buyer 3. Trial startup and verification consume exclusive pc-started and pc-verification files. A failed registration can require review even if no message was accepted.

## Tests and commands

~~~powershell
New-Item -ItemType Directory -Force build/wi140 | Out-Null
Set-Content -Encoding ascii -LiteralPath build/wi140/test.gradle -Value "allprojects { afterEvaluate { layout.buildDirectory.set(layout.projectDirectory.dir('build/wi140/output')) } }"
$env:ATS_SALES_RELEASE_ID='ats-pc-15-20261220'
.\gradlew.bat --offline --max-workers=2 --project-cache-dir build/wi140/project-cache -I build/wi140/test.gradle -PsalesRelease=true --console=plain test --tests '*SalesPcAccessTest' --tests '*SalesReleaseTest' --tests '*RestrictedSalesTest' --tests '*SalesJourneyTest'
~~~

[SalesPcAccessTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesPcAccessTest.java) 24, SalesReleaseTest 10, RestrictedSalesTest 16 and SalesJourneyTest 20 all passed, zero skipped. XML build/wi140/output/test-results/test. Gradle 42s with existing deprecation and unchecked warnings. No real DB, operator inputs, SENS, provider, inbox, or browser verified by this WI.

The authenticated PC mail sender read timeout was subsequently increased to 45 seconds for the 35-second bounded submission worker. Repeated the same four suites in 16s, all 70 passed. Existing modes keep their original timeouts.

## Risks, rollback and follow-up

Keep entry disabled to roll back. Do not clear launch or verification claims to retry. Compare unknown outcomes before disposal. WI141 covers synthetic integration, WI142 the restricted relay and WI143 the operator wrapper and cleanup. No ⑱ rebuild or deployment.

## Reference documents

[Handoff](WI-20261220-ATS-140-handoff.md) and [REQ-031](../user/REQ-20261220-ATS-031.md). MA injection per .claude/config/context-injection-rules.json, se implementation. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md.
