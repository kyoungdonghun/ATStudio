# Evidence Pack WI-20261223-ATS-009

## Summary

RE verified seven concurrent synthetic read cases across two boots of the archived WI135 pricing JAR on Windows on 2026-12-23 KST. [Summary](../user/WI-20261223-ATS-009-summary.md) · [Handoff](WI-20261223-ATS-009-handoff.md) · [Approval](../user/REQ-20261223-ATS-001.md)

## Scope and DoD

- [x] Exercise plan, media, member and administrator reads on the same isolated migrated MySQL fixture before and after restart.
- [x] Check separate role identities, expected denials, bounded response bodies, listener ownership, deadlines and selected database and file invariants.
- [x] Record per-case timing and JVM samples, preserve the release pin, and report limits and cleanup.

## Reference documents

Injected pointers per `.claude/config/context-injection-rules.json`, role `re`, required tiers [0], reliability validation.

| Tier | Handoff pointers | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope and evidence |
| 1 | `docs/policies/{security-policy,quality-gates}.md`, `docs/architecture/system-design.md` | Isolation and quality |
| 2 | `docs/index.md#current-decision-entry`, [REQ-001](../user/REQ-20261223-ATS-001.md), [REQ-031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI003](WI-20261223-ATS-003-evidence-pack.md), [WI135](WI-20261220-ATS-135-evidence-pack.md), `scripts/validation` | Candidate identity and workload limits |
| 2 conditional | `.agents/skills/react-best-practices/AGENTS.md`, `docs/standards/frontend-standards.md` | No React work |

## Evidence pointers

- [Harness](../../scripts/validation/sales_read_restart.py#L20) SHA-256 `b3a05978ede33d67bb4524ad86e8bda456d7e099a201698fc7093006912bce60`. Default path unchanged. Archive selection at [run](../../scripts/validation/sales_read_restart.py#L202) uses the same literal WI135 pin. No rebuild or authorization change.
- [Checks](../../scripts/validation/sales_read_restart.py#L102) cover Demo identity, 351 matching stream bytes and Content-Range, six active [seed plans](../../src/main/resources/seed.sql) with monthly and yearly prices, each verified profile's ID, email and role, and the forbidden response schema. Both catalogs have the same six active rows. Inactive-plan filtering remains untested.
- [Workload](../../scripts/validation/sales_read_restart.py#L146) uses two synthetic logins and eight waves of seven GETs per boot. One failed wave drains without launching the next. A 65,536-byte body limit plus one probe byte per response bounds 116 calls to 7,602,292 body bytes. Existing limits remain 120 calls, 8 MiB and a 120-second elapsed check excluding setup and disposal. Socket timeouts and deadline checks allow in-flight work to drain. No automatic retry.
- [Snapshot](../../scripts/validation/sales_read_restart.py#L216) compares instance UUID, user identity and verification, launch row, plan rows, order, entitlement, billing notice, license, download and user-subscription counts, receipt, WAV and MP3 digests. Session state changes on login. The checks cover selected fields and counts only.
- [Offline tests](../../scripts/validation/test_sales_read_restart.py#L12) SHA-256 `8a40305fcf013192ed88216d247dfbb8267dacdc064237c12c1aba85568f217f`. Covers caps, ownership, roles, media, missing or changed plans, malformed denial, duplicate token, mode drift, oversized body, unexpected status and stopped waves.

## Commands and tests

Use exclusive loopback port 18083, Windows PowerShell, local JDK 17, MySQL, FFmpeg and the local dependency cache required by the [fixture](../../scripts/sales_migration/rehearse.py#L148). Run from repository root.

~~~powershell
Get-FileHash build/wi135-final/*jar,scripts/validation/sales_read_restart.py,scripts/validation/test_sales_read_restart.py
python -B -m unittest discover -s scripts/validation -p test_sales_read_restart.py
python -B -u -c "import sys; sys.path.insert(0, 'scripts/validation'); import sales_read_restart as s; s.run(archive=True)"
~~~

The optional psutil import probe failed with ModuleNotFoundError before implementation. Used the built-in Windows Get-Process command scoped to the child instead. No installation. Offline 8/8 passed and passed again after suppressing synthetic timing output in tests. First archive run 15:26:56–15:28:07 KST exited 0, PASS CLEAN, SHA-256 `6b8968b1b30ceab3e9501d18f397dbced2ff259a6967a0377d5b761310a36c0a`. Two boots plus reads and checks took 50.201 seconds excluding setup and disposal. No further archive attempts. The fixture directory and application listener were gone on exit.

| GET path under /api and actor | Status | Calls per boot | Bytes per boot | Boot 1 p50 / p95 ms | Boot 2 p50 / p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| tracks public | 200 | 8 | 3496 | 23.11 / 202.43 | 25.44 / 272.73 |
| tracks/1/stream public | 206 | 8 | 2808 | 26.36 / 69.01 | 29.03 / 78.93 |
| subscriptions public | 200 | 8 | 12936 | 21.61 / 169.33 | 23.23 / 226.13 |
| users/me USER | 200 | 8 | 1832 | 24.14 / 157.36 | 25.90 / 196.85 |
| users/me ADMIN | 200 | 8 | 1840 | 24.93 / 159.06 | 25.76 / 192.48 |
| subscriptions/admin ADMIN | 200 | 8 | 12936 | 30.79 / 179.43 | 26.97 / 225.85 |
| subscriptions/admin USER | 403 | 8 | 728 | 10.94 / 130.11 | 13.47 / 137.59 |
| All reads | mixed | 56 | 36576 | 24.14 / 169.33 | 27.02 / 225.85 |

Nearest-rank p95 equals the maximum for each group of eight. Maxima across reads were 202.43 and 272.73 ms. The HTTP timer excludes listener ownership checks. Login response sizes were 499 and 500 bytes for USER and ADMIN respectively on both boots.

| Boot | Listener seconds | USER / ADMIN login ms | JVM cumulative CPU seconds before → after | Working set MiB before → after | Lifetime peak MiB at last sample |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 25.939 | 791.72 / 87.69 | 25.469 → 27.375 | 811.16 → 811.88 | 834.66 |
| 2 | 17.987 | 781.80 / 94.30 | 11.047 → 11.969 | 734.12 → 705.51 | 781.09 |

## Risks, rollback and follow-up

This was a shared local workstation. The JVM samples exclude MySQL and other processes. No sustained capacity, SLA, provider call, payment, external service, production readiness, crash under traffic or previous-version rollback was tested. The harness terminates the owned Java child after each drained workload, preserves the database between boots and then disposes of the entire temporary fixture. Revert only the two validation files' WI009 changes to reinstate WI120/WI135 behavior. Preserve all archived releases and records. Independently verify any rebuilt candidate against a separately reviewed digest and run mock write and rollback drills separately.
