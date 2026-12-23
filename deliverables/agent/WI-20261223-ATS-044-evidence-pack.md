# Evidence Pack · WI-20261223-ATS-044

## Summary

SE ran the ordinary application on Windows on 2026-12-23 KST. Chrome exercised 11 of 37 held operations on a fresh synthetic database. A reproducible whitelist CSV replay difference was fixed and rechecked.

## Scope / DoD Check

- [x] Exercise individual, business and administrator workflows through the current React bundle, Spring Security, HTTP controllers, services and H2.
- [x] Compare committed data between browser steps, including stale submissions, role gating, validation and fresh reads.
- [x] Preserve failure evidence, correct new CSV snapshots and repeat both the fixed-time test and browser run.
- [x] Keep the pilot, sales release guards, schedules, production data and external services untouched. No change to user roles.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261223-ATS-044-handoff.md) · [Approved REQ](../user/REQ-20261223-ATS-006.md) · [User summary](../user/WI-20261223-ATS-044-summary.md). Applied `.claude/config/context-injection-rules.json` as se, testing-qa, required tier [0].

| Tier | Inputs and reason |
| --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` for scope, implementation, records and terms |
| 1 | `docs/policies/{security-policy,quality-gates}.md` and `docs/architecture/system-design.md` for isolation, validation and ownership |
| 2 | `docs/index.md`, `docs/current-operations.md`, `docs/standards/frontend-standards.md`, `.agents/skills/react-best-practices/AGENTS.md` for release status and client state |
| 2 | REQ-20261223-ATS-006, REQ-20261220-ATS-031, WI-20261223-ATS-032 summary, WI012 and WI024–031 evidence on the same date, `deploy/single-vps/runbooks/sales-readiness.md` and [held inventory](../../scripts/validation/sales_held_operations.psv) for prior coverage and limits |

## Evidence Pointers

Base `main` at `2a37d8d59adde65b9ab0099c6b94745ad971eb1c` with concurrent local work. Current ordinary source compiled directly with [isolated Gradle configuration](../../scripts/validation/held-browser/fixture.gradle). No existing JAR, release build output or running instance was used. The [Spring fixture](../../scripts/validation/held-browser/HeldBrowserTest.java#L89) seeds three users, one grant and a synthetic historical order and payment. Its [database checks](../../scripts/validation/held-browser/HeldBrowserTest.java#L133) run outside the browser's HTTP transactions and acknowledge each step before the child continues.

The [Playwright child](../../scripts/validation/held-browser/screens.cjs#L239) builds the ordinary SPA with Vite, local environment loading disabled, audio downloads paused and a disposable web directory inside `build/wi044`. It serves only on IPv4 loopback port 19444, forwarding API requests to a random loopback Spring port. Browser contexts are disposable. Scripts block external traffic, service workers, track access to stream and download routes, payment routes for users and all writes outside a short [allowlist](../../scripts/validation/held-browser/screens.cjs#L11). The test checks that no unexpected request was blocked and no uncaught page error occurred. SMTP, mail relay, NCP and Toss use inert test doubles. No application API response is mocked. Test passwords travel through the parent pipe only.

### Results

Numbers are one-based data rows in the held inventory. One browser test contains 22 ordered database checkpoints, including additional actions supporting these 11 distinct operations.

| Rows | HTTP, UI and stored evidence | Limits |
| --- | --- | --- |
| 35–37 | [Channels](../../scripts/validation/held-browser/screens.cjs#L65). Member redirected home on admin navigation. Draft 201, request 200 twice from two tabs with unchanged pending version. Export 200, batch replay 200, one batch and item with identical CSV bytes. Admin status PUT 200, member removal 204 and admin status PUT 200. Member reloads showed registered then cancelled and the export remained. | Router denial only for the role check. Internal statuses do not establish YouTube or agency registration. |
| 21, 28 | [Preferences](../../scripts/validation/held-browser/screens.cjs#L128). Guide PUT 200 and reload matched. Consent and withdrawal each returned 200, persisted two choices and survived reloads. | Synthetic policy and text. No campaign or email. |
| 25 | [Password](../../scripts/validation/held-browser/screens.cjs#L149). PUT 204, changed hash matches only the new input, refresh field cleared. Old login returned 401 and fresh login 200, followed by profile load and refresh persistence. | No reset or mail flow. |
| 4–5 | [Refund review](../../scripts/validation/held-browser/screens.cjs#L166). Preview 200, request 200, approval 200. Second pending dialog from another tab received 400. One approved request, one approval audit, disabled approval after reload, unchanged synthetic payment, no execution actor or timestamp. | One synthetic administrator. No provider, execution, refund or settlement. |
| 29–31 | [Business certification](../../scripts/validation/held-browser/screens.cjs#L200). The saved guide appeared on the business application. Synthetic PDF submission 201. Missing reason stopped in the UI with no review audit. Revision 200, replaced document metadata 200, approval 200. Member reload and administrator audit rows agreed and a code was stored. | Synthetic bytes only. No real document, third-party verification or document download. |

## Commands & Outputs

PowerShell from the checkout root, with installed Chrome, Node 24.14.0, existing frontend dependencies and the already installed Playwright module. No package installation or network fetch.

```powershell
$env:PLAYWRIGHT_MODULE = (Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
.\gradlew.bat --offline --console=plain --max-workers=2 -I scripts/validation/held-browser/fixture.gradle -PheldCsvOnly test
.\gradlew.bat --offline --console=plain --max-workers=2 -I scripts/validation/held-browser/fixture.gradle test
node --check scripts/validation/held-browser/screens.cjs
python -B scripts/validation/sales_held_workflows.py
```

The CSV-only command runs the 16 service tests. The second command includes those same 16 tests plus one Chrome workflow. Inspect `build/wi044/test-results/test/TEST-*.xml` and the UI and DATABASE lines of the Gradle output. The matrix check passed 171 relay checks, 58 router declarations, 36 UI call sites, one standalone operation and 37 service markers.

## Tests and correction history

1. `build/wi044/initial.txt` stopped at the admin table because the status text also appeared inside the action selector. The assertion now targets the status cell.
2. `status-column.txt` and `csv-diff.txt` in that directory show a real mismatch after two HTTP 200 downloads. Column comparison isolated `exportedAt` to 9 versus 6 fractional digits. The other time field, `requestedAt`, already came from the persisted channel and matched. [Schema](../../src/main/resources/schema.sql) uses DATETIME with no fractional precision for these snapshots.
3. The [fixed-time unit case](../../src/test/java/com/atstudio/atstudio/service/AdminWhitelistChannelServiceTest.java#L529) failed before the fix at 23:59:59.987654321, with 15 of 16 passing in `csv-before.txt`. [New snapshot creation](../../src/main/java/com/atstudio/atstudio/service/AdminWhitelistChannelService.java#L199) now drops the fractional component once before rendering and persistence. `csv-after.txt` passed all 16. The formatter and prior snapshots are unchanged.
4. `csv-browser.txt` passed through the refund review. `business.txt` also passed all five company certification checkpoints using Chrome 159.0.8154.108. The child reads both downloaded files and compares all bytes.
5. After tightening the browser method allowlist and child cleanup, `verified.txt` completed at 19:32 KST in 84 seconds. The final two XML suites reported 16 and 1 tests, zero skipped, failed or errored. All 22 DATABASE checkpoints appeared. No listener on 19444 or temporary `web-*` directory remained. The service and test edits passed `git diff --check`.

## Risks / Rollback

This checks the ordinary application only. H2 in MySQL mode with Hibernate-created tables cannot establish behavior on actual MySQL, persistence across restart, provider delivery or clearance to enable held routes. The other 26 inventory operations have no UI-to-database claim in this WI. Independent review belongs to WI048.

The test creates a fresh in-memory schema, temporary public and private storage and short-lived Chrome contexts. Spring test shutdown discards those resources. Reverse only the new timestamp expression and corresponding service test edit if withdrawal is needed. Remove the three files under `scripts/validation/held-browser/` to retire this optional runner. No database migration or historical export rewrite is involved.
