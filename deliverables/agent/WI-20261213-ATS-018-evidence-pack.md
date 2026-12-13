# Evidence Pack for WI-20261213-ATS-018

2026-12-13 KST, qa-integ, Windows, main 0d2299e with existing work. [Handoff](WI-20261213-ATS-018-handoff.md) · [Scope](../user/REQ-20261213-ATS-003.md) · [Summary](../user/WI-20261213-ATS-018-summary.md)

## Scope and references

Tier 0 core principles, development and documentation standards, glossary. Tier 1 security and quality policies. Tier 2 documents per handoff and .claude/config/context-injection-rules.json, WI014, WI020, B2TrialConsentIntegrationTest, B2TrialService, B2TrialWorkGate, B2PilotEnrollment and windows_roundtrip.py. No web implementation or production effect.

The [driver](../../scripts/deployment/b2_enrollment_mysql/check.py) verifies the pinned B2 classes and dependencies and creates three 52-table fixture schemas in one disposable loopback MySQL 8.0.45. The [JPA exercise](../../scripts/deployment/b2_enrollment_mysql/PilotMysql.java) loads the real repositories via JpaRepositoryFactory and shared JPA context. JpaTransactionManager controls the enrollment transaction and shares a datasource with JdbcTemplate. The failure case raises an exception before committing and uses rollback-on-commit-failure.

## Inputs and tests

| Input | SHA-256 |
|---|---|
| WI020 B2 TEST JAR | ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75 |
| WI014 PilotMaintenance.java | 40bfaf434b05add0242d02c6efb6aabda4354f0b4a2f0f7df11148d0f8c7221c |
| src/main/resources/schema.sql | 582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca |
| check.py | 3C092B8E406758E1E808304B2EB51FA8693FE1BCE8BF120FDC4899D94C7B9400 |
| PilotMysql.java | 0B22D7DC74F154AA65F5800D12A880DCDBD7C3412AA56FC54E8AC6DAC4E55F3C |
| first.log | 5A79B0C99A3C378A51BD9F34B829438EE760F98FF1924BE9965E3714D8575C4D |

Run from the project root with the existing JDK 17 and MySQL 8 distribution.

    python -I -B -S scripts/deployment/b2_enrollment_mysql/check.py

[First run](../../build/WI-20261213-ATS-018/first.log) 3/3 passed. All original grants stayed intact. One download exactly at Korean midnight counted as one with a UTC JVM. The normal case verified all 30 pending identities, administrator access, unlisted user exclusion and matching sealed ledger. The synthetic post-seal commit failure preserved the ledger and an empty DB roster and blocked verification on startup. A false daily count for member 30 rolled back the batch without sealing. Every case refused a second call and compared all columns of users, subscriptions, user_subscriptions, tracks, track_downloads and licenses after the attempt. The temporary database process ended and the scratch folder was removed.

## Risks and rollback

Synthetic roster, credentials and documents only, test day fixed to 2026-12-13. The exercise does not start a Spring Boot server, run scheduled tasks, connect to a provider, assert remote host isolation or authorize any real enrollment. Do not extrapolate an injected pre-commit exception to a network failure after commit. Reconcile the newest ledger, DB and claim independently on uncertainty. Preserve preexisting artifacts and omit this harness for local rollback.
