# Evidence Pack · WI-20261219-ATS-023

## Summary

2026-12-19 KST · qa-integ · local main 2076274 plus candidate files · REQ-20261219-ATS-009. Synthetic proxy matrix and baseline regression passed.

## Scope / DoD Check

- [x] Separate candidate root and proxy fragment, deny originals by default and retain read access to the stream.
- [x] Hold provider lookups, enrollment, trial consent, withdrawal and billing mutations. Limit other writes to the candidate application allowlist.
- [x] Reject source and final configuration drift. Test B2 unchanged offline.

## Reference Documents

Tier pointers and scope from [the handoff](WI-20261219-ATS-023-handoff.md).

| Tier | References |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates}.md |
| 2 | docs/index.md, docs/ui, docs/design, docs/ui/atstudio-front-list.md, REQ-20261219-ATS-009, REQ-20261104-ATS-002, REQ-20261212-ATS-001/002, REQ-20261213-ATS-019, WI-20261219-ATS-017/020, WI-20261213-ATS-130, frontend/src, src/main, scripts/deployment |

## Evidence Pointers

- [Offline renderer](../../scripts/deployment/sales_candidate_nginx.py) checks the WI014 source digest, HTTP and upstream pins. It requires an exact held route segment from b2_nginx, b2_release_check/public_routes and b2_download_hold. The caller must supply trusted original bytes to verify_candidate. Keep private bytes in memory. No deploy action is provided.
- [Synthetic tests](../../scripts/deployment/test_sales_candidate_nginx.py) build a fixture with the original B2 template, policy routes, hold, eight legacy and ten evening monitor locations. The synthetic site digest replaces the private source digest for tests only. Only the download route changes when the explicit test flag is true. The candidate proxy uses a separate loopback port 18082 and preserves the Range header.
- [Summary](../user/WI-20261219-ATS-023-summary.md). No other files were edited in this WI.

## Commands & Outputs

From scripts/deployment, python -B -m unittest test_sales_candidate_nginx test_sales_candidate test_toss_sales_preflight test_b2_download_hold test_b2_nginx returned OK with 25 tests including four new tests.

## Tests

The offline matrix checks 168 normalized method and path pairs using the same five controller exclusions as test_b2_nginx. It checks route forwarding policy, not Spring authorization or nginx runtime behavior. Rejected routes may be absent, method-restricted or explicitly denied. No provider or server was contacted.

## Risks / Rollback

Live private bytes, loaded host configuration, nginx syntax, upstream availability and effective browser behavior remain unverified. Reassess the source pin after any host change. Do not publish this local candidate. No runtime rollback is needed.
