# WI-20261212-ATS-015 · Independent review of B2 consent and erasure

2026-12-12 KST · CR with privacy and reliability review · local Windows working tree on main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81. [Request](../user/REQ-20261212-ATS-002.md) · [Handoff](WI-20261212-ATS-015-handoff.md) · [Summary](../user/WI-20261212-ATS-015-summary.md).

## Scope and reference documents

- [x] Reviewed the working copy and tests directly against the seven [WI010 cases](WI-20261212-ATS-010-evidence-pack.md). Reported defects to the MA and implementation owners and inspected their corrections.
- [x] Checked authenticated, anonymous, admin and non-member behavior, original grant expiry, registration, session reuse, account and file removal, restore authority, scheduled work and payment ambiguity.
- [x] Kept code changes with WI011, WI012, WI013 and WI017. This WI owns only the two review documents and ignored local test outputs under `build/WI-20261212-ATS-015/`.

| Tier | Injected pointers from the handoff | Use |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md | Review scope and evidence requirements |
| 1 | docs/policies/security-policy.md, quality-gates.md | Identity, file, billing, consent and validation boundaries |
| 2 | docs/index.md, REQ-20261212-ATS-001/002, WI004, WI008, WI010, WI011/012/013/017, .agents/skills/react-best-practices/AGENTS.md, schema.sql and the active application and test trees | Existing releases, current owner decisions and acceptance cases |

Role cr under `.claude/config/context-injection-rules.json`. The current approved decision in REQ-002 governs the candidate. Historical B1 evidence does not identify the current eligible roster.

## Reported findings and corrected paths

Java paths below are relative to `src/main/java/com/atstudio/atstudio`. The historical defects describe the initial working copy. Implementation owners applied the changes.

| Priority | Reproduction and consequence | Corrected evidence |
|---|---|---|
| High | Restore a database from before signup and reuse a numeric ID. An unexpired access token previously depended on that ID alone. | `security/JwtTokenProvider.java:44–74,130–145`, `security/JwtAuthenticationFilter.java:78–110`, `service/B2TrialService.java:82–103`, `service/auth/AuthService.java:48–68,104–135`. B2 uses distinct token purposes plus a digest derived from the enrollment key. Login and refresh check eligibility. Refresh also checks the stored digest. Only a reconciled pilot identity or existing administrator accepts a legacy session in B2. `B2TrialConsentIntegrationTest.reusedIdCannotInheritLegacyOrPreviousTrialTokens` changes the enrollment key while retaining the numeric ID. |
| High | Restore the migrated database from before pilot enrollment after one pilot has withdrawn. A blank roster previously allowed the original 30 to receive new enrollment keys. | `service/B2PilotEnrollment.java:41–95`, `B2TrialExclusions.java:48–104`, `B2TrialErasureService.java:115–131`. The first pilot batch is sealed into independent history. Replay rejects the pre-enrollment database. Explicit roster and grant verification still precede enrollment. |
| High | Leave a prepared checkout before confirmation, optionally complete another checkout on the same agreement, then withdraw. IN_PROGRESS previously caused a permanent hold even when there was no provider attempt. | `service/BillingAgreementPrepareTransactionService.java:195–199`, `entity/PaymentOrder.java:160–191`, `service/B2TrialRecords.java:134–186`. Only the known local preparation descriptor with no attempt evidence qualifies. A separate completed charge must belong to the same owner and agreement. Inconsistent evidence and unresolved provider orders remain held. |
| High | Restore an earlier active agreement after a successful withdrawal. Incomplete replay followed by close could submit key cleanup again. A concurrent second withdrawal could also report success before queued files were gone. | `service/B2TrialErasureService.java:52–78,91–133,145–177`, `B2TrialWorkGate.java:123–139`. The paused gate rejects preview and close. Initial close excludes prior withdrawal keys from provider cleanup. A missing account plus a pending file queue yields a pending result. `B2TrialErasureMysqlFixture.java` exercises restoration with a retained key and a deferred file. |
| High | Export a draft channel, delete the channel, then withdraw. The nullable channel FK detached a snapshot and prevented account erasure. Search terms and notes could outlive the channel. | `service/WhitelistChannelService.java:178–188`, `B2TrialExports.java:13–54`, `AdminWhitelistChannelService.java:184–194,239–263`. Remove only attributed items before channel deletion, retain other members of mixed batches and check the exporting admin. New B2 batches omit notes and keep process-keyed search digests. `B2TrialConsentIntegrationTest.exerciseChannelDeletion` covers mixed, single-owner and empty exports. Old detached snapshots still require review. |
| High | Replace account A in a second tab before A's 401 response or while its refresh is in flight. A mutation could be replayed under B. | `frontend/src/api/client.ts:40–72,124–153,176–249`, `frontend/src/store/authStore.ts:51–104,151–197`. Both token values and session generation must still match. Partial storage failures discard only matching writes. `TrialSessionBoundary.test.tsx` covers replacement, failed refresh and parallel requests. |
| Medium | A failed cleanup could requeue a notice after admission stopped. A queue of unrelated ordinary users could be suppressed or block B2 notices. | `service/PaymentReconciliationIncidentService.java:364–378`, `service/mail/BillingMailOutbox.java:65–92`, `service/campaign/CampaignAudience.java:105–112`, `service/B2TrialWorker.java`. Checks cover the owner before notification and filter queued member work before pagination. Operator events have a separate audience. |
| Medium | B2 withdrawal on a browser previously used for B1 could leave local pilot credentials. | `frontend/src/pages/auth/TrialWithdrawal.tsx:23–51` and `frontend/src/store/pilotSession.ts` remove matching USER records on completed and pending withdrawal. Other users and admins remain. |

