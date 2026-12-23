# Evidence Pack WI-20261223-ATS-059

## Summary and scope

REQ-20261223-ATS-009 · se · 2026-12-23 · local Windows · main bf35a9a6 with concurrent worktree edits. Check #23–24 for policy campaigns and preserve both sales rehearsal write holds.

## Reference documents

[Injected packet](WI-20261223-ATS-059-handoff.md) lists Tier 0 core, development, documentation and glossary standards, Tier 1 security, quality and architecture, Tier 2 frontend guidance and checkpoint pointers. [WI057](../user/WI-20261223-ATS-057-summary.md) defines #24. [WI048](WI-20261223-ATS-048-evidence-pack.md) and [WI054](WI-20261223-ATS-054-evidence-pack.md) supply the local harness pattern and isolation rules.

## Evidence pointers

- [CampaignService](../../src/main/java/com/atstudio/atstudio/service/campaign/CampaignService.java#L31) uses SalesDomain archive detection alongside the B2 marker. Create and publish check kind, including previously saved drafts. Existing checks in audience selection, claim and delivery inherit the same restriction. [CampaignAudience](../../src/main/java/com/atstudio/atstudio/service/campaign/CampaignAudience.java#L107) excludes blocked ads before both queue limits.
- [MailCampaignsPage](../../frontend/src/pages/admin/MailCampaignsPage.tsx#L165) hides advertising actions, including old drafts. Both sales modes continue to prohibit all campaign writes. No changes to the routes, schedule, provider or marketing preferences.
- [B2TrialCampaignTest](../../src/test/java/com/atstudio/atstudio/service/campaign/B2TrialCampaignTest.java#L74) exercises mocked B2 and sales marker decisions separately. [MailCampaignWorkflow](../../frontend/src/pages/admin/MailCampaignWorkflow.test.tsx#L59) checks both sales modes with API doubles. Classification relies on declared kind. A reviewer still has to check free text for promotional content.
- [Opt-in fixture](../../scripts/validation/held-notice/fixture.gradle), [HTTP and DB](../../scripts/validation/held-notice/HeldNoticeTest.java), [ordinary Chrome](../../scripts/validation/held-notice/screens.cjs) use temporary H2, loopback 19559 and a random server port. Sender, billing and mail transports are mocked.

## Commands and outputs

From frontend run `npm.cmd test -- src/pages/admin/MailCampaignWorkflow.test.tsx` (16 passed) and `.\node_modules\.bin\prettier.cmd --check src/pages/admin/MailCampaign*.tsx` (initial spacing warnings corrected, both passed). From project root run this PowerShell after closing other trials using the same output directory.

```powershell
$env:PLAYWRIGHT_MODULE = (Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
$m = [Threading.Mutex]::new($false, 'Local\ATStudioHeldBrowser')
$m.WaitOne()
try {
New-Item -ItemType Directory -Force build/wi059 | Out-Null
.\gradlew.bat --offline --max-workers=1 --console=plain -I scripts/validation/held-notice/fixture.gradle test *> build/wi059/trial.log
Get-Content build/wi059/trial.log -Tail 25
} finally { $m.ReleaseMutex() }
```

## Tests and DoD

Gradle succeeded in 73 seconds. Initial XML retained under `build/wi059/initial-xml` records 13 passed, zero skipped or failed (B2TrialCampaignTest 4, MailCampaignIntegrationTest 8, HeldNoticeTest 1). The campaign integration tests cover deferred cohort selection, expired and unrelated recipients, ambiguous delivery and adverse terms. The ordinary Chrome 159.0.8154.108 trial recorded TERMS_DRAFT, TERMS_SENT, PRIVACY_DRAFT and PRIVACY_SENT in `build/wi059/trial.log`. Each same-day campaign produced HTTP 201 then 200, one matching public notice viewed via its link and one verified non-admin recipient. A second service publication returned the same notice. Two manual dispatch passes per campaign produced one simulated acceptance per kind, with the expected member, subject, revised text and notice link. No external transport calls. The sales trial API hold is tracked separately by WI061.

After preserving the original B2 denial wording, repeated the same Gradle command with `--tests '*B2TrialCampaignTest'` and log `build/wi059/guard.log`. Four regression cases passed in the focused run (XML in `build/wi059/test-results/test`). No browser rerun after that wording-only change.

## Risks and rollback

No real delivery, inbox, scheduled worker timing, external payment, deployed archive or production database was tested. A future launch requires independently approved routes, delivery configuration, operator review and actual receipt evidence. Roll back only the changes listed above and remove the new held-notice fixture. No schema or persistent data migration.

Next dependency is WI-20261223-ATS-061 after 058 and 060.
