# Evidence Pack WI-20261220-ATS-115

## Summary
2026-12-20, qa-fe, main 2076274 plus existing worktree changes. REQ-20261220-ATS-031 original 14D. Added self-service mock renewal cancellation and resumption in the local PRICING storefront.

## Scope / DoD Check
Local UI and bundle complete. Preserved existing paid access, price decisions and the expiry withdrawal path. Kept other modes unchanged. No server access, billing, provider calls, or Git writes.

## Reference Documents (Tier 0-2)
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md

See WI-107 evidence and WI-115 handoff. WI-114 owns runtime admission and pricing-routes.txt.

## Evidence Pointers
Relative to frontend/src. pages/subscriber/SubscriptionManagePage.tsx:1025 and SalesMemberNotice.tsx:38 expose the new controls and retire contradictory wording only in pricing mode. PricingRenewal.tsx checks local buyer, session, period and plan before confirmation writes and verifies the new state via GET. Resumption also checks an unversioned original catalog and empty offers. api/client.ts:95 disables authentication replay for these writes in the isolated storefront. salesRelease/pricingMember.test.tsx:306 onward covers both cycles, duplicate confirmation, stale and lost responses, changed catalog and pending offers.

## Commands & Outputs / Tests
Local frontend node_modules/.bin commands. ESLint and Prettier --check passed on all five files.
- vitest run src/salesRelease/pricingMember.test.tsx src/salesRelease/storefrontAccess.test.tsx src/pages/subscriber/SubscriptionManagePage.test.tsx src/api/domainApis.test.ts vite.config.test.ts --maxWorkers=3 passed 209/209. npm run typecheck flagged TS2550 on replaceAll in the new test. Used regex replace and reran typecheck, test-file lint and format checks, and pricingMember (33/33), all passed.
- ATS_SALES_RELEASE_ID=ats-local-18-20261220 vite build --mode sales-storefront passed. pricing-routes.txt SHA256 c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e. Both new route strings found in dist-sales-storefront/assets/main-E1REijOo.js SHA256 E5D26B65F70F8D388AC09AF0741A186D0EB176B9C2DB0239A7D03F7A74CF6A2F. index.html SHA256 AD1CD9E59711AF8E499DB9630256856A914F66A97CB604F19260A3A66F7663CA. Only test source changed after build.

## Risks / Rollback
Axios adapter tests cannot establish server payment proof or price history. The server remains authoritative. Reverse only WI-115 edits and rebuild the previous paired manifest and UI. Preserve unrelated changes.

## Follow-ups
WI-116 owns runtime checks. Stage 18 remains on hold.
