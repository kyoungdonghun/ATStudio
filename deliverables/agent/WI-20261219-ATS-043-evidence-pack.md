# Evidence Pack for WI-20261219-ATS-043

## Summary

On 2026-12-19 KST, se aligned local sales preview, plan and quoted checkout disclosures. Windows main 2076274 plus shared changes per handoff. [Korean review draft](../user/WI-20261219-ATS-043-summary.md).

## Scope / DoD Check

- [x] Explain confirmed failure, no extension, normal expiry, receipt date and later review without changing five statements or recurring assent.
- [x] Preserve signup source text, B2 restrictions and blocked candidate checkout. Exercise normal and held surfaces.

## Reference Documents

[Handoff](WI-20261219-ATS-043-handoff.md) for [REQ016](../user/REQ-20261219-ATS-016.md). Injected se implementation context per .claude/config/context-injection-rules.json.

| Tier | Pointers and purpose |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, code and records |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/index.md for isolation and entry |
| 2 | WI-20261219-ATS-028,030,037–042 evidence and summaries, docs/design/payment-refund-receipt-settlement-policy.md and frontend/src for decisions and rendered paths. Handoff also points to docs/ui, src/main, src/salesCandidate, src/salesCandidateTest and src/test. Backend results belong to prior reviewers. |

## Evidence Pointers

Under frontend/src, utils/purchaseTerms.ts:12 onward adds shared notices. pages/public/SubscriptionPlanPage.tsx:116,565 lacked candidate policy answers and promised changes before confirmation in ordinary FAQ. pages/auth/SignupPage.tsx:72 separates sales draft from versioned policy text. pages/subscriber/SubscriptionPaymentPage.tsx:876 adds missing receipt basis, uncertain outcome and access cutoffs to validated quotes only. Adjacent .test.tsx files cover the three surfaces. No router edits by WI043.

## Commands & Outputs / Tests

From frontend with local node_modules/.bin on Windows, vitest.cmd run SubscriptionPlanPage SignupPage SubscriptionPaymentPage salesCandidate.test.tsx b2CheckoutPlayer passed 217/217 across five suites, including the final 23:10:58 rerun after explicit whitelist termination, first posting, reposting and Art. 21(9) full refund exceptions were checked in candidate FAQ. eslint.cmd on the seven listed TS/TSX changes plus src/test/salesCandidate.test.tsx returned no diagnostics. prettier.cmd --check on those eight paths initially flagged seven CRLF files. Normalized only line endings to LF and all eight passed. Combined build belongs to the parent.

## Risks / Rollback

Synthetic fixtures only. No external requests, operations, publication, source policy edits, payments or Git writes. Candidate checkout stays closed. Before publication reconcile original Art. 21(7) and versioned texts. Revert listed UI and test hunks together, retaining shared exports while WI044 imports them. No successor in this handoff.

