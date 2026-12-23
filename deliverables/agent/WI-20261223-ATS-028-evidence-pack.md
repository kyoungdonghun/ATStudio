# Evidence Pack · WI-20261223-ATS-028

## Summary

Independent CR review on 2026-12-23 KST confirmed WI026's byte totals and traffic arithmetic after tightening the local runner. [Handoff](WI-20261223-ATS-028-handoff.md) · [Summary](../user/WI-20261223-ATS-028-summary.md)

## Scope and DoD

- [x] Inspect body framing, role and release identity, timing, limits and stop conditions.
- [x] Repeat the 1,003-call workload once on Windows loopback after MA assigned the ports. Confirm cleanup and return port ownership.
- [x] Recompute estimates offline and separate them from measured payloads.

## Reference documents

Handoff context per `.claude/config/context-injection-rules.json`, cr [0, 1], local test review. React guidance is inapplicable.

| Tier | Pointers | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, naming, evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md, docs/architecture/system-design.md | Review and isolation |
| 2 | docs/index.md#current-decision-entry, [REQ003](../user/REQ-20261223-ATS-003.md), [REQ031](../user/REQ-20261220-ATS-031.md), [WI121](../user/WI-20261220-ATS-121-summary.md), [WI018](../user/WI-20261223-ATS-018-summary.md) | Release boundaries |
| 2 | [WI026](WI-20261223-ATS-026-evidence-pack.md), [traffic model](../user/WI-20261223-ATS-026-summary.md) | Baseline and assumptions |

## Evidence pointers

- [Runner](../../scripts/validation/sales_load.py#L29) now derives the count from the stages it executes, requires 1,003 calls and checks every worker count. The previous ceiling allowed 1,010 calls. The body read ceiling including oversize probes is 1,003 × 65,537 = 65,733,611 bytes, below 64 MiB.
- [Response validation](../../scripts/validation/sales_load.py#L37) previously accepted an unframed parseable prefix and JSON fields repeated with a valid final value. Require an exact Content-Length without transfer coding or chunked framing recognized by the HTTP reader. Reject duplicate fields before role and catalog checks. Check Bearer type and distinct access tokens, then match each profile by ID, email, role and verified flag via [shared assertions](../../scripts/validation/sales_read_restart.py#L101).
- [Offline tests](../../scripts/validation/test_sales_load.py#L11) cover malformed or missing lengths, missing final chunk, ambiguous JSON, swapped identity fields, duplicate login, oversize, corrupted ranges, release, incorrect status, worker and body budgets, ownership loss, timeout and slow reads.

## Commands and tests

Repository root on main at 7fec0b9010a6520ed86d68837b3e370bb53c867a with pre-existing local changes. The tested JAR matched the WI026 pin. No rebuild or assertion of source parity. Reproduction requires exclusive loopback access and the existing Windows JDK 17, local MySQL and FFmpeg setup. Stop on any failure.

~~~powershell
Get-FileHash build/sales-journey18-java/libs/*.jar
python -B -m unittest discover -s scripts/validation -p test_sales_load.py
python -B -m unittest discover -s scripts/validation -p test_sales_read_restart.py
python -B -u scripts/validation/sales_load.py
~~~

One source inspection command failed to parse PowerShell brace expansion before execution. Repeated with explicit paths. The five original runner tests passed before launch. The expanded tests passed 9 + 10. The runner remained unchanged while adding tests. One application trial, exit 0, PASS CLEAN, SHA256 74b12337b6163f620f2c291d2466ad38bfb017772eeb907258a9e1313a2e2c62. Runner SHA256 815a63f8f5d59e82e33bf16dd1ad980e2753d87dcc44bcbeebc3b89697f2e6ab.

## Results

Listener ready in 16.737 s. USER and ADMIN login took 612.40 and 71.55 ms and returned 499 and 500 bytes. Wall time includes pacing and ownership checks. Individual nearest-rank timings span the request through the bounded body read.

| Workers × rounds | Wall s | GETs | Bytes | p50 / p95 / max ms | JVM cumulative CPU s | Peak working set MiB |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| 2 × 1 | 0.728 | 14 | 70,275 | 70.98 / 125.05 / 125.05 | 10.734 | 819.50 |
| 5 × 1 | 0.397 | 35 | 174,924 | 30.80 / 38.73 / 39.01 | 11.016 | 819.50 |
| 8 × 1 | 0.400 | 56 | 281,100 | 30.83 / 38.05 / 38.76 | 11.156 | 819.50 |
| 8 × 16 | 60.383 | 896 | 4,497,600 | 22.55 / 34.24 / 44.43 | 13.891 | 819.50 |

Offline Python arithmetic confirmed 72 × 34,374 USER bytes plus 71 × 35,901 ADMIN bytes = 5,023,899 GET bytes. This includes 143 × (16,000 + 8,000 + 8,000) = 4,576,000 audio bytes across 429 exact 206 responses from a 33,061-byte MP3. A balanced million journeys gives 35.1375 decimal GB. Separately, [128 kbps](../../src/main/java/com/atstudio/atstudio/service/audio/FfmpegAudioEncoder.java#L53) × 180 seconds ÷ 8 gives 2.88 MB. The summary uses max(0, monthly audio GB − assumed allowance) × 70 KRW, all examples within the assumed first band. No provider verification.

Selected account fields, launch row, plan rows, transaction counts and media and receipt hashes matched before and after. Temporary root and listener cleared. No real account, external request, scheduled task, production change or Git write.

## Risks and rollback

Two identities, short audio, fresh connections and paced bursts limit extrapolation. No wire overhead, saturation, full client sessions or writes under load were measured. The three-second threshold runs after the body read. The eight-second socket timeout and cooperative 135-second deadline do not forcibly stop a slow stream at a fixed wall time. An outstanding wave may drain after failure. Fixture setup and disposal are outside this deadline.

To withdraw the changes, revert only WI028's plan, verification and test additions in the two Python files to their WI026 state. Retain both evidence records and do not use the earlier framing checks as proof of completeness.
