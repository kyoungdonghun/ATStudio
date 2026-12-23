---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: re
category: guide
status: active
dependencies:
  - path: feature-trial/local-mixed-audio-controls.cjs
    reason: Offline limit checks
  - path: vps-selling-web/test_operator.py
    reason: Windows operator tests with synthetic inputs
  - path: test_sales_load.py
    reason: Offline sales request checks
---

# Offline rehearsal checks

Run these commands from the repository root on Windows. WI-034 used
Node 24.14.0 and Python 3.14.3. The checks require only their standard
libraries and the Windows user session for DPAPI. Use the commands as shown,
without a client configuration, credentials or a running service.

```powershell
node scripts/validation/feature-trial/local-mixed-audio-controls.cjs
python -I -B scripts/validation/vps-selling-web/test_operator.py
python -B -m unittest discover -s scripts/validation -p test_sales_load.py
```

| Check | Expected observation | What it exercises |
|---|---|---|
| [Audio controls](feature-trial/local-mixed-audio-controls.cjs) | One PASS line | Loopback URL rejection cases, reservations for concurrent work, timeout and a temporary stop marker. Passing an argument would start a separate client exercise. |
| [Operator tests](vps-selling-web/test_operator.py) | Six tests OK | Synthetic key roles, host and package checks, one-shot start and preservation of uncertain results. The test supplies a temporary control file and mocks process execution. `CANDIDATE_READY` and `REMOTE_START_EXIT_0` are simulated messages. |
| [Sales load tests](test_sales_load.py) | Nine tests OK | Request budgets, role checks, range bytes, truncated responses, duplicate fields, ownership loss and timeouts. The 1,003 requests in the plan are a calculation. These tests use mock responses. |

## Historical mixed audio fixture

The [Windows target](mixed-load/local_target.py) is the source behind the
[subscription example](../../deliverables/agent/WI-20261220-ATS-103-evidence-pack.md).
It generates a tone, creates an isolated MySQL database and seeds synthetic
member and administrator accounts. It starts a loopback application and writes
temporary client configuration containing credentials. Never retain or share
that configuration. The [audio client](feature-trial/local-mixed-audio.cjs)
combines browser playback and seeking with an original download and a test
upload. It enforces a 256 MiB accounting limit and a five-minute deadline.

The integrated exercise depends on the exact historical pilot JAR pinned by
[windows_roundtrip.py](synthetic-full-restore/windows_roundtrip.py), Java 17,
the [fixture helper](../reconstruction/retained-20261026/files/build/WI20261023-005-account-fixture/FixturePasswords.java),
MySQL 8.0, FFmpeg, Node 22+, Playwright and local Chromium or Chrome.
Keep the pin intact. A fresh build can have a different digest.
The offline checks above do not start the target, use an original recording
or demonstrate current download eligibility, throughput or restore success.

## Scope of reconstruction

Historical VPS load runners relied on a specific pilot UI, operator tools
and server state. The sales and receipt launchers required separate
deployment, forwarding and reconciliation procedures. Those tools remain
outside this exercise. For test design, separate read-only range checks,
synthetic writes, timeouts and unknown outcomes. Use the
[dated sales load evidence](../../deliverables/agent/WI-20261223-ATS-028-evidence-pack.md)
for the conditions of the earlier measurements.

The former one-track maintenance task for track 221 was a single-use action.
Its services, launchers, data access helpers, tests and Java sources are
excluded from this reconstruction. Keep the [packaging checks](../../build.gradle)
for the sales and B2 variants in place. A recovery exercise must preserve
the source catalog and reconcile the restored catalog independently.
