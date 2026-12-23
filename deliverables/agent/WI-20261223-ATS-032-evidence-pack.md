# Evidence Pack: WI-20261223-ATS-032

## Summary and scope

2026-12-23 KST, Windows, main at 7fec0b9010a6520ed86d68837b3e370bb53c867a with unrelated changes. Docops consolidated local synthetic results supplied by the MA and WI owners. No staging, deployment, provider access, real data or schedule changes by WI032.

- [x] Trace A–D through independent E review. Use final runs once.
- [x] Separate local rehearsal from operational decisions in the [summary](../user/WI-20261223-ATS-032-summary.md) and [REQ closeout](../user/REQ-20261223-ATS-003.md). These and this pack are the only WI032 edits.

## Reference documents

[Handoff](WI-20261223-ATS-032-handoff.md), docops, documentation review, required tier 0 under `.claude/config/context-injection-rules.json`.

| Tier | Injected pointers |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md |
| 2 | [Decision entry](../../docs/index.md#current-decision-entry), [roadmap](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [prior handoff](../user/WI-20261223-ATS-018-summary.md), [reservation](../user/WI-20261223-ATS-023-summary.md), REQ003 and WI024–031. React guidance in .agents/skills/react-best-practices/AGENTS.md and docs/standards/frontend-standards.md is conditional. No UI edits. |

## Evidence pointers and tests

Linked packs preserve commands, earlier revisions, discovery errors and trial limits. B and C used pinned application packages. Source parity with the working tree was not established.

| Area | First run and independent disposition |
|---|---|
| A [024](WI-20261223-ATS-024-evidence-pack.md) → [029](WI-20261223-ATS-029-evidence-pack.md) | Settlement import returned 415 with JSON. Multipart fixed the fixture. Explicit encoder configuration resolved a skip. After 554 passed, the reviewer added an individual membership test and tightened refund checks. Final 555/555 across 26 classes include ten audio cases. All ten invalid evidence variants rejected. 37 route probes stop before business execution. Separate service examples cover 37 operations. |
| B [025](WI-20261223-ATS-025-evidence-pack.md) → [030](WI-20261223-ATS-030-evidence-pack.md) | Initial mock readback failed one test. Retaining the transaction digest corrected it. Review reproduced three missing lock attempts and acceptance of a float. Cleanup and strict typing fixed all four. Final 39 passed. Withdrawing launch proof returned 503. Revoked rights held return until reversed and rechecked. Two-instance trial 95.499 s, separate sealed current/WI135 read trial 61.364 s, both clean. |
| C [026](WI-20261223-ATS-026-evidence-pack.md) → [028](WI-20261223-ATS-028-evidence-pack.md) | No failed application trial. Stricter framing, JSON and plan checks passed 19 tests. Final 1,001 GETs including ramp plus two logins with 999 additional bytes. Paced subset 896 GETs, p95 34.24 ms, max 44.43 ms. No saturation or billing inference. |
| D [027](WI-20261223-ATS-027-evidence-pack.md) → [031](WI-20261223-ATS-031-evidence-pack.md) | Original 14 passed. Review exposed 11 assertion failures including field-specific expectations, then six TypeErrors on unreadable weeks. Corrected receipt accounting, week handling and snapshot comparisons. Final 18 readiness and 48 watch checks passed. Seven synthetic slots still yield PRODUCTION_HOLD and restore_verified false. |

## Commands and outputs

MA supplementary checks on the same date. From frontend, reproduce the two disjoint tracked test selections with PowerShell. The second selection initially failed PowerShell parsing before execution. Corrected runs passed 828 in 32 files and 260 in 10 files, 1,088 total.

~~~powershell
$files = git ls-files -- src | Where-Object { $_ -match '\.test\.tsx?$' }
foreach ($pattern in @('sales/|whitelist|payment|certif|subscription|marketing|mailcampaign|profile|userManagePage|trackupload|trackmanagepage|adminlayout|passwordreset|loginpage|emailverify|audioprocessing|signup|annualrefund','salesRelease/|salesCandidate')) {
    $selection = @($files | Where-Object { $_ -match $pattern })
    & .\node_modules\.bin\vitest.cmd run --maxWorkers=2 @selection
    if ($LASTEXITCODE) { throw 'Vitest failed' }
}
~~~

MA rechecked WI029 reports with `python -B -X utf8 scripts/validation/sales_held_check.py --junit build/sales-integrated-java/test-results/test` (same 555). In a clean git archive of 7fec0b9, `python -B -u -m scripts.sales_migration.check_closure` passed on synthetic MySQL. Two members removed, one administrator, six plans and two audio hashes retained, counters reset, likes 1/0, next ID 42, repeat denied. The MA watch rerun overlaps WI031's 48.

Docops checked branch and HEAD with git status and git rev-parse, resolved relative Markdown links with Test-Path and compared the following local bytes with Get-FileHash SHA256. Earlier hashes remain revision-specific.

~~~text
deploy/single-vps/runbooks/sales-readiness.md 017863542776ee3aa98e809ae301be980863ddd1c9ac1884bf4edab38cc3d698
scripts/validation/sales_held_check.py 5295b91e455f31c490827f440326eef7eb734b5e0da86714b9cd9b26b01fc4b8
scripts/validation/sales_held_operations.psv 7a0d207ace6f747eed23b3a767a01ae2feb3a606bcfb2429c8ec274e7a9cdcb4
scripts/validation/sales_load.py 815a63f8f5d59e82e33bf16dd1ad980e2753d87dcc44bcbeebc3b89697f2e6ab
scripts/validation/sales_readiness.py 9f32cb4651c8fa4d0974b494187e5bd4b6bcd7f9bdbbd9bb878ffb21a816cc01
scripts/validation/sales_replacement.py 8b055f9d8857b2468da5adcefe502bb5dc9c7dc92169d607e263083c480f87d0
scripts/validation/sales_replacement_archive.py 7020404b3a4f46387d6c4022946853c5359b7defb29cd4f743335c71c02bd087
scripts/validation/test_sales_load.py 43798d8f621ffd11baacf0c792862395dc924f0ae8eb104bbb88e0a1798fba71
scripts/validation/test_sales_readiness.py 87f54f615f64c0210941fed652628f75c1993166caefba254f3f589055b5d471
scripts/validation/test_sales_replacement.py f9cfceeff7697834d96c1fa07a9bf34460142aef008ee25cc79e68cf33908da4
src/salesReleaseTest/java/com/atstudio/atstudio/config/SalesHeldRoutesTest.java 1097a8a2db1ba1b61a4be997b6d59b298f232fd8a6f0e137ac294290f0cdf52d
src/salesReleaseTest/java/com/atstudio/atstudio/service/SalesHeldTransitionsTest.java 82ea9df437dd0d2006e1876314a6ef3f2f21e1e9ca73092be95abfd651abfa4c
~~~

## Risks and rollback

⑭–⑰ remain open as detailed in the summary. Synthetic checks confer no authority to open access, change retention or retry uncertain operations. WI023 is schedule evidence only for December 23. To withdraw this conclusion, mark the closeout and reports superseded and retain the underlying attempts. No operational rollback applies.
