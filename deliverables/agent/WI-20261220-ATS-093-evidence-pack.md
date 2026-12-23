# Evidence Pack · WI-20261220-ATS-093

## Summary

Independent review found stale decision writes and a missing withdrawal path in the isolated stage 18 storefront. The frontend now compares the terms and version on submission, then verifies the saved result against the latest response.

## Scope / DoD Check

- [x] Review the original stage 18 web changes. Preserve the restricted sales notice, older storefront identifiers and ordinary pricing payload.
- [x] Reproduce stale decisions, reject missing or inconsistent versions, and check simultaneous revisions, duplicate clicks, account changes and Korean calendar boundaries.
- [x] When paid access is denied, display withdrawal only after a separate successful check of the authenticated buyer's existing consent. Keep paid features unavailable on that page.
- [x] Run local component tests, the original broad frontend suite, static checks and the stage 18 storefront build.

## Reference Documents

[Approved REQ](../user/REQ-20261220-ATS-028.md), [handoff](WI-20261220-ATS-093-handoff.md) and [prior frontend evidence](WI-20261220-ATS-089-evidence-pack.md). Context rule source `.claude/config/context-injection-rules.json`, role qa-fe.

| Tier | Handoff pointers | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md` | UI, scope and reporting |
| 1 | `docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md` | Local gates, session and release separation |
| 2 | `docs/index.md`, `docs/templates/eval-report-template.md`, `.agents/skills/react-best-practices/AGENTS.md` | Prior evidence and UI review |

## Evidence Pointers

- [Pricing API](../../frontend/src/api/pricingConsent.ts) sends the numeric decision version only on the paired storefront call. A first decision uses zero.
- [Pricing panel](../../frontend/src/pages/subscriber/PricingConsentPanel.tsx) checks the buyer, session and exact terms, loads before submission, sends the observed decision version and requires the resulting choice and new version on readback. A mismatch removes the controls and requests a refresh. The date attribute identifies each revision.
- [Subscription view](../../frontend/src/pages/subscriber/SubscriptionManagePage.tsx) handles a denied or absent subscription in stage 18 without fabricating active membership. A successful offers read may authorize an existing withdrawal only. A failed offers read exposes no pricing actions.
- [Member tests](../../frontend/src/salesRelease/pricingMember.test.tsx) exercise the real React views and Axios interceptors with a synthetic adapter, local clock and buyer. They include a repeated decision with a newer identifier, a revision during submission, permission failures, annual day 30 and the instant of entry into the effective date in Korea.

## Commands and outputs

Local Windows, 2026-12-20 KST. Branch main, 2076274 plus working files. Run in `frontend` using local binaries.

~~~powershell
$p = @('src/api/pricingConsent.ts','src/pages/subscriber/PricingConsentPanel.tsx','src/salesRelease/pricingMember.test.tsx','src/pages/subscriber/SubscriptionManagePage.tsx')
.\node_modules\.bin\vitest.cmd run src/salesRelease/pricingMember.test.tsx --maxWorkers=2
.\node_modules\.bin\vitest.cmd run vite.config.test.ts src/salesRelease src/pages/admin/AnnualRefundPreview.test.tsx src/pages/admin/PaymentOperationsPage.test.tsx src/pages/public/SubscriptionPlanPage.test.tsx src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/pages/subscriber/SubscriptionPaymentReplay.test.tsx src/pages/subscriber/SubscriptionSession.test.tsx src/pages/subscriber/ProfilePage.test.tsx src/pages/subscriber/SubscriptionManagePage.test.tsx src/utils/loginReturn.test.ts src/api/adminContracts.test.ts src/test/pricingConsent.test.tsx src/pages/subscriber/SalesMemberNotice.test.tsx --maxWorkers=3
.\node_modules\.bin\tsc.cmd -b
.\node_modules\.bin\eslint.cmd $p
.\node_modules\.bin\prettier.cmd --check $p
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'
.\node_modules\.bin\vite.cmd build --mode sales-storefront
Get-FileHash dist-sales-storefront/index.html,dist-sales-storefront/assets/main-*.js
~~~

TypeScript, ESLint, Prettier and Vite passed. Only tests changed after the bundle was built. Bundle SHA-256 values follow.

| Artifact | SHA-256 |
| --- | --- |
| index.html | b607dbc135888224c20cc72410216bf9e03459b66a2ad29164d03d209b39fd5b |
| assets/main-fDQK_C0E.js | c4b87c01f18e94d54c7a5dc95555adca9a2873f7b26149359422c142896e7f94 |
| assets/SubscriptionManagePage-C4T6Rg96.js | d2768c3693337f897c7ccf26c79fdd40b69bbe062f5d62cb389f15758fe34214 |

## Tests

The first expanded test run against the prior panel reported 13 failures and 10 passes. It used the new decision contract as well as the behavioral cases. The revised panel passed 23/23, then 24/24 with both subscription access cases, then 27/27 with extra version, annual and session tests. The broader original suite passed 714 tests at the intermediate point. The final 20-file run passed 717/717, including the 27 focused checks.

## Risks / Rollback

The client checks the Korean day with the browser clock. A clock mismatch can cause a safe refusal. The server must enforce version comparison under lock and retry eligibility even if the UI is bypassed. See the paired service and runtime work for evidence on actual transactions. This work did not access servers, payment providers, mail, backups or production data. Git history and index were left untouched.

For rollback discard the paired local storefront and restore the previous stage 18 web and service sources together. Keep the restricted release on hold. Forward paired local execution checks to WI-20261220-ATS-095.
