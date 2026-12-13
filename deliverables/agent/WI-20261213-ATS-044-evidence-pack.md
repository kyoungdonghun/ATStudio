---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: se
category: evidence-pack
status: stable
related_wi: WI-20261213-ATS-044
dependencies:
  - path: WI-20261213-ATS-044-handoff.md
    reason: B2 input and marketing scope
  - path: ../user/REQ-20261213-ATS-006.md
    reason: B2 TEST cutover scope
---

# WI-20261213-ATS-044 B2 contact and marketing restrictions

[Handoff and addendum](WI-20261213-ATS-044-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-044-summary.md)

## Scope and acceptance

SE, 2026-12-13 KST. Local Windows build and test only. Starting main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with unrelated changes already present. No outgoing email, real user data, server action, prior artifact mutation or Git write.

- [x] No new optional company number persists through registration, profile update or completion for B2. A valid supplied number is ignored in B2, so an older form can still update mandatory fields. Bean validation of invalid syntax is unchanged. Existing numbers are preserved by the null-handling update methods in User.java:75–80 and 113–120. The erasure path remains unchanged.
- [x] In B2, deny creation and publication of MARKETING campaigns, including a call against a stored draft. Scheduled snapshot and delivery queries omit advertising before the 32-row limit. An already selected, pending or claimed row is also checked before snapshot, claim and send. Existing rows are preserved. Member preference storage and unsubscribe behavior are unchanged.
- [x] Verified ordinary service flows, non-advertising mail, the B2 membership gate, the new release class delta and the WI040 data rehearsal.

## Reference documents

The [handoff](WI-20261213-ATS-044-handoff.md) supplies the complete injection under `.claude/config/context-injection-rules.json`, se, Tier 0 and 1.

| Tier | Inputs and purpose |
|---|---|
| 0 | docs/standards/core-principles.md, documentation-standards.md, development-standards.md and glossary.md for scope, Java conventions and reporting |
| 1 | docs/policies/security-policy.md, quality-gates.md and access-control-policy.md for boundary checks, tests and access |
| 2 | AGENTS.md, docs/index.md, ADR-20261212-001, REQ003–006, WI029, WI032, WI033, WI038 and the registration finding assigned from WI039. Additional WI040 for the release cross-check. No frontend edits. |

## Changed paths

Paths relative to `src/main/java/com/atstudio/atstudio/service`. All use the existing packaged B2 marker. No DTO, entity, schema or startup flag changes.

- `UserService.java:110,173,284,474` supplies null at all three optional writes. User and admin views return only existing values. `TestUserBootstrapRunner` seeds synthetic business contact data only with an explicit bootstrap flag. The B2 configuration disables that flag, and `AcceptanceStartupGuard.java:47–66` forbids it in production and without an explicit non-production profile. No change to developer fixtures.
- `campaign/CampaignService.java:30–38,59,93,115` central restriction, HTTP 403 and no audience fixation.
- `campaign/CampaignAudience.java:62,108,116` excludes ads from selections and both scans, without changing preference reads.
- `campaign/CampaignDelivery.java:43,67` rechecks at both durable boundaries before member lookup or mail I/O.
- Corresponding tests under `src/test/java/com/atstudio/atstudio/service` in `UserServiceTest.java:89` and `campaign/B2TrialCampaignTest.java:53–106`. Before copies and source hashes are in the private local WI directory.

## Local validation

All paths below are relative to `build/WI-20261213-ATS-044/` unless explicitly qualified. From the repository root run `./gradlew.bat -I build/WI-20261213-ATS-044/check.gradle -Pb2Test=true --offline --max-workers=2 --no-daemon --console plain test bootJar`. The init script redirects build and working directories to this WI's reg directory and includes only the five suites below. The JUnit invocation uses compiled classes with the B2 marker mocked for both modes. No provider connection. first.log reports 57 s, successful. XML in reg/test-results/test.

| Suite | Pass | Fail, error, skip |
|---|---:|---:|
| UserServiceTest | 78 | 0 |
| B2TrialCampaignTest | 3 | 0 |
| MailCampaignIntegrationTest | 8 | 0 |
| TestUserBootstrapRunnerTest | 3 | 0 |
| AcceptanceStartupGuardTest | 14 | 0 |
| Total | 106 | 0 |

Comparison in jar-delta.log. `reg/libs/ATStudio-0.0.1-SNAPSHOT-b2-test.jar` has 70,622,940 bytes and SHA-256 `39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876`. Compared with WI029 `bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2`, both have 960 regular files, no additions, no deletions and seven changed classes. The four outer classes above have behavior changes. For CampaignService Draft, View and RecipientAudit, `javap -p -v` matched after dropping file timestamps, checksums and normalizing line numbers (records.log). The TEST marker is present. No FixedTrack221 class.

From the root run `python -I -S -B build/WI-20261213-ATS-044/bridge-recheck.py` within the pilot window. The script pins the [WI040](WI-20261213-ATS-040-evidence-pack.md) checker and substitutes only the release path, exact reviewed new JAR hash and temporary directory in memory. bridge-recheck.log ended in PASS CLEANUP, exit 0. Extracted WI044 classes, synthetic MySQL loopback, 73 source rows, 43 to 52 tables, 30 pending seats, admin and exclusion checks, UTC and Asia/Seoul, no claim replay, usage mismatch and simulated commit abort all passed.

## Risks and rollback

No operational change. Retain both archives and the separate manifests. To discard this revision, use the six private before copies only after confirming the affected paths have no later changes. Do not revert unrelated work. Keep earlier field pins intact and regenerate a matched release, deployment inputs and backup/restore checks before any deployment. The advertising restriction covers typed campaign flows, not a classifier for mislabeled content or an external sender bypassing the application. Verify the SMTP relay separately. B2 flags and actual server behavior require independent WI046 review and MA field decisions.
