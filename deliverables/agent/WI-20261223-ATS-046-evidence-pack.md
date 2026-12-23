# Evidence Pack · WI-20261223-ATS-046

## Summary and scope

2026-12-23 KST · QA · [REQ006 D](../user/REQ-20261223-ATS-006.md) · [Handoff](WI-20261223-ATS-046-handoff.md) · [Summary](../user/WI-20261223-ATS-046-summary.md)

One Windows loopback trial passed all 1,750 calls with 308.656 seconds of paced load over two boots. Controlled restart through full serial checks took 25.489 s. The same disposable DB stayed online. Scope covered the scheduled mix, tail latency, throughput, payloads, stop conditions, post-restart assertions and cleanup.

## Reference documents

Handoff context per `.claude/config/context-injection-rules.json` for qa [0], local testing.

| Tier | Pointers | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, naming, tests and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md, docs/architecture/system-design.md | Isolation, gates and ownership |
| 2 | docs/index.md#current-decision-entry, docs/current-operations.md, [REQ006](../user/REQ-20261223-ATS-006.md), [REQ031](../user/REQ-20261220-ATS-031.md), [WI032](../user/WI-20261223-ATS-032-summary.md), WI024–031 evidence, especially [WI028](WI-20261223-ATS-028-evidence-pack.md) | Existing release pin and prior limits |
| 2 | scripts/validation/sales_held_operations.psv, deploy/single-vps/runbooks/sales-readiness.md | Scope exclusions and limits on recovery claims |

The handoff's React and frontend guidance does not apply to this Python and local HTTP trial.

## Changes and commands

Windows, Python 3.14.3, Java 17, disposable MySQL 8.0, existing FFmpeg and cached Java dependencies. Main at `2a37d8d59adde65b9ab0099c6b94745ad971eb1c` with concurrent work and pre-existing changes. A pinned artifact was used without rebuilding or asserting source parity.

