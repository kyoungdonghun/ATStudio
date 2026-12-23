# Evidence Pack · WI-20261223-ATS-002

## Summary

pg reviewed local signup, paid withdrawal and B2 trial closure against [REQ-20261223-ATS-001](../user/REQ-20261223-ATS-001.md) on 2026-12-23 KST. The main gaps concern the meaning of the age declaration and reconciliation before irreversible closure.

## Scope and completion

- [x] Distinguish sales preview, synthetic journey, designated PC test, B2 and eventual public signup.
- [x] Trace the private withdrawal request and immediate withdrawal hold.
- [x] Compare open-trial closure with the frozen projection and identify tests for remaining gaps.
- [x] Deliver the [summary](../user/WI-20261223-ATS-002-summary.md) and this evidence pack only. The [handoff](WI-20261223-ATS-002-handoff.md) belongs to MA.

## Reference documents

The handoff supplies the following context under `.claude/config/context-injection-rules.json` for pg, tiers 0 and 1, privacy and local review. The project tag is ATS in `.claude/config/workspace.json`.

| Tier | Handoff pointers | Use |
|---|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope, source review and evidence |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Authority, privacy and checks |
| 2 | `docs/index.md#current-decision-entry`, `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md` | Historical baseline and UI context |
| 2 | Current REQ, [REQ-031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI135](WI-20261220-ATS-135-evidence-pack.md), [WI119](WI-20261220-ATS-119-evidence-pack.md), `scripts/validation/sales*`, `src/`, `frontend/` | Sales journey, withdrawal, closure and migration |

MA supplied the later client clarification requiring guardian consent at signup as well as purchase. [WI109](WI-20261220-ATS-109-evidence-pack.md) covers post-closure reconciliation. [WI139](../user/WI-20261220-ATS-139-summary.md) describes the PC simulation and independent file review. The December 20 local results belong to those WIs.

## Evidence pointers and follow-up tests

Java paths below are relative to `src/<source set>/java/com/atstudio/atstudio/`. UI paths are relative to `frontend/src/`.

### Signup and payment

- `main/config/SalesDomain.java:16–23` identifies the candidate and release markers. `salesCandidate/config/SalesCandidate.java:148–175` denies signup POST. `salesRelease/config/SalesRelease.java:57` advertises HOLD. `pages/auth/SignupPage.tsx:45–90` renders a non-submitting preview. These constraints limit exposure.
- `main/service/UserService.java:87–120,504–519` checks age only for packaged B2. The generic versioned records cover terms, privacy and optional marketing. `main/dto/user/RegisterRequest.java:79–82` accepts only literal true for the shared declaration. `main/service/auth/OAuth2Service.java:66–71` checks the B2 marker before social account creation. Keep sales social registration closed and test the service boundary before enabling any additional route.
- `pages/auth/SignupPage.tsx:153,223–224,318,571–582` groups B2, storefront and PC for the same field. Only PC labels the participant as an adult. `salesRelease/journeyEntry.tsx:135` asks for 14+, `salesRelease/journey.ts:198–210` sends true. The synthetic guard in `salesRelease/config/SalesJourney.java:99–125` restricts the fixture. `salesRelease/config/SalesPcAccess.java:200–211` checks the designated buyer and `SalesPcTest.java:69,96` requires separate operator attestation. Neither test represents public age verification.
- For sales only, distinguish an adult declaration from the existing B2 declaration. Exercise missing, false, string, numeric and legacy-only values before account creation and verification mail. Keep the role and identity restrictions. Test under 14, 14, 18 and 19 as policy outcomes. Decline minor signup and purchases until a separate consent method exists for each. Do not infer purchase authority from signup, verified email or accepted terms. Keep unknown or unapproved people outside order preparation and confirmation. No guardian data collection or proof method was selected.
- Regression targets include `UserServiceTest`, `SalesJourneyTest`, `SalesPcAccessTest`, `pages/auth/SignupPage.test.tsx`, `salesRelease/journey.test.ts` and `router/TrialSessionBoundary.test.tsx`. Check the direct fixture in `scripts/validation/sales_journey.py:327`, storefront browser at line 228 and `sales_pc/browser.cjs:47,105`. Respect the independent PC review digest before a future external trial.

### Paid withdrawal

`main/service/UserService.java:179–185` rejects direct sales withdrawal before mutation. `pages/subscriber/PricingWithdrawal.tsx:39,63–66` submits the fixed `utils/withdrawalRequest.ts` private deletion inquiry. `main/service/QuestionService.java:50–54,71–106` locks the owner, reuses an active matching ticket and forces privacy for rights requests. WI135 observed repeat submission and retained history after an answer on synthetic data. Recheck concurrent duplicates, denial of another member's access, absence of account or billing changes after an answer, and the immediate withdrawal hold using `QuestionServiceTest`, `UserServiceTest` and `salesRelease/pricingMember.test.tsx`. Operator review of unused benefits, renewal status, refunds and retention is still required.

