# Evidence Pack: WI-20261220-ATS-053

## Summary

Reconcile local sales TEST package coverage against the original selling router and the prior restricted release. See [scope](../user/REQ-20261220-ATS-017.md), [handoff](WI-20261220-ATS-053-handoff.md) and [summary](../user/WI-20261220-ATS-053-summary.md).

## Scope / DoD Check

- [x] Match existing route, page-component and administrator menu sets.
- [x] Account for allowed and held API method/path pairs and prior modes.
- [x] Distinguish browser checks on isolated data from native proxy and external-provider acceptance.

## Reference Documents (Tier 0-2)

Injected under `.claude/config/context-injection-rules.json` for re, local integration verification.

| Tier | Input | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Work boundaries and naming |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Release and role boundaries |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Decision history and interface review |
| 2 | [Routes](WI-20261220-ATS-047-evidence-pack.md), [business acceptance](WI-20261220-ATS-048-evidence-pack.md), [decision](WI-20261220-ATS-049-evidence-pack.md) | ⑫-D baseline |

## Evidence Pointers

2026-12-20 KST, Windows, main 2076274 plus working files. WI-053 adds the two linked reports and closes REQ-017 for local scope. [Java](WI-20261220-ATS-050-evidence-pack.md), [SPA](WI-20261220-ATS-051-evidence-pack.md) and [proxy assembly](WI-20261220-ATS-052-evidence-pack.md) record 31 Java, 261 front-end, 6 assembly and 15 release regression checks respectively. These are component results, separate from browser coverage.

## Commands & Outputs

Independent re review, read-only Python from the repository root.

- Compare `git show HEAD:frontend/src/router/index.tsx` and the working file between `const sellingRoutes:` and `const listeningRoutes:`. Extract JSX names ending in Page and path declarations. Resolve child paths under /admin. Compare with menu paths from HEAD and working `frontend/src/layouts/AdminLayout.tsx`. Both sets have 56 page names, 59 paths and 16 menu links, with empty symmetric differences. The admin subscription component imports a second file named SubscriptionManagePage. The SPA wildcard is internal. The proxy covers the 58 explicit paths, including /admin, and adds /sales-lab. This measures declarations, including error pages and conditional gates.
- `python -B scripts/deployment/sales_integrated.py verify 614d0d05689bb270f43e4e56a7bb57eadb686480613da6404f005161376b2724` passed for ats-local-13-20261220. In `build/sales-integrated/<digest>/manifest.json`, group inventory by value and compare the proxy set with routes from restricted/manifest.json in `build/sales-isolation/ats-local-11c-20261220-12c1.zip`. All 11 prior restricted entries remain. Of 171 in scope, 125 are forwarded. Holds cover 20 financial or entitlement, 9 identity or messaging, 7 account or settings, 3 ingestion or removal, 3 registration or export, 3 certification and 1 original download. Five excluded maintenance and pilot entries are outside 171.

- After tightening browser path parameter checks, `python -B scripts/deployment/sales_integrated.py verify 28b5fd08fb2dab09e14322b3ff3e1184c6cc4ec4cec686247c8c60be833bc528` passed. The same coverage counts held for the updated package, including all 11 entries checked against the forwarded subset.

## Tests

MA local rehearsal uses [temporary MySQL](../../scripts/sales_migration/rehearse.py#L148), the package release ID, two synthetic principals, an owned loopback JAR with `--integrated-local` and Chrome request interception. The relay forwards API requests to the app and supplies the synthetic mode header. It does not start nginx.

First check with a subscription row alone returned 403 for playlists despite a successful subscription query. [PlaylistService](../../src/main/java/com/atstudio/atstudio/service/PlaylistService.java#L321) also checks purchase evidence. Keep this negative case and use [seed_paid_period](../../scripts/validation/sales_candidate_loopback.py#L19) for the positive case. The synthetic order is not a provider approval.

With the paid fixture, MA reported 20 admin routes, 23 member/public routes including sales notices, and the member's redirect away from the admin dashboard on the intermediate 614d0d package. The browser relay matched nginx.conf locations and the method list. Zero external page requests observed.

### Final MA replay on 28b5fd08

Run the same fixture with the in-memory release ID set before transfer and the paid rows for member 2, a playlist and a question. Use Java 17, the package app.jar, the fixture environment and loopback port 18083. Check the listener PID. Serve package web in Playwright at loopback 18084 with the relay above.

- Direct HTTP for each role passed login, /api/users/me, track detail, albums and logout (204). Member subscription and playlists returned 200. POST /api/likes/1 returned 201 and one matching DB row. Admin stats returned 403 for the member and 200 for the admin. An initial assumption that the admin subscription would return 200 was corrected after verifying the unsubscribed admin returned 403 with NO_ACTIVE_SUBSCRIPTION. Download returned 403 for both.
- GET /api/tracks/1/stream with three 16-byte ranges starting at offsets 0, 16530 and 33045 returned 206 with matching bytes, audio/mpeg and Content-Range over 33061 bytes.
- Chrome admin located all 16 [menu links](../../frontend/src/layouts/AdminLayout.tsx), visited each plus track edit, album new/edit and notice edit, searched for the member and loaded /api/users/2 and /api/users/2/licenses, created a tag and saw it after a reload.
- Chrome member visited home, track list/detail, albums and list/detail, subscriptions, notices list/detail, profile, likes, play history, licenses, downloads, playlists list/detail/edit, questions list/new/detail, whitelist channels, subscription management and checkout. The last two showed holds. These 23 checks include notices, not transaction acceptance. Created a playlist and verified persistence after reload. The separate dashboard attempt redirected home.
- No unexpected flags or external page requests for either role. MA stopped the owned JAR and closed the synthetic context.

## Risks / Rollback

The existing launcher remains separate. Stop the local child processes and discard only the isolated fixture. No production or backup changes. Native nginx startup and policy enforcement, complete write workflows, signup, mail delivery, provider callbacks, grants and actual license issuance require separate tests. Keep original downloads and real payments closed.
