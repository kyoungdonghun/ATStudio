# Evidence Pack · WI-20261223-ATS-061

## Summary and scope

2026-12-23 KST · qa-integ · Windows local working tree on main at bf35a9a66899a2ac6bb9c134e3c814c7697a4565 with uncommitted changes. Consolidated WI058–060 and checked the inventory. Independent review remains pending.

## Reference documents

[Injected context](WI-20261223-ATS-061-handoff.md) per .claude/config/context-injection-rules.json for qa-integ.

| Tier | Pointers and purpose |
| --- | --- |
| 0 | AGENTS.md and docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope and reporting |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md for boundaries |
| 2 | docs/index.md, docs/current-operations.md, REQ-20261220-ATS-031, REQ-20261223-ATS-008 and [009](../user/REQ-20261223-ATS-009.md), [WI057](WI-20261223-ATS-057-evidence-pack.md) and its WI051–056 baseline for decisions and counting. WI058–060 own the React work. |

## Evidence and DoD

Ordinary Chrome to Spring and H2 on synthetic fixtures. The owners below provide reproduction commands and test limitations.

| Owner | Distinct additions | Gradle | Vitest |
| --- | --- | ---: | ---: |
| [WI058](WI-20261223-ATS-058-evidence-pack.md) | Member 2 and admin 10–12. One simulated upgrade charge, scheduled downgrade, correction audit and mail queue conditional on configuration. Ordinary renewal grace differs from the candidate. | 98 | 111 |
| [WI059](WI-20261223-ATS-059-evidence-pack.md) | Admin 24. Two policy kinds, one notice and one simulated delivery per kind after repeated processing. Draft 23 already counted. Operators must review content. | 13 | 16 |
| [WI060](WI-20261223-ATS-060-evidence-pack.md) | Admin 32–33. Upload, failed conversion, retry with local FFmpeg and explicit activation. | 66 + 1 | 53 |

Ordinary Gradle 178 and Vitest 180. Separate WI058 candidate service tests 8. The 22 prior workflows plus seven give 29 of 37, leaving conditional 3/20/22/26 and held 1/15/27/34. Separately PUT /api/tracks/{trackId} in src/salesRelease/resources/integrated-routes.txt preserved likes, playlists, albums, tags, licenses, download history and original audio across status changes. Deactivation cancelled the pending replacement. Integrated UI coverage was component-level.

Read TEST-*.xml under build/{wi058,wi058-sales,wi059,wi060}/test-results/test and build/{wi059/initial-xml,wi060/first-attempt}. Compared classname and name. The four final WI059 cases were a subset of 13 after a wording change. The sole final WI060 pass matched the only failed case of 67. Keep the original selector and subsequent stream harness failures, and WI058's earlier grace expectation failure. No full rerun by WI061.

## Commands and changes

- Root agent reported frontend `npm run typecheck` exit 0.
- `python -B scripts/validation/sales_held_workflows.py` initially failed control 10. Updated LINE_MOVES for UserSubscriptionCorrectionModal, MailCampaignsPage and campaign/CampaignService. [WI043 matrix](WI-20261223-ATS-043-evidence-pack.md#ordinary-source-matrix) unchanged. Final pass for 37 source rows, 36 UI calls, one standalone API and 37 service markers.
- `python -B scripts/validation/test_sales_held_workflows.py` initially failed on stale anchors. Added wrong approval control and three shifted-source counterexamples. All three test methods passed.
- `python -B scripts/validation/sales_held_check.py` passed for sales_held_operations.psv, 171 relay comparisons, 132 pricing entries, 37 holds, two separate exclusions, 12 PC routes, 58 router declarations and 21 admin routes.
- `python -B -m unittest discover -s scripts/validation -p 'test_sales_*relay.py'` passed 41 stubbed relay tests. No deployed requests.
- Updated only stage ⑭ in docs/current-operations.md, REQ009 status and completion, and the [summary](../user/WI-20261223-ATS-061-summary.md).

## Risks and rollback

These checks establish local coverage and route exclusions. They cannot establish production MySQL behavior, release startup, real provider delivery, payment or deployment readiness. Notify the user before independent review. No successor WI in REQ009. If reverting the underlying changes, reverse the corresponding LINE_MOVES and regression additions together, restore prior status text and retain historical evidence. No data rollback.
