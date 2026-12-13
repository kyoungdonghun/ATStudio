# Evidence Pack: WI-20261213-ATS-023

## Summary

On 2026-12-13 KST, qa-fe reproduced 15 B2-only channel test failures on the local Windows working tree and corrected the two test files to distinguish internal trial review from the ordinary channel workflow. No runtime source, permission, remote service or participant data changed.

## Scope / DoD Check

- [x] Reproduce the earlier five administrator and ten member failures before editing.
- [x] Preserve both sets of wording, all cases, action visibility, mutation counts and error recovery assertions. Check accepted, missing, conflicting and rejected paths.
- [x] Run both modes and local quality checks. Separate the broad diagnostic from the focused result.

## Reference Documents (Tier 0-2)

Injected pointers and assignment are in [the handoff](WI-20261213-ATS-023-handoff.md) and [REQ-20261213-ATS-004](../user/REQ-20261213-ATS-004.md). The qa-fe role follows `.claude/config/context-injection-rules.json`.

| Tier | Relevant pointers | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, audit and preservation |
| 1 | `docs/policies/{security-policy,quality-gates,access-control-policy}.md` | Access and local checks |
| 2 | `docs/index.md`, `docs/ui/`, `docs/design/`, `docs/standards/frontend-standards.md`, `.agents/skills/react-best-practices/AGENTS.md`, [WI-20261212-ATS-018](WI-20261212-ATS-018-evidence-pack.md) | Channel workflow and prior mode mismatch |

## Evidence Pointers

