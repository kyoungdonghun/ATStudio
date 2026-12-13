# Evidence Pack for WI-20261212-ATS-011

Local candidate on 2026-12-12 KST. The SE controlled the admission, consent, authenticated session and original grant checks. The review follow-up below also covers changes to [WI012](WI-20261212-ATS-012-handoff.md). Baseline `main` at `0d2299e` with shared uncommitted work. No Git writes.

## Scope and references

- [x] Marker-only enrollment, required version and age checks, idempotent acceptance, optional marketing, limited pre-acceptance session, original grant and stale identity guards.
- [x] Synthetic accounts and disposable databases only. No external account lookup, mail, payment, provider cleanup, migration, deployment, changes to track 221 or use of the protected review bundle.
- [ ] Production cutover, signed issuance inventory, live policy versions, independent restore authority and provider decisions remain outside this work.

The [approved request](../user/REQ-20261212-ATS-002.md), [handoff](WI-20261212-ATS-011-handoff.md) and [WI010 matrix](WI-20261212-ATS-010-evidence-pack.md) define scope. The SE role follows `.claude/config/context-injection-rules.json`. Tier 0 includes core principles, development and documentation standards and glossary. Tier 1 includes security policy and quality gates. Tier 2 includes the current index, WI004 and WI008 checks, the November grant record, schema and API source. The [decision record](../../docs/adr/ADR-20261212-001-b2-trial-membership.md) describes identity recovery and rollback.

## Evidence pointers

Java paths are relative to `src/main/java/com/atstudio/atstudio`.

| Area | Implementation and verified limits |
| --- | --- |
| Provenance | `service/B2PilotEnrollment.java`, `service/B2TrialService.java`, `src/main/resources/schema.sql` and `scripts/database/manual-wi20261212-011-b2-trial.sql`. Reconcile 30 distinct issued identities to 30 current nonrenewing grant records in one transaction. An independent operator must supply both inputs. No automatic roster discovery or public enrollment action. |
| Consent | `controller/UserController.java`, `dto/user/{RegisterRequest,TrialConsentRequest,UserResponse}.java`, `service/UserService.java`, `service/EmailService.java`, `common/exception/BUSINESS_ERROR.java`, `scripts/deployment/b2_nginx.py`. The POST under `/api/users/me/trial-consent` checks declarations, required hashes and optional marketing. `accepted_at` records successful self-declaration, with no date of birth or identity verification. Required fields must be JSON booleans. |
| Access | `security/JwtAuthenticationFilter.java`, `security/JwtTokenProvider.java`, `service/auth/AuthService.java`. B2 token purposes and trial identity digests bind access and refresh. Legacy signed credentials are restricted to the admitted pilot and protected admins. Closing, paused or excluded users cannot obtain trial privileges. Pending members can inspect their profile, reconfirm, withdraw and log out. Public listening works anonymously. |
| Original grant | `service/{DownloadService,UserSubscriptionService,UtilService,BillingAgreementApplicationService,BillingAgreementPrepareTransactionService}.java`. Original expiry and KST quota apply to both downloads. Existing subscriptions cannot be replaced during the grant. Expiry permits a new explicit application without restoring rights. |
| Local fixtures | `service/{B2TrialConsentIntegrationTest,SignupPolicyBindingIntegrationTest,EmailServiceTest}.java` and `security/SalesBrowserFixtureTest.java` under the matching test source root. Synthetic mail, storage and provider doubles only. Browser evidence is separate. |

## WI012 and WI015 review follow-up

- `B2TrialWorkGate`, `B2TrialExclusions`, `B2TrialErasureService` and `B2TrialErasureMysqlFixture` reject a pre-enrollment restore with a sealed batch. Failed commits hold access. File cleanup still pending cannot count as complete even after concurrent account removal. An unresolved restored key cannot trigger another provider request through a second close.
- `B2TrialRecords` distinguishes a local deterministic checkout descriptor with no provider attempt from a hold. The MySQL fixture exercises a pure preparation, contradictory descriptor, attempt marker, transaction marker, separate completed order sharing an agreement, restored key and pending provider outcome. No unknown outcome triggers another charge or automatic reconciliation.
- `B2TrialExports`, `WhitelistChannelService`, `AdminWhitelistChannelService` and `AdminWhitelistChannelController` remove export items under channel ownership before immediate deletion, preserve other items, retire a changed keyword scope and gate batch retrieval to its administrator. New B2 notes and search text are not persisted. A keyed lookup expires when the process restarts. Detached legacy snapshots without trustworthy ownership remain a review hold.

## Commands and results

