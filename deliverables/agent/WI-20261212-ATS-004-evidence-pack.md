# Evidence Pack for WI-20261212-ATS-004

QA-Integ, 2026-12-12 KST. [Handoff](WI-20261212-ATS-004-handoff.md), [Request](../user/REQ-20261212-ATS-001.md), [User summary](../user/WI-20261212-ATS-004-summary.md).

## Scope and outcome

- [x] Four Chrome journeys on the WI008 B2 notice build, repeated on WI009 with internal channel notices. Checks include age self-declaration, marketing choice, both billing periods, simulated approval, entitlement, withdrawal from renewal, expiry and licenses.
- [x] Synthetic catalog mirroring the reported counts, two main screenshots and a one-page proposal limited to remaining additional work. No customer delivery or publication.
- [ ] The browser fixture has no production authority. Public cutover, live provider screens, policy sign-off, real mail receipt, physical phones and the result-report capture remain separate.

## Reference documents

Handoff role `qa-integ`, context rules `.claude/config/context-injection-rules.json`. Tier 0 consists of core principles, documentation and development standards, and glossary in `docs/standards/`. Tier 1 consists of the security and quality gates in `docs/policies/`. Tier 2 includes `docs/index.md`, REQ-20261104-ATS-002, REQ-20261212-ATS-001, WI-20261124-ATS-014, WI-20261212-ATS-001 through 003, WI008 handoff and `deploy/single-vps`. The WI008 update supersedes the initial WI003 browser candidate.

## Candidate and environment

Local Windows workspace on `main` at `0d2299e` with in-progress changes. The recorded commit alone does not identify this candidate. Both final tests loaded the actual `src/b2Test/resources/atstudio-b2-test` classpath marker and the non-lazy B2 guard. All 725 compiled production classes matched the corresponding classes in the WI008 B2 archive byte for byte. The Spring test classpath included H2 and local doubles, while the packaged executable is covered separately by WI008.

| Item | Identity or boundary |
| --- | --- |
| B2 JAR, SHA-256 | `1b233fca4af453420cc548984fe6019303b3fe5b425f24493fcc06bfbbb8ca4b` |
| Browser web root | `build/WI-20261212-ATS-008/b2-notices`, WI008 build, `index.html` SHA-256 `4461112fe633dd491fc9699e0449f887e23c147d439f27378caa4d31f9479d99` |
| Superseding web root | [WI009 channel notice build](WI-20261212-ATS-009-evidence-pack.md), `build/WI-20261212-ATS-009/b2-final`, 150 files, `index.html` SHA-256 `ae2869260d3a07af58469d15919a88dce3252f17c223b749552a490853d88bed` |
| Desktop | Chrome 1440 × 900, marketing unchecked |
| Mobile | Chrome 390 × 844 touch emulation, marketing checked |
| Application | Loopback 19412, H2 create-drop, temporary synthetic storage, scheduled workers with mail relay and provider replaced in the test only |
| Preview | Vite loopback 19413 proxy to Spring. All application API calls reached the local app. The browser served a deterministic Toss SDK response in-process and refused the external stylesheet host. |
| SMTP | Real B2 mail composition and dispatch to a mocked authenticated relay, no socket delivery. The in-process relay checked the expected recipient, the verification origin and the trial disclaimer for billing notices. The browser consumed only the local verification path. |

## Results and receipts

All run names below resolve below `build/WI-20261212-ATS-004/`. Retain those private outputs locally. Do not publish test order identifiers, generated licenses, credentials, links or raw logs.

| Run | Result |
| --- | --- |
| `b2-20261212164743` | Initial compile failed when generated class files became unavailable during test compilation. No browser effect. The root cause of the missing files was not independently proven. Subsequent runs used their own project cache, build directory and two fixture test sources. |
| `b2-20261212164924` | First non-marker run passed. Its pre-SMTP classes were superseded. |
| `b2-20261212165147` and `b2-20261212165423` | Crossed cycles on the previous candidate, with SMTP changes compiled but no marker and no SMTP relay path. The second run seeded the full synthetic counts. |
| `b2-20261212170213` | Marker-enabled signup and both sessions passed before the final plan FAQ change. |
| `b2-20261212170422` | WI008 notice UI. Desktop monthly, mobile annual. Both passed. |
| `b2-20261212170603` | WI008 notice UI. Desktop annual, mobile monthly. Both passed. |
| `b2-20261212171217` | WI009 channel UI. Desktop monthly, mobile annual. Both passed. |
| `b2-20261212171334` | WI009 channel UI. Desktop annual, mobile monthly. Both passed. |

