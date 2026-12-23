# Evidence Pack · WI-20261219-ATS-026

## Summary

2026-12-19 KST · qa-integ · local Windows main 2076274 and WI023 candidate. Independent comparison found a self-referential test fixture. The candidate renderer itself matched the reviewed historical structure.

## Scope / DoD Check

- [x] Reproduce the false positives and make the independent suite reject the same changes.
- [x] Cover candidate routing, playback, download controls and retained monitor locations.
- [x] Local synthetic inputs only. No host, private configuration or schedule access.

## Reference Documents

Context pointers from [WI026](WI-20261219-ATS-026-handoff.md) and .claude/config/context-injection-rules.json for qa-integ.

| Tier | References | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and traceability |
| 1 | docs/policies/{security-policy,quality-gates}.md | Sensitive data and test boundaries |
| 2 | docs/index.md, docs/ui/atstudio-front-list.md, docs/design, REQ-20261219-ATS-009/010, REQ-20261104-ATS-002, REQ-20261212-ATS-001/002, REQ-20261213-ATS-019, WI-20261219-ATS-020–023, WI-20261213-ATS-130, frontend/src, src/main and scripts/deployment | Release and behavior baseline |

## Evidence Pointers

- [Changed tests](../../scripts/deployment/test_sales_candidate_nginx.py) lines 16–51. Rebuild the pinned public renderer via b2_release_check/assemble.py and public_routes.extend. Verify its digest against b2_cutover_host/services_render.py before loading. Apply the WI083 in-memory route renderer, prior UI root, WI128 hold and WI130 UI selection. Use only synthetic peer data. Site pins on these synthetic bytes are patched only inside the test. Verify the candidate input pin and public proxy/HTTP bytes independently against b2_recovery/fallback.py before replacing the site pin.
- Lines 58–105. Check monitor prefix equivalence, candidate root, dedicated include, exact port, regular expression coverage, 58 concrete SPA paths and the fallback exclusion. Lines 107–159 retain the hold, normalized controller matrix and drift checks. Controller scope uses the same five exclusions as test_b2_nginx.py.
- [Renderer](../../scripts/deployment/sales_candidate_nginx.py) unchanged. [WI001 · public summary](../../docs/registry/git-checkpoint-20261223.md#december-19-backup-history) and [WI014](WI-20261219-ATS-014-evidence-pack.md) supply the dated ACL and active release reference. [User summary](../user/WI-20261219-ATS-026-summary.md).

## Commands and tests

Run from scripts/deployment with Python bytecode disabled.

1. Before correction, patch one constant at a time in sales_candidate_nginx via unittest.mock.patch.object and load SalesCandidate with unittest.defaultTestLoader. Replace CURRENT_ROOT with a nonexistent synthetic root, CANDIDATE_ROOT with CURRENT_ROOT, SALES_UPSTREAM with loopback port 18083, CANDIDATE_INCLUDE with a different include and SOURCE_SHA with 64 zeroes. Each variation passed all four original tests.
2. Run the same five in-memory changes after correction. All five variations failed the suite as expected. A wrong current root causes source reconstruction to refuse the input. The other four cause assertions to fail. No patch survives the test context.
3. `python -B -m unittest test_sales_candidate_nginx -v` passed 6/6. `python -B -m unittest test_sales_candidate_nginx test_sales_candidate test_toss_sales_preflight test_b2_download_hold test_b2_nginx` passed 27/27 including those six.

## Risks / Rollback

The checks compare synthetic bytes, route patterns and method selection. They do not certify the current server, nginx parsing, availability, HTTP delivery or effective app authorization. The in-memory rendering retains deployed TLS and monitoring references and must remain offline. No deployment or schedule change needs rollback. To revert these checks, restore only the test edits for this WI while retaining the WI023 implementation.
