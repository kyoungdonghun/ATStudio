# Evidence Pack — WI-20261212-ATS-008

2026-12-12 KST. Owner SE. Local checkout main at 0d2299e plus the shared in-progress changes. [Handoff](WI-20261212-ATS-008-handoff.md), [approved scope](../user/REQ-20261212-ATS-001.md).

## Scope and references

Tier 0 inputs were core-principles, documentation-standards, development-standards and glossary in docs/standards. Tier 1 inputs were security-policy and quality-gates in docs/policies. Tier 2 references were docs/index.md, the handoff, REQ, WI002, WI003, WI006, WI007, React guidance and current sources. The parent verified article 4.6 and privacy article 11.2 against client material. No policy text was published.

## Changes

- RegisterRequest accepts only JSON true as a positive self-declaration. UserService rejects all other values before any B2 user creation or mail. UtilService suppresses social capabilities and auth/OAuth2Service blocks provider handling before exchange in the classified B2 package. Existing policy versions and separate optional marketing consent remain in use. No age persistence, identity check or schema edit.
- SignupPolicyBindingIntegrationTest covers declared and undeclared age, policy binding and the provider bypass with synthetic H2 data and mocked effects.
- Frontend changes relative to WI003 include src/api/auth.ts, config/appMode.ts, layouts/MainLayout.tsx, pages/auth/SignupPage, public/SubscriptionPlanPage and subscriber/{LicenseListPage,SubscriptionPaymentPage} with matching tests. The B2 banner covers signup and downloads. The plan FAQ, comparison, checkout and license copy limit use to internal trial work and distinguish regular terms. Signup labels its required collection/use text separately from the public privacy policy. Buttons and API payloads retain the previous marketing choice. The ongoing channel copy update belongs to WI009.

## Local verification

1. From the repository root run `gradlew.bat --offline -Pb2Test=true bootJar test` with individual `--tests` filters prefixed by * for B2TestReleaseTest, SignupPolicyBindingIntegrationTest, AuthServiceTest, OAuth2ServiceTest, UtilServiceTest, UserServiceTest, EmailServiceTest, SalesCandidateJourneyIntegrationTest and ListeningPilotWorkflowIntegrationTest. XML totals including nested tests were 172 passed, no skips or failures.
2. Local harnesses smoke.py and signup_smoke.py under ignored build/WI-20261212-ATS-008 used the packaged application via PropertiesLauncher, H2 and synthetic settings. The B2 marker was present, maintenance classes absent. Synthetic TEST startup succeeded. The LIVE-shaped override failed startup at the guard with no synthetic secret in logs. Social providers were disabled. Five invalid registrations (omitted, false, null, numeric, string) returned 400. A sixth request hit the existing registration rate limit (429), so its stale-policy outcome was inconclusive. A separate isolated run limited to five requests returned 400 four times and 409 for true with a stale policy. No production calls.
3. `python -I -B scripts/validation/synthetic-full-restore/rehearse_b2_schema.py` passed on MySQL 8.0.45. Four migration steps took 43 tables to 49 with identical target DDL and preserved all 15 seeded rows. New tables were empty. The classified package passed startup validation on a SELECT-only account. Temporary database workspace removed. Sanitized local receipts are focused-tests.json, packaged-smoke.jsonl, packaged-signup-smoke.jsonl and schema-recheck.jsonl under the same ignored folder.
4. In frontend, run Vitest on SignupPage, SubscriptionPlanPage, TrackDetailPage, SubscriptionPaymentPage, LicenseListPage and SubscriptionManagePage with --maxWorkers=3. Two initial assertions exposed stale test spies after a new positive case. Reset mock calls per test and reran signup (10 passed), then all six files (241 passed). Full Vitest run passed 1,753 tests across 132 files. npm.cmd run typecheck, local ESLint --max-warnings 0 on changed TS/TSX, Prettier --check and git diff --check passed. Git printed line-ending warnings.

## Candidate identity and rollback

The superseding server artifact for WI002 is build/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar, SHA256 `1b233fca4af453420cc548984fe6019303b3fe5b425f24493fcc06bfbbb8ca4b`. Build the frontend with VITE_APP_MODE per row and `node node_modules/vite/bin/vite.js build --outDir ../build/WI-20261212-ATS-008/FOLDER` in an empty destination. Manifest method follows [WI003](WI-20261212-ATS-003-evidence-pack.md).

| Mode | Folder | Files | SHA256 manifest |
| --- | --- | ---: | --- |
| b2-test | b2-notices | 150 | 6bcc8e50416bc4fe66b47121fb6cf5da48b0095ddc28169a85d54a9c244471e4 |
| selling | selling | 150 | b2c778af5b30b5a357f1f1d3c6576cf8335643bf16c3d51193f7a8a64497a860 |
| pilot | pilot | 48 | fe94b6b911ed23bd3e2431a59f5eb59b48bd1975cf23a0093bbc65a85ededb4f |

This B2 UI replaces WI003 and the intermediate 008/b2-final candidate. All 149 assets matched single proxy rules under WI005. The pilot manifest matches WI003. Trial-only warnings were absent from the selling output. The B2 bundle excluded superseded 72-hour and Pro-tier claims. WI009 supersedes this UI and WI004 owns browser acceptance. Preserve the existing pilot pair on any failure. No production migration, real age verification, remote identity exchange, outbound mail, policy publication, payment or deployment was performed.
