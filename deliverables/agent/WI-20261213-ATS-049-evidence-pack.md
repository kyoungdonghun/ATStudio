# WI-20261213-ATS-049 B1 to empty second instance

[REQ006](../user/REQ-20261213-ATS-006.md) · [Handoff](WI-20261213-ATS-049-handoff.md) · [Summary](../user/WI-20261213-ATS-049-summary.md)

## Scope and evidence

SA, 2026-12-13 KST. Local Windows MySQL 8.0.45 only. No external work, credentials, user data, source edits, deployment or Git writes. This extends [WI040](WI-20261213-ATS-040-evidence-pack.md) after the WI042 counter finding. Its pinned guard and the WI044 candidate remain unchanged.

- [x] [shadow.py](../../scripts/deployment/b2_data_transition/shadow.py) verifies the two bound server UUIDs and schema on each client connection, compares server version, timezone defaults, UTC session, charset, collation and SQL settings, copies original data into an empty, same-name second database, and applies the five pinned manual steps. It samples information_schema without the default statistics cache. It raises only lower counters of the original tables on the new shadow. Higher values block the transition.
- [x] [test_shadow.py](../../scripts/deployment/b2_data_transition/test_shadow.py) starts two throwaway loopback instances using the WI040 Windows harness and synthetic WI018 grants. The original fixture setup reserves next IDs above the row maximum, including an inserted then rolled-back track and a raised counter on an empty table. No production data or deletes.

## Commands and results

Run `python -I -B -S scripts/deployment/b2_data_transition/test_shadow.py`. Local logs under `build/WI-20261213-ATS-049/`. first.log refused DDL drift. diag.log isolated added explicit CHARACTER SET declarations in mysqldump output. The final implementation pins the original schema bytes and copies data only. second.log refused an uninitialized counter on a newly introduced table. Restricted the cross-version comparison to the exact 38 original identity columns. third.log passed 43→44→46→49→49→52, 67 original rows, next values 1201, 555 and 800 with the other 35 counters preserved, distinct UUIDs, wrong-target refusal, lost fence refusal, consumed claims, nonempty target refusal, unchanged B1 and cleanup. A post-copy synthetic target counter change passed the prior row-and-DDL guard and failed the new check with NEXT_DRIFT. Exit 0. New B2 tables are DDL and pristine-state checked, without a B1 counter baseline.

## Owner contract and recovery

Use the reviewed guard and shadow modules in a trusted isolated import path. The owner supplies trusted absolute MySQL client and dump paths, a fresh protected persistent claim directory, two authenticated private defaults files pinned to dedicated endpoints with independently verified server UUIDs, matching schema settings, complete metadata visibility and an empty target schema. The source credential must be read-only. Keep the target isolated from replication, public access, workers and unrelated data. Owner guarantees uninterrupted fencing and locked files for all connections, sufficient capacity and a small bounded database. The 128 MiB limit checks captured command outputs after allocation. The dump is held in memory, never logged. Do not print client errors, row commitments, endpoint details or inputs.

Construct `Copy(Endpoint(sourceFile, sourceUuid), Endpoint(targetFile, targetUuid), schema, mysql, mysqldump, work, check_fence)`. The callback returns exactly True only under the owner's verified exclusion. Call `expected = job.capture()`, authenticate baseline and current authority independently, then `job.migrate_once(expected, migrationsDir, pristineLedgerBytes, original43Bytes)`. Original bytes come from `git show 1649de5da033eb3142301490559097e3307c23be:src/main/resources/schema.sql`, without newline translation. After separately controlled WI040 enrollment call `job.verify(expected, sealedLedgerBytes, sortedIdsTuple)`. No raw query interface should be exposed to users. A successful return covers the DB checks only.

On any uncertainty retain both instances and claim. DDL commits implicitly. No automatic retry, cutover or rollback. Separately check files, prior recovery point, effective JVM zone, independent exclusion authority and all WI040 return conditions. Real Linux compatibility, operator fence, media and deployment remain unproven here. WI047 receives these constraints.

## References

The WI049 handoff supplies the injected context per .claude/config/context-injection-rules.json, sa. Tier 0 uses core-principles, documentation-standards, development-standards and glossary for scope and reporting. Tier 1 uses security-policy, quality-gates and access-control-policy. Tier 2 includes AGENTS.md, docs/index.md, ADR-20261212-001, REQ003–006 and WI029/032/033/038/040/042/044 for release, field and trial boundaries.
