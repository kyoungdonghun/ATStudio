# WI-20261213-ATS-092 · Full navigation header

## Summary and scope

On 2026-12-13 KST the SE adjusted [Header.module.css](../../frontend/src/layouts/Header.module.css) for [REQ009](../user/REQ-20261213-ATS-009.md). The reference problem was [WI091](WI-20261213-ATS-091-evidence-pack.md). The fixed header's single row combined a nonshrinking search box, ten links with nonbreaking labels, a variable greeting and fixed-width controls. Their minimum combined width exceeded the client area.

- [x] Reserve room for account controls by reducing desktop spacing and allowing the search field to shrink to 120 CSS px. The compact rule overlaps the tablet rule at 1023 to cover fractional widths.
- [x] Bound the greeting to 150 px and hide that greeting at widths through 1199. Keep account and sign-out actions.
- [x] Use the existing full navigation drawer through 1023 px. Pilot tablet navigation stays inline, and its phone overlay stays hidden at tablet widths. Mobile account labels use a text ellipsis and the open drawer can break long words.
- [x] Leave the application's React handlers, account rules and server untouched. No new JavaScript resize listeners or dependencies.

## Reference documents

The [handoff](WI-20261213-ATS-092-handoff.md) provides Tier 0 principles, development, documentation and glossary, Tier 1 security and quality policy, and Tier 2 frontend and UI references under the project context injection rules. Compare [Header.tsx](../../frontend/src/layouts/Header.tsx) for existing mobile and pilot markup.

## Verification and reproduction

From frontend on Windows, using the local installed binaries and the working tree at main 0d2299e, final CSS SHA-256 prefix d9413c71bb48.

- `npx --no-install prettier --check src/layouts/Header.module.css` passed.
- `npx --no-install eslint --max-warnings 0 src/layouts/Header.tsx src/layouts/Header.test.tsx` passed on the unchanged component and tests.
- `npx --no-install vitest run --maxWorkers=2 src/layouts/Header.test.tsx src/layouts/MainLayout.test.tsx src/layouts/navigationFocus.crossLayout.test.tsx src/test/coverage/shellCatalogRouterGaps.coverage.test.tsx src/test/coverage/publicAuthShell.coverage.test.tsx` passed 82/82 across five files. The final run started at 14:44:17 KST and took 12.95 seconds. These are behavioral checks, not layout measurements.
- The first compact cutoff of 1349 left only 9.36 px for a scrollbar with a long nickname at 1350. WI093 reproduced a clipped sign-out action with a 15 px scrollbar. Extending the compact rule through 1365 resolved the case. The browser reviewer reported sign-out edges of 993/1009, 1108/1124 and 1249/1265 at 1024, 1139 and 1280 px respectively on the final build, including a 15 px gutter. See [WI093 assignment](WI-20261213-ATS-093-handoff.md) for the separate browser matrix.

The MA additionally ran all 134 frontend suites while spacing was being tuned. All 1,807 tests passed, with one known jsdom document navigation diagnostic. On the final CSS the MA verified type checking, Prettier and `git diff --check`. The 82 focused tests above were repeated on this final candidate. Counts overlap.

## Risks and rollback

Browser geometry depends on font metrics, scrollbars, text zoom and viewport. Fractional CSS widths were covered by inspection only. No production change or physical handset test was performed by this WI. Reverse only these CSS hunks to restore the previous layout, retaining unrelated work. Repeat the component tests and browser matrix before reuse.
