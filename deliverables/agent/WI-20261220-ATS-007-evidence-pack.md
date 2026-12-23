# Evidence Pack · WI-20261220-ATS-007

## Summary

2026-12-20 KST, cr, local Windows, main 2076274 plus the working tree. The earlier packaged run checked an account with no paid rights and a malformed checkout request. It could not establish that the hold also covered a paid license holder. The replacement fixture observes the grant, then repeats requests under the default hold.

## Scope and acceptance

Use temporary MySQL, the pinned candidate JAR, synthetic media and locally generated identities. Check authenticated HTTP responses, body bytes, persisted state and cleanup. Preserve the live B2 service, backup jobs and all external accounts.

## Reference documents

The [handoff](WI-20261220-ATS-007-handoff.md) carries the injected pointers from the project context rules for cr. Tier 0 covers the core principles, development, documentation, terminology and evidence standards. Tier 1 covers security, quality and access control. Tier 2 includes the [prior runtime](WI-20261220-ATS-004-evidence-pack.md), [transaction](WI-20261220-ATS-005-evidence-pack.md), [UI](WI-20261220-ATS-006-evidence-pack.md) and API evidence. [Approved scope](../user/REQ-20261220-ATS-003.md).

## Evidence pointers

- `scripts/validation/sales_candidate_loopback.py` uses the original fixture's loopback MySQL helper, generated password, fresh signing material, two generated WAV/MP3 pairs and clean child environment. Copy and pin the JAR before using its SQL resources or launching it.
- `seed_paid_period` supplies one completed synthetic KRW order, terms, consents, a paid period and entitlement. `positive_control` requires actual download responses and checks owner evidence, quota and one persisted grant. `check_mismatched_recording` changes only the second synthetic recording's expected hash in the disposable database and checks rollback.
- `check_held` runs after stopping the first child and starting the same copy with no download override. `financial_state` compares payment, billing, sale and download records, counters and user/session indicators. `check_checkout_blocked` sends controller-shaped bodies and the canonical prepare key. Consent and confirm reuse the synthetic completed order and quote to check the closed HTTP gate.
- Runtime paths reviewed include SalesCandidate.Preview, SecurityConfig, LicenseService, DownloadService.download, SalesLicenseEvidence.record, PurchaseConsentController and PaymentController.

## Commands and tests

Run `python -B -u scripts/validation/sales_candidate_loopback.py` at repository root on Windows with Python 3.11+, MySQL 8, Java 17 and the FFmpeg path from windows_roundtrip.py. Use exclusive loopback port 18082. The expected archive digest is `76f90a165db5b7aaf86da40e373543b22bf30be53ab58d1cd1a3e4fe633eb778`.

On the first expanded run, paid first and repeat delivery succeeded. The admin prepare assertion failed on HTTP 403 because the role filter uses a JSON denial. The fixture now checks the role-specific 403 body and independently requires empty 403 responses at the candidate interceptor for ordinary users. The next run passed and cleaned up. The final checks add the hash mismatch and both remaining checkout POSTs.

The final Python run completed with exit 0, PASS and CLEAN. Output was collected after the interactive wait was interrupted. At 00:37 KST, there was no listener on 18082. No further run was needed to determine that result.

| Check | Observed in the packaged app with 62 temporary MySQL tables |
| --- | --- |
| Single paid user, originals explicitly enabled inside the first child only | WAV bytes matched on both requests. A single download row, a version 4 license UUID, one evidence period and track counters 1 and 0 persisted. Remaining quota went from 5 to 4 and stayed at 4. |
| Second recording with incorrect catalog digest | HTTP 404 without attachment. The database comparison found no changes to the delivery records, counters, license, entitlement or notices. The synthetic catalog digest was restored. |
| Unsubscribed second user and admin, first child | Both received 403 for the WAV. Their quota was zero. |
| Default hold after restart, both tracks and three authenticated accounts | All 12 GET and HEAD checks returned 403 with an empty body and no attachment. The owner retained matching proof and history. The other member and administrator saw empty personal records and 404 for the owner's license via the personal endpoint. |
| Streaming while held | Guest, owner, second member and administrator received byte-identical MP3s on both tracks and HTTP 206 for bytes 2300–2650 with matching Content-Range. All four source file hashes survived both runs. |
| Payment writes in both modes | All 18 prepare, consent and confirm POSTs across three roles were refused with 403. The fixture checked watched rows around each group. No extra order or billing notice appeared. |

## Supplementary browser observation

The MA separately reported PASS and CLEAN for local Chrome against this JAR, a temporary MySQL and frontend asset `index-DB82rakS.js`. At 1366 and 320 CSS pixels using Seoul time, and 375 using US Pacific time, the MA observed synthetic login, owner license list and detail matching UUID, dates, ISRC, order and hash, download history, and four hold screens for checkout, success, failure and management. There was no horizontal overflow or payment API request. Logout and database comparison succeeded. These observations apply to the named build and browser widths only. The Python command above exercises the HTTP and database layer independently.

At 00:38 KST the MA reported the final Chrome run against `index-Bg57auAJ.js` with the same packaged app. The seven authenticated pages above passed at all three widths. Guest checks at the same widths covered individual and business monthly and annual plans, list prices, FAQ, signup display, hold state and absence of horizontal overflow. GET `/api/subscriptions` and `/api/utils/public-capabilities` returned HTTP 200 from the local JAR. The MA reported stable order, quota and session checks and PASS/CLEAN for the integrated fixture. These were Chrome viewport checks, with no physical handset or remote service involved.

## Limits and rollback

The paid inputs were seeded. No provider issued an approval or sent mail. The fixture checks the packaged hold, permission separation and local persistence, with no claim about actual provider behavior or production. To back out, revert only the WI007 additions to the local loopback helper. Keep WI004 and other work intact. The temporary app, database and generated files are scoped to each run.
