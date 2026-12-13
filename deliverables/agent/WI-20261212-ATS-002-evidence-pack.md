# Evidence Pack for WI-20261212-ATS-002

2026-12-12 KST. Owner SE. [Handoff](WI-20261212-ATS-002-handoff.md) · [REQ](../user/REQ-20261212-ATS-001.md) · [Summary](../user/WI-20261212-ATS-002-summary.md)

## Summary and scope

- [x] Guard the B2 packaged TEST rehearsal, preserve normal builds, audit sales roles and record cutover risks.
- [x] Keep the four FixedTrack221 sources intact and exclude maintenance classes and their tests from the B2 build.
- [x] Verify with synthetic data, local relay and no real payment, mail, database change or release.
- [ ] Live operational cutover is tracked separately. This evidence is for the local candidate only.

## Reference documents

The handoff follows the SE route in `.claude/config/context-injection-rules.json`.

| Tier | Input pointers |
|---|---|
| 0 | docs/standards/core-principles.md, documentation-standards.md, development-standards.md and glossary.md |
| 1 | docs/policies/security-policy.md and quality-gates.md |
| 2 | docs/index.md, REQ-20261212-ATS-001, REQ-20261104-ATS-002, src/main/java, scripts/deployment/toss_sales_preflight.py |

## Evidence pointers

Working tree on main, HEAD 0d2299e. Existing uncommitted storage fixes were present. No checkout, reset, stage, commit or upload.

- `build.gradle` and `src/b2Test/resources/atstudio-b2-test` put a marker only inside the classified bootJar and check the finished archive. An ordinary jar or unmarked JUnit classpath has no B2 guard.
- Under `src/main/java/com/atstudio/atstudio`, `config/B2TestRelease.java` checks effective bound Toss TEST types, official billing URLs and callbacks, encryption settings, sales access, policy snapshots, site mail origin, explicit external delivery, SMTP authentication and schedulers. This cannot prove that both keys belong to the same merchant or validate document provenance.
- `service/EmailService.java`, `service/mail/BillingMailDispatcher.java`, `service/mail/AuthenticatedBillingRelay.java` make B2 account mail use the same authenticated SMTP hop as billing. The relay requires local port 19125, credentials, and successful AUTH 235 on the connection before the envelope. Member billing details gain a TEST disclaimer. Operator and inquiry templates remain unchanged. The existing native validator limits details to 1,500 rendered tokens including the disclaimer. Check unexpected historical notices before enabling delivery.
- Under `src/test/java/com/atstudio/atstudio`, `config/B2TestReleaseTest.java`, `service/EmailServiceTest.java` and `service/mail/B2BillingNoticeTest.java` cover property overrides, fallback rejection and event classification. `scripts/validation/feature-trial/test_billing_relay.py --b2-journey` explicitly checks the disclaimer, feeds the exact classified jar to the dry native validator, and uses a temporary marker classpath for the Spring test.
- `config/SecurityConfig.java` applies when listening is disabled. Public routes include signup, credentials, catalog, notices, albums, tags and plans. USER-only payment and certification paths exclude ADMIN. Personal profile, library, likes, playlists, downloads and licenses require authentication plus endpoint/service checks. Administrator endpoints cover catalog writes, account management, review and /api/admin. The pilot has a separate filter and proxy allowlist. Review effective social, documentation, campaigns and operator settings independently.
- `service/TrackService.java`, `service/DownloadService.java`, `service/LicenseService.java`, `repository/UserSubscriptionRepository.java` and the SalesPublicationBoundaryIntegrationTest demonstrate the switch to active tracks, an in-period subscription for every download, and owner-bound UUIDs. B1 selection is not an additional B2 publication flag. CANCELLED pilot grants can still qualify before expiry in sales mode. The TEST marker does not create a new entitlement or license namespace.

### MA-supplied read-only observations

2026-12-12 about 16:51 KST, existing pinned VPS connection, aggregates only. SE did not connect. 43 base tables, none of the six additional sales tables. 212 tracks, 210 active and 210 selected with zero differences in both directions, zero active non-READY tracks, inactive 221 present, zero pending storage mutations. Six active priced plans, 33 subscription records including 30 not expired, 5 licenses, zero active automatic renewals, agreements, orders and payments. Zero albums, 40 tags and 3 admins. Recheck immediately before any transition.

## Commands and outcomes

```powershell
.\gradlew.bat --offline -Pb2Test=true bootJar test --tests "*B2TestReleaseTest" --tests "*B2BillingNoticeTest" --tests "*SalesCandidateJourneyIntegrationTest" --tests "*SalesPublicationBoundaryIntegrationTest" --tests "*SignupPolicyBindingIntegrationTest" --tests "*AuthenticatedBillingRelayTest" --tests "*EmailServiceTest" --tests "*DownloadServiceTest" --tests "*LicenseServiceTest" --tests "*ListeningPilotWorkflowIntegrationTest" --tests "*TossBillingProviderTest" --tests "*SubscriptionSchedulerTest" --tests "*AcceptanceStartupGuardTest" --console=plain
python -B scripts/validation/feature-trial/test_billing_relay.py --b2-journey
Get-FileHash build/libs/*-b2-test.jar
```

- Final 13 suites 125 passed, 0 failed, 0 skipped. Separate 4 suites 32 passed, 0 failed, 0 skipped. One committed cancellation reached the authenticated loopback relay, disclaimer check, dry Java validator and synthetic acceptance once despite two dispatch attempts. No SENS submission. Local receipts under `build/WI-20261212-ATS-002/` include `final-recheck.json`, `dry-final.json` and `dry-final.log`.
- Classified archive `build/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar`, 70,551,039 bytes, SHA-256 `05bc1c88c5c5d9ed39d0ab4f58c424a3eaa006f62606ec373e2be3225b0a77c8`. ZIP contents checked inside the build.
- Local `python -I -B build/WI-20261212-ATS-002/smoke.py` and `new-packaged-smoke.jsonl` exercise the exact Boot PropertiesLauncher with only H2 2.4.240 added via loader.path, disposable work directory, empty in-memory MySQL-mode database, loopback random web port, fixture policies and synthetic TEST settings. A higher-priority LIVE-shaped secret override failed startup with the expected guard. Synthetic TEST started. Both probes stopped. No actual credentials or traffic.
- Earlier failures retained: unsupported AssertJ method corrected, misplaced marker in META-INF detected by archive check and moved to classpath root. An earlier general test selector skipped the opt-in relay journey until a dry server was provided. The Java forwarding shim left a local synthetic process holding the temp directory on the first smoke probe. The exact owned process was stopped and the final probes use the direct JDK executable. The earlier archive digest was superseded.

## Risks and rollback

A cutover still requires the retained-data DDL rehearsal, fresh safety copy, proxy and approved policy review, cohort inventory, test merchant match, relay recipient policy and quotas, account-mail receipt checks, and comparison of protected catalog paths. The TEST audience should understand there is no paid license. No automated reset is implemented or authorized. Preserve admin changes in the primary catalog and prevent TEST membership, handles, licenses, historical notices and scheduled renewals entering LIVE. Reverting the local candidate means withholding the classified jar and restoring only these scoped changes. No remote rollback was required. Follow-on WI-004 and WI-006 address integrated readiness and schema rehearsal.
