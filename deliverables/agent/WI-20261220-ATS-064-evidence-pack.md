# Evidence Pack · WI-20261220-ATS-064

## Summary

Local integration review for REQ-20261220-ATS-020. Exercise the packaged ⑭ journey through loopback HTTP with isolated MySQL and independent SMTP and payment responders.

## Scope / DoD Check

- [x] Preserve the previous happy path and both other-role checks.
- [x] Exercise identity, authentication, verification, consent and duplicate confirmation errors.
- [x] Check payment responder counts against database effects and queued mail.
- [x] Recheck the final candidate with ambiguous key deletion.

## Reference Documents (Tier 0-2)

| Tier | Injected documents | Purpose |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md, frontend-standards.md | Scope, terminology and testing |
| 1 | docs/policies/quality-gates.md, security-policy.md, access-control-policy.md, versioning-policy.md | Release boundaries and data handling |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, WI-20261220-ATS-058 through 061 evidence | Baseline and acceptance |

Injection follows .claude/config/context-injection-rules.json and the [handoff](WI-20261220-ATS-064-handoff.md) for qa-integ, required tier 0 plus policy context. Approval and WI dependencies are in [REQ-020](../user/REQ-20261220-ATS-020.md).

## Evidence Pointers

- [sales_journey.py](../../scripts/validation/sales_journey.py) implements isolated fixtures, payment and mail responders, HTTP replay and MySQL assertions. A separate fixture is created for each named scenario.
- [sales_journey_relay.py](../../scripts/validation/sales_journey_relay.py) serves the single UUID v4 verification link as a no-store page, leaves confirmation to the application, skips request logging and checks the expected mode on reads and writes.
- [test_sales_journey_relay.py](../../scripts/validation/test_sales_journey_relay.py) covers relay responses, scope restrictions, verification entry and the exact agreement between the HTML button target and fallback URL.
- [sales_journey_browser.py](../../scripts/validation/sales_journey_browser.py) owns the local fixture and checks database effects for [sales_journey_browser.cjs](../../scripts/validation/sales_journey_browser.cjs). The Chrome runner receives generated input over a private pipe and suppresses payloads, browser traces and exception text. It aborts nonlocal requests, withholds the response after upstream acceptance in lost mode and delivers the same confirmation twice concurrently in race mode.

## Commands & Outputs

2026-12-20 KST, Windows, main 2076274 plus working files, qa-integ. Use Python with assertions enabled. Start only the dedicated local candidate after building its isolated journey JAR. Reserve loopback 18083 and run the browser separately.

- `python -B scripts/validation/test_sales_journey_relay.py` passed six checks. An earlier assertion saw the generated URL reaching the inherited request formatter even though the sink was disabled. The relay now overrides request logging itself.
- `python -B scripts/validation/sales_journey.py success lost mismatch refusal issue-mismatch smtp` passed six scenarios on intermediate JAR f5d8933f6ba2560deaa2b2d6a09da5c3feaa6e82ec5d8d0e6d47e8f505697bc3. This run preceded the empty-body deletion response and the payment variant without a customer key.
- `node --check scripts/validation/sales_journey_browser.cjs` and `python -B scripts/validation/sales_journey_browser.py --help` passed. MA owns the actual Chrome run via `python -B scripts/validation/sales_journey_browser.py mail lost race`. Set PLAYWRIGHT_MODULE to a local Playwright installation if the default module cannot be resolved. Chrome must already be installed.
- `python -B scripts/validation/sales_journey.py delete-pending refusal smtp success lost mismatch issue-mismatch` passed seven fresh scenarios on ats-local-14r-20261220, JAR SHA-256 5d4d5ccb82a26ce30a8b08b483748b996f8ffaf81ec9cd4bd35256f02d1940ec.

## Tests

| HTTP scenario | Observed outcome on the final JAR |
|---|---|
| delete-pending | Card refusal 403 then deletion 202. One failed order, cancelled agreement, retained key ciphertext and fingerprint, pending provider confirmation, one open reconciliation incident after both confirmation calls. |
| refusal | Card refusal 403 then empty 200 deletion. One failed order. Key ciphertext and fingerprint cleared. No open incident. |
| smtp | First recipient rejected with SMTP 550. Registration 503, no buyer or verification token left. New registration 201 with a later generated ID, verified once. Payment response using Korean card method, a masked card object and no customer key completed. The masked form and method matched the agreement. |
| success | Two confirmations returned DONE and ACTIVE, one mock issue and one charge. Both synthetic WAV responses matched the fixture hash. One track history, one UUID license and one matching license period. One daily slot used and four left. The other member and admin were denied the original. The other member could not access the buyer's license. |
| lost | The payment responder counted an approval and dropped its connection before any response. Both attempts returned 400. One charge, no key deletion. The order stayed PENDING_PROVIDER_CONFIRMATION. |
| mismatch | The payment responder returned DONE with a total one unit larger than the order. Two requests left the order PENDING_PROVIDER_CONFIRMATION with one charge and no key deletion. |
| issue-mismatch | The issued key's customer differed from the requester. One issue, no charge, no deletion. The order stayed PENDING_PROVIDER_CONFIRMATION through both attempts. |

In each case the app rejected missing and stale modes with 409 and an out-of-scope signup with 403. Duplicate token parameters, unknown UUID and reuse of the successful token returned 400. Login before verification returned 403. Consent missing one of five items, absent renewal consent and confirmation before consent each returned 400 with zero calls to the mock provider. Confirmed consent was saved once.

Both successful payment flows recorded one pending payment notification. All five unconfirmed or refused flows denied downloads with 403 and created no paid period, entitlement, payment, active user subscription, license, download history or success notification. The failed and pending orders record one provider attempt. The payment responder logged only one request for each applicable operation. No verification token, buyer password, session or provider key is included in this record.

## Risks / Rollback

The relay runs on local Python HTTP. Production nginx, external identity services, actual Toss and SENS, charge settlement, later reconciliation and recurring jobs remain outside this replay. Billing notification dispatch stays disabled. Context exit stops the owned app, responders and temporary database. Keep the restricted application and the B2 download block unchanged. To retire the test, stop the dedicated local fixture and leave the journey build unused.
