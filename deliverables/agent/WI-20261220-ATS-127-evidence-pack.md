# Evidence Pack for WI-20261220-ATS-127

## Summary and DoD

REQ-20261220-ATS-031 original 14. On 2026-12-20 qa-integ verified monthly buyer withdrawal intake. Main 207627434fa350a8908f9d4eb02d1115a9ce9496 had pre-existing changes. Dependencies WI125 and WI126.

- [x] Synthetic signup, verification, monthly checkout, download, redownload and license proof.
- [x] Two sequential profile submissions returned 201 for the same private OPEN PRIVACY_DELETION ticket. Both receipt links opened its detail. Another member saw no matching row and received 403 for detail.
- [x] Admin saw OPEN and posted one answer. The buyer signed in again, read the answer and saw IN_PROGRESS via the API.
- [x] One ticket, one answer, unchanged purchase evidence and one pending notice per inquiry event.

## Reference documents

WI-20261220-ATS-127-handoff.md, qa-integ, integration testing, .claude/config/context-injection-rules.json. Injected pointers follow.

- Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md
- Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md
- Tier 2 docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
- Context REQ-20261220-ATS-031 and WI057–100 packet references, WI116/117 harness and WI125/126 artifacts.

## Evidence pointers

- scripts/validation/sales_storefront_browser.cjs lines 28, 41, 550–578, 681–684, 785–807 add pricing-only member, second member, operator and returning member steps.
- scripts/validation/sales_storefront_browser.py lines 366–393, 424–425, 489–490, 512–515, 548 compare all rows of 12 order, entitlement, payment, agreement, subscription, license and download tables after delivery and after the answer. Common mail assertions run at PROOF.
- Four queued rows total including the original payment notice. Three PENDING inquiry events matched keys and audience. INQUIRY_RECEIVED and INQUIRY_ANSWERED belonged to the buyer, OPERATOR_INQUIRY had a null user. None of their details contained the full title, request, reply, buyer nickname or an at sign. One mock charge and one synthetic verification mail throughout.

## Reproduction and results

Windows, headless Chrome, temporary MySQL, loopback relay, mock payment and mail. WI125 jar SHA256 5C1CC4A705970E4FA0A3C789568170F281D9C871958CFEDDB4768023EB026D01 and WI126 frontend/dist-sales-storefront entry main-pWbtZeMR.js SHA256 CD6B5FAF81E2D5A7A27EC34B4DC2DDC37B40208B786768EBEDCED270AB5FD09F. The entry hash covers only that file.

```powershell
node --check scripts/validation/sales_storefront_browser.cjs
$env:PLAYWRIGHT_MODULE=Join-Path $env:LOCALAPPDATA 'npm-cache/_npx/e41f203b7505f1fb/node_modules/playwright-core'
$env:ATS_STOREFRONT_PRICING='18'
python -B scripts/validation/sales_storefront_browser.py monthly-withdrawal
Get-NetTCPConnection -State Listen | Where-Object LocalPort -In 18083,18084
```

Syntax passed. One requested browser scenario passed on first run, exit 0. Expected subscription denials and foreign license 404 observed. Final output was PASS monthly-withdrawal one private ticket, one answer, three inquiry notices, unchanged purchase. Neither port had a listener after exit.

## Risks, rollback and follow-up

No concurrent submissions, annual or mobile variant, actual deletion, cancellation, refund adjudication, external delivery or deployment tested. Full-string checks do not rule out partial disclosure. Retain human review for unused term and refund eligibility. Remove only monthly-withdrawal additions in these two scripts to roll back. No persistent fixture changes. Continue to WI128. Original 18 remains on hold.
