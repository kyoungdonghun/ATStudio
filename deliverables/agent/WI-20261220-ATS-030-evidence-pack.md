# WI-20261220-ATS-030 · Offline sales release bundle

## Summary and scope

2026-12-20 KST, Windows, qa-integ, local main 2076274 plus pre-existing edits. [REQ](../user/REQ-20261220-ATS-010.md) and [handoff](WI-20261220-ATS-030-handoff.md). Stage 11-A covers local assembly and static validation only. No live configuration or backup access.

- [x] Dedicated loopback maintenance configuration and explicit route review.
- [x] Reproducible offline assembly from matching local build inputs.
- [x] Verify ID, payloads, variant, database definitions, proxy and route drift. No business transition.

## Reference documents

| Tier | Handoff inputs |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md |
| 2 | docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/index.md |

[WI025](WI-20261220-ATS-025-evidence-pack.md) and [WI027](WI-20261220-ATS-027-evidence-pack.md) supply the route and release design.

## Evidence pointers

- [Renderer input](../../scripts/deployment/sales_release_hold.conf.in). Prefix-relative web root and temporary paths, loopback 18084 only. Root and index show maintenance. Only exact JS and CSS files are included. A single GET can reach the capability handler on loopback 18083. Other API paths and all writes are denied. This is a standalone local template, never an overlay for the running site.
- [Inventory and identity](../../scripts/deployment/sales_release.py#L39). The existing five controller exclusions apply to the historical set. Exact method and template strings are sorted and pinned. Two additional sales POSTs are reviewed and denied here. No route scan grants a proxy permission. The scan uses current annotation syntax and does not enumerate dynamic Spring registrations.
- [Assembler](../../scripts/deployment/sales_release.py#L128). An external manifest binds the JAR, current four SQL inputs, web bytes, mode, ID, inventory, template and rendered proxy. Identical reassembly is allowed. Changed inputs with an existing ID require a new ID. A temporary folder is staged and verified before publication. Verification recomputes the description relative to this source tree. Check the printed SHA-256 against an independently retained value before reuse. This local digest is not a signature or runtime admission proof.

## Commands and outputs

From repository root after both local builds, with Python 3.14 on Windows:

```powershell
$env:ATS_SALES_RELEASE_ID='ats-local-20261220'
python -B scripts/deployment/sales_release.py assemble
python -B scripts/deployment/sales_release.py verify
```

The reviewer invoked the same assemble function on the generated JAR and web in a disposable temporary destination. At test time it returned manifest SHA-256 `34e89151c61c49d5b148997bbce479e68c87acf77e007c10a89dbf88b0d27802`. Subsequent rebuilds require fresh evidence. The default CLI destination is `build/sales-bundles/<releaseId>/`. Use that directory as the nginx prefix, with a trailing slash. No nginx executable was on the reviewer's Windows PATH.

## Tests

From scripts/deployment run `python -B -m unittest test_sales_release test_sales_candidate_nginx test_sales_candidate test_toss_sales_preflight test_b2_download_hold test_b2_nginx`. All 36 tests passed, including nine [new checks](../../scripts/deployment/test_sales_release.py). They cover ID syntax, exact ID bytes, mismatched mode or release, wrong variants, file drift, static policy, nonreplacement, and the two extra routes. The first static check of the generated web rejected its empty inline favicon. The parser now permits that exact data URI and still rejects unrelated references. A repeat check and assembly passed.

## Separate MA integration results

MA reported that the two CLI commands above both returned `34e89151c61c49d5b148997bbce479e68c87acf77e007c10a89dbf88b0d27802`. The bundled app SHA-256 was `9243dfe6dae8079dc67bd333792db5279e9d5025db15dc3b85732808ec2877c7`. MA launched it directly on JDK 17 and observed the capability GET and 12 other requests rejected with 405 or 503. With a temporary local Node HTTP bridge, Chrome showed the expected state at widths 1366, 375 and 320 pixels and stayed closed on a release mismatch at 360 pixels. This did not exercise nginx.

The initial standalone check left a child process after the Java path wrapper exited and temporary folder cleanup failed. MA identified and stopped the test child, removed the empty folder and confirmed port release and cleanup after the final direct JDK 17 run.

## Risks and rollback

Native nginx syntax and HTTP execution through nginx still need separate evidence. No operational database, real provider, private configuration or scheduler was queried. No operational rollback. Supersede only these new helper files and the local bundle. No downstream WI in this request.
