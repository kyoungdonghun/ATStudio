# Evidence Pack · WI-20261220-ATS-073

## Summary

On 2026-12-20 KST, re reconciled the local ⑮ review on Windows, main 2076274 plus working files. The MA owns the final Chrome observations. [Approved scope](../user/REQ-20261220-ATS-022.md) · [Summary](../user/WI-20261220-ATS-073-summary.md)

## Scope / DoD Check

- [x] Compare the earlier storefront with the reviewed web, application and route inventory.
- [x] Trace ownership, purchase restrictions, recovery, failed checks and corrective changes to the component owners.
- [x] Reconcile the final packaged browser replay and regression totals.

## Reference Documents

[Handoff](WI-20261220-ATS-073-handoff.md) under `.claude/config/context-injection-rules.json`, re testing and reconciliation, required tier 0.

| Tier | Injected documents | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md` | Domain, licensing, interface and evidence standards |
| 1 | `docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md` | Authority, test scope and artifact identity |
| 2 | `docs/index.md`, `docs/templates/eval-report-template.md`, `.agents/skills/react-best-practices/AGENTS.md`, WI-057 through WI-069 | Historical checkpoints, evaluation and React context |

## Evidence Pointers

- The [⑬ screen inventory](WI-20261220-ATS-057-evidence-pack.md), [⑭ application](WI-20261220-ATS-065-evidence-pack.md) and [first ⑮ run](WI-20261220-ATS-069-evidence-pack.md) provide the baseline. WI-069 used the former 15 web and JAR digest beginning `5d4d5ccb`. Its three browser runs are historical.
- [WI-070](WI-20261220-ATS-070-evidence-pack.md) owns the [local buyer and return guards](../../frontend/src/config/storefront.ts), [login return handling](../../frontend/src/utils/loginReturn.ts) and [profile navigation](../../frontend/src/pages/subscriber/ProfilePage.tsx). A regression reproduced authorization parameters reaching the login URL before the fix. Re-entry retains only safe order status context. The subscription view checks the owner, product and dates.
- [WI-071](WI-20261220-ATS-071-evidence-pack.md) owns the [opt-in application checks](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java) and [decline and cleanup tests](../../src/salesCandidateTest/java/com/atstudio/atstudio/service/SalesOrderEvidenceIntegrationTest.java). Earlier tests supplied a null cleanup result and an approval timestamp preceding fresh consent. The corrected fixture invokes actual cleanup with a local provider and timestamps approval at charge time. Uncertain cleanup keeps a reconciliation incident and blocks further preparation.
- [WI-072](WI-20261220-ATS-072-evidence-pack.md) owns the [relay](../../scripts/validation/sales_storefront_relay.py), [Chrome driver](../../scripts/validation/sales_storefront_browser.cjs), [runner](../../scripts/validation/sales_storefront_browser.py) and [database assertions](../../scripts/validation/sales_journey_browser.py). Its four desktop runs used the intermediate 15r bundle. On that build the MA reached license proof at mobile width, then observed 403 at logout. The initial JSON restriction had rejected an empty POST. The corrected relay permits that empty logout while retaining the origin, query and mode checks.
- WI-073 adds this reconciliation, its linked summary and the status entry in REQ-022. Previous evidence remains intact.

## Commands & Outputs

Checked `git rev-parse HEAD`, `git branch --show-current` and `git status --porcelain`. From the repository root use Python with assertions enabled and bytecode generation disabled. The local readers opened the JAR, web files and test XML without starting services.

```python
import hashlib, json, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path("scripts/validation").resolve()))
import sales_storefront_relay as r
h = lambda b: hashlib.sha256(b).hexdigest()
web = Path("frontend/dist-sales-storefront")
a = r.assets()
r.routes()
w = {p.relative_to(web).as_posix(): h(p.read_bytes()) for p in web.rglob("*") if p.is_file()}
print(len(w), h(json.dumps(w, sort_keys=True, separators=(",", ":")).encode()))
print(len(a), h("".join(h(a[k][1])+"  "+k+"\n" for k in sorted(a)).encode()))
jar, = Path("build/sales-journey-java/libs").glob("*sales-release.jar")
with zipfile.ZipFile(jar) as z:
    raw = z.read("BOOT-INF/classes/journey-routes.txt").replace(b"\r\n", b"\n")
