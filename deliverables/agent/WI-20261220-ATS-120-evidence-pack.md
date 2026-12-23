# Evidence Pack WI-20261220-ATS-120

## Summary and scope

RE, 2026-12-20 22:57 KST. Windows local main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus working changes. [REQ-031](../user/REQ-20261220-ATS-031.md) original step 16, [handoff](WI-20261220-ATS-120-handoff.md), [summary](../user/WI-20261220-ATS-120-summary.md). PASS for a small mixed read and a controlled child replacement with the same synthetic database and media.

## References

MA handoff tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md, tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md, tier 2 docs/index.md, docs/templates/eval-report-template.md and .agents/skills/react-best-practices/AGENTS.md. Context includes WI111 and WI119 recovery and closure evidence, WI114 and WI115 renewal controls. [WI112](WI-20261220-ATS-112-evidence-pack.md) pinned the package and [WI116](WI-20261220-ATS-116-evidence-pack.md) released the ports before execution.

## Patch and repro

- [New Windows harness](../../scripts/validation/sales_read_restart.py#L36) SHA-256 prefix b5950e3b0add. Checks single loopback listener on 18083 against live child before each request. Uses [migrated disposable fixture](../../scripts/sales_migration/rehearse.py#L148) once, reserved loopback-only mail and payment destinations, pricing journey mode, same JAR SHA-256 b1e57e90f8c67f1a6c85914225bb9fdc568f00883ea4576d460af416b6b5f369 on both boots.
- [Read checks](../../scripts/validation/sales_read_restart.py#L80) and [snapshot](../../scripts/validation/sales_read_restart.py#L142) compare one Demo track, exact 351-byte MP3 range and Content-Range, member email and role, stable user IDs, nicknames, verification and roles, same database UUID, receipt, original WAV and MP3 hashes. Login writes session state. The measured workload uses GET only.
- [Unit tests](../../scripts/validation/test_sales_read_restart.py#L8) SHA-256 prefix e67147f1f7cb. From repo root with the existing JDK 17, FFmpeg, MySQL and pinned build, reserve 18083 exclusively.

~~~powershell
python -B -m unittest discover -s scripts/validation -p test_sales_read_restart.py
python -B -u scripts/validation/sales_read_restart.py
~~~

## Tests and direct console results

4/4 unit tests passed. First runtime attempt exited 0 PASS CLEAN. Three simultaneous client workers, each making eight sequential reads per boot. Two anonymous workers for list and range, one member for profile. All 48 reads and two synthetic logins succeeded. Body bytes exclude headers and transport. Each body capped at 65536 bytes. Read latencies measure HTTP request through body read, excluding listener checks, using nearest rank across 24 reads per boot.

| Boot | Listener seconds | Read bytes | p50 / p95 / max ms | Login bytes | Login ms |
|---|---:|---:|---|---:|---:|
| 1 | 16.575 | 8136 | 34.99 / 90.42 / 116.86 | 499 | 574.62 |
| 2 | 18.252 | 8136 | 31.57 / 115.31 / 136.15 | 499 | 689.76 |

Total 17270 response body bytes. Both starts, reads, child stops and comparisons took 38.299 s within the 120 s workload window excluding fixture setup and disposal. Checked listener release and temporary root removal.

## Limits and rollback

Windows Popen.terminate targeted the retained child handle after reads drained, followed by wait and listener checks. Spring graceful shutdown was not established. Fresh login each boot. No proof of session or billing key continuity, crash recovery, restore, external services, production capacity, SLO or VPS performance. WI121 should retain these limits and original step 18 HOLD. Withdraw only the two new scripts and WI120 reports to revert. No shared code, operational data or Git writes.
