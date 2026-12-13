---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: se
category: evidence-pack
status: stable
related_wi: WI-20261213-ATS-028
dependencies:
  - path: WI-20261213-ATS-028-handoff.md
    reason: Corrective scope
  - path: WI-20261213-ATS-026-evidence-pack.md
    reason: Prior failure and original test inputs
---

# WI-20261213-ATS-028 returning playlist correction

## Change summary and scope

On 2026-12-13 KST the empty-library check prevented the WI026 overflow on a fresh SUBSCRIBE after expiry. Real JPA playlist checks passed in both the B2 synthetic checkout slice and the focused ordinary test run.

- [x] Kept active playlists including renamed lists, seeded empty libraries, retained existing memberships and replay behavior.
- [x] Stored the new B2 archive separately. No schema, checkout, price, provider, authentication, frontend or installed release changes. No existing records were cleaned up.

## Reference documents

Injected pointers per WI028 handoff and `.claude/config/context-injection-rules.json`, se, implementation and tests. MA follow-up included the isolated fixture failure below.

| Tier | References | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | JPA, change and evidence scope |
| 1 | docs/policies/{security-policy,quality-gates}.md | Synthetic tests and isolation |
| 2 | docs/index.md, docs/standards/evidence-pack-standard.md, deliverables/user/REQ-20261213-ATS-004.md, WI-20261212-ATS-020, WI-20261213-ATS-021 and WI-20261213-ATS-026 evidence | Baseline and reproducer |
| 2 | docs/SR/SR-72.md:16–19, docs/design/usecase/sound-playlist.md:30,95–96, src/main/resources/seed.sql:17–22 | Seed and capacity rules |

## Evidence pointers

Local Windows working tree on main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with pre-existing changes. All scratch paths below are relative to `build/WI-20261213-ATS-028/`. This evidence and `deliverables/user/WI-20261213-ATS-028-summary.md` accompany three changed source paths.

| Source or artifact | SHA-256 |
|---|---|
| src/main/java/com/atstudio/atstudio/service/PlaylistService.java:287–299 | 048747757e444aa1dc31924be8921c4134fafaea72488209e893711efc23bd14 |
| src/test/java/com/atstudio/atstudio/service/PlaylistDefaultIntegrationTest.java | 7062119b39dadff5eed100f6d2eaacae8956519a59e1b61c6de249d8c166f254 |
| src/test/java/com/atstudio/atstudio/service/PaymentReturningSubscriberIntegrationTest.java:186–198 | 05a629c10af74aef792f81dbdf70eedb323fecbe3af7301ca90caeb6ca2ebc9d |
| jar/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar | bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2 |
| Original WI020 B2 JAR | ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75 |
| run.py | 8be9017eaeb4137055770bddbe9a6b53a8e41fe6d28a7dc1a67275ca747611cd |
| cases.txt | 0c8e3aed44c8dd29764c3285589fd963cf46ffe86b2b83ffab9c123cd3cad1e5 |

Only `BOOT-INF/classes/com/atstudio/atstudio/service/PlaylistService.class` changed among 960 file entries. No entries added or removed. The service counts active playlists for the user in the existing transaction and returns if any remain. It does not infer identity from the title or acquire an additional lock. `PaymentCommandTransactionService.java:553–617` still locks agreement, subscription and order before finalization. The other caller in `TestUserBootstrapRunner.java:219–221` already checks for an empty active library.

## Reproduction and results

Run from the repository root with `$wi='build/WI-20261213-ATS-028'`. Helpers use isolated Gradle output, project cache and an environment allowlist. Keep raw XML and logs private. To preserve evidence, reuse only the read-only checks or use a separate clean working copy with the recorded inputs for writes.

1. `python -I -B -S "$wi/buildjar.py"` ran `gradlew.bat --offline --max-workers=2 -Pb2Test=true bootJar` with jar.gradle, succeeded in 10 seconds and compared unpacked files against WI020. See jar.log.
2. `python -I -B -S "$wi/run.py" a` selected the WI026 synthetic payment fixture, used the B2 marker, real playlist service and repositories, and asserted the corrected counts. The staged tests exclude the unrelated conflict-fixture method below. New output suffix required for a replay. All 751 main classes and marker matched the new JAR. Eight tests passed in a/gradle.log and a/g/test-results/test/. The fake provider, trial authorization, mail and other external collaborators remain isolated as in WI026.

| Scenario | WI026 after | WI028 after |
|---|---:|---:|
| First purchase or empty return, two cases | 1 | 1 |
| Existing default or renamed list, two cases | 2 | 1 |
| Full at 3 | 4 | 3 |
| Full at 10 | 11 | 10 |
| Changed source or declined charge, two cases | 3 | 3 |

Repeated confirmation of each successful order preserved counts and one simulated charge. Existing active IDs, titles, membership IDs and track order survived. Manual creation at capacity still raised PLAYLIST_LIMIT_EXCEEDED.

3. Ordinary tests initially ran with `python -E -s -B -S "$wi/reg.py"`. **49 passed, 1 failed** in reg.log and reg/test-results/test/. The original multipleSourceSnapshotsForOneRequestFailExplicitlyWithoutChoosingOrCreatingAnOrder fixture at line 188 detached the subscription before reading Subscription.priceChanges via PaymentCommandKeyFactory.bindSubscriptionSource:64. Hibernate raised LazyInitializationException before the ambiguity checks. The suite mocks PlaylistService.
4. `python -E -s -B -S "$wi/baseline.py"` ran just that original test with the 751 WI020 classes first on the classpath. Same failure, baseline/gradle.log and baseline/g/test-results/test/. Baseline inputs were copied before the fixture edit. Retain that snapshot. Production `BillingAgreementPrepareTransactionService.claim:105–146` loads and binds the source within REQUIRES_NEW. No production payment class changed. Only the test's conflicting order construction and save now share a TransactionTemplate callback. Byte comparison after removing the wrapper and indentation verified every assertion stayed identical.
5. `python -E -s -B -S "$wi/fix.py"` passed all 12 returning tests, then `python -E -s -B -S "$wi/confirmed.py"` passed the five selected suites together in 42 seconds. See fix.log, confirmed.log and confirmed/test-results/test/. Zero skipped, failed or errored. The focused rerun counts are included in the combined run.

| Ordinary suite | Passed |
|---|---:|
| PlaylistDefaultIntegrationTest, new, including inactive rows and other owners | 4 |
| PlaylistServiceTest | 29 |
| PaymentReturningSubscriberIntegrationTest | 12 |
| PaymentProviderSuccessRecoveryIntegrationTest | 2 |
| TestUserBootstrapRunnerTest | 3 |
| Total | 50 |

Scoped git diff whitespace check passed. Git reported pre-existing mixed line endings in PlaylistService.java.

## Risk and rollback

Sequential H2 tests cannot establish MySQL concurrency, deployed behavior, actual provider, enrollment or backup compatibility. Existing over-limit data remains untouched. Withhold this new artifact if validation fails. Keep WI020 as the historical reference. To undo the source changes revert only the two scoped hunks and the new integration test in this WI. Preserve the original failed attempts.
