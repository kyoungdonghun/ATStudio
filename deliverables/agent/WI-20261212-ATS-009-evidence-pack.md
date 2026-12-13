# Evidence Pack — WI-20261212-ATS-009

## Summary and scope

On 2026-12-12 KST, SE verified the internal channel review flow and updated the B2 presentation on local main at 0d2299e plus the shared worktree. [Handoff](WI-20261212-ATS-009-handoff.md) and [approved scope](../user/REQ-20261212-ATS-001.md).

- [x] Checked the current user, administrator and withdrawal paths for external Content ID transfers.
- [x] Kept existing actions and roles. Scoped notices, status labels, dialogs and responses to B2.
- [x] Built separate local UI candidates, verified the proxy contract and provided the current folder to WI004. Used only synthetic tests.

## Reference documents

| Tier | Input | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,documentation-standards,development-standards,glossary}.md | Traceability, handling and scope |
| 1 | docs/policies/{security-policy,quality-gates}.md | No real records or external effects |
| 2 | docs/index.md, REQ above, [WI007](../user/WI-20261212-ATS-007-summary.md), [WI008](WI-20261212-ATS-008-evidence-pack.md), .agents/skills/react-best-practices/AGENTS.md | Trial terms, candidate identity, UI |

## Evidence and changes

- Under src/main/java/com/atstudio/atstudio, service/WhitelistChannelService performs local validation, ownership checks, plan limits and database changes. AdminWhitelistChannelService.exportChannels stores a batch and item snapshots, then changes matching PENDING rows to EXPORTED. The admin may also set REGISTERED directly from PENDING. The CSV response contains member email and channel details. AdminWhitelistChannelController returns bytes to the caller. UserService invokes repository/WhitelistChannelRepository.requestExternalRemovalForWithdrawal, a database status update only. No automatic external transfer was present on these paths.
- Under frontend/src, api/whitelistChannels.ts and api/admin.ts use existing application endpoints. Browser links to supplied safe YouTube URLs are user-initiated. No network calls were added. config/whitelistCopy.ts shares mode-dependent labels for the two screens. pages/subscriber/WhitelistChannelPage.tsx qualifies requests, exported times, edit and removal confirmations. pages/admin/WhitelistChannelManagePage.tsx qualifies filter options, transitions, CSV scope, retries and success messages. The change does not disable local administrator CSV generation or control copies after download. Apply internal-only handling to those files.
- The associated WhitelistChannelPage.test.tsx and WhitelistChannelManagePage.render.test.tsx exercise the trial alongside existing selling cases. In B2 the shared status map overrides ordinary labels at render time. The unselected base map contains selling strings. UI assertions distinguish displayed labels from inert bundle literals.

## Verification

From frontend run `node node_modules/vitest/vitest.mjs run WhitelistChannel whitelistChannelPolicy --maxWorkers=3 --reporter=dot`. Five suites passed with 104 tests. Existing jsdom navigation warning observed. Run `npm.cmd run typecheck`, local Prettier --check and ESLint --max-warnings 0 on the five files above. All passed. Git diff --check passed.

Full regression from frontend with `node node_modules/vitest/vitest.mjs run --maxWorkers=4 --reporter=dot` passed 1,759 tests in 132 files. Existing router and jsdom warnings were visible.

Build each mode with VITE_APP_MODE per row in a new output folder via `node node_modules/vite/bin/vite.js build --outDir ../build/WI-20261212-ATS-009/FOLDER`. Hash the UTF-8 concatenation of lowercase file SHA256, two spaces, relative POSIX path and LF, sorted by path.

| Mode | Folder | Files | SHA256 manifest |
| --- | --- | ---: | --- |
| b2-test | b2-final | 150 | d7f17063d09ab51613d3ebbd100e3b6bab95813c49d35e0580145d973c90045c |
| selling | selling | 150 | 1e05842d4571e65722a0be324f368f6e04791793f401b946ab0b7ace9e230805 |
| pilot | pilot | 48 | fe94b6b911ed23bd3e2431a59f5eb59b48bd1975cf23a0093bbc65a85ededb4f |

Pilot identity matches WI003 and WI008. The B2 UI supersedes WI008/b2-notices. Pair with the WI008 JAR SHA256 `1b233fca4af453420cc548984fe6019303b3fe5b425f24493fcc06bfbbb8ca4b`. From the repository root run `python -I -B -m unittest discover -s scripts/deployment -p test_b2_nginx.py` for eight passing synthetic checks. Apply B2Contract.matches to each asset path prefixed by a slash. All 149 B2 assets matched exactly one rule.

## Limits and rollback

Local mocks and static route checks do not prove deployed behavior. WI004 owns integrated browser verification. No live export, third-party transfer, deployment, policy publication, real mail, database update or permission change. Keep the existing pilot on any failed preflight. Discard only the new candidate if necessary and preserve prior build receipts and all channel data.
