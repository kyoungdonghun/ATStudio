# Evidence Pack: WI-20261220-ATS-051

## Summary (one-liner)
Dedicated local integrated TEST entry reuses the existing React SPA, role guards, membership pages and administrator layout.

## Scope / DoD Check
- [x] REQ-20261220-ATS-017, 2026-12-20 KST, Windows, main 2076274 plus working files. Owner qa-fe.
- [x] Compare the full and integrated top-level layout children, retain 16 admin menu entries, and preserve HOLD and RESTRICTED release contracts.
- [x] Gate checkout callbacks, original downloads and actions outside the integrated API contract. Retain the earlier diagnostic client at /sales-lab.
- [x] No operational access, scheduler changes, external service calls, real data or Git writes.

## Reference Documents (Tier 0-2)
Injected from WI-20261220-ATS-051-handoff.md.

| Tier | Documents | Reason |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Engineering and documentation |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Role and release boundaries |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Current checkpoint and UI quality |

Injection rules applied from .claude/config/context-injection-rules.json. Assignee qa-fe, task type frontend integration, required tiers 0 and 1. Related WI 047 through 049.

## Evidence Pointers
All paths below are under frontend.
- package.json, vite.config.ts, vite.config.test.ts, .gitignore and sales-integrated/index.html define a separate root, CSP, output, API manifest and release marker.
- src/salesRelease/{hold,requests,integrated}.ts check exact loopback origin, app capabilities and proxy identity. The old release does not opt in. src/api/{auth,client}.ts restore the SPA auth capability shape, restrict dispatch and check successful response headers including refresh. src/utils/safeStorage.ts separates session storage.
- src/config/appMode.ts, src/router/index.tsx, src/layouts/{AdminLayout,MainLayout,PlayerBar}.tsx, src/components/track/TrackRow.tsx, src/pages/public/{AlbumDetailPage,AlbumListPage,AlbumListImagePage,TrackDetailPage}.tsx and src/pages/subscriber/{LikeListPage,PlaylistListPage,PlaylistDetailPage,QuestionDetailPage,QuestionListPage,WhitelistChannelPage,ProfilePage}.tsx restore local actions. The original signup, checkout, payment callback, account password, marketing, company submission and billing mutation gates remain. Administrator pages retain some visible actions with an integrated-mode warning and pre-dispatch rejection for disallowed requests.
- src/salesRelease/integrated.test.ts and src/test/salesCandidate.test.tsx verify contract, route and storage isolation and held actions. The launch route declarations include 59 explicit path entries counting the /admin parent and wildcard, plus an index redirect. The 125-line shared route manifest is a verb/path allowlist, not a count of successful actions.

## Commands & Outputs
- Set ATS_SALES_RELEASE_ID to ats-local-13-20261220 in the build process. npm run build:sales-integrated passed TypeScript project build and Vite build. npm run typecheck passed.
- Local ESLint with --max-warnings 0 on touched TS/TSX files passed. Prettier needed a second pass on integrated.test.ts, then --check passed for changed TS/TSX files and the new HTML.

- Final local web build contained 158 files. SHA-256 of compact sorted JSON mapping POSIX relative paths to SHA-256 was db8538b401ca2b668e11dc3190731852a47317d8739ec8f52ab2ac295e1822e7. The index.html SHA-256 was 63514c6f09eb1acca2e13e545026f86584d2d7eff142d27356eb0261779ff6dc.

## Tests
- npm test -- src/salesRelease src/test/salesCandidate.test.tsx src/api/authContracts.test.ts src/api/client.test.ts vite.config.test.ts src/pages/auth/LoginPage.test.tsx src/layouts/AdminLayout.test.tsx src/pages/subscriber/ProfilePage.test.tsx src/router/index.test.tsx src/layouts/PlayerBar.test.tsx src/utils/safeStorage.test.ts --maxWorkers 3 passed 261 tests in 13 files after aligning numeric IDs, order IDs and setting keys to the Java and proxy grammars. The earlier 260-test pass preceded that added regression.
- Licensed and downloaded history pages show the existing policy notice regardless of subscription status. The notice alone is not evidence of query failure.

## Risks / Rollback
- Component tests use synthetic data. Browser inspection, actual application permissions, database persistence and proxy interaction belong to the combined local run. No inference about LIVE readiness.
- Stop serving the local dist-sales-integrated output. The existing production and restricted builds retain their own entries and directories. Rebuild whenever the route manifest changes.

## Follow-ups
WI-20261220-ATS-053 owns combined verification and any remaining environment-specific blockers.
