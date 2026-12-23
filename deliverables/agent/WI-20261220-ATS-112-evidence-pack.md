# Evidence Pack · WI-20261220-ATS-112

## Summary and scope

QA, Windows local main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working files, 2026-12-20 around 22:53 KST. [REQ-031](../user/REQ-20261220-ATS-031.md) · [handoff](WI-20261220-ATS-112-handoff.md) · [summary](../user/WI-20261220-ATS-112-summary.md). Static comparison complete for the pricing rehearsal only.

## Reference documents

MA context per handoff. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md. [104 baseline](../user/WI-20261220-ATS-104-summary.md) and [108 regression](WI-20261220-ATS-108-evidence-pack.md) predate [114](WI-20261220-ATS-114-evidence-pack.md) and [115](WI-20261220-ATS-115-evidence-pack.md).

## Evidence pointers and patch

- [New checker](../../scripts/validation/sales_pair_check.py) follows [launcher](../../scripts/validation/sales_journey.py#L213) build/sales-journey18-java/libs/*-sales-release.jar. ID ats-local-18-20261220. All 794 BOOT-INF/classes class paths and contents equal classes/java/main. Release marker, entry point, ID, pricing-routes.txt and all five SQL files match expected inputs. SQL includes main schema and seed plus salesCandidate order evidence, license evidence and refund.
- [Relay](../../scripts/validation/sales_storefront_relay.py#L38) routes() and assets() accepted the manifest and compiled contract, release ID and asset graph. 153 served URLs. Web and SQL digests hash sorted records of lowercase SHA-256 hex, two spaces, URL or basename and LF. Manifest digest uses LF. JAR digest uses raw bytes.
- [WI-101 inventory](WI-20261220-ATS-101-evidence-pack.md#L91) exact set comparison. 130 allowed and 41 held became 132 allowed and 39 held of 171. Added DELETE /api/user-subscriptions/me and POST /api/user-subscriptions/me/reactivate only. The baseline is historical and does not enumerate later controller changes.

## Reproduction and tests

~~~powershell
python -B -m unittest discover -s scripts/validation -p test_sales_pair_check.py
$env:ATS_STOREFRONT_PRICING='18'
python -B scripts/validation/sales_pair_check.py --jar-sha256 b1e57e90f8c67f1a6c85914225bb9fdc568f00883ea4576d460af416b6b5f369 --web-sha256 eaf06cae34b76825dc8c61102a4ef7b3c66b35afd54b33de0ceae6bbf0bae625 --sql-sha256 a3e48d573c644e85534ac56cab55f37a1828de65f5a18f6e01a1b98c2fb49c11 --manifest-sha256 c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e
~~~

Both unpinned inventory and pinned replay passed. [Python unittest](../../scripts/validation/test_sales_pair_check.py) first rejected 11 expected diagnostics because the assertion omitted quotes around filenames. Corrected the test to include repr. Final 4/4 passed, zero skips. Negative controls include stale, extra and missing entries, digest drift and equal-count route substitution.

## Limits, rollback and follow-ups

No rebuild, source-to-bytecode proof, browser, DB, port, external TEST or operational action. The checker does not establish source freshness, deployment identity or runtime behavior. Keep historical digests separate from subsequent rebuilds. See [111](WI-20261220-ATS-111-evidence-pack.md), [113](WI-20261220-ATS-113-evidence-pack.md) and [118](WI-20261220-ATS-118-evidence-pack.md) for distinct synthetic proofs. WI-116, 117 and 119 results excluded. WI-120 and 121 follow the REQ dependencies. Guardian workflow and stage 18 remain held. Roll back only the two new validation files and WI-112 plan edits if necessary, retaining evidence.