Each of the two final runs has independent `desktop/browser-receipt.json` and `mobile/browser-receipt.json`, `run/catalog.json`, `run/marker`, `run/receipt.json` and `run/mail.json`. Both Gradle fixtures exited successfully. Each pair had two distinct license fingerprints, two simulated initial charges, zero further charges, two verification messages, two successful payment notices and two cancellation notices. No local 5xx responses were observed. Before consent, the browser checked that the age box was initially clear, counted no new user requests after a rejected submission and verified the accepted payload explicitly declared age eligibility. Direct negative backend validation is tracked by WI008. Age is self-declared.

| Check | Observed on both billing periods and both viewports |
| --- | --- |
| Catalog | 210 active synthetic tracks, 40 sample tags, zero albums. Both album lists responded 200. The source maps empty arrays to no cards, leaving section headings and links. Six recent track links rendered and the first tag group expanded from eight to ten, then collapsed. No synthetic albums were added. |
| Trial messaging | Home, reopened plan FAQ, checkout and license modal explain internal test use only. Checkout explicitly distinguishes the future paid policy on published content. |
| Member channels | On both final runs the internal-review notice and exclusion of external Content ID submission or registration were visible on `/whitelist-channels`. Each account made one GET returning 200, with no mutations, export or external channel operations. Admin presentation is covered separately by WI009. |
| Signup | Registration 201, local verification 200, login 200. Policy text was synthetic. |
| Subscription | Prepare 201, five required controls, one stub SDK load after all checks, confirmation 200. Amounts were 10 KRW monthly and 100 KRW yearly. Next charge displays were 2027-01-12 and 2027-12-12 for this test date. |
| Entitlement | Download 403 before subscription, 200 after simulated approval. Renewal cancellation 204. Remaining-term download 200 and same license UUID. Each file matched the 2,502-byte sample by SHA-256. |
| Expiry | The fixture moved the two cancelled account dates into the past and invoked the processors. The license remained visible, redownload returned 403 and each member had one order, payment, license and original download row. |

## Reproduction and rollback

1. Use a fresh `ATSTUDIO_B2_QA_RUN` of the form `b2-YYYYMMDDHHMMSS`, `ATSTUDIO_BROWSER_FIXTURE=local-only` and `ATSTUDIO_B2_CATALOG=yes`. Check that ports 19412 and 19413 are free. Prepare the WI009 web root and WI008 B2 archive. No real environment credentials are needed.
2. Reuse the saved per-run `qa.gradle` structure with a fresh output path. In an `allprojects` block set `layout.buildDirectory` to the run's `gradle` folder. In `afterEvaluate`, put `project.files('src/b2Test/resources')` ahead of the test classpath and limit test sources to `**/SalesBrowserFixtureTest.java` and `**/SyntheticAudioFixtures.java`. Run `gradlew.bat --offline --max-workers=2 --project-cache-dir <run>/project-cache -I <run>/qa.gradle -Pb2Test=true test --tests "*SalesBrowserFixtureTest"`.
3. With the same run variables start `node scripts/validation/feature-trial/selling-preview.mjs`. Wait for `run/ready.json` and `run/marker`. Provide local `CHROME_PATH` and `PLAYWRIGHT_MODULE`. Run `node scripts/validation/feature-trial/sales-browser-journey.cjs desktop` and again with `mobile`. For the opposite billing pair use a fresh run with `ATSTUDIO_B2_SWAP_CYCLES=yes` on the browser commands.
4. Compare the two receipts, distinct fingerprints and expiry markers. Write `run/stop` and signal the owned preview on stdin. Check exit codes, aggregate receipts and closed listeners. Successful fixture completion removes local verification links and test credentials. The in-memory DB and temporary media are discarded. No production rollback is necessary. The local changes are confined to the fixture, preview, browser script and WI004 deliverables. Preserve earlier runs and all unrelated work.

## Deliverables

The [capture index · public summary](../../docs/registry/git-checkpoint-20261223.md#b2-proposal-and-previews), [desktop · public summary](../../docs/registry/git-checkpoint-20261223.md#b2-proposal-and-previews) and [mobile · public summary](../../docs/registry/git-checkpoint-20261223.md#b2-proposal-and-previews) are unmodified first-viewport captures from the WI009 17:12 session. They are local simulations. No test order, personal data or consent screens were included in the client folder. SHA-256 for desktop and mobile respectively is `e82c961ad5f84f12f3257c468482ef5372dac41f506689aa07d980be84fc36e1` and `be87cc4da46e2de7f8551413504e9bc91b83b3e3da7495ca9dd880d9c1e9dd33`.

The [Markdown proposal · public summary](../../docs/registry/git-checkpoint-20261223.md#b2-proposal-and-previews) and [Word proposal · public summary](../../docs/registry/git-checkpoint-20261223.md#b2-proposal-and-previews) separate existing work and additional acceptance items. The Windows host lacked LibreOffice. The bundled artifact renderer and PDFium produced one page, visually checked with Korean font fallback, saved locally at `build/WI-20261212-ATS-004/preview-1.png`. The Word file contains one editable four-row table, no external relationships and no personal author name.
