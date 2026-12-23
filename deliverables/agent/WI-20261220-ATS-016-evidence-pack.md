# Evidence Pack for WI-20261220-ATS-016

## Summary

On 2026-12-20 KST, qa-integ recovered a synthetic sales snapshot into a separate local MySQL instance and verified the default hold using the pinned JAR. Windows main at 207627434fa350a8908f9d4eb02d1115a9ce9496 with shared changes. [Request](../user/REQ-20261220-ATS-006.md) stage 9 and [handoff](WI-20261220-ATS-016-handoff.md). No downstream WI.

## Scope and DoD

- The source app issued one license on the first WAV download and preserved it across repeat delivery. Residual SIGNUP membership blocked startup before HTTP on the source. A mismatched recording gave 404 with watched rows unchanged.
- After stopping the source app, insert synthetic renewal, refund and revoked entitlement decision rows solely for persistence coverage. Dump with mysqldump and snapshot the dump, two WAVs, two MP3s and a private marker in a new local restic repository. Stop the source DB and rename both original media roots before starting the separate restore.
- Compare all six file digests, the reviewed 52 plus 10 base table names and types, then DDL tokens and row multisets via online_restore.compare_sql. It accepts a redundant charset spelling. 28 total rows, 12 across ten sales tables including two recordings and two entitlements.
- Recreate the temporary application DB principal and start the restored app with the download switch absent. Compare owner proof, remaining quota 4/5, nonowner and admin 404s, anonymous and authenticated full streams and byte ranges 2300–2650 for both tracks. Members and admin receive 403 for original GET/HEAD and checkout prepare, consent and confirm. Compare watched rows before boot and after each logout including delivery timestamps, orders, entitlements, trial records, licenses and download counters. Login and playback can update other fields.

## Reference documents

Tier 0 under docs/standards includes core-principles, development-standards, documentation-standards, glossary and evidence-pack-standard. Tier 1 under docs/policies includes security-policy, quality-gates and access-control-policy. Tier 2 includes docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md. See the handoff for exact references, WI-20261219-ATS-020 context and WI012/015 evidence.

## Evidence pointers

- [Round trip](../../scripts/validation/sales_roundtrip.py) inventory, dump, backup and restore. SHA-256 prefix 7d59fef10e8c1f1c.
- [Loopback](../../scripts/validation/sales_candidate_loopback.py) positive_control, check_held and opt-in main branch. SHA-256 prefix 22955c19bfba8cad. Existing entry still defaults to its original DB.
- Pinned JAR SHA-256 4114bd9a696655400a0f7ef003da864a8c6abe058c686f9372199f04828fcbe3. Existing windows_roundtrip supplies isolated MySQL, restic 0.19.1 pin, Java, ffmpeg, minimal child environment and manifest comparison.

## Commands and tests

Run `python -B -u scripts/validation/sales_roundtrip.py` from the repository root with local tool prerequisites and loopback port 18082 available.

1. First attempt exited 1 at the mixed startup exception check. The general fixture schema name failed the candidate JDBC restriction. The dedicated dump now uses atstudio_sales_candidate with unmodified application guards.
2. Second attempt exited 0 with PASS and CLEAN. Separate copies with missing or damaged SQL, WAV and MP3 failed manifest validation before import.
3. In-memory inventory checks accepted the exact list and rejected a missing table, a substituted name and a view. Final integration run started at 01:23:15 KST. Exit 0 with PASS and CLEAN after the full rerun. The good repository passed restic check --read-data and restore --verify. A single flipped bit in a copied pack caused a nonzero check naming the affected pack. All six damaged or missing file probes were rejected again.
4. MA independently checked inventory() against CREATE TABLE declarations from schema.sql and three sales SQL files. All 62 matched and all 124 one-at-a-time fake name and VIEW substitutions failed.

## Risks and rollback

Generated data, keys, credentials, isolated localhost services and stopped writers only. The three supplemental evidence rows test storage semantics and do not validate a refund or renewal workflow. No scheduler, real snapshot, operator data, external provider, production recovery, cross-host key recovery or timing objective was tested. Temporary directories removed on success. To revert, remove only this WI’s helper and reports, restore the original single database context and remove the optional roundtrip branch and ExitStack import. Preserve WI015 and all unrelated changes.
