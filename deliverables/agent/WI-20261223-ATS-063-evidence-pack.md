---
version: 1.0
last_updated: 2026-12-23
project: PRJ-ATS-001
owner: qa-integ
category: evidence-pack
status: stable
dependencies:
  - path: WI-20261223-ATS-063-handoff.md
    reason: Approved scope and injected evidence
  - path: ../user/REQ-20261223-ATS-010.md
    reason: Independent review of first-sale workflows
---

# Evidence Pack WI-20261223-ATS-063

## Summary and scope

Independent local integration review of #24, policy publication and individual notices. qa-integ on 2026-12-23 KST, Windows, branch `main`, HEAD `bf35a9a66899a2ac6bb9c134e3c814c7697a4565` plus concurrent uncommitted work. Preserve the earlier [WI059 results](WI-20261223-ATS-059-evidence-pack.md), including the 13 original checks in `build/wi059/initial-xml` and four focused checks in `build/wi059/test-results/test`.

## Reference documents

[WI063 handoff](WI-20261223-ATS-063-handoff.md) and `.claude/config/context-injection-rules.json` for qa-integ, required tiers 0 and 1.

| Tier | Context | Use |
|---|---|---|
| 0 | `docs/standards/{core-principles,documentation-standards,development-standards,glossary}.md` | Scope, evidence and implementation |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Synthetic isolation and independent review |
| 2 | `docs/index.md` current entry, `docs/current-operations.md`, frontend standards and React guidance, REQ-20261220-ATS-031, REQ-20261223-ATS-009/010, WI057–061, `scripts/validation/sales_held_operations.psv` rows 23–24 | Sales holds, ordinary workflows, prior evidence |
| 2 | [Campaign behavior](../user/WI-20261203-ATS-002-summary.md) and [notice coverage](../user/WI-20261219-ATS-029-summary.md) | Fix the cohort when due and recheck eligibility before submission. Policy mail is independent of advertising opt-in. |

## Findings and changes