### Closure and projection

1. `scripts/sales_migration/check_closure.py:40–72,140–150` seeds two signup members and an administrator without charge records. `ClosureProjectionTest.java:49–77` binds the roster and exercises a stale plan, closure and replay refusal. `main/service/B2TrialErasureService.java:99–110,148–185` appends closure before per-owner cleanup. `B2TrialRecords.java:30–133` removes contact, inquiry, consent and rights data even when payments subsequently require review. It can schedule files for deletion. The client must decide disposition and preservation before this step.
2. `B2TrialRecords.java:155–204,232–245` allows the charge match to omit selected order references when NULL and lacks a required confirmation timestamp for DONE charges. `src/main/resources/schema.sql:514–584` permits those missing fields. A matching payment can therefore disappear during closure before the stricter post-closure test in `scripts/sales_migration/project.py:160–201`. This is a source-level discrepancy. No live or synthetic loss was observed in this WI.
3. Before calling `close` in an isolated drill, compare both directions of charge and payment ownership, amounts, cycle, agreement, entitlement, confirmation and exact provider reference. Preserve the zero-value mandate exception. Exercise missing confirmation, missing identifiers, case or trailing-space mismatch, residual billing key, uncertain payment and unreconciled settlement. Require unchanged source rows, files and ledger, no provider call, no target rows or projection claim. Hold open questions on evidence retention, external registrations, attachments and file ownership before closing. The rehearsal's `retired=True` and `reconciled=True` are synthetic assumptions.
4. `project.py:16–17,195–209,228–295` restricts copied rows to reviewed admin and catalog tables, requires empty settings and target, clears refresh tokens and recalculates counts. `test_rehearse.py:8–85` covers payment negatives on a closed fixture and checks zero destination orders. Add an independent allowlist comparison and verify all 48 excluded tables stay empty before commit and on readback. Check the fresh trial control row and only reviewed recordings separately. Keep the existing admin, price, media, generator, duplicate claim and rollback checks. Include an approved synthetic terminal payment and expired rights in the source to prove their exclusion.
5. Suggested offline reproduction after remediation on fresh isolated fixtures only — `python -B -m scripts.sales_migration.check_closure` and `python -B scripts/sales_migration/test_rehearse.py -v`. Do not reuse an uncertain claim or clear a receipt after a failure.

## Commands and tests

- `git status -sb` and `git rev-parse HEAD` showed main at `93a907c9adf8717fa0069bf7ed4865b1f6ad8fbf` with extensive pre-existing edits and untracked files. All observations refer to the working tree at inspection.
- `rg -n` and `Get-Content` located the paths above. Initial PowerShell brace selections and wildcard paths passed literally to rg failed. Explicit file paths, iteration by WI number and directory searches with glob filters completed the reads.
- A local Python pathlib check resolved nine relative links in the evidence and two in the summary. Neither file contained trailing whitespace.
- Read-only `python -B -` static check passed. Use Python AST to read the literal COPY tuple from project.py and collect CREATE TABLE names from the four DDL paths in `rehearse.py:14–16`. The base set contains 52 names and the union contains 62. Subtract 12 COPY names, b2_trial_control and sales_recording to obtain 48. Membership assertions covered billing agreements, orders, payments, subscriptions, licenses, both token tables, consents, questions, attachments, trial membership and whitelist channels. This checks the intended table set only.
- SHA-256 of the files at review time follows. The closure check and Java fixture match WI119. No application build, runtime tests, database or external checks were performed here.

| File | SHA-256 |
|---|---|
| project.py | `098072f03065220ada7a955b1f0af415352fab162e3dece354e87394abf8599e` |
| check_closure.py | `df360d7f4556ae7ce795ef6a7a41feee1489e1cc12c7f2b59d640e64908e8089` |
| ClosureProjectionTest.java | `d5ec792547e2b7439994bc614576027d0fac8954dfebd1337977f16fb03f6c4c` |
| test_rehearse.py | `768b78bc077b1fcd65bc9366248f6772ce6a68d0d351317956fe6088664eea0c` |
| B2TrialRecords.java | `11a911510126f40726dad1e2b8ff8b73ca15021b3bb7cc6b37331299c431318a` |
| UserService.java | `4933ec003ba4144df9a1bc3d246ed3406b5c83e316b46f53ab645deaeb4c1bb3` |
| SignupPage.tsx | `15c74a140e30fb5295e9b2cf6c89b72077e7c9717596d01b49bfac2db12aacc7` |

## Risks and rollback

The review does not authorize opening enrollment, purchases, downloads, closing B2, real migration, provider work or changing backup schedules. Preserve unresolved evidence and prior claims. Rollback of this documentation-only WI is limited to its summary and evidence pack. No runtime change requires reversal.
