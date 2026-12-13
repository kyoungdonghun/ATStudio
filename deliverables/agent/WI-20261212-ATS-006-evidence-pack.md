# Evidence Pack for WI-20261212-ATS-006

2026-12-12 KST, SE. [Handoff](WI-20261212-ATS-006-handoff.md) · [Request](../user/REQ-20261212-ATS-001.md) · [Summary](../user/WI-20261212-ATS-006-summary.md)

## Summary and scope

- [x] Recreate the reviewed historical shape locally, reject an unrecognized baseline and detect partial or completed schemas before replay.
- [x] Apply only the four documented additive files to one seeded disposable schema. Compare it to a separate empty reference schema built from current DDL.
- [x] Verify all seeded rows, new enum values, billing audience constraints, schema identity and classified Boot archive startup. Stop the private processes and dispose of their work area.
- [x] No external effects, use of existing databases, production data, raw audio, recipients or payment provider.

## Reference documents

SE routing per `.claude/config/context-injection-rules.json`, inputs per [handoff](WI-20261212-ATS-006-handoff.md).

| Tier | Pointers |
|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md and glossary.md |
| 1 | docs/policies/security-policy.md and quality-gates.md |
| 2 | docs/index.md, REQ-20261212-ATS-001, scripts/database/README.md, schema.sql under src/main/resources at 1649de5 and the working tree, scripts/database/manual-wi007-billing-mail.sql and the three manual-wi20261203 files, build/WI-20261212-ATS-006 |

## Reproduction and evidence

Windows, MySQL 8.0.45, JDK 17, main at 0d2299e with WI002 local candidate. From repository root:

```powershell
.\gradlew.bat --offline -Pb2Test=true bootJar
python -I -B scripts/validation/synthetic-full-restore/rehearse_b2_schema.py
```

The new script takes no connection or credential arguments. Reuses the isolated `windows_roundtrip.database` lifecycle, pins the historical Git object, checks the datadir and table/column shape, creates randomly named local schemas under one new loopback MySQL process, and generates disposable credentials. The fresh install definition runs only against the separate empty reference. No historical guarded bootstrap was repurposed. A startup test holds the local SMTP port without listening and uses fixture settings, a read-only DB login and Hibernate validation. Source SHA-256 of the script was `1d09b21ddcb6ec50b070382ff286af7420630749ea2202cea363d70359aab9c7`.

Local sanitized evidence at `build/WI-20261212-ATS-006/attempt-1.jsonl` (schema and data rehearsal) and `build/WI-20261212-ATS-006/final.jsonl` (fresh repeat including packaged startup). Both passed. Input digests are for the observed checkout bytes, including line endings.

| Input | SHA-256 | Tables after |
|---|---|---:|
| 1649de5da033eb3142301490559097e3307c23be schema.sql | 60f3e427a26a56aa155437f141d92cb440b5255edfb6483a615fccd80261acd4 | 43 |
| manual-wi007-billing-mail.sql | 81effb9b0a89dff8b030f59d2bc5e863ee7038233b3222bb2e4b68adbd00384f | 44 |
| manual-wi20261203-001-subscription-pricing.sql | 7801d2e3d20d11bc77a733e946eeb5af11cba1d0c8a1357d0cb5353336174eef | 46 |
| manual-wi20261203-002-mail-campaigns.sql | b42c3e1f6357841a9d7c4da1681a1e1eb7db1308536b8cf8afccbd5d8d0779d1 | 49 |
| manual-wi20261203-003-operational-mail.sql | e7460ad537e07f7210291254b836492789ef4442503f50ccbed11131c0353792 | 49 |
| Current reference schema.sql | 0aebea09be4f8171be6e6fc511f50373c28c5b42930337e8c33018d496db8bd8 | 49 |

The historical schema matched MA's read-only VPS aggregate from approximately 16:51 KST. The shared query in `META` computes SHA-256 of ordered column names, types, nullability, defaults and extras using group_concat_max_len 1048576. The source and VPS match on this projection and counts. This does not establish full structural or data equivalence with the VPS.

| Projection | Tables | Columns | Index entries | Foreign keys | SHA-256 |
|---|---:|---:|---:|---:|---|
| Historical | 43 | 520 | 234 | 91 | 5d6a7efed1239242fff1c4bedaf0d4ab17741330314ce477d2ec836f01479e5c |
| Migrated and separate reference | 49 | 571 | 269 | 103 | 8ece303acfb3d467c90cced10d2fac8b4f9af02fd73c08c1c0a3adf5a35938e3 |

Normalized SHOW CREATE TABLE matched for all 49 tables after ignoring only current AUTO_INCREMENT counters. Local normalized hash `89e7b880fe0c4b25acaac162b4869a8147029cdc5bf4ee0247649c9f31e9a7b7`. All 15 synthetic rows across 13 tables stayed equal at each step. Four valid probes, including PRIVACY_ACCESS, user and operator inquiries, and a price request succeeded in a rolled back transaction. Two invalid audience combinations failed with check violation 3819. The six added tables held no remaining rows. Archive `05bc1c88c5c5d9ed39d0ab4f58c424a3eaa006f62606ec373e2be3225b0a77c8` started with SELECT permission and ddl-auto validate. Data was compared once more after shutdown.

## Risks and rollback

- Steps 3 and 4 both yield 49 tables. Compare column signatures, both altered enum definitions and the revised billing audience constraint. Manual SQL is apply-once. Each intermediate snapshot failed the original-baseline predicate. A partial rollout requires inspection of the last successful statement before any recovery attempt.
- This is a local compatibility rehearsal. Before a separate VPS operation, compare current schema, actual rows and protected media references, require a verified rollback point, preserve new administrator changes, and bound writes while switching. Do not run fresh schema SQL over retained data. Multi-statement DDL cannot be treated as a single rollback transaction. If uncertain, hold writes and reconcile or recover to an isolated copy first.
- This script only handles its own private instance. It shut down the owned processes and removed its unique temporary workspace. No production rollback is applicable. WI004 receives the local schema evidence.
