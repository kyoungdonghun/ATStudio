# Evidence Pack · WI-20261220-ATS-065

## Summary

Local reconciliation of the revised ⑭ sales exercise under [REQ-020](../user/REQ-20261220-ATS-020.md), 2026-12-20 KST, Windows main 2076274 plus working files. The MA owns Chrome observations. The re role compared artifacts, checks and acceptance limits. The [local acceptance summary](../user/WI-20261220-ATS-065-summary.md) records the final result.

## Scope / DoD Check

- [x] Check release identity and route parity against [the initial rehearsal](WI-20261220-ATS-061-evidence-pack.md).
- [x] Reconcile application, browser, local billing and mail findings on the final revision.
- [x] Keep ⑬ separate and preserve operational boundaries.

## Reference Documents

[Handoff](WI-20261220-ATS-065-handoff.md) under `.claude/config/context-injection-rules.json`. Assignee re, verification and regression reconciliation.

| Tier | Injected references | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Evidence and contract terminology |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Synthetic identities, isolation and release scope |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Checkpoints, results and UI context |

## Evidence Pointers

- Earlier [app](WI-20261220-ATS-058-evidence-pack.md), [web](WI-20261220-ATS-059-evidence-pack.md) and [local exercise](WI-20261220-ATS-060-evidence-pack.md) identify the baseline.
- The [application review](WI-20261220-ATS-062-evidence-pack.md) and [UI review](WI-20261220-ATS-063-evidence-pack.md) own implementation and focused checks. See [sign-up](../../src/main/java/com/atstudio/atstudio/service/EmailService.java#L61), [admission](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L96), [key and charge](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/TossBillingProvider.java#L331), [key deletion](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/TossBillingProvider.java#L418) and [browser contract](../../frontend/src/salesRelease/journey.ts#L102).
- [Integration review](WI-20261220-ATS-064-evidence-pack.md) owns the [HTTP fixture](../../scripts/validation/sales_journey.py) and [temporary relay](../../scripts/validation/sales_journey_relay.py). The MA checked the local response variants against the [Toss API](https://docs.tosspayments.com/reference) and [error codes](https://docs.tosspayments.com/reference/error-codes).
- This WI owns reconciliation documentation only.

## Commands & Outputs

Checked `git status --porcelain --branch` and `git rev-parse HEAD`. From the repository root, Python with `-B` used zipfile, hashlib and ElementTree to inspect the JAR, linked web assets and JUnit XML. Read text as UTF-8, normalize CRLF in manifests and inspect JAR entries directly. An initial attempt assumed an unpacked classes directory and the system encoding. Those assumptions were removed.

The JAR release ID, web release-id.txt and JS bundle matched `ats-local-14r-20261220`. The default marker remained `TEST HOLD`. The sole [journey manifest](../../src/salesRelease/resources/journey-routes.txt) in the package matched the source and its SHA-256 pin `9cb5442ea21a3b36922def00b55d34c6a488a85e4453f15f85f3bff70d087b8f`. All 125 [integrated routes](../../src/salesRelease/resources/integrated-routes.txt) were retained. Registration, verification, billing confirmation and original retrieval brought the set to 129 distinct entries. This is a manifest comparison. The temporary relay admits a narrower set.

| Local artifact | SHA-256 |
|---|---|
| Intermediate build/sales-journey-java/libs/*-sales-release.jar | f5d8933f6ba2560deaa2b2d6a09da5c3feaa6e82ec5d8d0e6d47e8f505697bc3 |
| Revised build/sales-journey-java/libs/*-sales-release.jar | 5d4d5ccb82a26ce30a8b08b483748b996f8ffaf81ec9cd4bd35256f02d1940ec |
| frontend/dist-sales-journey/index.html | 739adf53b36d2289b7f10b31cea8dcd3296996e9731be95654fd2090ea965025 |
| assets/index-BQ_OxY9D.js | e43b3f0901383026aa6653e546efc4f8b2360ed21268deebab369f10f038952e |
| assets/index-C41dz0-q.css | 5dacfa808a4de296d6cdc414c9c9726f02644bf29ac077e75af9401873023508 |

## Tests

### Focused regression

The re role read 11 JUnit suites from `build/sales-journey-java/test-results/test` and one from `build/test-results/test`. They contained 110 and 42 cases with no failures, errors or skips. WI-063 reported 128 release and build tests plus 85 UI regression tests. These groups exclude superseded attempts. The frontend checks also covered TypeScript, ESLint and Prettier.

### Revised HTTP fixture

WI-064 recorded six relay and mail checks plus seven fresh database exercises on 5d4d5ccb. Reproduce via `python -B scripts/validation/test_sales_journey_relay.py` and `python -B scripts/validation/sales_journey.py delete-pending refusal smtp success lost mismatch issue-mismatch`. The ⑭ route, account and mode checks were enforced. Invalid and reused tokens, premature login, omitted confirmations, missing renewal consent and premature approval were rejected.

The two successful cases included retrying registration after SMTP rejection without resetting the MySQL sequence. In each, two confirmations produced one charge and one success notice in PENDING. Two matching WAV responses used one daily slot and yielded one license and one period. The seeded member and administrator could not download, and the member could not see the buyer's license.

After simulated provider approval, both a dropped provider response and a wrong amount left the order pending with a single charge request. A different customer at issuance left the order pending with zero charge requests. A card refusal with confirmed key deletion cleared the key. A refusal with HTTP 202 deletion left the key protected and one incident open. Both orders failed. In these five non-grant cases there was no active grant, license, download history or success notice.

### Revised Chrome fixture

The MA ran `python -B scripts/validation/sales_journey_browser.py mail lost race` with PLAYWRIGHT_MODULE pointing to a local installation and Chrome 159.0.8154.108. All three cases exited successfully on 5d4d5ccb. The [Python fixture](../../scripts/validation/sales_journey_browser.py) creates separate MySQL databases and compares the buyer, monthly quote, five confirmations and renewal, DONE order, active grant, matching payment and one pending notice. The [browser checks](../../scripts/validation/sales_journey_browser.cjs) restrict network requests to the local origin. Each case recorded one accepted mock charge.

| Case | Browser and database result |
|---|---|
| mail | The SMTP verification button and fallback URL matched. The page cleared the query and kept the token out of the inspected DOM, browser storage and referrers. Verification ran once after explicit confirmation. Two WAV requests, one download history row, one license and one period. Logout reached the end screen. |
| lost | The app committed approval. The browser received no approval response and stopped with an uncertain result and no submit controls. One upstream confirmation. Zero download, license or period rows. |
| race | One click produced two concurrent identical upstream confirmations. At least one returned 200. The allowed second statuses were 200, 400 and 409. The exact pair was not recorded. The browser response was withheld. One charge, one active subscription, one queued success notice and zero download, license or period rows. |

### Intermediate Chrome runs

The MA ran two fresh Playwright Chrome sessions on the f5d8933f package. Use `with journey() as (fx, lab), relay(lab)` in a fresh loopback fixture for each. Restrict requests to the relay origin and pass only synthetic inputs through a private pipe. Start at `/sales-journey`. Do not persist tokens or enable tracing.

1. Reconstruct the local verification URL from the token parsed from captured SMTP. Load it in Chrome and confirm there is no verification request until the user clicks. The token was absent from the resulting address, DOM, web storage and outgoing referrer checks. One verification request followed the click. Signup, verification, login, monthly preparation, consent, confirmation, subscription, two WAV receipts, license list and detail, then logout completed. All 33 API responses succeeded. The browser recorded no external request. The joined buyer, quote, consent mask 31 plus renewal, DONE order, nonrevoked grant, ACTIVE subscription, period and license matched the same track. The fixture counted one each of order, consent, entitlement, subscription, payment, success notice, download record, license and period. Local signup SMTP, billing issue and charge were each accepted once.
2. Use the manual token path. On the confirmation request, obtain HTTP 200 via `route.fetch` then abort the browser response. The UI showed uncertainty with no submit controls or automatic retry. The browser saw 16 API responses excluding the dropped one and no outside requests. The backend showed one order, subscription, payment, grant and queued success notice. Download, license and period counts remained zero.

## Risks / Rollback

This exercise covers a dedicated local personal monthly journey with synthetic inputs. Payment mail is checked at the queue. No external mail delivery, provider TEST or LIVE, native nginx, full ⑬ screen integration or automatic reconciliation of pending orders was established here. Stop the temporary relay and dispose of owned fixtures. Retain HOLD outside the explicit exercise. No operational access, B2 change, backup scheduling or Git write was authorized.