The isolated Gradle init file contains `allprojects { layout.buildDirectory = file('build/WI-20261212-ATS-011/out') }`. All caches and build outputs for WI011 are under `build/WI-20261212-ATS-011`. The independent WI012 script uses its own isolated directory.

1. `python -I -B -m unittest discover -s scripts/deployment -p test_b2_nginx.py` passed 8 static tests. No active proxy changes.
2. `python -I -B scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py` passed all four disposable MySQL stages and disposed the temporary workspace. The first run verified withdrawal, replay, mixed data and closure. A second run included the offline restored-key hold and no second provider cleanup. The test uses a synthetic dump and local mock provider.
3. `python -I -B scripts/validation/synthetic-full-restore/rehearse_b2_consent.py` exercises the same admission test class against a fresh loopback MySQL with the full schema. The independent SQL check requires 30 pilot identities, one accepted, two licenses and no committed orders. The access, refresh and stale-ledger cases run in that test class.
4. `python -I -B scripts/validation/synthetic-full-restore/rehearse_b2_schema.py` replays the original 43-table schema through the prior 49-table stage and the new 52-table target. It compares generated and fresh definitions and preserves all 15 synthetic rows plus one new control row. Application startup uses a SELECT-only account.

Earlier failures are retained in the private build folder. H2 rejected the MySQL datetime declaration, corrected by using MySQL compatibility for the relevant fixture. A pre-existing mock relay test lacked the new trial gate and failed once. Supplying the mock eligibility check restored the intended relay refusal test. Scoped Spring test slices may omit trial beans only outside the marker, while B2 calls require them. No release was restarted.

### Regression selection

```powershell
.\gradlew.bat --offline -I build/WI-20261212-ATS-011/isolate.gradle --project-cache-dir build/WI-20261212-ATS-011/project-cache --max-workers=2 --console=plain -Pb2Test=true bootJar test --tests "*B2TrialConsentIntegrationTest" --tests "*JwtAuthenticationFilterTest" --tests "*EmailServiceTest" --tests "*UserServiceTest" --tests "*AuthServiceTest" --tests "*DownloadServiceTest" --tests "*UtilServiceTest" --tests "*UserSubscriptionServiceTest" --tests "*BillingAgreementApplicationServiceTest" --tests "*SignupPolicyBindingIntegrationTest" --tests "*B2TestReleaseTest" --tests "*SecurityFilterChainTest" --tests "*SalesCandidateJourneyIntegrationTest" --tests "*ListeningPilotWorkflowIntegrationTest" --tests "*JwtTokenProviderTest" --tests "*WhitelistChannelServiceTest" --tests "*WhitelistChannelControllerTest" --tests "*WhitelistExportBatchRepositoryTest"
```

The broader run passed 322 tests with zero failures, skips or errors. It covered prior pilot and sales workflows, JWT and refresh, signup, mail, subscriptions, downloads, channel CRUD and CSV scopes, before the last replay pause guard and later independent-payment test. The separate MySQL test passed all three scenarios after those additions. The final scenario models the last KST minute and following midnight at the date boundary. It manually supplies an independent synthetic order and associated payment in a rolled-back transaction. Updating only the subscription status or adding only an order did not authorize a download. No actual TEST gateway was called.

### Final candidate

```powershell
.\gradlew.bat --offline -I build/WI-20261212-ATS-011/isolate.gradle --project-cache-dir build/WI-20261212-ATS-011/project-cache --max-workers=2 --console=plain -Pb2Test=true bootJar test --tests "*B2TrialConsentIntegrationTest" --tests "*B2TrialErasureGuardTest" --tests "*B2TrialWorkerTest"
```

At 18:01 KST, 14 tests passed (consent 3, erasure guard 5, worker 6). These include repeated checks from the prior runs. No aggregate count is implied. The fresh B2 classifier JAR SHA-256 was `ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75`. The schema comparison and SELECT-only startup on that artifact passed. The resulting 52-table DDL digest was `63e11a17d8ff2c4151f636dd97dcd92c22f18057e8e69ed0258117234ea9a390`. Temporary MySQL workspaces were removed. The reviewed JAR is local and supersedes the earlier local 49-table build for this scope only.

## Limits and rollback

Local HTTP tests use an in-process marker and test doubles. Whole-browser and scheduling checks are separate WIs. They do not prove real-world identity provenance, production billing, credential disposal on a provider or erasure of downloaded files. The migration is additive and unexecuted outside disposable tests. Keep all prior work and original evidence. Discard only these temporary fixtures. After real admission, stop external work and preserve the external authority before any recovery. A pre-admission backup with a later enrollment event must stay isolated.
