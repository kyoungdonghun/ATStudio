# Evidence Pack — WI-20261220-ATS-067

## Summary

On 2026-12-20 KST, qa-integ paired the opt-in storefront with the existing local JOURNEY responder on Windows main 2076274 plus working changes. [REQ-021](../user/REQ-20261220-ATS-021.md) · [Summary](../user/WI-20261220-ATS-067-summary.md)

## Scope / DoD Check

- [x] Load the 58 storefront page patterns, the pinned 129-operation manifest and the static web build.
- [x] Validate browser and app versions separately. Pass the original capability response unchanged.
- [x] Check local ownership, browser origin, route exclusions, version markers and media headers. Hand off the real purchase and role checks to WI-068.

## Reference Documents

The [handoff](WI-20261220-ATS-067-handoff.md) supplied the Tier 0 standards, Tier 1 access/security/quality/versioning policy and Tier 2 index and UI references for qa-integ under .claude/config/context-injection-rules.json. [Integrated UI](WI-20261220-ATS-057-evidence-pack.md) and [journey](WI-20261220-ATS-065-evidence-pack.md) describe earlier results.

## Evidence Pointers

- [Storefront relay](../../scripts/validation/sales_storefront_relay.py) uses [existing page patterns](../../scripts/deployment/sales_integrated.py) and the [JOURNEY manifest](../../src/salesRelease/resources/journey-routes.txt). Only the synthetic track 1 download is forwarded. Authentication, payment and ownership are decided by the app.
- The relay expects STOREFRONT ats-local-15-20261220, except that initial capabilities, artwork and streams can omit the marker. It only proxies API requests to the owned 127.0.0.1 port 18083 fixture, with JOURNEY ats-local-14r-20261220. A different app marker or redirect fails closed. Cookies and acceleration headers do not propagate. The relay adds a same-origin content policy and disables caching and access logging.
- [Contract tests](../../scripts/validation/test_sales_storefront_relay.py) use ephemeral loopback ports and a stub upstream.

## Commands & Outputs

From scripts/validation, run `python -B -c "import sales_storefront_relay as r; print(len(r.assets()),len(r.edge.PAGES),len(r.MANIFEST.read_text().splitlines()))"` after building the dedicated storefront. Initial validation called checked_id on the wrong module and failed before browser testing. Corrected it to edge.base.checked_id and added a miniature asset fixture. Recheck returned 151, 58, 129. The build graph included 150 assets and one index. The API manifest was present once in the compiled scripts and the external Toss SDK host was absent.

## Tests

`python -B scripts/validation/test_sales_storefront_relay.py` passed nine tests. These exercise asset, page and method scope, write and verification guards, header allowlists, media ranges, upstream ownership and marker mismatch. The first eight passed before a browser navigation exposed a downstream connection abort on Windows. The ninth verifies that an abandoned request closes once without replay. Browser and database assertions are recorded separately in WI-068.

## Risks / Rollback

The loopback relay buffers media and is only suitable for isolated synthetic data. It does not establish native nginx, real provider or production behavior. Exit relay(lab) to release the temporary listener. No operational data, scheduler, deployment, external service or Git reference was changed.
