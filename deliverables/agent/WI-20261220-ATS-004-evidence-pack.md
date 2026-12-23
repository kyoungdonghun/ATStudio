# WI-20261220-ATS-004 candidate runtime rehearsal

## Scope and references

2026-12-20 KST, qa-integ, Windows local main 2076274 plus working changes. [Handoff and injected Tier 0–2 inputs](WI-20261220-ATS-004-handoff.md), [approved REQ](../user/REQ-20261220-ATS-002.md), [summary](../user/WI-20261220-ATS-004-summary.md).

## Evidence and commands

Run `python -B scripts/validation/sales_candidate_loopback.py` from repository root with Windows JDK 17, MySQL 8 and the fixture FFmpeg referenced by windows_roundtrip.py. The helper pins the existing candidate JAR SHA-256 76f90a165db5b7aaf86da40e373543b22bf30be53ab58d1cd1a3e4fe633eb778. It uses disposable synthetic credentials, loopback and separate media roots. Only env_for, sha, database, run, stop and tool paths from the roundtrip helper are used. No backup job runs.

The initial scratch launch and a diagnostic run failed at the media root depth check. Moving public and private one directory deeper inside the temporary directory satisfied the guard. A Python function shadowed http.client in the next attempt. Importing HTTPConnection locally fixed the harness. The interactive scratch run passed with all 62 tables, guest capabilities and catalog 200. Both member and admin login and profile returned 200. MP3 bytes 2300–2650 matched the synthetic source with 206. Download GET and HEAD plus billing prepare POST returned 403 for each role. Both logouts returned 204. Order, license, user and mail counts stayed 0, 0, 2 and 0. Temporary workspace removal confirmed.

MA independently reported ten offline candidate and proxy tests passing. Chrome via Playwright loaded dist-sales-candidate index-x0ejmyBO.js and actual loopback JAR APIs during the scratch run. A premature business-plan assertion ran while loading. Waiting for the actual terms produced passes at widths 1366 and 375 for individual and business monthly and annual views, PREMIUM 999,000 and 99,900 KRW, disabled actions, FAQ, download hold and signup policies. No browser writes.

The persisted helper then passed a second independent run including its cleanup assertion. The browser session was limited to the first successful run.

## Limits and rollback

Synthetic only. This verifies a blocked transaction route, not completed payments or external mail delivery. No production, backup, or live gateway actions. Withdraw only this helper and corresponding evidence if needed.
