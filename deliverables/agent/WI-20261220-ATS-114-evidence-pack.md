# Evidence Pack WI-20261220-ATS-114

## Summary and scope
REQ-20261220-ATS-031, roadmap 14D, depends on WI108. The local pricing rehearsal admits the synthetic buyer's two renewal controls. WI116 owns end-to-end observation.

- [x] Added only DELETE /api/user-subscriptions/me and POST /api/user-subscriptions/me/reactivate to the pricing manifest and pinned its digest in both consumers.
- [x] Tested identity, state and request restrictions locally. No external effects or Git writes.
- [ ] Browser and MySQL evidence deferred to WI116. Stage 18 remains on hold.

## Reference documents
MA context per WI114 handoff INPUT POINTERS and .claude/config/context-injection-rules.json, se, local Java and relay.
- Tier 0 under docs/standards includes core-principles, development-standards, documentation-standards, glossary and frontend-standards.
- Tier 1 under docs/policies includes quality-gates, security-policy, access-control-policy and versioning-policy.
- Tier 2 includes docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md and WI108 evidence.

## Evidence pointers
- SalesJourney.java lines 287–315, 338–354, 378–408. The read fallback is GET-only. Both writes require the authenticated verified fixture buyer, current paid proof including approval and entitlement, sole owned subscription and matching TOSS agreement, original local-payment-14 mock order and matching status/date. Cancel allows a valid changed catalog. Resume needs original amounts and no price-change row at all, even historical, no pending plan or cycle, and an available retained key.
- sales_storefront_relay.py around line 126 enforces empty bodies, no query and bearer presence alongside existing marker and origin checks. The backend validates identity.
- Existing UserSubscriptionService.java lines 265–305 and 349–370 lock and update the agreement and subscription without issuing a charge. The local catalog guard precedes that transaction. Concurrent price administration is outside this serial fixture.
- SalesJourneyTest exercises manifest isolation, wrong principal, absent proof, H2 owner, provider receipt identity, status and pending changes. test_sales_storefront_relay.py uses an ephemeral loopback listener and stub upstream.

## Reproduction and results
2026-12-20 local se, main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus preexisting untracked sales tree.
```powershell
$env:ATS_SALES_RELEASE_ID='ats-local-18-20261220'; .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*SalesJourneyTest' --tests '*IntegratedRoutesTest' --tests '*RestrictedSalesTest' --tests '*UserSubscriptionServiceTest' --console=plain bootJar
Set-Location scripts/validation
python -B -m unittest test_sales_storefront_relay
$env:ATS_STOREFRONT_PRICING='18'
python -B -m unittest test_sales_storefront_relay
Remove-Item Env:ATS_STOREFRONT_PRICING
$env:ATS_STOREFRONT_LEGACY='15'
python -B -m unittest test_sales_storefront_relay
```
JUnit 62 passed, zero failures, errors or skips under build/sales-journey18-java/test-results/test. BootJar succeeded. Python 33 passed in each of default, pricing and legacy modes in separate shells.

## SHA-256
- `src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java` 4b5469e9d30cff68111626e3529fefe1324c66d7ed06ddb7aefdc44db64bd196
- `src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesJourneyTest.java` 0d587ddaeb1de16a5a63e336d172f35bb55dde45abe4199f14f67a9a5c48edd6
- `src/salesRelease/resources/pricing-routes.txt` c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e
- `scripts/validation/sales_storefront_relay.py` 58b307687b2e730506f0c57aeef7008ca5c0ef3fa198d2612fab26da184044b9
- `scripts/validation/test_sales_storefront_relay.py` b1f34001815c2e8999ff3b5b7406a79c701aed06ecb6c0976d4ca01109185618
- `build/sales-journey18-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar` b1e57e90f8c67f1a6c85914225bb9fdc568f00883ea4576d460af416b6b5f369

## Risks, rollback and follow-up
WI116 should check charge count, paid access, dates, owner and state before and after each action. No production authority, provider, external mail or actual customer test. Roll back only the two manifest entries, both pins, renewal guards and associated tests, then rebuild both paired local bundles. Prior pricing digest aa006f00a000839bdaceb382d2b0a206fde55ac62b9ef2fdb718eacc906cde56.
