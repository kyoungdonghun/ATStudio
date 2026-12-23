# Evidence Pack · WI-20261223-ATS-048

## Summary and scope

2026-12-23 KST · independent cr · Windows main `2a37d8d59adde65b9ab0099c6b94745ad971eb1c`, shared working tree. [Summary](../user/WI-20261223-ATS-048-summary.md) · [Handoff](WI-20261223-ATS-048-handoff.md) · [REQ](../user/REQ-20261223-ATS-006.md).

- [x] Review [WI043](WI-20261223-ATS-043-evidence-pack.md#ordinary-source-matrix) against ordinary routes, callers, controllers and services. Preserve the 37-row inventory and recommendations.
- [x] Review [WI044](WI-20261223-ATS-044-evidence-pack.md) and the fix, extend the checks, run an independent ordinary browser and service trial, and distinguish 12 verified operations from the remaining 25.
- [x] Check both sales client gates without live dispatch. No release, role, schedule or Git changes.

## Reference documents

Applied `.claude/config/context-injection-rules.json` for cr review, required tiers [0, 1].

| Tier | Inputs and use |
| --- | --- |
| 0 | AGENTS.md and docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for implementation and traceability |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md for isolation, review and evidence |
| 2 | docs/index.md current entry, docs/current-operations.md, REQ-20261223-ATS-006 and REQ-20261220-ATS-031, WI032 summary, WI024–031 evidence dated December 23 and deploy/single-vps/runbooks/sales-readiness.md for prior scope. docs/standards/frontend-standards.md and .agents/skills/react-best-practices/AGENTS.md for component and state checks. |

## Evidence pointers and corrections

1. The previous checker accepted a substitution of PasswordResetPage:261 for :159, even though one form consumes a token and the other requests a message. A wrong page substitution also left the source checks green. [Source checker](../../scripts/validation/sales_held_workflows.py#L17) now checks the lazy page, three nested components, route wrappers, panel callbacks and enclosing functions. [Counterexamples](../../scripts/validation/test_sales_held_workflows.py) include wrong approval vs execution, shared form, service marker, page, gate and missing child. Ten rejected in memory. Earlier exploratory searches guessed the wrong paths for campaign and storage classes, and a row inspection included the reference table. Located the campaign classes in service/campaign, inspected StorageMutationCoordinator and scoped the inspection to the ordinary matrix.
2. [Client helper](../../frontend/src/test/heldOperations.ts) reads the [same rows](../../scripts/validation/sales_held_operations.psv) as the route probes. [Pricing](../../frontend/src/salesRelease/pricingMember.test.tsx#L143) uses the 132-route pricing file and [PC](../../frontend/src/salesRelease/pcTest.test.tsx#L250) uses its synthetic capabilities fixture. Each checks a permitted subscription read, the exact refusal message for 37 operations and zero dispatches of held requests to the adapter. This uses jsdom and simulated adapters. [WI029](WI-20261223-ATS-029-evidence-pack.md) owns the historical server role probes. Its 555 cases were not rerun.
3. Reviewed [the whole-second snapshot](../../src/main/java/com/atstudio/atstudio/service/AdminWhitelistChannelService.java#L199) and [fixed-time case](../../src/test/java/com/atstudio/atstudio/service/AdminWhitelistChannelServiceTest.java#L529). The new item is rendered from the value used for storage, matching exported_at_snapshot DATETIME in src/main/resources/schema.sql. The replay uses saved items. No further product edits. [Browser](../../scripts/validation/held-browser/screens.cjs#L36) now checks exact status codes, matches every admitted write to an observed response, compares the original CSV both immediately and after cancellation, and adds [draft only](../../scripts/validation/held-browser/screens.cjs#L248) with duplicate rejection. Publication remains outside the allowlist.
4. [Spring fixture](../../scripts/validation/held-browser/HeldBrowserTest.java#L135) checks the private file against the DB key, owner, byte length and two distinct synthetic payloads. Old bytes disappear after resubmission. [Draft checks](../../scripts/validation/held-browser/HeldBrowserTest.java#L224) require one draft, zero notices and recipients, no publisher or audience fixation. Mail doubles received no calls. Toss had only permitted metadata queries.

## Commands and results

From the root, use WI044's installed Playwright resolution and ordinary isolated Gradle command. No package fetch. The preflight found 19444 free. Chrome 159.0.8154.108 loaded the ordinary Vite build on loopback, with random loopback Spring port, H2 MySQL mode, temporary files and synthetic users. The PC fixture's jsdom URL opens no socket.

```powershell
$env:PLAYWRIGHT_MODULE = (Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
node --check scripts/validation/held-browser/screens.cjs
.\gradlew.bat --offline --console=plain --max-workers=2 -I scripts/validation/held-browser/fixture.gradle test
python -B -X utf8 scripts/validation/sales_held_workflows.py
python -B -X utf8 scripts/validation/test_sales_held_workflows.py -v
```

Gradle passed in 79 s from 19:38 KST. Local log `build/wi044/f48-193831.txt`, SHA256 `BAFE4D7A5D4A3ACEE7CA220DED2686757164F2E45A8B8674ECA377F063F251CA`. XML under `build/wi044/test-results/test` reported 16/16 service tests and 1/1 browser workflow with no failures, errors or skips. No 19444 listener or web-* directory remained. The source run passed 171 relay examples, 132 pricing entries, 37 holds, two separate exclusions, 12 PC routes, 58 page declarations, 36 UI callers and 37 service markers. Both negative test groups passed.

Cross-check the browser XML system-out lines beginning with UI against method and path in the inventory, substituting 1 for fixture IDs and COMPANY_CERT_GUIDE for the setting key. Count each successful operation once and pair with DATABASE lines. The independent run included 25 unique checkpoints and all 11 operations from WI044 plus #23. The earlier run overlaps this one.

| Rows | Observed HTTP statuses and stored outcomes |
| --- | --- |
| 4, 5 | 200, 200 and stale 400. One approval audit, no execution and unchanged synthetic payment. |
| 21, 23, 25 | 200 twice for consent choices. Draft 201 and duplicate 409 followed by one draft on reload. Password 204, cleared refresh state, old login 401 and new login 200. |
| 28–31 | Guide 200, application 201, replacement 200, review 200 twice. Missing reason stopped before review. File and approval checks passed. |
| 35–37 | Two 200 requests with unchanged pending version, two 200 status changes and one 200 export. Two supporting GETs returned the original bytes. Member admin-page denial was a router check. |

For frontend reproduction run the [WI043 Vitest module](WI-20261223-ATS-043-evidence-pack.md#commands-and-tests) from frontend with the filter list replaced by `['src/salesRelease/pcTest.test.tsx','src/salesRelease/pricingMember.test.tsx']`. Version 4.1.4 passed 58/58 in 6.20 s at 19:41 KST. Local log `build/wi044/f48-vitest.txt`. Installed `tsc --noEmit --pretty false` passed. Installed `eslint --max-warnings 0` and `prettier --check` passed on both test files and src/test/heldOperations.ts. Targeted git diff --check passed on the tracked frontend tests and WI044 service and test changes.

## Limits, rollback and follow-up

Rows 1–3, 6–20, 22, 24, 26–27 and 32–34 have no ordinary browser-to-database result here. #1 has no identified ordinary control. The other 24 have source callers. Line anchors cannot prove every runtime guard or payload. H2 does not verify actual MySQL, production, delivery, real documents, external registration, settlement, execution, or sales clearance.

To withdraw WI048, remove only its helper, counterexamples and report pair, undo the two test additions and restore the WI043 checker and WI044 fixture edits to their prior versions. Retain the earlier evidence and product fix. No schema or operational rollback. WI050 consumes the reconciled counts.