- [Campaign editor](../../frontend/src/pages/admin/MailCampaignsPage.tsx#L268) and [regression cases](../../frontend/src/pages/admin/MailCampaignWorkflow.test.tsx#L59). Both marketing → privacy and terms → marketing retained the previous title, revision and reason before the fix. Remount the editor on a change between advertising and policy, clear the prior review and warn about discarded text and dates. Block switching during the request. An operator must still review the actual words. No content classifier was introduced.
- [Admin navigation](../../frontend/src/layouts/AdminLayout.tsx#L109) and [four mode checks](../../frontend/src/layouts/AdminLayout.test.tsx#L133). Both sales variants previously advertised marketing and [promised a future audience selection](../../frontend/src/pages/admin/MailCampaignsPage.tsx#L432) on a previously scheduled ad despite disabled dispatch. Display the policy menu and pause message, preserving historical audit records. Campaign writes remain disabled in both sales variants.
- [Integration tests](../../src/test/java/com/atstudio/atstudio/service/campaign/MailCampaignIntegrationTest.java#L188) add publication authorization, repeat claims and delivery, and scheduled plan/verification changes. No backend business logic, schema, scheduler, access controls or launch settings changed.
- [Marker fixture](../../scripts/validation/held-notice/HeldNoticeSalesMarker.java) uses [separate test classpaths](../../scripts/validation/held-notice/fixture.gradle) with the real resources included by `build.gradle` lines 174 and 241. [SalesDomain](../../src/main/java/com/atstudio/atstudio/config/SalesDomain.java) and [campaign guards](../../src/main/java/com/atstudio/atstudio/service/campaign/CampaignService.java#L31) run without static mocks here. [SalesCandidate](../../src/salesCandidate/java/com/atstudio/atstudio/config/SalesCandidate.java#L88) and [RestrictedSales](../../src/salesRelease/java/com/atstudio/atstudio/config/RestrictedSales.java#L195) require campaign dispatch off. Integrated, journey and pricing route files allow campaign GETs only.
- [Chrome](../../scripts/validation/held-notice/screens.cjs#L46) and [Spring H2](../../scripts/validation/held-notice/HeldNoticeTest.java#L102) exercise the ordinary app and real MIME construction. SMTP and authenticated relay are mocks. The separate delayed dispatch test advances the campaign to the due date by changing its synthetic H2 row.

## Commands and outputs

From the project root, use fresh output directories. Keep the same browser mutex for concurrent local work.

```powershell
$ErrorActionPreference = 'Stop'
$env:PLAYWRIGHT_MODULE = (Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
function Invoke-NoticeReview([string]$name,[string[]]$testArgs) {
    $dir = "build/wi063-$name"
    New-Item -ItemType Directory $dir | Out-Null
    $fixture = (Get-Content -Encoding utf8 -Raw scripts/validation/held-notice/fixture.gradle).Replace('build/wi059',$dir)
    [IO.File]::WriteAllText((Join-Path (Resolve-Path $dir) 'init.gradle'),$fixture)
    $mutex = [Threading.Mutex]::new($false,'Local\ATStudioHeldBrowser')
    $locked = $false
    try {
        $locked = $mutex.WaitOne()
        $ErrorActionPreference = 'Continue'
        .\gradlew.bat --offline --max-workers=1 --console=plain -I "$dir/init.gradle" test @testArgs *> "$dir/trial.log"
        $result = $LASTEXITCODE
        Get-Content "$dir/trial.log" -Tail 14
        if($result -ne 0){throw "Trial $name failed"}
    } finally { if($locked){$mutex.ReleaseMutex()}; $mutex.Dispose() }
}
Invoke-NoticeReview 'candidate' @('-PheldNoticeMarker=candidate')
Invoke-NoticeReview 'release' @('-PheldNoticeMarker=release')
Invoke-NoticeReview 'ordinary' @()
```

From `frontend` run `npm.cmd test -- src/pages/admin/MailCampaignWorkflow.test.tsx src/layouts/AdminLayout.test.tsx src/layouts/AdminLayout.listening.test.tsx`, `npm.cmd run typecheck` and local Prettier `--check` and ESLint `--max-warnings 0` on the four changed TSX files. Initial failures are preserved in `build/wi063/{frontend-before,nav-before,scheduled-before}.log`, two failed cases each. A Prettier warning in the campaign editor was corrected. Final results in `build/wi063/frontend-all-final.log` show 33 tests passed, typecheck, Prettier and ESLint exit 0.

## Tests and DoD

All three Gradle invocations passed. Inspect `build/wi063-{candidate,release,ordinary}/trial.log` and each run's `test-results/test/*.xml`. No skipped, failed or errored JUnit checks.

| Run | Passed | Observation |
|---|---:|---|
| Candidate marker | 1 | Real candidate resource. HTTP status 403 at the service boundary for ad creation and approval of a saved draft. A policy row after 33 blocked ad rows still appeared in both limited queues. |
| Release marker | 1 | Same standalone class with the real release resource. The same denials and queue behavior held. |
| Ordinary | 15 | Four B2 guard tests with mocks, ten integration tests, one end-to-end Chrome test. |
| Frontend | 33 | 18 campaign, 14 admin layout, one listening layout. API doubles for component tests. |

- [x] Ordinary Chrome 159.0.8154.108 used loopback port 19559 and a random Spring server port. Each of TERMS, PRIVACY and ADVERSE_TERMS returned 201 on create and 200 on publish. Verify six `DATABASE` checkpoints, three `UI … ACCEPTED 1` entries and three public notice bodies through their links. Each same-day campaign retained one notice and one recipient after repeated publication and two manual dispatch passes. Captured MIME verified the sole eligible member, event fingerprint, subject, revised text and notice reference. No promotional carryover or unsubscribe link.
- [x] Anonymous and member attempts at publication returned 401 and 403. Repeat administrator publication after another signup preserved the first cohort. Repeated claim and delivery produced one submission. Prior unknown outcomes stayed held.
- [x] Scheduled plan case started with three estimated recipients. One left before the snapshot and a newly verified member became eligible. A withdrawal after claim and an expiry before claim produced two suppressions. The remaining member had cancelled with access through today and opted out of marketing. That member alone received the simulated policy notice. A subscription entering scope after the snapshot was excluded.
- [x] Sales conditions and route controls remain separate. The two marker checks use the ordinary Java classes plus one directory of sales resources per run. WI065 owns the shared source inventory, including updated campaign editor lines 211, 214, 270 and 423.

## Risks and rollback

No sales JAR was started in this WI. No actual scheduler timing, production MySQL, provider, inbox, pilot changes, outbound traffic or real recipient data. The simulated relay acceptance is local evidence only. Enabling notices requires approved routes and delivery configuration, an operator review of affected members and approved text, and separate evidence of receipt. Late joins after the snapshot and rights holders outside the selected audience require review. This review covers policy changes only, with no periodic notification schedule inferred.

To roll back, reverse only the WI063 editor and navigation hunks with their test hunks, remove the two new integration cases and the isolated marker class, and restore the three WI059 fixture files from their pre-review content. Preserve the existing sales and B2 guards, prior tests and all earlier evidence. No persistent data migration was made.

Next dependency is WI-20261223-ATS-065 after WI062 and WI064.
