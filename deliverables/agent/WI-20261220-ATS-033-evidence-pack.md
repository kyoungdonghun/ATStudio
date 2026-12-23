# Evidence Pack · WI-20261220-ATS-033

2026-12-20 KST · local Windows · main 2076274 plus uncommitted work · se

## Summary and scope

- [x] Preserve TEST HOLD by default. Mount a scoped React client only after exact RESTRICTED capabilities on the local test origin.
- [x] Connect synthetic login, current member, catalog streaming, subscription quote and consent, annual review preview and ISRC registration to real endpoint contracts.
- [x] Assemble and verify the offline bundle and separate opt-in loopback proxy. No external execution or change to active configuration.

## Reference documents

[Handoff](WI-20261220-ATS-033-handoff.md) lists the injected Tier 0 standards, Tier 1 security, access, quality and versioning policies and Tier 2 template, React and decision index references. Rule source is .claude/config/context-injection-rules.json. [REQ](../user/REQ-20261220-ATS-011.md), [surface design](WI-20261220-ATS-025-evidence-pack.md) and [baseline](WI-20261220-ATS-030-evidence-pack.md) define boundaries.

## Evidence pointers

- frontend/vite.config.ts, frontend/sales-release/hold.css and frontend/src/salesRelease/{main.ts,hold.ts,requests.ts,restricted.tsx,restricted.test.tsx}. The scoped UI shares purchase terms, DTOs and KST expiry checks. Bearer state stays in memory. Each JSON API call first rechecks phase and release identity. No third-party SDK, provider redirect, charge, refund execution or original download.
- scripts/deployment/sales_release_restricted.py, sales_release_restricted.conf.in and test_sales_release_restricted.py. Eleven explicit method/path pairs including the new recording controller. All alternate test paths display the same role-specific panel. No ordinary application route fallback. The generated proxy denies query strings, noncanonical paths and unspecified API routes. Its separate manifest binds the default HOLD manifest digest.

## Commands and outputs

Set ATS_SALES_RELEASE_ID to ats-local-11b-20261220 in the local child environment.

- frontend · npm run build:sales-release (tsc -b and Vite), eslint src/salesRelease vite.config.ts and prettier --check src/salesRelease vite.config.ts sales-release/hold.css passed. The first build with tests caught an incorrect PERSONAL fixture enum. Corrected it to INDIVIDUAL and moved mounting out of the component module to clear a refresh warning.
- frontend · vitest run src/salesRelease vite.config.test.ts passed 47/47 after correction including stale phase, terms drift, renewal consent and preview edit invalidation.
- scripts/deployment · python -B -m unittest test_sales_release_restricted test_sales_release passed 13/13 including manifest drift, mixed releases and method filters.
- Repository root · python -B scripts/deployment/sales_release.py assemble and verify, then python -B scripts/deployment/sales_release_restricted.py twice. Immutable HOLD manifest 44be1e4c33cdffb87edde498735340fe24bcd69919d5ad99704da7ad6cbbf99e and alternate manifest 6eabd7d95d100a7740c6827bd52b12775f2808c1ae07f5b34b04f9a0252d3cb2. Local build/sales-bundles/ats-local-11b-20261220/app.jar SHA-256 179edd801205055073f02b6a66e823ccfcabc27bdeb4c0a9845b0a7b05109a4c. Bundled JS matches dist-sales-release SHA-256 db3bc70574758d9b2436cc30ddb43ea7bf8fe821cb9d5181ddb4b65087658485.

## MA integration evidence

MA separately reported Chrome via temporary Node forwarding from 18084 to 18083 on the migrated local fixture using the JAR and web above. Member at 1366×800 logged in, prepared a quote (201), selected six checks and stored consent (200, DB count one). Administrator at 375×800 logged in and obtained KRW 699,300 annual preview. Both logged out (204) with no horizontal overflow observed. This does not validate native nginx.

## Limits and rollback

Local scoped tests only. No native nginx execution, full 58-screen SPA acceptance, actual device, provider credentials, actual refunds, operational DB, backup reservation or deployment. The stream tag uses the same-origin stream path and relies on the backend guard for subsequent range requests. To revert the rehearsal, stop its isolated processes and use the unmodified default HOLD configuration and no restricted startup argument. No active service changes to revert.
