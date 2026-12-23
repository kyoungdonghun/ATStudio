# Evidence Pack WI-20261220-ATS-057

## Summary

Reconciled the revised local sales TEST bundle against the original selling UI, the prior restricted rehearsal and the first integrated release. See [scope](../user/REQ-20261220-ATS-018.md), [handoff](WI-20261220-ATS-057-handoff.md) and [summary](../user/WI-20261220-ATS-057-summary.md).

## Scope / DoD Check

- [x] Compare per-path page names, role wrappers and menu links against main at 2076274.
- [x] Verify the revised package, forwarded method set and held work against the earlier integrated release.
- [x] Distinguish direct application and browser results from native Linux and external-service verification.

## Reference Documents (Tier 0-2)

Injected per `.claude/config/context-injection-rules.json` for re, independent review and integrated local retest.

| Tier | References | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Scope, terms and test reporting |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Authorization and release boundaries |
| 2 | docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md | Prior decisions and review method |
| 2 | [App](WI-20261220-ATS-050-evidence-pack.md), [web](WI-20261220-ATS-051-evidence-pack.md), [proxy](WI-20261220-ATS-052-evidence-pack.md), [initial replay](WI-20261220-ATS-053-evidence-pack.md) | Stage 13 baseline |

## Evidence Pointers

2026-12-20 KST, Windows, main at 2076274 plus working files. WI-057 owns the two reports and local closure of REQ-018. Component changes and commands are in [application review](WI-20261220-ATS-054-evidence-pack.md), [UI review](WI-20261220-ATS-055-evidence-pack.md) and [proxy review](WI-20261220-ATS-056-evidence-pack.md).

## Commands & Outputs

Independent re checks from the repository root.

- `python -B scripts/deployment/sales_integrated.py verify bcbf74d7916be7da13dc07d25c65efaa7461b2948f05fdb6f6a496a155a1e26c` accepted `ats-local-13r-20261220`.
- Compare `git show HEAD:frontend/src/router/index.tsx` to the [working router](../../frontend/src/router/index.tsx) between sellingRoutes and listeningRoutes. Split on path declarations, prefix relative child paths with /admin, extract the set of JSX names ending in Page and the ordered authRequired and *Only wrapper names for each path. All 59 entries matched with 56 distinct page names. The 11 authRequired, 4 subscriberOnly, 4 userPaymentOnly, 2 businessOnly and one enclosing adminOnly guard matched. Child screens inherit the admin guard. The [layout](../../frontend/src/layouts/AdminLayout.tsx) kept all 16 administrator links in the same order. Explicit routes in manifest.json equal these paths excluding the SPA wildcard, plus the diagnostic /sales-lab.
- Compare manifest.json under build/sales-integrated/ for this digest and 28b5fd08. Pages, inventory, exclusions, phase, environment and signup, checkout and download holds match. All 11 entries in restricted/manifest.json from build/sales-isolation/ats-local-11c-20261220-12c1.zip are still forwarded.
- For each method and path, use a representative 7 for numeric parameters and x_A1-z for order IDs and setting keys. Check the first matching generated nginx location regex and method expression. All 171 inventory decisions and 5 separate pilot or maintenance exclusions agreed. Of 171, 125 are forwarded and 46 held. Holds cover 20 financial or entitlement changes, 9 identity or messaging actions, 7 account or settings updates, 3 ingestion or removal actions, 3 registration or export actions, 3 certifications and one original-download route. This offline comparison cannot demonstrate native nginx behavior.

## Tests

Component records report 403 checks passed across Java (35), UI (343), integrated packaging (10) and release regression (15). The 125 requests in the client matrix used simulated adapters. These are component test counts, separate from the browser observations. WI-057 independently counted 35 tests in the five Gradle XML reports with no skips, failures or errors. The packaged app hash matched WI-054. The compact sorted manifest web map hash and index hash matched WI-055.

[MA packaged rehearsal](../../scripts/sales_migration/rehearse.py#L148) uses a disposable MySQL fixture with two synthetic principals, the current package identity, [synthetic paid evidence](../../scripts/validation/sales_candidate_loopback.py#L19), Java 17 and the bundled app.jar with `--integrated-local`. The source track starts inactive. The original package accepted the activation with HTTP 200 but playback remained at 403. On the revised package the stream was denied before activation and returned 206 immediately after it. Sending a replacement audio file returned 403 without changing the WAV or MP3 hashes. Member edits returned 403. Notice attachment totals of one retained plus five additions returned 413 and one plus four returned 200. Six inquiry files or one file over 20 MiB by one byte returned 413. A 13 MiB file returned 201. The storage mutation check found no unfinished rows.

The MA also observed HTTP 409 for a supplied stale client marker and 200 for matched capabilities. Three 16-byte MP3 ranges matched the known media bytes and Content-Range headers. The synthetic member received 403 for administrator stats, track administration, payment orders, user-license administration and tag creation. The denied tag was absent from the database. The member read an existing seeded license and playlists and saved a like with one confirmed database row. No new license was issued. Both principals received 403 for the original download and 204 on logout.

The MA exercised Chrome with an HTTP relay on loopback port 18084 forwarding to the owned Java process on 18083. The relay checked packaged location patterns, allowed methods, origin, client write versions and app response markers, with the configured CSP. The initial admin license lookup assertion checked a page that was already idle and did not observe the expected request in time.

The final full replay exited 0 after the check awaited HTTP 200 from GET /api/users/2/licenses and the expected title in the results table. All 16 menu links were present. The admin sequence covered the /admin redirect, 16 menu destinations and four children. Audio replacement was disabled. A created tag persisted after reload. A guest visited home, signup, marketing unsubscribe, social login, email verification, password reset, the error page, /sales-lab and two protected routes that redirected to login. Both synthetic accounts used the login page. The 31 member visits extended the 23 initial public and member checks with seeded license detail, marketing preferences, complete profile, checkout success and failure, both corporate routes and administrator dashboard. The individual member was redirected home from the two corporate routes and administrator dashboard. The new playlist persisted after reload. These overlapping role visits cover all 58 explicit paths by address, including holds and redirects. The extra /sales-lab is separate. The MA reported no unexpected flags or external page requests and closed the owned app and isolated database.

## Risks / Rollback

Local route parity does not prove all business actions. The rehearsal did not run native nginx, reach a provider, change production or schedule backups. Repeat the version, request buffering, multipart and role checks with native Linux nginx before accepting this package outside the rehearsal. Keep signup, original download, payment approval, provider mail, licensing and other held operations closed pending their own integration tests. Stop disposable processes, retain the previous bundle separately and use only same-version components.
