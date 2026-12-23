# Evidence Pack: WI-20261219-ATS-044

## Summary

2026-12-19 KST, se, Windows local main 2076274 plus existing worktree. Sales candidate members can read the subscription rules while the payment gate stays closed and see corrections alongside the original period evidence.

## Scope / DoD Check

- [x] Keep B2 and unavailable actions isolated. Explain the last paid day, D+3, refund receipt, usage review and publication limits.
- [x] Preserve historical proof, show replacement and revocation, reject malformed corrections and exercise synthetic regressions.

## Reference Documents (Tier 0-2)

Injected pointers from [WI044](WI-20261219-ATS-044-handoff.md) for se under .claude/config/context-injection-rules.json.

| Tier | Document | Reason |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and delivery rules |
| 1 | docs/index.md and docs/policies/{security-policy,quality-gates}.md | Read-only boundaries |
| 2 | [REQ016](../user/REQ-20261219-ATS-016.md), WI028, WI030, WI040–042, WI043 shared purchaseTerms.ts, LicenseResponse.Period, SalesLicenseEvidence, SalesPeriodGrant | Candidate policy and correction fields |

## Evidence Pointers

Paths under frontend/src. Limit review to this WI's hunks because several files include earlier changes.

- router/index.tsx candidateGate, pages/subscriber/{SalesMemberNotice,SubscriptionManagePage,PricingConsentPanel,ProfilePage}.tsx. The payment gate previously hid all guidance. Show static terms before the protected components mount, prevent price submissions and separate cancellation from refund. The profile also shows the rules with the subscription. WI043 owns the shared terms.
- api/licenses.ts and pages/subscriber/{LicenseListPage,LicenseDetailPage}.tsx. The summary modal omitted periods and the detail showed only original dates. Link to the existing owner-checked detail. Validate validUntil, revoked and optional supersededAtKst in validHistory. Keep the original dates visible next to adjustments. A late renewal can replace a period after its paid end without extending access through the gap.
- pages/subscriber/DownloadHistoryPage.tsx and both license views explain paused transfers, ordinary expiry, full refund remedies and separate duplicate returns.
- pages/subscriber/{SalesMemberNotice,LicenseDetailPage,DownloadHistoryPage}.test.tsx cover notice content, no price fetch, delayed replacement, revocation, malformed proof and B2 separation.

## Commands & Outputs / Tests

From frontend on the local installed dependencies at 23:11 KST, run `node_modules/.bin/vitest.cmd run SalesMemberNotice LicenseDetailPage LicenseListPage DownloadHistoryPage PricingConsentPanel ProfilePage SubscriptionManagePage salesCandidate --maxWorkers=2`. All 211 tests in 10 files passed in 30.17 s. Local eslint and prettier --check passed for the 12 WI paths above. git diff --check reported no tracked whitespace errors.

## Risks / Rollback

Synthetic component and route checks only. No real service, original transfer, financial action, external registration, deployment, backup change or legal validation. An absent history cannot reconstruct grants. Remove only WI044 hunks and the two new SalesMemberNotice source and test files before removing shared WI043 exports. Keep prior owner protections and payment gates intact.
