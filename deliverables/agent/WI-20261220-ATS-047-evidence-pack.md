# WI-20261220-ATS-047 · Sales route and release reconciliation

2026-12-20 KST · qa-integ · Windows main 2076274 with uncommitted changes. [Handoff](WI-20261220-ATS-047-handoff.md) · [REQ](../user/REQ-20261220-ATS-016.md) · [Summary](../user/WI-20261220-ATS-047-summary.md)

## Scope and references

- [x] Recounted roles, pages, API inventory, proxy forwarding and native smoke coverage. Only these two documents were written.
- Handoff via .claude/config/context-injection-rules.json. Tier 0 core, development, documentation, glossary and frontend standards. Tier 1 quality, security, access and versioning policies. Tier 2 docs/index.md, evaluation template, React guidance and WI023–046.

## Local reproduction and results

Read-only PowerShell, rg and Python -B, no hosts or private configuration. Use [WI017](WI-20261219-ATS-017-evidence-pack.md) for the 59-entry matrix and [WI025](WI-20261220-ATS-025-evidence-pack.md) for the prior design. The field addenda for [B2 app · public summary](../../docs/registry/git-checkpoint-20261223.md#december-13-b2-restrictions) and [later original hold · public summary](../../docs/registry/git-checkpoint-20261223.md#december-13-b2-restrictions) describe the older deployment. B2 retained playback and blocked originals. Neither the production processes observed in WI046 nor the local source counts prove current availability of every screen.

1. In [router](../../frontend/src/router/index.tsx#L159) between sellingRoutes and pilotUser, count path declarations and unique JSX element names ending in Page. There are 59 paths including one wildcard, 58 explicit paths including the admin parent, and 56 page components including errors. Count 16 [admin menu entries](../../frontend/src/layouts/AdminLayout.tsx#L19) plus four non-menu children. B2 wraps the selling tree. The listening tree is separate.
2. SHA-256 of build/sales-isolation/ats-local-11c-20261220-12c1.zip was fbe1bfd9975872fd37fa3281f7323314ff4fda8df27e45cd21d3bf85f564150f. Compare both manifests via Python zipfile/json. The bundled HOLD inventory equals [inventory()](../../scripts/deployment/sales_release.py#L41). Main 168 reviewed pairs plus consent and annual preview plus recording registration equals 171. Excluded controllers are listed in SKIP. Only public capabilities is proxied in HOLD. Compare [READ and WRITE](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L241) plus that capabilities GET to restricted/manifest.json and restricted/nginx.conf. Match API locations with their method guards, replacing positive numeric patterns with trackId or paymentId. Both sets equal all 11 entries. This inventory includes trial-specific entries and is not a target allowlist.
3. The [separate web entry](../../frontend/vite.config.ts#L137) renders one [loopback-only component](../../frontend/src/salesRelease/main.ts) for RESTRICTED. The ZIP JS contains the test screen title and the consent-only completion message from [Restricted](../../frontend/src/salesRelease/restricted.tsx#L110). Proxy deep links do not load independent selling pages. [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L225) requires exactly two synthetic identities and a matching DB receipt. Registration, checkout and downloads are disabled. [App mode](../../frontend/src/config/appMode.ts#L13) also holds downloads in the broad B2 and sales-candidate builds.
4. The archived fixture matches [smoke](../../scripts/sales_isolation/fixture.py#L262) after newline normalization. Normalize its path literals to the manifest. Reconcile the [native result](WI-20261220-ATS-046-evidence-pack.md) with [earlier local Chrome relay and direct probes](WI-20261220-ATS-037-evidence-pack.md).

| Under /api | Native restricted trial |
|---|---|
| GET utils/public-capabilities, tracks/{trackId}/stream, users/me | Exercised. Three MP3 byte ranges and identity checks |
| POST auth/login, auth/logout | Exercised. One synthetic member and one administrator, refresh state cleared |
| GET subscriptions, tracks | No native list requests in smoke |
| POST payments/billing-agreements/prepare and consent | Not exercised by native smoke. Local order and consent observations do not prove provider authorization |
| POST admin/payments/refund-preview/{paymentId}/annual and admin/tracks/{trackId}/recording | Not exercised by native smoke. Earlier local preview and registration checks remain bounded |

The separate /login HTML byte match is outside the API count. Both original GET requests hit the expected nginx 404 outside the 11 allowed pairs. This differs from direct app 403 and B2 field 403. None proves paid file access. No additional tests executed here.

## Risks and rollback

Keep B2 unchanged. Do not substitute the rehearsal ZIP. Review the integrated release route by route against WI017 and WI025, including conditional social providers, active evidence links, former tabs, cross-account denials, business review, subscription state, real browser callbacks, mobile, held originals and monitor rules. Require an approved, isolated TEST build before limited live acceptance. No system rollback applies.