assert raw == r.MANIFEST.read_bytes().replace(b"\r\n", b"\n") and h(raw) == r.PIN
prior = set(r.MANIFEST.with_name("integrated-routes.txt").read_text().splitlines())
current = set(raw.decode("ascii").splitlines())
print(len(r.edge.PAGES), len(prior), len(current), len(prior-current), h(jar.read_bytes()))
```

The counts were 58 page patterns, 125 existing operations, 129 current and zero removed. Signup, email verification, agreement confirmation and track download account for the four additions. Route presence alone cannot establish that all screen actions work.

| Final artifact | SHA-256 |
| --- | --- |
| ats-local-15r-20261220, 154 files including release-id.txt | 3d00fbb6ccd91816f98eed23e24d45ce7ac2c877df471041564e62f102502057 |
| 153 served files using the WI-069 digest method | c8ef4d79591f78fa68f588c56e1ed9c8a0d5b5eb363b8c779c2a70b3ca4f9e10 |
| index.html | bc169e08940055823a91024d5baae8026d72ab2950bbe155055b7d811e6af6a4 |
| assets/index-C60x6Foo.js | fdc436dc34cd0622a0d328cf53bd3acdbaca3577a72739da2d4eac74bb1f0c94 |
| assets/main-Bg0SHBwi.js | 6258cd67ba4d094f859f31c03191ec552387ca885c1a7ac4d7439ba3d34e1830 |
| ats-local-14r-20261220 rebuilt JAR | 45eebb13f2c52b57d047519a399f853be5e7d6e3546f546758e04924fcde8f02 |
| journey-routes.txt, LF | 9cb5442ea21a3b36922def00b55d34c6a488a85e4453f15f85f3bff70d087b8f |
| sales_storefront_relay.py | c1052ee8377cecff5ad910c5870342bc3f4ab0e1001a6c9a623a5dacb4f72c0a |
| sales_storefront_browser.py | 88823803e94836fe075969f386596fd2889c1667b42955d1459497aec7e76b2f |
| sales_storefront_browser.cjs | 35262e61dc17fafd1384517c6f86bd05e8fc46af28471ec88baeb396a7b5f6b1 |

## Tests

Parsed JUnit XML under `build/sales-journey-java/test-results/test` and `build/test-results/test`. The 15 release suites passed 140 tests and the three candidate suites passed 122 tests. Both had zero errors, failures or skips. WI-072 reports 12 relay checks passing. Focused reruns are counted only within their final suites.

WI-070 reports 2,142 passing checks in 144 files, including the 27 storefront-access cases. TypeScript, ESLint, selected Prettier checks and the isolated build passed. The owner also compared in-memory builds for the integrated, journey, default sales-release and B2 test modes. The synthetic billing marker stayed confined to the intended local exercise. Browser navigation has separate evidence because the unit-test DOM cannot model every document transition.

The first replay on the final web reached HTTP 204 at logout and then failed while expecting an empty history screen after switching to a non-subscriber. The [frontend standard](../../docs/standards/frontend-standards.md#L405), [testing guide](../../docs/client/testing-guide.md#L60), [route definition](../../frontend/src/router/index.tsx#L220) and [subscriber guard](../../frontend/src/router/SubscriberRoute.tsx) require a redirect to plans. The checker now expects `NO_ACTIVE_SUBSCRIPTION`, the plans view and no prior buyer data or re-download action. It checks the empty history through the API and the empty license view separately. This correction only changed the browser check.

A subsequent mobile check passed the redirect and absence of prior buyer data, then failed in the grouped ownership step before the direct license response. Its bounded output did not identify the failing assertion. A complete instrumented replay with per-step labels on the same build passed the ownership probes including the direct license 404. The earlier failure remains recorded with cause unconfirmed.

Use a local Chrome installation, PLAYWRIGHT_MODULE pointing to the installed Playwright Core and a fresh isolated MySQL fixture per scenario. The app and relay exclusively use loopback 18083 and 18084. The MA owns runtime execution.

    python -B -u scripts/validation/sales_storefront_browser.py mobile mail lost race provider

### Packaged Chrome results

The MA ran the five cases in the order above. The process exited 0 at 19:27 KST. The artifact hashes remained unchanged. Each case used a fresh fixture, a captured signup message, explicit verification, five mandatory checkout confirmations and separate renewal consent.

- **mobile** passed at 390 × 844 with touch emulation. The mobile menu led to profile subscription management, a first download, re-download and matching license evidence. The corrected logout returned 204. Another member signed in without a document reload, reached the inactive subscription redirect, saw no prior buyer data and had empty personal history and licenses. The first buyer's order and license returned 404. Admin queries, download and checkout preparation returned 403. Database and mock counts showed one charge, one subscription, one queued success notice, one history entry and one license.
- **mail** passed at 1440 × 960. First and repeat downloads matched the same fixture SHA-256. One charge, active subscription, queued success notice, history record and license matched the buyer. The second member's access checks passed. The administrator reached the matching order, amount, buyer, track and license through the dashboard and menus, and could not prepare a purchase or download.
- **lost** passed. The app returned 200 but Chrome lost that response. It retrieved the completed order and showed an active subscription, also reachable through the profile.
- **race** passed. Two concurrent deliveries returned 400 and 200 upstream. Chrome lost both responses and recovered the completed order. Each of the lost and race cases recorded one charge, one subscription and one queued success notice with zero licenses and downloads.
- **provider** passed. Disallowed products, cycles, purposes, amounts, authorization or missing quotes returned 403. Incomplete or absent consent returned 400. No attempted charge, provider call or grant existed at that checkpoint. After valid consent the mock accepted once but disconnected. Confirmation returned 400. The order remained `PENDING_PROVIDER_CONFIRMATION` after the status recheck. No grant, payment record, download, license or success notice was created.

The MA observed zero local listeners remaining on ports 18083 and 18084 and a clean selected-path `git diff --check`. A link check of REQ-022 and all 12 handoff, evidence and summary documents found no broken local targets.

## Risks / Rollback

Scope is limited to synthetic individual Standard monthly purchases at KRW 9,900 on a local application, Python relay, local SMTP capture and a mock billing endpoint. Physical devices, native nginx, external delivery, Toss TEST or LIVE, annual checkout, renewals, subscription changes, cancellation, refunds and subsequent reconciliation require separate evidence. To withdraw the rehearsal, stop its relay and disposable fixture and retain the previous artifacts and evidence. Default HOLD and restricted modes remain separate. No changes to operation, B2 download restrictions, backup schedules or Git history.
