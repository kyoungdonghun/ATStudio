# Evidence Pack | WI-20261223-ATS-006

## Summary
Sales registration requires an explicit 19+ declaration in the local sales modes.

## Scope and DoD
- [x] Keep the candidate preview non-submitting and separate the sales and B2 declarations.
- [x] Check JSON input and reject missing or invalid sales declarations before saving or sending mail.
- [x] Align the journey, storefront and designated PC fixtures. Preserve identity, policy and marketing restrictions.
- [x] Leave reviewed pins and packaged artifacts alone.

## Reference documents
The [handoff](WI-20261223-ATS-006-handoff.md) supplies the context for se, registration implementation under .claude/config/context-injection-rules.json.

| Tier | Pointers | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and quality |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md | Guard boundaries |
| 2 | docs/index.md#current-decision-entry, .agents/skills/react-best-practices/AGENTS.md, docs/standards/frontend-standards.md | Baseline and UI |
| 2 | [REQ](../user/REQ-20261223-ATS-001.md), [prior REQ](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI002](WI-20261223-ATS-002-evidence-pack.md) | Decisions and gaps |

## Evidence pointers
Java paths use src/<source set>/java/com/atstudio/atstudio/.

- main/dto/user/RegisterRequest.java setAdultConfirmed and main/service/UserService.java validateRequiredConsents apply the sales marker and literal boolean check. No persistence change.
- salesRelease/config/{SalesJourney,SalesPcAccess}.java buyer guards require the new declaration. salesReleaseTest/config/{SalesJourneyTest,SalesPcAccessTest}.java cover legacy-only rejection and success. test/service/UserServiceTest.java covers missing, false, null, numeric and string values with no repository or mail interaction.
- frontend/src/api/auth.ts and frontend/src/pages/auth/SignupPage{,.test}.tsx cover the preview, ordinary form, B2 and mocked sales forms. frontend/src/salesRelease/{journey.ts,journeyEntry.tsx,journey.test.ts} propagate the checked value and reject a missing declaration before signup.
- scripts/validation/{sales_journey.py,sales_storefront_browser.cjs,sales_pc/browser.cjs} use the sales field or checkbox. The PC fixture checks the request excludes the B2 field.

## Commands and tests
Local Windows, se, 2026-12-23 KST. No test failures. Initial PowerShell search globs passed literally to rg failed and were replaced with directory searches and -g filters.

- With ATS_SALES_RELEASE_ID=ats-local-14r-20261220 run gradlew.bat --offline -PsalesRelease=true test --tests '*SalesJourneyTest' --tests '*SalesPcAccessTest' --tests '*UserServiceTest' -x bootJar. Passed 20 + 26 + 80 respectively under build/sales-journey-java/test-results/test. PC access ran as a unit fixture in this source set.
- From frontend run npm.cmd test -- src/pages/auth/SignupPage.test.tsx src/salesRelease/journey.test.ts src/router/TrialSessionBoundary.test.tsx. 88 passed initially and 90 passed after adding the two direct sales form tests. npm.cmd run typecheck passed both times.
- node --check on each changed CJS and Python ast.parse on sales_journey.py passed. Syntax only.

## Risks and rollback
The declaration cannot verify ages or establish guardian or purchase consent. Keep minors and public registration closed. No packaged PC or storefront execution, provider mail, payment, private evidence, external access or reviewed pin update. Require independent review of changed browser scripts and future artifacts before any operational use. To roll back, keep signup on hold and revert only this WI's listed registration edits together. No database change is needed.
