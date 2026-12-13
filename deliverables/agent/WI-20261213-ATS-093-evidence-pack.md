# Evidence Pack — WI-20261213-ATS-093

## Summary and scope

On 2026-12-13 KST QA-FE reproduced the B2 desktop navigation overflow, found a second issue at the first proposed desktop breakpoint and verified the corrected stylesheet in 240 local layout cases. No live service was used.

## Reference documents

The [handoff](WI-20261213-ATS-093-handoff.md) supplies the Tier 0 core, development, documentation and glossary standards, Tier 1 security/quality/access policies and Tier 2 developer and UI references under the context injection rules. [REQ009](../user/REQ-20261213-ATS-009.md) follows the [WI091 field observation](WI-20261213-ATS-091-evidence-pack.md). The [header](../../frontend/src/layouts/Header.tsx) and [CSS](../../frontend/src/layouts/Header.module.css) belong to WI092.

## Evidence pointers and commands

The QA-only files are in the local ignored directory `build/WI-20261213-ATS-093`. The fixture `probe.cjs` (SHA-256 prefix 6c97914a22c10fbb) adapts the WI089 Playwright harness. It fulfills a loopback URL from local assets with synthetic data, blocks service workers and external requests, and strips the remote font links. Font metrics differ from production. No local listener was opened.

- [x] From that folder run `node probe.cjs pass0` for the retained WI089 pass2 build. The baseline on the subscriptions screen at 1139 px put the profile and logout right edges at 1240.94 and 1334.94. The logout action also overflowed at 1280 px. See `pass0.jsonl` and `pass0-regular-1139-header.png`.
- [x] First candidate, `pass1-bars.jsonl`, showed the logout edge at 1340.64 over a client width of 1335 for a 1350 px viewport with a long Latin name and 15 px scrollbar. WI092 extended compact styling through 1365 px.
- [x] From frontend, set VITE_APP_MODE to b2-test, unset APP_PUBLIC_BASE_URL, and run local Vite build with `--outDir ../build/WI-20261213-ATS-093/pass2`. Use a fresh numeric suffix for future trials. Header CSS hash prefix d9413c71bb484105 and index prefix a3527780754c2a48. From the QA folder run `node probe.cjs pass2` and `node probe.cjs pass2 bars`. See `pass2.jsonl` and `pass2-bars.jsonl`. All eight contexts reported zero page errors, unknown routes and external requests.
- [x] Checked 30 integer widths per context from 320 to 1920, including 1023/1024, 1199/1200, 1365/1366, 1139, 1280, 1440. Normal member, long Korean and Latin names, guest and administrator contributed 150 checks. A forced Chromium scrollbar with 15 px gutter for the three member variants added 90 checks. Regular member logout right edge / client width with scrollbar at 1024, 1139, 1280 and 1366 was 993/1009, 1108/1124, 1249/1265 and 1334.94/1351. Long names reached 1340.64/1351 at 1366.
- [x] Checked geometry and center hit testing of visible controls. At 320, 360, 390, 768 and 1023, opened the drawer, typed a sample query, checked navigation count and horizontal fit, trial-clicked profile/logout for members and dismissed with Escape. At 390 tapped Albums and confirmed the route and menu close. At 1139 checked desktop search entry and member profile/logout actionability. No logout was submitted. View `pass2-regular-1139-header.png`, `pass2-gutter-regular-1139-header.png` and `pass2-regular-390-menu.png`.

## Limits and rollback

The counts cover viewport and user combinations in headless Chrome with emulated touch. They do not establish phone hardware behavior, deployed fonts, live API behavior or deployment. The harness closes its browser and contexts. The ignored QA folder is disposable. This WI changed no application files. [Summary](../user/WI-20261213-ATS-093-summary.md)
