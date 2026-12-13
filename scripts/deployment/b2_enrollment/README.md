# B2 pilot membership maintenance

The callable entry point is PilotMaintenance.runOnce. It has no command-line source of authority. Keep it outside the deployed application. An isolated operator must first verify the exact WI020 candidate and quiesce all other writers, background jobs and traffic. Supply the packaged enrollment and trial services, their shared work gate, JdbcTemplate and transaction manager from one dedicated context. Never start the normal web application to run this operation. Do not distribute the rehearsal class.

The caller must supply a fixed, exclusive, durable directory separate from media, deployments and database restores. Ensure that it is private, owned by the maintenance identity and outside cleanup jobs. The exclusive b2-pilot.claim marker is never removed. Preserve any attempted state, including an empty marker after interruption. The database and the separate exclusion ledger must start in agreement. Do not manufacture a fresh ledger to bypass an existing seal.

Pass two separately authenticated byte arrays and their independent, lowercase SHA-256 digests. A hash identifies bytes only. The operator must independently establish provenance and read the original issuance list and snapshot through protected channels, never using command arguments or logs. Do not infer the roster from user IDs, email patterns or the same snapshot. Each file is ASCII with LF, a header, exactly 30 rows in ascending numeric user ID order and a final LF.

- Original header B1-ISSUANCE-V1. Each row is an original user ID.
- Current header B1-GRANTS-V1,YYYY-MM-DD using the KST snapshot day. Each row is user ID,grant ID,plan ID,2026-11-23,2026-12-22,5,downloads today with no spaces. Match the application's default time zone for stored download timestamps.

VERIFIED_30 means sealed and read back, pending member consent. Any other result, lost response, process failure or HOLD requires offline reconciliation. Keep access closed. Preserve the claim and both stores even if the database transaction rolled back. A committed exclusion event might outlive a failed database commit. Do not replay a request, reset a seal, switch to an earlier unrestricted build, or silently reissue identities.

## Local rehearsal

From the repository root run `python -I -B -S scripts/deployment/b2_enrollment/test_offline.py`. Requires JDK 17, the original pinned WI020 JAR and H2 2.4.240 from the local Gradle cache. Only the standalone adapter and its test are compiled. Test-only synthetic repository proxies and an in-memory SQL database do not validate production JPA, operator identity or Windows-to-Linux durability.
