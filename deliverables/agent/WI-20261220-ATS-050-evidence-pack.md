# Evidence Pack: WI-20261220-ATS-050

## Summary

The sales release now has an explicit integrated loopback mode for the existing SPA. The ordinary HOLD and narrow restricted modes remain available. Owned by se, 2026-12-20 KST, Windows main 2076274 plus local changes, REQ-20261220-ATS-017.

## Scope / DoD Check

- [x] Package an isolated sales JAR under a distinct directory with a specific release identity.
- [x] Keep the launch, synthetic actor, local provider, stream, catalog, and storage checks.
- [x] Check the shared list of 125 method/path pairs against Spring mapping annotations.
- [x] Run focused tests including HOLD and restricted mode. The MA confirmed a packaged launch with the JAR below. See WI-053 for end-to-end results.

## Reference Documents (Tier 0-2)

Injected references from [handoff](WI-20261220-ATS-050-handoff.md), per .claude/config/context-injection-rules.json, se implementation and integration.

| Tier | Document | Reason |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md, frontend-standards.md | Scope, code and reporting |
| 1 | docs/policies/quality-gates.md, security-policy.md, access-control-policy.md, versioning-policy.md | Packaging, roles and isolation |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Current decisions, evidence and shared interface |

## Evidence Pointers

- build.gradle salesRelease branch, src/salesRelease/java/com/atstudio/atstudio/config/SalesRelease.java and IntegratedRoutes.java. Only ats-local-13-20261220 receives the pinned manifest for --integrated-local.
- RestrictedSales.java Policy checks the mapped method, path and actual URI. GET artwork is limited to three thumbnail directories and four image extensions. The manifest is owned by WI-052. Canonical LF SHA-256 is 436ad14d6de992c515bd74c0bc9c0712f1951719ef05e6eaedbf1b7f8a8585eb.
- src/salesReleaseTest/java/com/atstudio/atstudio/config/IntegratedRoutesTest.java verifies missing, modified and ambiguous manifests, mismatched IDs, mapped routes, proof loss, stream checks, artwork and capability flags.

## Commands & Outputs

PowerShell from repo root:

    $env:ATS_SALES_RELEASE_ID='ats-local-13-20261220'
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 bootJar
    .\gradlew.bat --offline -PsalesRelease=true --max-workers=3 test --tests '*RestrictedSalesTest' --tests '*SalesReleaseTest' --tests '*SalesRecordingTest' --tests '*IntegratedRoutesTest'

build/sales-integrated-java/libs/ATStudio-0.0.1-SNAPSHOT-sales-release.jar SHA-256 d39737db5ae7ce63ecba5c87941dd5b7fe98b7d1593dd0588f9da085e958d7d4.

## Tests

First run 30/31. The unit classpath lacks the deployment marker, so Spring's component scanner skipped PurchaseConsentController and SalesRefundController. The mapping test now inspects those two conditional controllers explicitly. Targeted rerun passed, then 31/31 passed. See build/sales-integrated-java/test-results/test for 3 integrated, 16 restricted, 10 release and 2 recording tests.

The authenticated subscription endpoint returns NO_ACTIVE_SUBSCRIPTION (403) for an actor without a subscription. PlaylistService.ordinaryLibrary also requires matching purchase evidence via SalesLicenseEvidence.inspect. An active subscription alone is insufficient for playlist access. Use the synthetic seed_paid_period example in scripts/validation/sales_candidate_loopback.py with matching plan and user type. The initial incomplete fixture remains a negative observation.

## Risks / Rollback

Annotation presence does not demonstrate a successful business transaction or every role. WI-053 owns runtime coverage. No live operations, external providers, original downloads, production or scheduling changes. Stop the disposable app and use the previous separately packaged restricted JAR for the earlier drill. Keep the integrated JAR and its paired manifest together for reproducibility.
