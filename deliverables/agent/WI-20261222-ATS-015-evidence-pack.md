# Evidence Pack: WI-20261222-ATS-015

## Summary

Two reproducible synthetic review kits bind the stage D worker to the VPS and Windows monitor adapters. Verified locally by se on 2026-12-22 KST.

## Scope / DoD Check

- [x] Exercise in-memory authenticated SMTP, replay, owner rejection before claim and isolated PC monitoring.
- [x] Reserve fixed shares before fake submission, test holds and verify archive reproducibility.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261222-ATS-015-handoff.md) for se, engineering under .claude/config/context-injection-rules.json, tiers 0 and 1 required. MA supplied the scope and constraints.

| Tier | Reference | Purpose |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md | Engineering and reporting |
| 1 | docs/policies/security-policy.md, quality-gates.md | Local boundaries |
| 2 | docs/index.md, [REQ](../user/REQ-20261222-ATS-006.md), [design](../user/WI-20261222-ATS-003-summary.md) | Approved scope and routing |
| Task | scripts/nhn_mail/README.md, VPS.md, PC.md, [D review](WI-20261222-ATS-012-evidence-pack.md) | Pins, interfaces, recovery |

## Evidence Pointers

[Builder](../../scripts/nhn_mail/package_kits.py) pins stage D sources and dependencies, including the four JARs from WI010. [Runner](../../scripts/nhn_mail/package_runner.py) contains Plan, Reservations, Metered, run_vps and run_pc. [Checks](../../scripts/nhn_mail/test_package_kits.py) verify extracted kits, altered worker refusal at build and runtime, stale allocations, attempted resets, timeout, concurrency and continued backup observations on alert hold. [Operating notes](../../scripts/nhn_mail/package.md) cover restrictions. [Summary](../user/WI-20261222-ATS-015-summary.md).

## Commands & Outputs / Tests

Windows, Python 3.14.3 and Java 17.0.12. Local main at 207627434fa350a8908f9d4eb02d1115a9ce9496 with uncommitted files outside HEAD.

1. `python -B -m unittest discover -s scripts/nhn_mail -p 'test_package*.py' -v` passed 10/10 in 18.766 seconds after strengthening the peer ledger check.
2. `python -ISB scripts/nhn_mail/package_kits.py` twice verified identical SHA-256 values under build/WI-20261222-ATS-015.

| Kit | SHA-256 |
|---|---|
| PC.zip | 34d8f1dabf8891807d22c4075f380149a871837fd045adb8d6b5de289776c4ab |
| VPS.zip | c546ad80c9b9ebf421732f92ed9449eaf5b3a3e4e4ac4f1a68988ff8615333b6 |

## Risks / Rollback

Synthetic quotas partition an illustrative monthly ceiling. A separate two-unit TRIAL share is withheld from both kits. No real account-wide reconciliation, cost, activation, external service, production timeout, enrollment, schedule or delivery was checked. Each exercise starts fresh temporary state. Never use fresh state for an existing writer. Leave the kits disabled, preserve all existing claims and reconcile independently before any separately approved change. No dependent WI.
