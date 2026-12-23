# Evidence Pack for WI-20261219-ATS-042

## Summary

Independent review of WI039 for REQ-20261219-ATS-015 on Windows, 2026-12-19 KST. The local branch was main at 207627434fa350a8908f9d4eb02d1115a9ce9496 with unrelated work and concurrent WI040 and WI041 changes.

## Scope and DoD check

- [x] Check initial, renewal, delayed approval, paid and zero-price upgrade periods, expiry, holds and duplicate charge separation. Preserve the selected paid day boundary and block the gap through late approval. D+3 is a retry limit.
- [x] Enforce paid limits and stop new use during a refund hold. Preserve private historical evidence, registration removal and existing immutable export recovery.
- [x] Verify authorization, the original order link and partial correction boundaries. Keep the original paid end alongside the adjusted end and revocation.
- [x] Run isolated synthetic regression tests. No downstream WI is listed in the handoff.

## Reference documents

The [handoff](WI-20261219-ATS-042-handoff.md) assigned cr for review with tiers 0 and 1 under `.claude/config/context-injection-rules.json` lines 63 and 233–238.

| Tier | Inputs and purpose |
|---|---|
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` for scope, Java, reporting and domain terms |
| 1 | `docs/policies/{security-policy,quality-gates}.md` and `docs/index.md` for private evidence, safe export and current decision entry |
| 2 | [Approved review](../user/REQ-20261219-ATS-015.md), [WI030](WI-20261219-ATS-030-evidence-pack.md), [WI037](WI-20261219-ATS-037-evidence-pack.md), [WI038](WI-20261219-ATS-038-evidence-pack.md), [WI039](WI-20261219-ATS-039-evidence-pack.md), `docs/design/payment-refund-receipt-settlement-policy.md` and the candidate, shared and test sources for current behavior. The later user decision excludes post-term grace. |

## Evidence pointers

Paths below use `src/{main,salesCandidate,salesCandidateTest}/java/com/atstudio/atstudio/service/`.

| Defect and reproduction | Change and coverage |
|---|---|
| A subscription could still appear active during a refund hold. Playlist access, member registration or edits, administrator registration or new export, and remaining daily downloads relied on mutable plan or status checks. | `LicenseEvidence.java`, `SalesLicenseEvidence.java:38–101`, `PlaylistService.java:309–331`, `PilotAccess.java:63–71`, `WhitelistChannelService.java:107,145–157`, `AdminWhitelistChannelService.java:137,189–198,317–340` and `UtilService.java:125–147`. Read without write locks for display. Lock before mutations. Use Seoul dates and the original quote or WI040 order terms. WI041 supplies the common refund hold and requires the linked correction decision for release. Tests at `SalesLicenseEvidenceTest.java:521–573` cover three hold states, allowed removals, intake, plan limits and normal use. |
| An individual identity could inherit business terms via the same user ID. A first license issued after partial shortening used the adjusted end as its original paid end. | `SalesLicenseEvidence.java:76–101,151` validates the identity class and frozen terms and records the payment snapshot end. The effective end remains separate. Tests at lines 419 and 445. Existing historical license lookup stays independent of active service. |
| A delayed renewal could be shortened to an end before access began. Non-admin actors could pass direct service checks. | `SalesPeriodGrant.java:98–191` validates the actual grant start, order, refund, correction and account links. `AdminPaymentEntitlementCorrectionService.java:141,189,228,403–411` requires an active admin for candidate request, approval and execution. Tests at lines 431, 451 and 458. This was a service-layer finding. Admin HTTP writes remained closed. |
| Previous duplicate coverage changed the reason on the legitimate paid order. | `SalesLicenseEvidenceTest.java:600` now checks that this cannot revoke rights or lift a hold. A separate duplicate charge does not suspend the legitimate purchase. Other coverage at lines 332–417 and 585 covers replacement, recovery, rollback and historical isolation. |

The shared `DownloadService` and `LicenseService` already separate private history and file issuance. Their calls were reviewed and tested without changing those services. Default playlist seeding during initial purchase stays outside the member access check. No marker, delivery switch or operational schema changed in this WI.

## Commands and tests

Recreate the isolated test output and Gradle project cache with a new scratch directory for each review.

```powershell
$run = 'ATS-WI042-' + [guid]::NewGuid().ToString('N')
$root = Join-Path $env:TEMP $run
New-Item -ItemType Directory -Path $root -ErrorAction Stop
$init = Join-Path $root 'isolate.gradle'
$cache = Join-Path $root 'project-cache'
Set-Content -Encoding utf8 $init "allprojects { layout.buildDirectory.set(new File(System.getProperty('java.io.tmpdir'),'$run/out')) }"
.\gradlew.bat --offline -PsalesCandidate=true --no-configuration-cache --project-cache-dir $cache -I $init --max-workers=2 --console=plain test --tests "*SalesLicenseEvidenceTest" --tests "*AdminPaymentEntitlementCorrectionServiceTest" --tests "*DownloadServiceTest" --tests "*LicenseServiceTest" --tests "*PlaylistServiceTest" --tests "*WhitelistChannelServiceTest" --tests "*UtilServiceTest" --tests "*B2TrialConsentIntegrationTest"
```

- The first build stopped in `SalesRefundPolicy` while the WI041 verification constructor was changing. After that change landed, a 30-case run reproduced the delayed correction and non-admin execution failures. Four additional fixture errors came from H2 90098 evaluating an IN check after the schema connection closed. The fixture now keeps one connection per test and destroys it after each case. WI040 also refined the constraint.
- The 30-case rerun passed. The expanded run finished at 23:00:00 KST with 171 passed and zero failed, errored or skipped. The JUnit XML under `%TEMP%/ATS-WI042-20261219-i31amq/out/test-results/test` was read directly. Totals include 35 candidate evidence, 18 admin correction, 16 admin whitelist, 33 member whitelist, 29 playlist, 16 utility, 11 download, 7 license and 6 B2 consent cases. Do not add overlapping runs to these totals.
- Scope-limited `git diff --check` on the changed tracked services produced only line-ending notices. No Git writes.

## Separate MA observation

The MA reported a temporary MySQL 8.0.45 synthetic fixture. At 22:53:56 KST the pre-fix candidate allowed a second channel request and playlist creation during PROCESSING and still returned an unlimited quota. At 22:56:53 the intermediate guarded JAR and 62-table fixture allowed all three before the hold and denied all three during it. MA also reported one concurrent refund creation, pending status, lookup-only recovery using a synthetic transaction and one correction after two executions with preserved proof. This was an intermediate JAR and temporary harness. It does not verify the full final worktree.

## Risks and rollback

The focused run uses synthetic H2 MySQL mode, mocked repositories for service boundaries and a B2 consent fixture. No live B2 runtime, sales release, external registration, real charge, provider response, file receipt, backup, UI or mail verification. Existing immutable exports and previously registered external channels remain subject to operator handling. Mixed upgrade refund allocation stays on hold. Undo only WI042 hunks in coordination with WI040 and WI041 and discard the isolated scratch output if no longer needed. Preserve the unrelated worktree, prior evidence and all ledgers.
