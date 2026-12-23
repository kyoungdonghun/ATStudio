# WI-20261220-ATS-029 · Sales HOLD web

## Summary and scope

2026-12-20 KST, Windows local main 2076274 with existing changes, qa-fe. Built the dedicated offline shell for [REQ010](../user/REQ-20261220-ATS-010.md). No runtime access to the deployed site or backup schedules. No business flows enabled.

## References

[Handoff](WI-20261220-ATS-029-handoff.md) · [web design](WI-20261220-ATS-025-evidence-pack.md) · [integration design](WI-20261220-ATS-027-evidence-pack.md)

| Tier | Reference scope |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md |
| 2 | docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/index.md, frontend source |

## Evidence pointers

- [Build](../../frontend/package.json) and [configuration](../../frontend/vite.config.ts) use an isolated root, dedicated ignored dist-sales-release and explicit non-secret build identifier. No public directory, dev proxy or ordinary SPA entry in this mode. [Config tests](../../frontend/vite.config.test.ts) include candidate and ordinary paths.
- [HTML](../../frontend/sales-release/index.html) and [CSS](../../frontend/sales-release/hold.css) render the hold without a working backend. [Entry](../../frontend/src/salesRelease/main.ts) changes only the status text. [Contract](../../frontend/src/salesRelease/hold.ts) and [tests](../../frontend/src/salesRelease/hold.test.ts) check one anonymous nonredirecting same-origin GET, strict response fields, timeout handling and refusal behavior. No browser storage, business SDK or session bootstrap.

## Commands, tests and limits

From frontend with installed dependencies. Set ATS_SALES_RELEASE_ID to ats-local-20261220 for the build.

1. npm.cmd run build:sales-release passed tsc -b and Vite 6.4.3. The first build preceded formatting. After Prettier corrected index.html and hold.ts, the final build retained the JS and CSS names. The HTML SHA-256 is 765DB6A4AF83857505D2170F0FC6286F82A98724B8E0281D84B53A4E984DF26A.
2. node_modules/.bin/vitest.cmd run vite.config.test.ts src/salesRelease/hold.test.ts passed 34 tests in two files. Fetch used synthetic responses. Timeout is configured for five seconds and was not timed in the browser.
3. node_modules/.bin/eslint.cmd src/salesRelease vite.config.ts vite.config.test.ts --ext .ts --max-warnings 0 and node_modules/.bin/prettier.cmd --check sales-release src/salesRelease vite.config.ts vite.config.test.ts package.json passed. git diff --check passed for edited tracked paths.
4. Vite build with malformed ID bad.id was rejected. The initial PowerShell output check applied -notmatch to a collection. Checking joined output confirmed nonzero status and the intended validation error. Previous successful output remained intact. Package only after a successful build and verify identifiers.
5. MA separately reported Chrome with an isolated profile and synthetic local HTTP. Initial build at widths 1366, 375 and 320 confirmed HOLD. Width 360 showed unavailable status after ID mismatch. All four had one capabilities GET, no horizontal overflow, inputs, links or buttons. Physical devices and app integration are outside this evidence.

## Risks and rollback

No deployment. Keep the maintenance shell isolated and discard a mismatched artifact. If reverting, remove only this release entry, test additions, output ignore rule and script, preserving the candidate changes. Require fresh verification before any future scope expansion. No dependent WI.
