# Evidence Pack for WI-20261220-ATS-055

## Summary

Independent qa-fe review of the integrated synthetic TEST web for REQ-20261220-ATS-018. Verified on 2026-12-20 KST, Windows main 2076274 plus worktree changes.

## Scope / DoD Check

- [x] Checked effective session, route, release marker and hold behavior, including auth error processing.
- [x] Preserved existing browser paths, local metadata editing, diagnostic requests and restricted builds.
- [x] Rebuilt the integrated web and retested. Package assembly and runtime verification belong to WI-056 and WI-057.

## Reference Documents (Tier 0-2)

From [handoff](WI-20261220-ATS-055-handoff.md), qa-fe context with .claude/config/context-injection-rules.json.

| Tier | Inputs | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Workflow, UI and evidence |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Review and release scope |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Checkpoints and UI quality |

Baseline [WI-051](WI-20261220-ATS-051-evidence-pack.md) and [WI-053](WI-20261220-ATS-053-evidence-pack.md).

## Evidence Pointers

- frontend/vite.config.ts and src/utils/safeStorage.ts under frontend pin the reviewed integration release and isolate storage by that ID. Ordinary, pilot, B2 and candidate storage selection is unchanged.
- src/api/{client,auth}.ts and src/salesRelease/{hold,requests}.ts check response identity before reacting to errors, validate the full capabilities body on a later fetch, discard stale successful responses after a session change, and send X-ATStudio-App-Mode on writes including refresh and the diagnostic client. A release marker is a version check. Spring still owns role and resource authorization.
- src/pages/admin/TrackManagePage.tsx, src/pages/creator/{TrackEditPage,TrackUploadPage}.tsx and src/components/track/AudioProcessingStatus.tsx hold audio creation, replacement, retry and deletion in the integrated build. The Axios layer rejects replacement FormData and keeps metadata updates. Administrator actions outside the reviewed route set may still be visible with the existing mode warning and blocked on dispatch.
- Regression files include vite.config.test.ts, src/salesRelease/integrated.test.ts, src/pages/admin/TrackManagePage{,.listening}.test.tsx and src/pages/creator/{TrackEditPage,TrackUploadPage}.test.tsx.

## Commands & Outputs

Run from frontend with local dependencies. ATS_SALES_RELEASE_ID was ats-local-13r-20261220 during npm run build:sales-integrated. TypeScript build and Vite completed with 338 modules and 158 files. The generated index.html SHA-256 was 7db46cd76a12970638940353b96d41aae53eca1fea0bd042bddf3a116318e394. The SHA-256 of compact sorted JSON mapping relative POSIX paths to SHA-256 was 9e76e83e1f1e66e724bd9374c8d67fdee3813288537e70cf3452be5517bd1790. Later edits concerned tests only.

- npm run typecheck passed. ESLint with --max-warnings 0 and Prettier --check passed on all 16 touched files after formatting the changed lines.
- npm test -- src/salesRelease src/test/salesCandidate.test.tsx src/api/authContracts.test.ts src/api/client.test.ts vite.config.test.ts src/pages/auth/LoginPage.test.tsx src/layouts/AdminLayout.test.tsx src/pages/subscriber/ProfilePage.test.tsx src/router/index.test.tsx src/layouts/PlayerBar.test.tsx src/utils/safeStorage.test.ts src/pages/admin/TrackManagePage src/pages/creator/TrackEditPage.test.tsx src/pages/creator/TrackUploadPage.test.tsx src/components/track/AudioProcessingStatus.test.tsx --maxWorkers 3

## Tests

The initial reproduction yielded six expected failures in 30 tests, including a stale 401 reaching the refresh adapter, a 403 entering role handling and an audio replacement reaching dispatch. After fixes, 341 passed. Two further regressions added coverage for every permitted method and for a delayed admin response after logout. A direct Node module import lacked types in the browser project and Vite rejected a raw file outside its root. The revised test loads the server manifest in the test process only through Vitest. The targeted 13 tests passed, then 343 tests passed across 18 files. The 125 requests used simulated adapters and include local diagnostic operations. They do not prove that all server operations succeed.

## Risks / Rollback

No production, scheduler, Git, credential, mail or payment actions. Discard this opt-in local bundle as a unit. Do not mix the prior app or proxy with the revised web. Native proxy checks and complete transactional workflows remain separate.

## Follow-ups

WI-057 records cross-layer coverage and open verification boundaries.