The remaining source checks cover the legacy grant at original KST expiry, version and age checks, opt-in and revocation, ordinary admin paths, shared catalog references, reset and verification token deletion and rejection of non-B2 erasure. See `service/B2TrialService.java`, `DownloadService.java`, `UserService.java`, `B2TrialFiles.java`, `B2TrialRecords.java`, `src/main/resources/schema.sql` and `scripts/database/manual-wi20261212-011-b2-trial.sql`. Billing confirmation checks order ownership, agreement, customer key and amount before an attempt in `service/PaymentCommandTransactionService.java:180–240`.

## Independent tests

Run from the project root. The isolated Gradle init file sets only the output directory. The marker is packaged into the B2 executable archive. Unit and Spring tests simulate marker state using test doubles. H2 uses generated records and no external fixture variable.

```powershell
$base='build/WI-20261212-ATS-015'
New-Item -ItemType Directory -Force -Path $base | Out-Null
Set-Content -Encoding ascii -Path "$base/isolated.gradle" -Value "allprojects { layout.buildDirectory = file('build/WI-20261212-ATS-015/out') }"
.\gradlew.bat --offline --project-cache-dir "$base/cache" -I "$base/isolated.gradle" --max-workers=1 -Pb2Test=true test --tests '*B2Trial*Test' --tests '*JwtTokenProviderTest' --tests '*JwtAuthenticationFilterTest' --tests '*SignupPolicyBindingIntegrationTest' --tests '*WhitelistChannelServiceTest'
python -B scripts/deployment/test_b2_nginx.py -v
Push-Location frontend
.\node_modules\.bin\vitest.cmd run --no-cache --maxWorkers=1 src/router/TrialSessionBoundary.test.tsx src/api/client.test.ts src/store/authStore.test.ts
Pop-Location
```

- Gradle and JUnit passed 33 initial tests and 82 on expansion with whitelist suites. A final 82-case repeat after the replay protections passed with zero failures, errors or skips in 15 XML suites. The larger run includes the smaller set. See `focused.log`, `final-focused.log`, `review-final.log` and `out/test-results/test/` under the output directory above.
- Vitest passed 19 initial cases and 88 across three suites after the storage corrections, recorded in `fe.log` and `fe-final.log`. These are component and adapter tests.
- All eight offline nginx contract tests passed, including the POST-only consent endpoint, public routing, bounded media methods and receipt mappings. See `nginx.log`.
- The original SQL predicate classified an unclaimed IN_PROGRESS descriptor as held. Extracting the revised first predicate of `B2TrialRecords.paymentUncertain` and adapting only MySQL BINARY casts to SQLite BLOB casts passed 16 in-memory cases. These cover the preparation descriptor, all three provider states, attempt indicators, missing owner links, a second completed order and a conflicting owner. See the local probe `payment-predicate.py` and `payment-predicate.log`. This probe checks boolean logic only.
- Separately inspected WI011 and WI012 owner results at 18:00 KST. `build/WI-20261212-ATS-011/mysql4.log` reports three loopback MySQL cases, 30 pilots, one acceptance, two licenses and no remaining orders. `erasure2.log` in the same directory reports successful prepare, withdraw, restore, close and fixture disposal. The corresponding fixture includes a paused replay with a retained key, a blocked close and zero provider calls. [WI017](WI-20261212-ATS-017-evidence-pack.md) reports the separate 94-case worker run. These reports are not added to WI015 test totals.

## Limits and release conditions

This is a local review. Before selling, verify the latest independent ledger head and terminal closure against the approved original roster. Require complete replay in isolation, zero residual trial members, zero queued trial files and no unresolved ownership, payment, storage or notice work. Reconcile copies and restore exclusions independently. An ordinary sales build cannot detect a still-live B2 password account just from the token purpose. Opening the ordinary application on an unreconciled database would undermine fresh registration. Verify the protected admin, unrelated users and paid rights, catalog, hashes and evidence links before any reopening.

An unresolved provider or file outcome is incomplete erasure. A disabled record may still contain data. No retention exception, period or production cleanup is approved here. The exclusion ledger is private and needs an independently protected current copy. Database and ledger rollback together cannot be detected from these two artifacts alone. B2 keyword recovery is scoped to the current process, so search history cannot be reconstructed by keyword after restart. Other devices, copied files, external recipients, vendor systems and historical logs remain outside this test.

No live access, real provider or mail, production restore, deployment, Git write, full regression suite or multi-node concurrency trial occurred in WI015. For rollback, withdraw this candidate and keep the previous verified release paired with its own data and restore controls. Never roll back durable exclusions. Supersede only these two review files if this review changes.
