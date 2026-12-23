# WI-20261220-ATS-023 · Sales readiness

## Summary and scope

On 2026-12-20 KST docops reconciled local Windows evidence against the candidate on shared main 2076274. The checkout includes uncommitted work. HEAD alone cannot identify the candidate. Public paid sales remain on hold.

- [x] Map stages 1–9 to dated evidence in the [decision matrix](../user/WI-20261220-ATS-023-summary.md).
- [x] Identify release work, owners, stop criteria and recovery limits. No deployment approval.

## References

[REQ](../user/REQ-20261220-ATS-008.md) and [handoff](WI-20261220-ATS-023-handoff.md).

| Tier | Handoff inputs |
|---|---|
| 0 | docs/standards/{core-principles,documentation-standards,glossary,development-standards,evidence-pack-standard}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md |

The [initial inventory](../user/WI-20261219-ATS-020-summary.md) and later dated reports take precedence over the November index snapshot. [WI022](WI-20261220-ATS-022-evidence-pack.md) separates the interrupted review from completed synthetic comparisons.

## Evidence pointers

- [Build](../../build.gradle#L158) adds candidate sources and marker only under the guarded build with payment off. MA also checked [B2 TEST](../../src/main/java/com/atstudio/atstudio/config/B2TestRelease.java#L43) and the [provider branch](../../src/main/java/com/atstudio/atstudio/service/payment/provider/recurring/TossBillingProvider.java#L693). A key swap cannot deliver this feature set.
- [Candidate](../../src/salesCandidate/java/com/atstudio/atstudio/config/SalesCandidate.java#L45) requires clean trial state, local services and restricted tasks. Lines 156–174 constrain HTTP methods and payment routes. [UI mode](../../frontend/src/config/appMode.ts#L9) independently pauses downloads. Releasing sales requires a supported runtime and front end, with the test guards preserved.
- [Initial sales inventory](../user/WI-20261220-ATS-011-summary.md) requires nine empty business tables plus validated recording metadata. [Startup](../user/WI-20261220-ATS-015-summary.md) rejects a closed trial DB. Neither the DDL rehearsal nor the [sales recovery](WI-20261220-ATS-019-evidence-pack.md) proves a complete operational migration.
- [Observer](WI-20261220-ATS-020-evidence-pack.md) exercised simulated ticks only. A real independent observer, persistent journal, tested notification delivery and fresh restore evidence remain open.

## Commands and tests

Read-only checks included `git rev-parse --short HEAD` (2076274), `Get-FileHash build/libs/*-sales-candidate.jar` (SHA-256 `4114bd9a696655400a0f7ef003da864a8c6abe058c686f9372199f04828fcbe3`, matching WI019), `rg -n 'salesCandidate|[Ss]ales' build.gradle`, and Get-Content on the linked sources and reports. No new runtime tests. Prior synthetic and external outcomes are bounded to their cited environments. No process or fixture was provisioned.

MA checked the same JAR using Python zipfile. Its entry point is SalesCandidate, the B2 marker is absent, all seven candidate source classes are represented and the three SQL files plus the marker match the local bytes. This does not prove compiled class identity with current source. MA reported git ls-files counts of zero tracked out of 11 candidate files and zero out of eight candidate test files. Select and screen dependencies and changes, commit under separate authority and verify a fresh build before release.

The [registration consent check](../../src/main/java/com/atstudio/atstudio/service/UserService.java#L501) conditions age confirmation on B2 packaging. Confirm age and minor purchase criteria before testing acceptance and refusal. [December 19 scheduling evidence · public summary](../../docs/registry/git-checkpoint-20261223.md#december-19-backup-history) predates the last scheduled run and cannot establish its outcome.

## Risks and rollback

No current operational state, live payment, backup schedule or provider status was inspected. Retire only this report and its paired decision matrix if superseded. No system rollback or dependent WI.
