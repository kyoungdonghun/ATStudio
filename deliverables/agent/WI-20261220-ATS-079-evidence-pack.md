# Evidence Pack — WI-20261220-ATS-079

## Summary

The independent integration review extended the annual purchase checks to cover the payment period used for refunds, the administrator's read-only estimate and a subsequent change in the current catalog price.

## Scope / DoD Check

- [x] Reviewed the [076 browser checks](WI-20261220-ATS-076-evidence-pack.md) under the [079 handoff](WI-20261220-ATS-079-handoff.md) and [REQ-024](../user/REQ-20261220-ATS-024.md).
- [x] Retained monthly purchase, lost response, provider uncertainty, repeat action, member separation and mobile cases. Added annual provider uncertainty and repeat action cases.
- [x] Added focused tests for the isolated price change and ran the relay suite in both modes.
- [x] Assigned real local Chrome, MySQL and candidate artifact execution to WI-080. Operational and release status remains HOLD.

## Reference Documents (Tier 0-2)

| Tier | Handoff context | Purpose |
|---|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md` | Ownership, naming, code and evidence rules |
| 1 | `docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md` | Isolation, roles, release boundaries |
| 2 | `docs/index.md`, `docs/templates/eval-report-template.md`, `.agents/skills/react-best-practices/AGENTS.md` | Current checkpoints, evaluation and browser context |

Injection rules follow `.claude/config/context-injection-rules.json` for qa-integ, a cross-layer review with Tier 0 and Tier 1 requirements.

## Evidence Pointers

The previous journey could pass without checking the stored payment period's monthly list price against the consented quote. A correct annual charge and an active subscription alone would miss an inconsistent refund basis.

- [SQL assertions](../../scripts/validation/sales_journey_browser.py) in `assertions` now join the quote, five confirmations, order, order period, payment period, subscription, entitlement, renewal date, payment and pending success notice. The period must have the same monthly list price, amount, price version, dates and cycle. Delivery additionally ties the license to the same dates. Refund, case and entitlement-decision counts must stay zero.
- [Python runner](../../scripts/validation/sales_storefront_browser.py) in `reprice_fixture` requires the owned disposable annual fixture, launch marker, server UUID, database, subscription and synthetic payment. A single current list price moves from KRW 9,900 to KRW 12,900. The stored quote and payment evidence stay unchanged. The provider uncertainty case checks one accepted attempt pending confirmation, zero grants and zero payment-success notices.
- [Chrome journey](../../scripts/validation/sales_storefront_browser.cjs) in `member-preview-denial` through `operator-annual-result` checks the buyer's denial, administrator validation and an estimate using the original monthly price after repricing. With zero complete months, no extras and no prior refunds, the expected estimate is KRW 99,000. No refund is submitted. The three-month calculation belongs to WI-078.
- [Guard tests](../../scripts/validation/test_sales_storefront_relay.py) reject a wrong release, amount, missing ownership and an update count other than one.

## Commands & Outputs

On 2026-12-20 KST, qa-integ ran the following on Windows, `main` at `2076274` plus working files.

```powershell
Set-Location scripts/validation
node --check sales_storefront_browser.cjs
python -B -m unittest test_sales_storefront_relay
$env:ATS_STOREFRONT_LEGACY='15'
python -B -m unittest test_sales_storefront_relay
```

## Tests

CJS syntax passed. The same 17 relay tests passed in default mode and again in legacy mode. These checks verify guard behavior and parsing only. WI-080 owns integrated results for the real local browser and disposable database.

## Risks / Rollback

The synthetic price update applies only within the temporary database. A wrong row count stops the run. Discard the isolated fixture through its existing lifecycle. To remove the added assertions, reverse only the WI-079 changes in the four validation files above. This WI changed no runtime service, production data, payment, mail or backup schedule.

## Follow-ups

WI-080 should run the full local journey in a fresh shell without the legacy override and record each outcome separately, including any failures. The short-lived annual browser order cannot demonstrate three elapsed months. Check WI-078 for that boundary.