~~~powershell
Get-FileHash build/sales-journey18-java/libs/*.jar
python -B -m unittest discover -s scripts/validation -p test_sales_load.py
python -B -m unittest discover -s scripts/validation -p test_sales_read_restart.py
python -B -m unittest discover -s scripts/validation -p test_sales_sustained.py
python -B -u scripts/validation/sales_sustained.py
~~~

Run only with exclusive loopback port 18083 and no other trial using that port. The [new runner](../../scripts/validation/sales_sustained.py) reuses WI028's [HTTP checks](../../scripts/validation/sales_load.py#L43), [Windows child launcher](../../scripts/validation/sales_read_restart.py#L72) and [isolated fixture](../../scripts/sales_migration/rehearse.py#L32). No changes to these dependencies. SHA-256 at execution follows.

| File | SHA-256 |
| --- | --- |
| Pricing JAR | `74b12337b6163f620f2c291d2466ad38bfb017772eeb907258a9e1313a2e2c62` |
| sales_sustained.py | `56d3df2a2be3507842e3a1e6ea25ba0b7259aab04f11287056486e7a453a3ad1` |
| test_sales_sustained.py | `d45cf44141165b65e7d5e75456bbc6b4487db4d78a89d1b7a22220ba0a2ae576` |
| sales_load.py | `815a63f8f5d59e82e33bf16dd1ad980e2753d87dcc44bcbeebc3b89697f2e6ab` |
| sales_read_restart.py | `9a9e55e4b5375a8561a8aa13e5e1734b15556bca0ccdb99a19e7303a61014f64` |

## Tests and limits

Existing suites passed 9 + 10 tests before launch. One initial offline error in the [new tests](../../scripts/validation/test_sales_sustained.py) involved a plain Mock that did not support path division. Using a Path with mocked digest fixed it. Targeted `-k db_checks` and the original six tests passed. Added `-k restart_guard`, then all seven passed. Test changes during the run did not alter the running harness.

- [Plan](../../scripts/validation/sales_sustained.py#L25) rotates nine cases over 144 batches per interval. Each batch mixes 4, 6, 8 or 6 workers on alternating 0.86 and 1.30 second intervals. The paced portion includes admission and listener checks. Each case runs 96 times per interval. Each boot adds two fresh logins and nine serial probes, excluded from paced metrics.
- Maximum 1,750 calls × 65,537 bytes read including the oversized-body sentinel gives 114,689,750 bytes, below 110 MiB. Latency spans a fresh request through bounded body read. Percentiles use nearest rank. The payload byte count excludes headers, request bodies and wire overhead.
- [Admission and stop checks](../../scripts/validation/sales_sustained.py#L73) include child and loopback listener ownership before each batch, release header, framing, duplicate JSON fields, exact roles and denials, prices, track, and exact bytes and range headers. Stop on first observed error. Admitted requests may drain. No automatic retries. Reject schedule lag at 0.8 s, interval outside 150–160 s or any response above 3 s after reading. The 8 s socket timeout and 450 s cooperative deadline do not forcibly interrupt in-flight operations. Fixture creation and disposal fall outside that deadline.

## Results

One application trial, exit 0, PASS CLEAN. No unexpected responses, deadline violations or retried requests. Exit and state checks passed twice. Temporary root removed and final listener count independently checked as zero. Trial duration from before the first launch through final state checks was 358.265 s.

| Paced reads | Wall s | GET/s | Count | Body bytes | p50 / p95 / p99 / max ms |
| --- | ---: | ---: | ---: | ---: | --- |
| Before restart | 154.378 | 5.597 | 864 | 3,477,216 | 20.75 / 37.22 / 72.55 / 93.73 |
| After restart | 154.277 | 5.600 | 864 | 3,477,216 | 15.99 / 30.48 / 38.45 / 45.65 |
| Combined | 308.656 | 5.598 | 1,728 | 6,954,432 | 18.14 / 34.77 / 51.75 / 93.73 |

Totals use unrounded intervals. Including 22 login and probe requests, 1,750 responses returned 7,028,872 bytes with p50 / p95 / p99 / max of 18.26 / 36.04 / 68.37 / 766.02 ms. Paced reads included 960 HTTP 200, 576 exact HTTP 206 slices (6,144,000 bytes) and 192 expected HTTP 403 responses. Re-summing the 18 printed groups matched all paced byte, request and denial totals.

| 96 reads per interval per case | Bytes per interval | Before p95 / p99 / max ms | After p95 / p99 / max ms |
| --- | ---: | --- | --- |
| Track catalog | 41,952 | 36.45 / 81.21 / 81.21 | 27.56 / 36.06 / 36.06 |
| Plan catalog | 155,232 | 36.24 / 80.74 / 80.74 | 27.67 / 39.57 / 39.57 |
| Range 0–15999 | 1,536,000 | 42.22 / 79.75 / 79.75 | 32.3 / 39.49 / 39.49 |
| Range 24000–31999 | 768,000 | 45.53 / 87.56 / 87.56 | 35.56 / 45.4 / 45.4 |
| Range 8000–15999 | 768,000 | 45.7 / 93.73 / 93.73 | 29.34 / 45.65 / 45.65 |
| Member profile | 21,984 | 36.15 / 68.37 / 68.37 | 31.87 / 35.85 / 35.85 |
| Member admin denial | 8,736 | 23.2 / 34.01 / 34.01 | 24.52 / 30.16 / 30.16 |
| Admin profile | 22,080 | 36.15 / 71.06 / 71.06 | 31.06 / 39.59 / 39.59 |
| Admin plans | 155,232 | 42.21 / 58.21 / 58.21 | 36.6 / 42.92 / 42.92 |

| Boot | Launch to listener s | Through serial checks s | Login and probe bytes | JVM cumulative CPU s before / after paced reads | Peak working set MiB |
| --- | ---: | ---: | ---: | --- | ---: |
| Initial | 19.996 | 21.740 | 37,220 | 14.188 / 19.047 | 766.78 |
| Restart | 23.266 | 25.489 | 37,220 | 20.500 / 23.688 | 796.42 |

## Recovery and remaining risks

The [restart path](../../scripts/validation/sales_sustained.py#L125) stops the owned JVM by child handle only after a drained interval, confirms exit and absence of its listener and checks the [same fixture](../../scripts/validation/sales_sustained.py#L40). The second JVM starts on loopback with the same temporary database. The timer starts just before exiting the first launch context. It covers exit, intermediate state checks, another boot, fresh login for each identity, all nine serial checks and listener ownership. This is a controlled recovery observation with a request gap. No requests were active at shutdown.

Both post-exit comparisons include DB name, port, bind address, disabled event scheduler, launch binding, server UUID, account identity and verification fields, plans, selected track fields, receipt, source WAV, MP3 and JAR. Orders, subscription payments, entitlements, billing notices, licenses, downloads and user subscriptions remained empty at the checkpoints. Login can update session state. These selected checks do not claim every table or token remained unchanged.

Two synthetic identities shared the workload. The audio is a two-second, 33,061-byte MP3. Range slices check seeking over HTTP. No browser playback, production network, payment or mail service, write-heavy workload, saturation point, cross-host restore, failover under active traffic or approved recovery objective was tested. Retain these limits when comparing with WI028's shorter, differently paced workload.

## Rollback and follow-up

Remove only the two new Python files to withdraw the harness. Preserve the handoff, summary and evidence. Existing pins, schedules, access settings and application files are unchanged. WI049 owns independent review under REQ006.
