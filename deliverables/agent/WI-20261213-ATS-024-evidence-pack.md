# Evidence Pack · WI-20261213-ATS-024

## Summary and scope

2026-12-13 KST, cr, Windows, local synthetic evidence only. Independent review of [WI021](WI-20261213-ATS-021-evidence-pack.md), [WI022](WI-20261213-ATS-022-evidence-pack.md), [WI023](WI-20261213-ATS-023-evidence-pack.md) and [WI025](WI-20261213-ATS-025-evidence-pack.md). The scoped browser receipts match the reviewed candidate. Forced B2 regression remains red. Operational acceptance stays open.

- [x] Compare artifacts, success, denial, missing, conflicting and failed records.
- [x] Check the two test changes and mode-specific expectations. Preserve prior failed runs.
- [x] Document pending work in [REQ004](../user/REQ-20261213-ATS-004.md) and [summary](../user/WI-20261213-ATS-024-summary.md). These, this pack and the local checker are the only review edits.

## Injected references

[Handoff](WI-20261213-ATS-024-handoff.md), review role per `.claude/config/context-injection-rules.json`.

| Tier | Inputs and use |
|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` for scope, tests and traceability |
| 1 | `docs/policies/{security-policy,quality-gates}.md` for redaction and bounded review |
| 2 | `docs/index.md`, [December 12 candidate](WI-20261212-ATS-020-evidence-pack.md), [REQ002](../user/REQ-20261213-ATS-002.md), [REQ003](../user/REQ-20261213-ATS-003.md), REQ004 and linked WI records for release identity and operational dependencies. Full inventory in handoff. |

## Evidence and reproduction

From the repository root, `git branch --show-current`, `git rev-parse HEAD` and `git status --short` showed main at `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with extensive pre-existing and concurrent edits. The candidate is December **12** WI020. December 13 WI020 verified unit syntax. Neither the ordinary JAR nor `frontend/dist` was substituted.

`python -I -B -S build/WI-20261213-ATS-024/review.py` passed. [Checker](../../build/WI-20261213-ATS-024/review.py) SHA-256 `13008c3d30b82ee28c8c41bca1460c2820bf304f89b76132c29a92b7ee510d09`. Retain ignored build directories. This command only reads local evidence.

- Manifest `91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6`, JAR `ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75`. All 152 web files match WI013. All 751 main classes matched in each of WI021 runs ending 012224, 012407 and 013115. Spring/H2 exercised four lifecycle combinations and two additional library combinations. Download stages returned 403, 200, 200, 403 in each. Each pair showed two simulated charges, zero additional charges, two erased identities, two new identities and zero external mail. In-memory removal of download evidence, conflicting cycle and HTTP 500 each failed the check as intended.
- WI021 recorded two library timeouts at capacity one and a separate JavaScript parse failure. The two successful library cases used capacity three. WI022 recorded two socket startup failures before shortening the local temporary path. Its 012710 run used the sealed JAR with ephemeral MySQL. Both viewports found one result, resumed after seek with stream 206 and denied inactive detail, inactive stream and anonymous download with 404, 404 and 401. All six gallery images match the public originals byte for byte.
- `Get-FileHash` matched both before and after pairs in WI023. `git diff --no-index --unified=0` between each saved original under `build/WI-20261213-ATS-023/` and the corresponding `frontend/src/pages/{admin/WhitelistChannelManagePage.render,subscriber/WhitelistChannelPage}.test.tsx` showed test-only label changes and additional exclusion assertions. The mode marker agrees with `frontend/src/config/appMode.ts:5–6` and `whitelistCopy.ts`. Both actions and request counts remain checked. This verifies the supplied diffs, without attributing unrelated worktree changes.

## Regression and unresolved risks

WI023 initially saw 15 channel failures. Both focused suites now pass 135/135 per mode. In `b2-all.log` all 66 failures are in 16 other files, 1,716/1,782 passed. The 39 named B2 cases overlap. MA separately reported 1,782/1,782 default tests passing in 133 files at 01:29:20 KST, 94.51 s, using `frontend` and `.\node_modules\.bin\vitest.cmd run --maxWorkers=5 --reporter=dot`. MA also reported passing the candidate verifier and 15 offline proxy checks. These controls do not clear the forced-mode failures.

- 15 mixed B1 fixtures, three LIVE expectations, nine copy or UI cases, 15 route assumptions and 24 client, session or notice cases. `authStore.ts:55–65` and `api/client.ts:43–69` require storage ownership. Direct fixture seeding can fail before adapter dispatch. [WI027](WI-20261213-ATS-027-handoff.md) will examine authenticated refresh, logout, notices and profile navigation.
- [WI026](WI-20261213-ATS-026-handoff.md) checks a distinct new SUBSCRIBE after expiry. In `service/BillingAgreementPrepareTransactionService.java:116–120` an expired grant can lead to SUBSCRIBE. `PaymentCommandTransactionService.java:564–617` returns early for completed or already paid orders but calls `createDefaultPlaylist` after restarting a subscription. `PlaylistService.java:294–300` omits the count check at lines 55–57. `schema.sql:256–267` allows repeated titles. Static risk at review time. Withdrawal followed by a fresh account cannot settle this question.

MA alone reported public redirects 308 → 302 → tracks 200 at 01:20–01:22 KST with no common candidate entry assets. No SSH in that observation. The [summary](../user/WI-20261213-ATS-024-summary.md) lists launch checks. Preserve all failed evidence. Retire only this local checker if superseded and append corrections to REQ004. No service or product rollback. Handoff lists no downstream dependency.
