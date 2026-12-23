# Evidence Pack — WI-20261220-ATS-069

## Summary

On 2026-12-20 KST, re reconciled the existing React storefront, a local relay and the isolated JOURNEY application on Windows, main 2076274 plus working files. [REQ-021](../user/REQ-20261220-ATS-021.md) · [Summary](../user/WI-20261220-ATS-069-summary.md)

## Scope / DoD Check

- [x] Match the final storefront, relay and application versions to the tested interface.
- [x] Trace one synthetic personal Standard monthly purchase through member and operator views.
- [x] Separate duplicate delivery and browser response loss from provider uncertainty. Identify remaining gates.

## Reference Documents

The [handoff](WI-20261220-ATS-069-handoff.md) supplies Tier 0 core, documentation, development, glossary and frontend standards, Tier 1 quality, security, access and versioning policies, Tier 2 index, evaluation template and React guidance. The [⑬ screen inventory](WI-20261220-ATS-057-evidence-pack.md) and [⑭ synthetic application](WI-20261220-ATS-065-evidence-pack.md) supply the baseline.

## Evidence Pointers

- [Frontend](WI-20261220-ATS-066-evidence-pack.md) built the isolated storefront, verified the exact local callbacks and replaced the external SDK in this build. The fixture uses local policy text and an inert card simulator.
- [Relay](WI-20261220-ATS-067-evidence-pack.md) checked browser and application identities separately. Its 151-file preflight predates the final 153 served files. Only track 1 is downloadable.
- [Chrome run](WI-20261220-ATS-068-evidence-pack.md) and [browser assertions](../../scripts/validation/sales_storefront_browser.cjs) cover the UI. The [runner](../../scripts/validation/sales_storefront_browser.py) uses the [database checks](../../scripts/validation/sales_journey_browser.py) in a fresh isolated fixture per case.

## Commands & Outputs

WI-069 read and compared the artifacts without starting a server. From scripts/validation, use Python with assertions enabled and bytecode writes disabled.

```python
import hashlib
import sales_storefront_relay as r
h = lambda b: hashlib.sha256(b).hexdigest()
a = r.assets()
r.routes()
print(len(r.edge.PAGES), len(a), len(r.MANIFEST.read_text().splitlines()))
print(h(''.join(h(a[k][1])+'  '+k+'\n' for k in sorted(a)).encode()))
```

The counts were 58 page patterns, 153 served files and 129 API operations. The inventory excludes release-id.txt. No served body contained the external provider script host. Get-FileHash, hashlib and zipfile established the following identities. The normalized journey route bytes matched the source and the pin.

| Artifact | SHA-256 |
|---|---|
| ats-local-15-20261220 served inventory | 5a2169c075fa93b64f8bc4e8dd16fe955038beacd2977c14f8afa4c53a049d94 |
| index.html | 372f5b0cb880412150f6c5f16a0361c7cf4b09a0955056fd438e2b86cddc801e |
| assets/main-D52g6OK5.js | c23fa6f5b2dd59c3153b42dc9e8f62af5145089b19e778ad55af5d383cacb368 |
| ats-local-14r-20261220 JAR | 5d4d5ccb82a26ce30a8b08b483748b996f8ffaf81ec9cd4bd35256f02d1940ec |
| journey-routes.txt (LF) | 9cb5442ea21a3b36922def00b55d34c6a488a85e4453f15f85f3bff70d087b8f |

## Tests

The component owners reported 221 frontend checks across 14 files and 9 relay checks. The separate Chrome scenarios used the actual local application and MySQL. A prior approval reached DONE while the management page still displayed a hold. The final checks require visible active status and expiry.

- mail — Signup, captured SMTP link and explicit verification, login, monthly selection, five mandatory confirmations and renewal agreement. Approval for KRW 9,900 recorded one payment, active subscription, entitlement and queued success notice. The first and repeat downloads matched the synthetic WAV hash and left one history record and one license. The member detail matched the order and hash. Another member saw an empty list and was denied the direct detail. Operator views matched the order, amount, buyer, track and license.
- lost — The app committed and the browser did not receive its response. The screen queried the order outcome automatically and displayed active access.
- race — Two concurrent upstream deliveries of one click yielded 400 and 200. The browser lost the response and recovered through order lookup. Both recovery cases ended with one charge, one grant and one queued notice per fixture. Neither requested a download or created a license.

Invalid token handling and provider-to-server response loss were previously exercised on the same JAR in [WI-064](WI-20261220-ATS-064-evidence-pack.md). They are separate from this storefront browser count.

## Risks / Rollback

The checks cover the specified purchase and role paths only. The route inventory does not establish every screen action. Independent review, native nginx, real provider and SENS delivery, annual purchase, renewals, cancellation, refunds and subsequent reconciliation remain separate. Stop the local relay and disposable fixture to end the exercise. No production, backup schedule, B2 download policy or Git history changes.
