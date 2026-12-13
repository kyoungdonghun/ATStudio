# Evidence Pack — WI-20261213-ATS-003

2026-12-13 KST · qa-integ · Windows Python 3.14.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus shared local changes.

## Summary and DoD

- [x] Added Windows one-shot PC operations and tested the signed witness, mutually authenticated transport, worker and receipt chain with synthetic data.
- [x] Checked time boundaries, pin drift, command framing, ambiguous deposit and alert results, damaged and missing state, late retries and conflicting receipt originals.
- [x] Preserved earlier evidence, packages and B1. No external connection, payment, live data, enrollment, actual send, task installation or Git write.

## Reference documents

[Handoff](WI-20261213-ATS-003-handoff.md) under .claude/config/context-injection-rules.json for qa-integ, isolated integration testing.

| Tier | Inputs |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | docs/index.md, [REQ001](../user/REQ-20261213-ATS-001.md), evidence-pack-standard, eval-report-template, December 12 WI001, 020, 021, 024, 028–049 pointers. No frontend change. |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b1_final,b2_evening,b2_evening_pc}, WI036, WI041–043 build pointers. [WI048](WI-20261212-ATS-048-evidence-pack.md) pins WI045, WI046, WI047/03 and OpenSSL. [Signer](WI-20261213-ATS-001-evidence-pack.md) and [TLS](WI-20261213-ATS-002-evidence-pack.md) cover the new peers. |

## Evidence pointers

| Changed path under scripts/deployment/backup/b2_link | SHA-256 |
|---|---|
| [pc_runner.py](../../scripts/deployment/backup/b2_link/pc_runner.py) | 92a73753ac16d4fe05dbb52cf3a6846846bd223479cfa0a574982dc05963b086 |
| [test_pc_runner.py](../../scripts/deployment/backup/b2_link/test_pc_runner.py) | 1d775e9cd7b39e59bc1ee370f45f1e6dfd4d887da9d9f8ce29285f41db147686 |
| [README.md](../../scripts/deployment/backup/b2_link/README.md) | 492f652ffb986a0571f5b48bd34dd66b7ea984a84f1f662ed51a49fbbecab5e7 |

The test checks the WI048 stages and memory HTTPS sources before import. stages.verify() verifies the ZIP and member digests. The signed data originated in a fresh Windows child using signer_bridge.issue with WI047/03, mock POSIX checks, synthetic heads and a fixed clock. The PC opens WI046 directly, uses local OpenSSL verification and reopens SQLite files on every operation. The test changes only the TCP destination to loopback for WI002 and substitutes the recipient path checks. No witness signing key enters the runner. The WI047/03 synthetic worker used 28 OpenSSL verification calls. Seven December 13–19 originals matched the persisted records after in-memory HTTPS. One second before each due time the PC returned no event.

## Commands and tests

Run `python -I -B -S scripts/deployment/backup/b2_link/test_pc_runner.py -v` from the repository root. Use separate interpreters for signer-only and PC tests to isolate package names.

Initial 4/4 passed in 27.839 s. [Expanded](../../build/WI-20261213-ATS-003/runner.log) 7/7 passed. [Stderr check](../../build/WI-20261213-ATS-003/final.log) 8/8 passed in 56.547 s. Excess stdout could wait for stderr EOF for the full timeout, so the runner now rejects excess before that wait.

[Final bounded run](../../build/WI-20261213-ATS-003/bounded.log) SHA-256 5faa75bc49f8e8e5b7708863d25b7a9f3d9490c43933f61ce8eaa8b46e0bab16 passed **8/8 in 25.888 s** with zero skips or failures. A one-byte stderr signal rejected a valid frame. A lost deposit reply preserved DELIVERY_UNCERTAIN after a successful comparison. Eight hourly missing observations produced one LOCAL_ONLY claim. An injected alert callback raised a timeout once and the second observation retained SUBMISSION_UNCERTAIN without another call. See [Korean summary](../user/WI-20261213-ATS-003-summary.md).

## Risks and rollback

The observation summary covers receipts only. Independent launcher and approval custody, private ACLs, ingress, clock synchronization, service availability, release reconciliation, actual backup and restore remain unverified. A fully rolled back valid journal needs independent detection. Withhold the new caller on discrepancy and preserve each claim, partial file and receipt. No operational reversal. No dependent WI in this handoff.
