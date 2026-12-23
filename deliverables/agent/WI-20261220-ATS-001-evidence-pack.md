# Evidence Pack · WI-20261220-ATS-001

## Summary

Independent cr verification, local Windows 2026-12-20 KST, main 2076274 plus shared worktree. [REQ](../user/REQ-20261220-ATS-001.md), [handoff](WI-20261220-ATS-001-handoff.md), [summary](../user/WI-20261220-ATS-001-summary.md).

## Scope / DoD Check

- [x] Trace sales candidate offer, signup review and quoted checkout against the order and pricing gates, repair mismatches, retain pilot restrictions and recheck with local synthetic fixtures.
- [x] Verify candidate scope, current disclosures, frozen statements, annual basis and late approval limits. No successor is blocked by this handoff.

## Reference Documents

Tier 0 context per handoff includes core, development, documentation, glossary and evidence standards. Tier 1 includes security, access and quality gates. Tier 2 includes docs/index.md, docs/ui, frontend standards, React guidance, evaluation template and the local source. Consulted WI-20261219-ATS-027/030 decisions and WI040–045 evidence, especially WI043. The current user decisions supersede older unresolved policy options.

## Evidence Pointers

- The candidate rendered static premium support and omitted the six plan scopes. Frontend paths below are relative to frontend/src. utils/purchaseTerms.ts now exposes the reviewed rights version and five distinct labels across six combinations from SalesOrderEvidence.scope. pages/public/SubscriptionPlanPage.tsx uses these on cards and comparison rows. Annual equivalents are labeled and the monthly list price is separate. SignupPage.tsx in pages/auth displays conditional renewal terms apart from versioned consent. B2 retains trial-only use and no purchase of external rights.
- pages/subscriber/SubscriptionPaymentPage.tsx previously accepted an incompatible business advertising scope for an individual STANDARD fixture. matchesPurchaseQuote verifies scope for the known candidate rights version before confirmation. Other versions retain the existing provider-independent validation. No provider, payment flow or permission change.
- Price increases require approval per PricingConsentService.permits and PaymentCommandTransactionService. The checkout and signup draft now distinguish a conditional renewal, voluntary cancellation, paid expiry, and a separate refund application. SalesOrderEvidence.bindPeriod stores the renewal anchor separately from actual approval. SalesRefundPolicy.period and calculate count whole months from that anchor. The shared notice distinguishes that basis from the rights start. Normal expiry now explicitly covers first downloads, re-downloads, substantial edits, re-uploads and new projects.

## Commands & Outputs / Tests

- Before the fixes, six targeted tests failed for missing disclosures or scope. A second targeted run passed 17 and failed one for the wrong rights fixture. These are historical overlapping runs. Test changes are adjacent to all three pages.
- From frontend, node_modules/.bin/vitest.cmd run --maxWorkers=2 SubscriptionPlanPage SignupPage SubscriptionPaymentPage salesCandidate.test.tsx b2CheckoutPlayer SubscriptionSession SalesMemberNotice passed 226 tests in seven files. ESLint and Prettier --check passed for those three page sources, their adjacent tests and utils/purchaseTerms.ts after correcting wrapping in the plan page. git diff --check for the tracked page paths passed.
- Local Python literal comparison initially matched six items when looking only in SalesOrderEvidence after the cancellation constant moved to OrderEvidence.CANCEL in a concurrent review. Rechecked the five statements and renewal consent plus that inherited cancellation path, all seven matched. All five distinct Korean scope strings in SalesOrderEvidence.scope and the rights_version literal were present in purchaseTerms.ts.

### Follow-up on displayed download quotas

The plan cards and checkout quota could still imply available downloads while the independent audio hold was in force. A targeted pre-fix run of SubscriptionPlanPage with the "keeps quotas" filter failed for B2, candidate and the paused ordinary mode. The unpaused ordinary mode passed. Both pages now render downloadHoldNotice from purchaseTerms.ts based on audioDownloadsPaused() without changing the quota or access checks. Added B2 checkout coverage. Reran the same seven suites with 230 passing cases including the prior 226. ESLint and Prettier passed again on the same seven files.

## Risks / Rollback

Only synthetic Vitest component runs and source checks. No original terms publication, live trial, external calls, mail, charge, deployment, backup or production operation. The sales checkout route stays held. Review any future rights version with its new labels. Roll back only the WI001 hunks in the seven frontend files, coordinating shared notice changes with WI002 and preserving all unrelated edits.
