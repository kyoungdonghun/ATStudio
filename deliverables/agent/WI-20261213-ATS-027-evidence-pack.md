# Evidence Pack: WI-20261213-ATS-027

## Summary

On 2026-12-13 KST, qa-fe ran six staged B2 suites on Windows with synthetic Axios responses and jsdom. **89 of 91 passed.** Two ordinary-mode feedback expectations failed after forced storage errors. No request replay or stored session survived either error.

## Scope / DoD Check

- [x] Exercise all eight administrator notice cases with a session created by the real store, accepted trial state and the trial boundary.
- [x] Verify successful, missing, conflicting and failed credentials, deliberate profile destinations and logout ownership.
- [x] Preserve failed runs and isolate the two feedback discrepancies.
- [ ] Both ordinary-mode client feedback expectations hold in B2. These remain failed.

## Reference Documents (Tier 0-2)

The [handoff](WI-20261213-ATS-027-handoff.md) contains the full input inventory for [REQ-20261213-ATS-004](../user/REQ-20261213-ATS-004.md). Role qa-fe, testing, under `.claude/config/context-injection-rules.json`.

| Tier | Pointers | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope and evidence |
| 1 | `docs/policies/{security-policy,quality-gates}.md` | Local controls |
| 2 | `docs/index.md`, `docs/ui/`, `docs/design/`, `docs/standards/frontend-standards.md`, [WI023](WI-20261213-ATS-023-evidence-pack.md) | Mode differences and baseline |

## Evidence Pointers

Base `main` at `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with pre-existing changes. The 368 working-tree files under `frontend/src` matched the initial manifest after the run. All test changes were confined to `build/WI-20261213-ATS-027/`. The only other new outputs are this pack and the [summary](../user/WI-20261213-ATS-027-summary.md).

| Local artifact | SHA-256 |
| --- | --- |
| `source.sha256` | `cbb4278007b7212da72142346ef236dc138b13a83823e3e79c4df498c73bbeed` |
| `staged.sha256` | `80cb9aad21f0488b56bc8372b5070f4781593e665b572c7df913045ae52821bc` |
| `verified.json` | `6fee789c533f9362ffa5c5c5f920f5abde735ad3b0353ff9bd52fff4c66b512e` |

The staged tree contains copies of the existing dependencies, configuration and source. The seven changed or added files are the six suites below and `src/test/setup.ts`, which blocks default Axios transport and checks B2 mode. The administrator fixture at lines 143–165 verifies the user, role, trial state, generation and refresh owner after login. Line 418 uses another login for the ownership change. The logout race asserts immediate rejection before dispatch because the B2 interceptor blocks pending-logout writes. The storage failure tests retain both original feedback assertions using a soft first check.

## Commands & Outputs

Run from the retained staged directory with Node 24.14.0 and Vitest 4.1.4. Preserve the original results under their recorded names.

```powershell
$env:VITE_APP_MODE = 'b2-test'
$files = @('src/pages/admin/NoticeAdminShellIntegration.test.tsx','src/api/client.test.ts','src/api/listeningCatalog.test.ts','src/store/authStore.test.ts','src/test/B2Profile.test.tsx','src/test/B2Feedback.test.tsx')
node node_modules/vitest/vitest.mjs run --no-cache --maxWorkers=2 --reporter=json --outputFile=recheck.json @files
node node_modules/prettier/bin/prettier.cjs --check @files src/test/setup.ts
node node_modules/eslint/bin/eslint.js --max-warnings 0 @files src/test/setup.ts
node node_modules/typescript/bin/tsc --noEmit
python verify-final.py
```

`verified-quality.log` records Vitest exit 1 and the quality checks. `verify-final.py` checks the archived run, all file counts, no skips or todos and the staging boundary. It expects the two outstanding failures.

## Tests

| Suite | Passed / run | Observation |
| --- | ---: | --- |
| NoticeAdminShellIntegration | 8 / 8 | Pending-save logout block and release after success, 4xx or lost response. Four update/delete cases produced one application action, one 401, one refresh and one retry. A retired save did not navigate the replacement user. |
| authStore | 26 / 26 | Confirmed and unconfirmed logout, coalescing, playback preservation and owner changes |
| listeningCatalog | 2 / 2 | A 401 triggered no automatic refresh or replay |
| client | 37 / 39 | The remaining failures concern feedback on token storage failure |
| B2Profile | 9 / 9 | Account and subscription tabs followed by five explicit activity destinations, a sanitized failure, duplicate logout yielding one authenticated POST, and rejection of either foreign token before dispatch |
| B2Feedback | 7 / 7 | Two storage keys across protected and public routes, two stale outcomes after account replacement, and a missing refresh token |

The original WI023 forced-mode result remains 66 failed out of 1,782. These runs overlap. `first.json` recorded 73/75 and `focused.json` recorded the two failures with both feedback assertions. The filtered diagnostic omitted 37 cases. `feedback.json` initially expected one subscription GET across two accounts, but PlayerBar reloads when identity changes. The revised adapter limits the 401 to the original owner and requires exactly one GET for each owner. `ownership.json` and `final.json` encountered a jsdom ResizeObserver error. The authoritative run added a resize stub and a home heading check. `render.json` passed 7/7. `verified.json` includes all six files with no filters, skips or todos. The two canvas warnings in `verified.err` limit graphics claims.

### Feedback difference

For each storage key, a signed-in request received a simulated 401 followed by a successful refresh and one rejected storage write. `src/store/authStore.ts:91–104,313–324` clears the owning session and changes its generation. The original generation no longer qualifies for the toast or router call at `src/api/client.ts:138–151`. In both cases the user and tokens were removed and the original request was never replayed.

- On `/profile`, a failed refresh of `/users/me` caused ProtectedRoute to display one login-required warning and open `/login?returnTo=%2Fprofile`. LoginPage rendered successfully.
- On `/`, the PlayerBar subscription request caused the same storage failure. HomePage remained visible with login controls and no toast. This leaves a silent sign-out on that public path.
- A new login before the old refresh settled preserved the replacement account on both success and failure. Each owner had one subscription GET. Only the first session refreshed. No toast or redirect leaked to the new account.

## Risks / Rollback

The router uses memory history, a spy on direct application-router calls and real layout, boundary, guard and page components. Activity destinations use placeholders. No browser graphics, backend, actual email, transaction, deployment or live session was exercised. The ordinary client feedback contract remains unresolved for B2. No product files changed and no deployment rollback is required. Retain the staged evidence and independent WI023 history.