Base `main` at `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with pre-existing local changes in both files. Checks use the working tree, not a clean checkout. SHA-256 values below cover the file bytes in the local frontend directory.

| Changed test file | Before | After |
| --- | --- | --- |
| `src/pages/admin/WhitelistChannelManagePage.render.test.tsx` | `22A972D6D6913EE75CF2BF335B8A342BCA39B0F976960D571BD31C1C1455E8D1` | `3699DF6EB7B75B07D10CB5FE88F7ABD4DD31AB71819A3991FADC0062825EE39C` |
| `src/pages/subscriber/WhitelistChannelPage.test.tsx` | `A84D3F1C48353F0149D6BAF8748180FF669CF75157085E827D9C1486F7332157` | `2BA17FA55534BFFD7EE122F555AA30A5A5F83C5CA203F6DDD4D1EEE69E8696A4` |

- Admin lines 6–10 and 294–431 check scope, cancellation, applied filters, unchanged non-pending records, ambiguous recovery and final rejection. The internal CSV disclosure explicitly prohibits external transfer.
- Member lines 79–110, 216–350 and 545 check state-specific actions, the absence of the wrong mode's action, resubmission, removal and independent concurrent requests. Expected labels are independent literals selected using the marker from `src/config/appMode.ts:5–6`.
- `src/router/index.tsx:181,209–231,285–290` places the member screen under authentication and the administrator screen under admin access. B2 wraps sales routes in the trial session boundary. The guard tests cover guest and role denial, consent version conflicts and unknown status. Component tests assert internal handling and mocked request counts. These do not verify a real external integration or the server's authorization.

## Commands & Outputs

From `frontend/`, use the installed Vitest 4.1.4 with no cache. The local scratch directory is `build/WI-20261213-ATS-023/` at the repository root. Its original-file copies and logs stay local.

```powershell
$a = 'src/pages/admin/WhitelistChannelManagePage.render.test.tsx'
$m = 'src/pages/subscriber/WhitelistChannelPage.test.tsx'
Remove-Item Env:VITE_APP_MODE -ErrorAction SilentlyContinue
node node_modules/vitest/vitest.mjs run --no-cache --maxWorkers=2 $a $m
$env:VITE_APP_MODE = 'b2-test'
node node_modules/vitest/vitest.mjs run --no-cache --maxWorkers=2 $a $m
# Run the next line separately with the variable unset and with b2-test.
node node_modules/vitest/vitest.mjs run --no-cache --maxWorkers=1 $a $m src/router/ProtectedRoute.test.tsx src/router/TrialSessionBoundary.test.tsx src/pages/subscriber/whitelistChannelPolicy.test.ts src/pages/admin/WhitelistChannelManagePage.test.ts src/api/adminWhitelistChannels.test.ts
node node_modules/prettier/bin/prettier.cjs --check $a $m
node node_modules/eslint/bin/eslint.js --max-warnings 0 $a $m
npm run typecheck
```

## Tests

| Local execution | Result | Log |
| --- | --- | --- |
| Initial forced B2, two pages | 61 passed, 15 failed in 6.51 s | `before.log` |
| Corrected ordinary / forced B2, two pages | 76/76 in 8.25 s and 76/76 in 6.71 s | `default.log`, `b2-test.log` |
| Final files including formatting, seven suites, ordinary / forced B2 | 135/135 in 28.00 s and 135/135 in 22.06 s | `normal-plus.log`, `b2-plus.log` |
| Prettier, ESLint, TypeScript | All exited 0 | Local CLI |

The seven suites include the two pages. Counts overlap. jsdom reported unsupported document navigation. No browser CSV download or external registration is claimed.

## Independent scope diagnostic

With `VITE_APP_MODE=b2-test`, the unfiltered `node node_modules/vitest/vitest.mjs run --no-cache --maxWorkers=2` **failed** in 233.25 s. It ran 133 files, 117 passed and 16 failed, with 1,716 tests passed and 66 failed out of 1,782. The preserved `b2-all.log` is the primary result. Neither edited file failed. No change was made to the 16 other files.

| Group | Failed | Observations under the forced mode |
| --- | ---: | --- |
| `api/pilotSession`, `router/pilotLibrary`, `router/pilotPersonalPages`, `pages/subscriber/LicenseDetailPage.pilot` | 15 | Fixtures force the B1 pilot flag while the process enables B2. The runtime selects one mode. |
| `pages/subscriber/SubscriptionPaymentPage` | 3 | Ordinary LIVE disclosures cannot appear when B2 rejects LIVE at `SubscriptionPaymentPage.tsx:405`. Dedicated B2 tests check both rejections. |
| `pages/auth/SignupPage`, `pages/public/HomePage`, coverage for `publicAuthShell`, `adminSubscriberPages`, `adminSubscriberGaps` | 9 | The ordinary fixtures expect different signup controls, copy and license heading. The profile coverage test uses the last button as a fallback while B2 adds withdrawal. This test does not establish that the intended profile link works. |
| `router/index`, coverage for `shellCatalogRouterGaps` | 15 | Tests assume the first-level sales route shape or mock a store without `getAuthSessionGeneration`. B2 wraps the route array in `TrialSessionBoundary`. |
| `api/client`, `api/listeningCatalog`, `store/authStore`, `pages/admin/NoticeAdminShellIntegration` | 24 | The session fixtures seed storage or store state directly. B2 checks both tokens against the session owner (`store/authStore.ts:55–65`). Stale-session rejections occur before the expected adapters. Timeouts, notice rendering and logout assertions require a mode-aware setup before concluding that B2 behavior is sound. |

Rechecks use the same installed Vitest CLI and `--no-cache` from the frontend directory. File lists below reside in the scratch directory. They contain relative paths to the original tests.

```powershell
$out = '../build/WI-20261213-ATS-023'
Remove-Item Env:VITE_APP_MODE -ErrorAction SilentlyContinue
$first = Get-Content "$out/default-check-1.list"
$last = Get-Content "$out/default-check-2.list"
node node_modules/vitest/vitest.mjs run --no-cache --maxWorkers=1 @first
node node_modules/vitest/vitest.mjs run --no-cache --maxWorkers=2 @last
$env:VITE_APP_MODE = 'b2-test'
$files = rg --files-with-matches 'b2-test' src -g '*.test.ts*'
node node_modules/vitest/vitest.mjs run --no-cache --maxWorkers=2 --reporter=verbose -t 'B2' @files
```

- The same 16 failing files in normal mode passed 345/345 in 68.28 s and 14/14 in 5.66 s. Logs `default-check-1.log` and `default-check-2.log`. This is a 359-test control, not a full normal-mode rerun.
- All nine files with the explicit trial marker contributed **39/39** B2-named tests passing in 13.72 s. The name filter excluded 301 other tests, recorded in `explicit-b2.log`. The 39 include 23 session cases, six channel cases, two signup cases, one each for plans, track and licenses, two renewal or upgrade cases and three checkout cases. These are overlapping subsets of the full run.
- No runtime defect was isolated by this diagnostic. The broad run remains failed. In particular, verify administrator notice mutations across an authenticated refresh and deliberate profile navigation with a populated B2 session before drawing conclusions from those synthetic failures.

## Risks / Rollback

Mode-dependent labels must stay aligned with UI changes. Revert only this WI's test hunks against the original-file copies after checking hashes. Preserve unrelated edits. This WI has no deployed artifact to revert.
