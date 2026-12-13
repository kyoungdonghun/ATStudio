# Evidence Pack — WI-20261213-ATS-087

## Summary

Independent QA-FE reproduced checkout ownership, navigation and player regressions. The revised local candidate passed all 27 independent probes and seven permanent integration cases on 2026-12-13 KST.

## Scope and DoD

- [x] Reproduce delayed reactions across a mounted player, auth change, same-user reauthentication and route exit.
- [x] Verify normal success, a read-only status retry, inactive and error states, stale responses and unmount.
- [x] Notify MA and WI088 of failures, rerun after both repairs and retire the temporary test from frontend source.

## Reference documents

[REQ008](../user/REQ-20261213-ATS-008.md) and the [handoff](WI-20261213-ATS-087-handoff.md) supply the local-only QA-FE scope. Tier inputs follow `.claude/config/context-injection-rules.json`.

| Tier | Handoff inputs |
| --- | --- |
| 0 | Project core, development and documentation standards and glossary in `docs/standards/` |
| 1 | Security, quality gates and access control in `docs/policies/` |
| 2 | AGENTS, context rules, project index, React guidance, ADR-20261212-001, REQ003–005 and 008, WI029/032/033/038/084/085 evidence, UI screen flow, design index and frontend inputs listed in the handoff |

## Evidence pointers

Windows, branch `main`, base `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` plus working changes. The following are SHA-256 prefixes for the inputs tested. The QA owner changed no product code or permanent tests.

| Source | Initial | First revision | Final verified |
| --- | --- | --- | --- |
| [Checkout callback](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L166) | `612aa065ee57` | `3174452ea755` | `1074cbb473c6` |
| [Player owner and session](../../frontend/src/layouts/PlayerBar.tsx#L96) | `a31d090287f2` | `2fed6dbb7cb6` | `2fed6dbb7cb6` |
| [Invalidation listener](../../frontend/src/store/subscriptionInvalidation.ts) | `42d0f56569f6` | `42d0f56569f6` | `42d0f56569f6` |

## Findings and verification

1. Initial independent run with 18 cases had 11 passes and seven failures across three behaviors. The [real response interceptor](../../frontend/src/api/client.ts#L164) rejected stale confirmations, but the checkout catch initiated a fresh outcome GET for the old order in the replacement session. A same-user re-login also changed ownership. Separately, a late canonical read forced navigation and a success toast after leaving checkout. Direct login replacement also left the prior download control present on the first React commit, measured with Profiler. The latter is a DOM observation only. No unauthorized download, visual exposure on a physical display or backend data disclosure was established.
2. Three additional StrictMode probes passed on the initial candidate. They covered token rotation within one login, replacement in storage before delivery of a storage event, and the same-session player after an already pending agreement check. The first revision passed all 21 probes.
3. Two more cases failed on the first revision. Leaving for `/tracks` before confirmation or order outcome resolved left the subscription prompt visible despite successful server fixtures. Four corresponding account-switch and unresolved-order cases passed. Both early exits were reported to WI088.
4. With [separate session and callback ownership](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx#L249), all 27 independent cases passed, including 14 under React StrictMode. Normal success preserved slider identity with a single simulated confirmation and success notification. Leaving before any of the three results preserved the destination and suppressed the toast while refreshing the same session's player. Replacement, inactive or inconsistent states gave no download action. Retrying a player read after an error did not repeat confirmation. Rechecking an unresolved card failure issued no confirmation. Out-of-order results, wrong-member signals and listener cleanup were covered.

## Commands and reproduction

The disposable fixture mounted TrialSessionBoundary, a memory router, checkout and PlayerBar in jsdom. It used real stores and the B2 Axios request and response interceptors with a synthetic adapter. The waveform canvas and router singleton navigation used test substitutes. Deferred promises paused confirmation, order outcome, agreement or subscription reads. Each run used synthetic member identities. A 403 `NO_ACTIVE_SUBSCRIPTION` modeled the [subscription contract](../../src/main/java/com/atstudio/atstudio/service/UserSubscriptionService.java#L89). No server was started.

Permanent coverage is in [b2CheckoutPlayer.integration.test.tsx](../../frontend/src/test/b2CheckoutPlayer.integration.test.tsx#L129). The local reproduction copy remains in ignored `build/WI-20261213-ATS-087/wi087Player.test.tsx`, SHA-256 `46332D1B188248ADC2239E225BFC5EDD24D834BB4CC762B324D06F279FFA237F`. From the frontend directory, copy that fixture to the named temporary test only if the destination is absent, then run the commands below. Remove the copy after checking that its hash is unchanged.

```powershell
.\node_modules\.bin\vitest.cmd run src/test/wi087Player.test.tsx src/test/b2CheckoutPlayer.integration.test.tsx --reporter=verbose
npm run typecheck
```

Vitest passed 34/34 in one combined run. TypeScript passed with the fixture present and again after cleanup. The original temporary source file is absent. This WI added only this evidence, the [Korean summary](../user/WI-20261213-ATS-087-summary.md) and the disposable local copy.

## Risks and rollback

Testing used synthetic transport. Real page reloads across tabs, provider acceptance, live downloads and physical displays remain outside these results. The storage test stopped before the browser's storage event and did not simulate a cross-tab reload. No Git writes, remote traffic or runtime changes were performed. The retained local copy may be removed independently. The implementation and its rollback belong to [WI088](WI-20261213-ATS-088-handoff.md).
