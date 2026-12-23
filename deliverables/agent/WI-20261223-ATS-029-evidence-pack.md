# WI-20261223-ATS-029 · Independent review of 37 held sales operations

## Summary

2026-12-23 KST · cr · Windows, local synthetic fixtures. All 37 held routes remained closed under pricing and PC checks. The independent run passed 555 JUnit cases, including an additional business membership check. This run overlaps [WI024](WI-20261223-ATS-024-evidence-pack.md).

## Scope and DoD

- [x] Reconcile operation, role and controller against the earlier inventory and inspect the referenced tests.
- [x] Check controller mapping on ordinary admission, pricing denial and the member-type rule. Verify specific refund rejection reasons.
- [x] Require unique business executions, reject incomplete evidence and run all 26 selected test classes offline.

## Reference documents

[Handoff](WI-20261223-ATS-029-handoff.md) under `.claude/config/context-injection-rules.json` · cr, independent review, required tiers 0 and 1.

| Tier | Inputs |
|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md`, `AGENTS.md` |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` |
| 2 | `docs/index.md#current-decision-entry`, [REQ-003](../user/REQ-20261223-ATS-003.md), [REQ-031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI018](../user/WI-20261223-ATS-018-summary.md), [WI024](WI-20261223-ATS-024-evidence-pack.md). The React references in the handoff apply to frontend changes. This review only checked router declarations. |

## Evidence pointers

Local main at `7fec0b9010a6520ed86d68837b3e370bb53c867a` with existing unrelated tracked and untracked work. The following are workspace results.

- The [matrix](../../scripts/validation/sales_held_operations.psv) matched all 37 method, path, role and controller tuples in [WI001](WI-20261223-ATS-001-evidence-pack.md#all-37-held-operations) after expanding controller suffixes. The 171 API pairs consist of 132 pricing entries, the 37 holds and two separate exclusions for trial consent and direct withdrawal. Static checks covered 58 selling pages, 21 admin, 36 screen references and 12 PC declarations.
- [SalesHeldRoutesTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesHeldRoutesTest.java) now checks the handler and mapping on ordinary admission as well as pricing. It also checks the loaded pricing manifest directly. Across guest, USER, ADMIN and mixed USER+ADMIN, the ordinary probe admitted 84 of 148 before argument binding. The role categories were 24 admin, five public, four authenticated self operations, two USER-only and two USER-only with separate business membership requirements. Pricing yielded 32 guest 401s and 116 other 403s. PC denied 37 of 37 with a positive login control. The pricing policy accepted 28 distinct positive read controls with mocked readiness. These controls do not exercise end-to-end authorization of those reads.
- [SalesHeldTransitionsTest](../../src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesHeldTransitionsTest.java) checks that the service reads the locked user for both initial company certification and resubmission, rejects an individual with `RESOURCE_NOT_ACCESS` and leaves certification, documents, storage and audit collaborators untouched. Refund approval now distinguishes `ADMIN_ROLE_REQUIRED` from `INVALID_STATE_TRANSITION`, retaining the first approval and single audit.
- [sales_held_check.py](../../scripts/validation/sales_held_check.py) now preserves multiplicity when matching case names, excludes route probes from business proof and checks Gradle suite counts, class identity, support classes and zero skips. All 37 references, including six with Korean text, each matched one distinct passing execution. The corresponding test bodies include intentional refusals, deduplication and recovery. A matching test does not imply a successful commercial transaction.

## Commands and outputs

Follow [WI024 commands](WI-20261223-ATS-024-evidence-pack.md#commands-and-outputs) unchanged at repository root, using its exact 26 class filters, process-local `ATS_SALES_RELEASE_ID=ats-local-13r-20261220` and hash-verified FFmpeg. Only the shared test source set uses the 13r output directory. The Java test loads the pinned pricing policy `ats-local-18-20261220` from resources. No pricing build or server startup.

| Check | Result |
|---|---|
| `.\gradlew.bat --offline --max-workers=2 -PsalesRelease=true test @filters --console=plain` | 17:37:01–17:38:28 KST, 1m27s. 26 classes, 43 XML reports including nested classes. 555 passed, zero failures, errors or skips. |
| `python -B -X utf8 scripts/validation/sales_held_check.py --junit build/sales-integrated-java/test-results/test` | 171 relay examples, 37 unique route probes and 37 distinct business examples passed. |
| Read-only cross-check | All XML suite timestamps were inside the run. Compared the ten parameterized case tuples in the audio XML against the ten CSV inputs in [TrackAudioPipelineIntegrationTest](../../src/test/java/com/atstudio/atstudio/service/storage/TrackAudioPipelineIntegrationTest.java#L324). All matched. The initial method-name lookup returned zero because Gradle displays argument values for this parameterized test. |
| In-memory negative checks | With Python `unittest.mock.patch`, feed `junit` a copy of the parsed XML or matrix and change one item at a time. It rejected duplicate route and referenced business cases with adjusted totals, a missing EmailServiceTest class, a failure, error, skip, inconsistent count, a reused business case, a route as business evidence and an altered Korean fragment. All ten rejected. Original reports stayed intact. |

The initial shell inventory glob and a relay lookup in the deployment folder failed. Explicit handoff paths and `scripts/validation/sales_storefront_relay.py` resolved both. No Gradle or matrix run failed. Gradle replaces the XML directory on the next test run.

## Risks and rollback

Ordinary roles use synthetic principals, mocked controllers, disabled rate limiting and the Spring request and method rules. Service tests use separate synthetic fixtures. No production readiness, external delivery, provider action, real purchase or complete screen-to-database flow follows. Existing B2, commercial, original download and schedule restrictions are unchanged.

To revert only this review, remove the additional mapping and direct route assertions, individual membership test, precise refund error assertions and checker changes described above. Preserve the WI024 files, historical evidence and original matrix. No operational rollback applies. [User summary](../user/WI-20261223-ATS-029-summary.md) feeds integrated review.
