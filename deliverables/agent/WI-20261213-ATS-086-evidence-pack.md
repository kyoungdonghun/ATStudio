# WI-20261213-ATS-086 · Card callback review

## Summary and scope

On 2026-12-13 KST the independent CR reproduced five UI failures in 17 local probes. All 17 passed after WI088 corrected hint precedence and retry visibility. The subsequent account and player review has its own scope and source revisions.

## Reference documents

The [assignment](WI-20261213-ATS-086-handoff.md) supplies Tier 0 core, development, documentation and glossary guidance, Tier 1 security, quality and access-control policies and Tier 2 checkout references under the project context injection rules. [REQ008](../user/REQ-20261213-ATS-008.md) limits work to local checks. Earlier evidence covers [component behavior](WI-20261213-ATS-084-evidence-pack.md) and [player integration](WI-20261213-ATS-085-evidence-pack.md).

## Findings and reproducibility

Windows frontend on main 0d2299e with local changes. The initial SHA-256 prefixes for SubscriptionPaymentPage.tsx and its test were 547ccc63 and a4234336. At 14:15 KST the corrected versions checked here were 612aa065 and fe819da3. The CR changed only this evidence and its user summary.

- [x] The old purpose-mismatch branch returned before suppressing the card hint. Both DONE and IN_PROGRESS for SUBSCRIBE with a BILLING_AGREEMENT callback showed a misleading error. [Reconciliation](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L234) now suppresses the hint and keeps the unknown outcome.
- [x] Missing and duplicated order identifiers produced inert retry buttons. An invalid purpose with a single order identifier let the retry trigger a read after initial rejection. The [button guard](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L564) excludes these cases. None of the failures showed an additional approval request.
- [x] Vitest 4.1.4 in jsdom, using startVitest from vitest/node with watch and cache disabled, one worker, testNamePattern WI086. A pre-transform supplied temporary cases inside the existing SubscriptionPaymentPage suite, preserving its renderPage and synthetic API mocks. No test file was overwritten. The [persistent regressions](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.test.tsx#L1042) cover the fixes.
- [x] Recreate the 17-case matrix on the failure route with the unsupported-card code. Use the two mismatched purposes above, the three missing or invalid contexts, and one IN_PROGRESS then DONE recheck. For seven matching cases use FAILED, CANCELLED, EXPIRED, IN_PROGRESS, PROCESSING, READY and a rejected read. Test three unusable code forms with repeated identical values, NUL and trailing space. Test DONE with a rejected subscription read. Require a fixed hint only for permitted cases, no raw query text, no repeated confirmation and no false success. Results changed from 12 passing and 5 failing to 17 passing.
- [x] From frontend run `npx --no-install vitest run --maxWorkers=1 src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/pages/subscriber/SubscriptionPaymentReplay.test.tsx`. Both suites passed, 137 tests in 7.73 seconds.

## Limits and rollback

Local mocked responses only. No production, provider, user or payment operation occurred. No runtime rollback is needed for this review. Recheck these cases if the checkout is revised again.

## Final WI088 recheck

At 14:22 KST on 2026-12-13 the CR repeated the same 17 in-memory card callback probes after the late-response ownership guard was integrated. All 17 passed. The WI086 name filter excluded the 135 other fixture tests. This is a rerun of the same matrix. The SHA-256 values below were identical before and after the rerun.

| Source | SHA-256 |
| --- | --- |
| SubscriptionPaymentPage.tsx | 1074cbb473c6e5caaa4dbdc599a2e226c5c882ed35a06870f2c85430104fb173 |
| SubscriptionPaymentPage.test.tsx | 51de2a1eef4c5475331e1697696931758de1ced452dcff73ce24ec7e6cbdc82b |
