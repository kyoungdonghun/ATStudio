# Evidence Pack for WI-20261220-ATS-126

## Summary and scope

2026-12-20, qa-fe, main 207627434fa350a8908f9d4eb02d1115a9ce9496 with pre-existing changes. REQ-20261220-ATS-031 original 14. Implemented and tested private withdrawal intake in the synthetic pricing storefront. Preserved B2 and non-sales behavior. No new route, deletion, cancellation, refund, production or Git action.

## Reference Documents

WI-126 handoff, WI-107, 115 and 125 evidence. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md.

## Evidence pointers and reasoning

Under frontend/src, pages/subscriber/ProfilePage.tsx:549 gates the existing profile section on pricing mode, verified synthetic identity and a matching paid period. PricingWithdrawal.tsx checks session ownership and confirmation, locks the submit action, and links to renewal management separately. api/questions.ts:91 accepts an optional skipAuthReplay flag. The server's QuestionResponse.fromCreate omits the owner, so GET detail must verify owner, ID and the private pending contract before showing a receipt. Unknown outcomes direct users to their own list. WI-125 serializes matching submissions across reloads. utils/withdrawalRequest.ts shares the private deletion request signature with pages/subscriber/QuestionDetailPage.tsx:304 for suppressing owner and administrator deletion while under review.

## Commands and tests

Windows frontend local node_modules/.bin. ATS_SALES_RELEASE_ID=ats-local-18-20261220 vite build --mode sales-storefront passed. dist-sales-storefront/assets/main-pWbtZeMR.js SHA256 CD6B5FAF81E2D5A7A27EC34B4DC2DDC37B40208B786768EBEDCED270AB5FD09F, index.html SHA256 52646F9DF08F8EEB78951EA9B1FD17E6848617EDFA1821F5081820E323051C78. Only tests changed subsequently in this WI.

- Initial fixture insertion failed on CP949 decoding, leaving seven tests without ProfilePage. Added imports and mock route entries in UTF-8. Narrow test passed 7/7. Prettier flagged line endings after fixture edits, corrected locally.
- vitest run src/salesRelease/pricingMember.test.tsx src/pages/subscriber/ProfilePage.test.tsx src/pages/subscriber/QuestionDetailPage.test.tsx src/api/domainApis.test.ts src/router/TrialSessionBoundary.test.tsx --maxWorkers=3 passed 137/137. Added two detail deletion tests, reran QuestionDetailPage and pricingMember together, 67/67 passed. pricingMember.test.tsx:435 checks exact fields, no attachments, no replay, duplicate clicks, cancelled access, lost response, public or wrong owner, changed session and unrelated subscription.
- npm run typecheck, ESLint and Prettier --check passed on final code (lint and formatting on the seven touched files).

## Risks, rollback and follow-up

The local adapter cannot establish actual operator handling or monetary outcomes. WI-127 owns browser evidence. Reverse only the seven WI-126 changes and rebuild the paired storefront. Retain submitted requests. Stage 18 remains on hold.
