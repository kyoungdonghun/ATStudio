# Evidence Pack · WI-20261223-ATS-026

## Summary and scope

RE · 2026-12-23 KST · main 7fec0b9010a6520ed86d68837b3e370bb53c867a with existing local changes. [Handoff](WI-20261223-ATS-026-handoff.md) · [Summary](../user/WI-20261223-ATS-026-summary.md)

- [x] Single JVM per trial, Windows synthetic MySQL, fixed 127.0.0.1:18083. No external requests.
- [x] Read timings, payload sizes, seeks, role enforcement, failure checks and illustrative volume model.

## Reference documents

Injected under .claude/config/context-injection-rules.json for re [0], local load testing.

| Tier | Inputs | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md, docs/architecture/system-design.md | Review boundaries |
| 2 | docs/index.md#current-decision-entry, [REQ003](../user/REQ-20261223-ATS-003.md), [REQ031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md) | Decisions and restrictions |
| 2 | [WI009](WI-20261223-ATS-009-evidence-pack.md), [WI014](WI-20261223-ATS-014-evidence-pack.md), [WI015](WI-20261223-ATS-015-evidence-pack.md) | Historical read mix, package identity and guard corrections |

## Evidence pointers and reproduction

[Runner](../../scripts/validation/sales_load.py) uses [existing launcher and assertions](../../scripts/validation/sales_read_restart.py) and [synthetic seed](../../scripts/sales_migration/rehearse.py#L127). [Tests](../../scripts/validation/test_sales_load.py) cover fixed mix, corrupted ranges, framing, wrong release/status, ownership, timeout and slow-response stop. Windows JDK 17, local MySQL and FFmpeg per WI014. Reserve the listener exclusively. From repository root, stop on any nonzero exit.

~~~powershell
Get-FileHash build/sales-journey18-java/libs/*.jar
python -B -m unittest discover -s scripts/validation -p test_sales_load.py
python -B -m unittest discover -s scripts/validation -p test_sales_read_restart.py
python -B -u scripts/validation/sales_load.py
~~~

SHA256 74b12337b6163f620f2c291d2466ad38bfb017772eeb907258a9e1313a2e2c62 matches WI014. No rebuild or claim of source parity after WI014. Five new plus ten existing offline tests passed.

## Observations

Initial ramp-only revision passed cleanly. 107 calls including two logins, 526,299 GET bytes. GET p95 for 2/5/8 workers was 93.10/28.36/35.73 ms. The final revision adds 16 paced rounds in a fresh trial. Listener ready in 29.291 s. USER and ADMIN login took 1476.01 and 109.02 ms, bodies 499 and 500 bytes. GETs use fresh connections. Nearest-rank timings span request through body read. Wall time includes pacing and ownership checks.

| Workers × rounds | Seconds | GETs | Body bytes | p50 / p95 / max ms | JVM cumulative CPU s | Peak working set MiB |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| 2 × 1 | 1.166 | 14 | 70,275 | 105.38 / 170.32 / 170.32 | 31.125 | 776.96 |
| 5 × 1 | 0.523 | 35 | 174,924 | 35.00 / 53.93 / 54.05 | 31.328 | 778.75 |
| 8 × 1 | 0.662 | 56 | 281,100 | 46.74 / 61.47 / 63.70 | 32.109 | 791.29 |
| 8 × 16 | 60.420 | 896 | 4,497,600 | 29.33 / 51.47 / 63.41 | 36.453 | 795.29 |

Each round synchronizes workers before each of seven requests. The paced phase starts rounds four seconds apart. Two shared identities only. Across 143 journeys, track and plan catalogs matched, 143 profiles matched, 72 USER attempts returned the exact 403 denial and 71 ADMIN attempts returned six plans. Three exact 206 ranges per journey from the 33,061-byte MP3 covered 0–15999, 24000–31999 and 8000–15999 inclusive. Their paced p95 values were 54.23, 51.91 and 53.58 ms. Repeated bytes count again. Total 429 audio responses carried 4,576,000 bytes. All 1,001 GET bodies totaled 5,023,899 bytes. PASS CLEAN, no unexpected status, timeout or failed trial. Selected account fields, launch and plan rows, transaction counts, receipt and media hashes unchanged after shutdown. Temporary root and listener cleared.

## Limits and rollback

Budget 1,003 calls, at most 65,537 bytes read per response including oversize probe, below 64 MiB combined. Slow responses over 3 seconds fail after read, socket timeout capped at 8 seconds. The 135-second cooperative deadline covers launch through post-check, excluding setup and disposal. On a failure, outstanding wave members may finish, no next wave or retry. JVM-only figures include startup and exclude MySQL and the OS. Warmup and host contention confound stage comparisons. No saturation, long playback, distinct session scale, writes under load, network overhead or provider performance established.

See the [volume model](../user/WI-20261223-ATS-026-summary.md). Review independently before any further trial. To withdraw, retire only the two new Python files and retain this record. No service configuration, installed application, backup, real account or scheduled operation changed.
