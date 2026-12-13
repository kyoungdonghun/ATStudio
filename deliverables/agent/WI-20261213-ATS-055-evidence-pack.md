# WI-20261213-ATS-055 | Fenced logical relay with a dedicated temporary reader

[REQ006](../user/REQ-20261213-ATS-006.md) · [Handoff](WI-20261213-ATS-055-handoff.md) · [Korean summary](../user/WI-20261213-ATS-055-summary.md)

## Summary and scope

SA, 2026-12-13 KST. Local synthetic Windows MySQL 8.0 only. A dedicated SELECT account on a separate temporary relay was sufficient for the existing WI049 migration. No additional user or privilege on the simulated legacy server was needed after fixture setup.

- [x] [test_relay.py](../../scripts/deployment/b2_data_transition/test_relay.py) lines 23–72 use the reviewed DDL order and exact 43-table and 520-column inventory, and carry data through a validated hex projection with a distinct SQL NULL. Foreign key checks stay enabled. The three intentional counter gaps are restored only in the relay, with the same lower-only rule as WI049/053. The 38 counters and row commitment are compared against the original.
- [x] Lines 73–132 pin WI040/049/053 helpers, schema and synthetic fixture. Three disposable loopback-only data directories have independent initialization, verified server UUIDs and the same schema name. The legacy fixture setup ends before the first capture. All subsequent source probes use fixed SELECT or SHOW queries in read-only transactions with connection-local settings, endpoint assertions and rollback. No legacy mysqldump, DDL, account creation, GRANT, lock acquisition, credential cloning or physical copy. Only app tables enter the relay. The user rows necessarily include synthetic application login data. The owner's database credentials and system schema are never exported.
- [x] Lines 133 onward create two temporary readers solely on the relay. A table-limited reader fails SCHEMA_SET. The proper reader has USAGE and SELECT for the single synthetic schema, no active roles or grant option. A synthetic owner count confirms neither reader exists elsewhere without retrieving credentials. A mismatched server UUID fails CLIENT_OR_SIZE. A deliberately stale expected counter list fails SOURCE_DRIFT without writing to legacy. The owner with full metadata visibility separately checks the relay before and after WI049. The target validates the 52-table schema, all original values and counters, and pristine pre-enrollment state. Original and relay metadata, data and counters match at the end.

## Reproduction and evidence

Run `python -I -S -B scripts/deployment/b2_data_transition/test_relay.py` without arguments. Requires the original build/WI-20261124-ATS-012/gradle/resources/main/schema.sql after CRLF normalization, WI018 synthetic seed, WI040/049/053 source and [windows_roundtrip.py](../../scripts/validation/synthetic-full-restore/windows_roundtrip.py). The new test SHA-256 is 912f0cb4c18e2fe504ca1b9412dac1e67607cfb6a36615a0f33d474fcdbf0908. No changes to predecessor source, archive or evidence.

The sanitized local log build/WI-20261213-ATS-055/first.log shows exit 0 results for 68 synthetic rows, including 30 pilot grants and a Unicode tag with control and punctuation characters. SQL payloads, row commitments and connection data were kept out of the log. Timings are from the test's monotonic clock.

| Segment | Seconds |
|---|---:|
| Start three instances and seed synthetic legacy | 17.62 |
| Legacy snapshot checks and relay copy | 4.01 |
| Account and failure controls, metadata and source comparisons | 3.02 |
| Existing WI049 migration and its checks | 6.77 |
| Final comparison | 2.80 |
| Total including shutdown and cleanup | 36.30 |

## Limits and rollback

This is a disposable proof, not a field entry. No SSH, outside connection, VPS access, credential request, production action, Git command or new service remains. The local fixture has one synchronous owner and no competing writers. The constant fence callback only represents that controlled condition. Session read-only prevents writes in the transaction, without stopping any other writer. The text prefix assertion is for internal fixed probes only and must never be treated as a SQL firewall.

For any later field design require confirmed exclusive custody with the app, workers, backups and competing writers fenced continuously. Verify the original metadata visibility, reviewed endpoint and binary identities, full DDL and settings, original counters and current recovery point. A trusted owner must see hidden triggers, events, routines and every app table. SELECT-only metadata can omit these. The synthetic account-count query is a lab assertion, not a reason to expand legacy privileges. Keep original credentials local to their existing owner. Provision separate private data directories, sockets, processes and credentials for the relay and target and prevent any additional access. Protect the full temporary data and dispose of it according to the approved custody procedure. Check RAM, disk, reservation window and actual bounded payload before use. The 4 MiB fixture projection check occurs after the client result has been captured. No throughput or real freeze duration is established by the above measurements.

The owned synthetic lab shut down all three instances and removed its temporary root. Any field drift, ambiguous outcome, incomplete source visibility or failed check must block cutover. Retain the claim and isolated evidence for reconciliation, avoid repeating a write, and never reseed a sealed pilot. Post-admission recovery requires the distinct WI053 controls. WI054 receives this evidence for independent review.

## References

Injection per WI055 handoff and .claude/config/context-injection-rules.json, sa. Tier 0 core-principles, development-standards, documentation-standards and glossary. Tier 1 security-policy, quality-gates and access-control-policy. Tier 2 AGENTS.md, docs/index.md, React best practices, ADR-20261212-001, REQ003–006, WI029/032/033/038 and [WI040](WI-20261213-ATS-040-evidence-pack.md), [WI049](WI-20261213-ATS-049-evidence-pack.md), [WI053](WI-20261213-ATS-053-evidence-pack.md) for admission, replay and release boundaries.
