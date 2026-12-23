# Evidence Pack WI-20261220-ATS-138

## Summary and DoD

QA integration, Windows main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus concurrent work. Verified 2026-12-20 KST. [REQ-031](../user/REQ-20261220-ATS-031.md), [handoff](WI-20261220-ATS-138-handoff.md), [summary](../user/WI-20261220-ATS-138-summary.md).

- [x] Pair a pinned React build to the approved loopback backend and allow only the required UI and API surface.
- [x] Use one application path for synthetic rehearsal and future operator use. Keep the offline factory exclusively in the browser harness.
- [x] Verify browser flow, readback and blocked repeat in the isolated WI141 MySQL integration.

## Reference documents

MA context per .claude/config/context-injection-rules.json. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md. Direct context [WI131](WI-20261220-ATS-131-evidence-pack.md), [WI136](WI-20261220-ATS-136-evidence-pack.md), [WI140](WI-20261220-ATS-140-handoff.md), [WI141](WI-20261220-ATS-141-handoff.md).

## Changes and verification

- [edge.py](../../scripts/validation/sales_pc/edge.py) SHA-256 `639b22782526844a91c88614422a891f05656419e64615fa1c5150a29128fad5`. The owner calls `make_edge()` after checking the app PID, then serves, shuts down and closes the returned server. Synthetic defaults pin the known test pair. For the separately reviewed operator only, pass independent `client_sha256` and `recipient_sha256`. Bind 127.0.0.1:19413, send only approved methods, paths and headers to 127.0.0.1:19412. Check the backend marker, TEST release, designated account scope and all three policy digests on the same HTTP connection before sending account data. No cookies forwarded, redirects, automatic retries, access logs or diagnostic URLs. The app separately enforces the owner and business rules.
- [browser.cjs](../../scripts/validation/sales_pc/browser.cjs) SHA-256 `d4182365d5b190a24402528665cb546f54e539bb170894e1289b0025643bcecc`. Headless Chrome with a fresh context, off-origin requests blocked and synthetic factory installed before navigation. Child receives only mode and one synthetic token via private pipes. Output is limited to stage labels. An intentional return replay after completion is limited to that synthetic context.
- [client.ts](../../frontend/src/api/client.ts#L36) sets 110 seconds only for this PC mode due to the 45-second SMTP bound plus provider time. Other builds keep 15 seconds. This replaces the WI136 output pins. The new index SHA-256 is `3a83f1659b46b7221794191e2af6af8f137be80f7417770889fa66972c369eba`. The exact JS and CSS pins are in [PINS](../../scripts/validation/sales_pc/edge.py#L36). The unused storefront order chunk is never served.
- Ran `python -B -m unittest scripts.validation.sales_pc.test_edge -v`. [Seven tests](../../scripts/validation/sales_pc/test_edge.py) passed with ephemeral loopback listeners, including mixed app/role/policy, broken persistence, no retry, wrong host, cross-site, unlisted routes and unexpected writes. `node --check scripts/validation/sales_pc/browser.cjs` passed.
- Repeated WI136 Prettier, ESLint, typecheck and isolated build successfully. A first chained Vitest invocation inherited the PC release ID and was correctly refused in normal test mode. A fresh process without the build ID ran all 390 tests in the ten WI136 files successfully.
- WI141 owner executed [the integrated rehearsal](../../scripts/validation/sales_pc/rehearse.py#L221) with local MySQL, an offline application launcher using the PC JAR contents, synthetic browser and mail capture. Verified JAR SHA-256 `5a306057f4a2daab94e9903e83d27edabddc56c5cf11f4a52c5e828132bbeba2`. First Chrome pass succeeded. One signup, one verification, one monthly KRW 9,900 order, one consent, one simulated issue and charge, one accepted simulated receipt, matching ledger, no additional approval on replay. This is a shared integration result.

## Limits, rollback and follow-up

No real participant data, merchant secrets, remote SDK, hosted authentication, external provider calls, real inbox or proof of actual delivery. Keep external access and original ⑱ closed. WI143 owns separate operator readiness, retained-run reconciliation and cleanup. Withhold the PC output and revert only the above edge, harness, tests and PC timeout branch for rollback. No state changes to shared environments.
