# Evidence Pack: WI-20261220-ATS-052

## Summary

The local synthetic integrated TEST release binds the Spring allowlist, bundled SPA and loopback proxy to the same reviewed routes and release identity.

## Scope / DoD Check

- [x] Inventory check for 171 API method/path pairs, plus explicit exclusions for five pilot and maintenance pairs.
- [x] Router comparison for 58 concrete declarations including the admin redirect parent, plus in-app wildcard and a separate /sales-lab diagnostic page. All 16 admin menu targets are present.
- [x] Immutable assembly under build/sales-integrated with manifest verification. Earlier HOLD and RESTRICTED bundles are untouched.
- [x] Synthetic tests and release regressions. Runtime exercise belongs to WI-053.

## Reference Documents (Tier 0-2)

Injected context pointers from WI-20261220-ATS-052-handoff.md, assignee qa-integ, local release QA, tiers 0-2 per .claude/config/context-injection-rules.json.

| Tier | Documents | Reason |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Scope and quality |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Boundaries and identity |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/ui/atstudio-front-list.md | Historical inventory and current router comparison |

REQ-20261220-ATS-017 and WI-047 through WI-049 provide the task context. The current sellingRoutes declaration governs over the older inventory count.

## Evidence Pointers

- src/salesRelease/resources/integrated-routes.txt contains 125 allowed method/path pairs. The manifest classifies the other 46, including original downloads, account enrollment, mail, payments and entitlement mutations, certification, whitelist registration and export, settings updates, media ingestion and removal. Financial previews and local purchase preparations remain explicit exceptions. The proxy does not grant application roles.
- scripts/deployment/sales_integrated.py pins the list, compares the Java resource and compiled SPA array, checks SQL and entry identity, follows lazy dependencies, and verifies the immutable package.
- scripts/deployment/sales_integrated.conf.in restricts access to loopback, verifies write origin and normalized paths, passes query strings, Range and authorization, and does not expose arbitrary uploads.
- scripts/deployment/test_sales_integrated.py compares generated rules with source declarations, role menu paths and held methods. The check for SPA links does not prove authorization.

## Commands & Outputs

2026-12-20 KST, Windows, qa-integ, main 2076274 plus working files. Run at repository root after WI-050 and WI-051 builds.

- `python -B scripts/deployment/sales_integrated.py assemble`
- `python -B scripts/deployment/sales_integrated.py verify 614d0d05689bb270f43e4e56a7bb57eadb686480613da6404f005161376b2724`

Release ats-local-13-20261220. The verified digest names the directory under build/sales-integrated. The graph contains 100 JS and 56 CSS files. The first check rejected Vite .module-HASH.js assets. The constrained filename pattern now accepts those generated modules. Later builds produce their own digest.

## Tests

- `python -B scripts/deployment/test_sales_integrated.py` passed 6 tests.
- `python -B -m unittest discover -s scripts/deployment -p "test_sales_release*.py"` passed 15 tests.

## Risks / Rollback

Native nginx was unavailable on this Windows host. Generated routing checks do not establish nginx startup, runtime authorization, external provider behavior or production readiness. WI-053 covers local integration. No deployment, production access, scheduler, payment or mail change occurred. Stop using the opt-in digest directory to roll back. Existing bundles remain separate.
