# Evidence Pack — WI-20261220-ATS-061

## Summary

The local synthetic monthly path passed in separate HTTP and Chrome fixtures. The MA ran Chrome. The re role reconciled the component reports, artifact identity and scope on 2026-12-20 KST, Windows, main 2076274 plus working files.

## Scope / DoD Check

- [x] Link one synthetic buyer's signup, email verification, quoted terms, consent, local confirmation, grant and license.
- [x] Check duplicate approval, redelivery, denied access and release pairing.
- [x] Preserve the distinction between the ⑬ UI and this standalone ⑭ journey.

## Reference Documents

[Handoff](WI-20261220-ATS-061-handoff.md) lists Tier 0 standards, Tier 1 quality, security, access and versioning policy, and Tier 2 project and UI references. [REQ](../user/REQ-20261220-ATS-019.md) and [prior scope](WI-20261220-ATS-057-evidence-pack.md) bound this work.

## Evidence Pointers

[App](WI-20261220-ATS-058-evidence-pack.md) covers Java 39/39. [Web](WI-20261220-ATS-059-evidence-pack.md) covers 89/89 and build checks. [Replay](WI-20261220-ATS-060-evidence-pack.md) covers synthetic MySQL, SMTP capture, billing simulator and relay. WI-061 records this pack, the linked user summary and request status.

## Commands & Outputs

Get-FileHash and Python zipfile/hashlib read the executable and static files. The JAR identity, web release-id.txt and JavaScript marker all matched ats-local-14-20261220. The packaged journey route file matched the source after line-ending normalization. Compare-Object against integrated-routes.txt retained all 125 previous entries and added four, registration, verification, confirmation and original retrieval. Application guards and the limited relay restrict access further.

| Local artifact | SHA-256 |
|---|---|
| build/sales-journey-java/libs/*-sales-release.jar | 949e426a5272a272dce7cbee06a9fbd0502e5c133cd614512ec969b9787bf779 |
| frontend/dist-sales-journey/index.html | e50452a87a522ef64207d80cb774796cb2a4d7f81fc9c9dd0d9d659d9c5d84dd |
| assets/index-B9NPLM3y.js | 93fee86b7cbbdc04be5addcfc45f38fbc12653c7856ebf14a6665999a2a22e3c |
| assets/index-C41dz0-q.css | 5dacfa808a4de296d6cdc414c9c9726f02644bf29ac077e75af9401873023508 |

## Tests

MA launched headless Chrome via Playwright on /sales-journey at loopback port 18084 under journey() and relay(lab). A fresh browser process received synthetic credentials and the captured verification token privately through a pipe. Signup with three required boxes returned 201. Verify and login returned 200. Monthly preparation returned 201. Consent, confirmation, subscription and two WAV responses with license list and detail each returned 200. The browser compared both in-memory audio digests to the period evidence and checked the same license identity, then reached the end screen after logout 204. There were 32 API responses including capability reads, zero HTTP errors and no external browser attempts.

The MA joined sales_order_quote, sales_order_consent (mask 31, renewal accepted), DONE payment order, nonrevoked entitlement, ACTIVE subscription, sales_license_period and licenses for this buyer and track. One joined row matched. Each order, payment, consent, entitlement, subscription, license, period and track download table held one corresponding row. One payment notification was queued. Local verification SMTP, mock billing issue and mock charge counters each read one. The separate HTTP replay checked repeated confirmation, residual quota and cross-account denial.

The final WI-060 HTTP replay returned 400 for a missing mandatory confirmation, absent renewal consent and premature approval. At that point the mock issue and charge counters and corresponding consent, entitlement, subscription and license rows were zero. After valid consent, both approval requests returned 200 with only one issue, charge and success notification. Three relay checks also passed.

## Risks / Rollback

The owned temporary processes and fixture closed. No operational rollout or scheduler change. Keep ⑬ and the B2 original block intact. The test uses a dedicated page, Python relay and local responders. Native nginx, full UI integration, real provider TEST/LIVE, external delivery and the entire subscription lifecycle are outside this result. Independent review remains separate.
