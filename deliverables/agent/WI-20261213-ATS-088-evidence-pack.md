# Evidence Pack — WI-20261213-ATS-088

## Summary

On 2026-12-13 KST, the se assignee repaired the callback and player ownership regressions reproduced by WI086 and WI087. Verification used local synthetic inputs on the existing main worktree at `0d2299e`, including earlier uncommitted B2 changes.

## Scope and acceptance

- [x] A purpose conflict remains unresolved. Neither a success notification nor a provider card hint can override the conflict. Invalid or absent order context cannot initiate a retry. A valid pending order may be read again without another mutation.
- [x] An old login cannot issue a follow-up order lookup in a new session, even if the user signs in again with the same account. A different login or order gets a recovery message instead of a stale spinner.
- [x] The current session can finish read-only verification after leaving checkout. Verified subscription success refreshes the persistent player without forcing navigation or a success toast on another page.
- [x] Player subscription state belongs to the user and session that requested it. A changed account cannot render the prior download action even on its first commit.

## Reference documents

The [WI handoff](WI-20261213-ATS-088-handoff.md) supplies the ordered input pointers under `.claude/config/context-injection-rules.json` for se. The [approved request](../user/REQ-20261213-ATS-008.md) limits effects to local review, remediation and retest.

| Tier | Injected references | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Local engineering, evidence and terminology |
| 1 | `docs/policies/{security-policy,quality-gates,access-control-policy}.md` | Session isolation and validation |
| 2 | `AGENTS.md`, `docs/index.md`, `.agents/skills/react-best-practices/AGENTS.md`, `docs/adr/ADR-20261212-001-b2-trial-membership.md`, `docs/ui/screen-flow.md`, `docs/design/index.md`, `frontend/package.json` | B2 and React context |
| 2 | 20261213 ATS REQ003–005 and REQ008, WI029/032/033/038/084/085 evidence and WI086/087 handoffs | Scope, earlier evidence and review inputs |

## Evidence pointers

Paths are relative to `frontend/src`. SHA-256 prefixes identify local file bytes after the repair.

| File | SHA-256 prefix | Coverage |
| --- | --- | --- |
| `pages/subscriber/SubscriptionPaymentPage.tsx` | `1074cbb473c6` | Sanitized route and login ownership, read-only reconciliation and actionable recovery controls |
| `pages/subscriber/SubscriptionPaymentPage.test.tsx` | `51de2a1eef4c` | Conflicting outcomes, malformed and orderless failures, pending to done |
| `pages/subscriber/SubscriptionPaymentReplay.test.tsx` | `79641811ad18` | StrictMode, navigation and delayed agreement |
| `layouts/PlayerBar.tsx` | `2fed6dbb7cb6` | Owner-bound rendering before effect cleanup |
| `test/b2CheckoutPlayer.integration.test.tsx` | `0bf567c3e1ae` | Login replacement, first-frame action visibility and early departure during confirmation or outcome |
| `test/coverage/shellCatalogRouterGaps.coverage.test.tsx` | `9d14b5abe5ca` | Added the missing session generation to the test double |

## Commands and results

From `frontend`, run the following PowerShell command for the durable subset.

```powershell
.\node_modules\.bin\vitest.cmd run --maxWorkers=3 src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/pages/subscriber/SubscriptionPaymentReplay.test.tsx src/test/b2CheckoutPlayer.integration.test.tsx src/layouts/PlayerBar.test.tsx src/test/coverage/shellCatalogRouterGaps.coverage.test.tsx src/test/coverage/publicAuthShell.coverage.test.tsx src/layouts/PlayerBar.drawer.test.tsx
```

- Initial card regression run had 8 failures out of 135. The next run passed all 135, while four new session, navigation and render checks still failed in the companion tests. These exposed a prior-order GET, navigation to management and a prior download action during account replacement.
- A first repair passed 199 checks including 21 temporary WI087 checks. Wider coverage then found six failures from a missing mock export and two new failing integration cases on early departure. Added the missing export and separated same-session verification from screen effects.
- Final execution included the seven durable files above and the reviewer-owned temporary `src/test/wi087Player.test.tsx`. All 267 checks across eight files passed, comprising 240 durable checks and 27 temporary checks. The reviewer owns removal of the temporary fixture and independent results.
- Local ESLint with `--max-warnings 0` and Prettier with `--check` passed for all six listed files. `git diff --check` passed for tracked changes in that set.

## Limits and rollback

All scenarios used synthetic local inputs. No remote access, real payment, mail, deployment, credential handling, Git staging, commit or push was performed by this WI. Browser checks belong to WI089. To roll back, reverse only the WI088 hunks listed above, preserving the preexisting B2 work and WI084/085 fixtures. Repeat the durable subset before any further integration.

## Final MA verification — 2026-12-13 KST

The MA ran `vitest run --maxWorkers=3 --exclude 'src/test/wi087*'` with Vitest 4.1.4 in `frontend` at 14:20:15 KST. All 134 permanent files and 1,807 tests passed in 120.47 seconds. WI087 removed the temporary review fixture. The run emitted one jsdom diagnostic, `Not implemented: navigation to another Document`. Earlier WI023 and WI045 also documented this diagnostic. At 14:22:48 KST the MA separately reproduced it with `vitest run src/pages/admin/WhitelistChannelManagePage.render.test.tsx` alone. All 14 tests passed. This identifies a source outside the payment and player changes. No admin code was changed.

The MA confirmed `npm run typecheck`, targeted `git diff --check`, ESLint with `--max-warnings 0` and Prettier checks. The eight checked files comprise the six above plus `store/subscriptionInvalidation.ts` and `layouts/PlayerBar.test.tsx` under `frontend/src`. All eight hashes matched before and after verification.

| Independent local check | Result |
| --- | --- |
| [WI086](WI-20261213-ATS-086-evidence-pack.md) card and order handling | 17/17 |
| [WI087](WI-20261213-ATS-087-evidence-pack.md) session and player behavior | 27/27 |
| [WI089](WI-20261213-ATS-089-evidence-pack.md) synthetic Chrome flows at desktop and mobile viewport sizes | 12/12 |

The focused, independent and full executions overlap. Their counts are reported separately. These results establish local behavior only. They do not confirm deployment, a physical phone, live provider responses or an actual payment.
