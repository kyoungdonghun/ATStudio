# WI-20261220-ATS-037 · Sales release integration review

2026-12-20 KST · Windows · main 2076274 with local changes · qa-integ. [REQ](../user/REQ-20261220-ATS-012.md) · [Handoff](WI-20261220-ATS-037-handoff.md) · [Summary](../user/WI-20261220-ATS-037-summary.md)

## Scope and references

- [x] Confirm the local HOLD bundle and the separate optional RESTRICTED proxy agree on the release and admitted operations.
- [x] Reconcile the MA's packaged application and browser observations with the component reviews below. No servers started by this reviewer. Changes limited to this evidence pack and its user summary.

Per .claude/config/context-injection-rules.json, the handoff injects Tier 0 core, development, documentation, frontend and glossary standards, Tier 1 security, quality, access and version policies, and Tier 2 docs/index.md, evaluation and React references. [Design](WI-20261220-ATS-027-evidence-pack.md), [app](WI-20261220-ATS-034-evidence-pack.md), [database](WI-20261220-ATS-035-evidence-pack.md), [web and proxy](WI-20261220-ATS-036-evidence-pack.md).

## Independent read-only checks

The following identities are SHA-256 of the actual local files under build/sales-bundles for release ats-local-11c-20261220. The optional directory is restricted-local/ats-local-11c-20261220.

| File | Digest |
|---|---|
| app.jar | 18fb4c035b5cf13a6eaadca7adf6308e29fe5372cadb99f178d4e7a0f062c98d |
| manifest.json | 2098e4ddfb17524637d255159f4df8d55cc4affc91f0ae7f6fe22ca3a91ef8e8 |
| nginx.conf | c6543e8d059f858590f7b9f4951b366526e85812bf53573200dbbb71464bc414 |
| Optional manifest.json | 1dc33ff20e69a4f430affbd1ae1ce4c47a6302719509fca2ab560441268b5281 |
| Optional nginx.conf | 02030b53a06be347b64b9a95dff970674510e1141ef977591dc11bf1e271de8a |

1. Set the child process variable ATS_SALES_RELEASE_ID to the release ID above and run `python -B scripts/deployment/sales_release.py verify` from the repository root. TEST HOLD matched. The [verifier](../../scripts/deployment/sales_release.py) checked the marker, entry point, exclusions, required classes, four SQL assets and web files.
2. In memory with Python hashlib, json and zipfile, compare app.jar to the sales release JAR under build/libs and all four bundled web files to frontend/dist-sales-release. Rehash the four SQL members inside the archive. All digests matched. Read the optional configuration and compare its bytes to [render](../../scripts/deployment/sales_release_restricted.py) applied to the verified web directory. The optional manifest contains the correct HOLD manifest digest, config digest, release ID, environment, phase and sorted allowed list.
3. Parse [READ and WRITE](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java), add the capabilities GET, and compare exact method/path pairs to the optional manifest. Confirm every path literal in RestrictedSales$Policy.class. Compare the 11 pairs to all generated API location and method checks, expanding track and payment ID variables to positive integer patterns. Agreement across all 11, five GET and six POST. The default HOLD inventory exposes only the status route among 171 reviewed entries. Each proxy has its own phase and release header and suppresses the upstream header.

## MA packaged tests and reproduction

Final counts were 28 JUnit, 62 frontend, 15 proxy and bundle, and five isolated MySQL cases, all passing. MA reran `python -B scripts/sales_migration/test_rehearse.py -v` after the last changes, 5/5 in 135.579 seconds. These 110 cases count each final test once.

MA executed these trials separately with the same JAR. These observations are additional to the component case counts. The local Node relay and request driver were temporary. The steps below describe their inputs and assertions.

1. Run the packaged JAR without arguments in a disposable directory on loopback 18083. The capabilities GET returned 200 with HOLD. Five other methods returned 405. Nine unrelated requests including login, signup, stream, original, order and refund preview returned 503. Stop this process before restricted checks.
2. Use [fixture()](../../scripts/sales_migration/rehearse.py) in a temporary MySQL instance. It supplies a frozen synthetic 52-table source, a fresh 62-table projection, separate launch control, synthetic credentials and distinct 2-second WAV and MP3 files. For the restricted boot, map fixture PORT, USER, PASSWORD, RECEIPT, PUBLIC and PRIVATE to the corresponding ATS_11B_ process variables privately. Use Java 17 with temporary directory above the fixture root and the sole app argument `--restricted-local`. Keep provider calls and tasks disabled. Substituting reserved for receipt prevented startup. Correct startup passed. Changing the receipt bytes, launch server UUID or member verification separately returned 503, restoring each value before proceeding. A status query string returned 403.
3. Sign in as both fixture roles. Original GET and HEAD returned 403. Unlinking the stream with optional fallback returned 403. Restoring the MP3 and removing its recording entry kept the first, middle and last 16 bytes playable via three 206 responses matching the file. Prepare returned 409. Member recording registration returned 403. Fractional version returned 400, wrong generation or hash 409. Two identical admin registrations left one row. Replacing its code returned 409.
4. Submit the monthly plan 1 prepare command twice under one UUID. Both 201 responses identified one order and quote. A mismatched original digest blocked consent with 409. Missing renewal or fifth check returned 400 and another principal returned 403. Two concurrent valid consent submissions returned 200 with one row. Provider confirmation returned 403 and no subscription payment existed before the synthetic refund fixture.
5. Seed synthetic annual payment 711 and matching period from 2025-01-10 with request received 2025-04-10 KST. Member preview 403, admin preview 200. KRW 999,000 less three completed months at KRW 99,900 yielded KRW 699,300. False, string and numeric usage confirmations returned 400. No refund was created. Logout returned 204. A changed MP3 timestamp stopped streaming with 403. Restore the test timestamp and restart. Counts 55 and 14, one consent and one synthetic payment persisted, with zero refunds.
6. In a separate projected fixture, relay 18084 to 18083 locally and serve the assembled web files. The relay used the generated proxy mode and ID header. Playwright with local Chrome withheld login when the header was absent, HOLD or a different ID. At 1366×800 the user signed in, opened the catalog, advanced muted MP3 playback with a 206 response, prepared annual plan 1 (201) and checked all six boxes (200, one consent). At 375×800 the administrator saw 699,300 and editing an input invalidated the preview. Zero refunds. Both roles logged out with 204 and neither viewport overflowed horizontally.

## Limits and rollback

These checks concern a local restricted rehearsal. Native nginx syntax and forwarding, a physical phone, audio quality, the entire sales UI, real member erasure, real provider activity, independent receipt custody, restoration to another server and operational load remain unverified. The proxy header detects mismatches and cannot authenticate a caller. The catalog is frozen and the two roles are synthetic. Do not use this harness for LIVE or reuse 11-B receipts with the changed launch schema. On mismatch stop the disposable processes and retain HOLD. Reconcile an interrupted transfer with both records before any recovery. Never repeat initialization or restore the previous trial over later sales. No production or backup changes.
