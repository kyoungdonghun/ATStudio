# WI-20261220-ATS-032 · Frozen source projection

2026-12-20 KST. SE on local Windows main 2076274 with uncommitted work. [Scope](../user/REQ-20261220-ATS-011.md) · [Handoff](WI-20261220-ATS-032-handoff.md) · [Table matrix](WI-20261220-ATS-026-evidence-pack.md) · [User summary](../user/WI-20261220-ATS-032-summary.md)

## Scope and evidence

- [x] [project.py](../../scripts/sales_migration/project.py) projects a frozen, reviewed post-closure source into a fresh sales schema. It checks 52 and 62 table inventories, schema fingerprints, approval snapshot, status, role, disposition, visibility, queues, file roots, SHA-256, generation and ISRC. A reviewed unlinked listening-only recording has no sales registration. Missing linked identity stops transfer.
- [x] Only the 12 named catalog/editorial tables can transfer. Unknown site settings block this first implementation. Only verified local password administrators are eligible. Review covers entire eligible tables via source digest. No arbitrary per-row selection. A different owner type, mixed approved/unapproved notices or nonempty settings needs a reviewed projection before real use.
- [x] Allocate source high-water marks on the empty target before DML. Stage referenced files once per key. Clear refresh authority on projection. Compare copied fields and row counts before resetting target track plays/downloads and recounting both like totals. Write the launch row and counters in one transaction. Reserve before data insertion and attest after commit with exclusive file creation.
- [x] [rehearse.py](../../scripts/sales_migration/rehearse.py) creates a temporary loopback MySQL 8.0.45 process using no defaults, a new datadir, disabled event scheduler, temporary random credentials and verified datadir. It loads schema.sql on both empty schemas and the three sales SQL assets on the target only. Seed only the synthetic source. After transfer create the synthetic buyer. Only the integration harness has the temporary administrative SQL callable. The business user has application DML and control read access.
- [x] [test_rehearse.py](../../scripts/sales_migration/test_rehearse.py) covers evidence mismatches, interrupted launch, recovery and preserved counters.

## Injected references

| Tier | Documents | Purpose |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md | Scope and reporting |
| 1 | docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md | Isolation and verification |
| 2 | docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/index.md, WI024–030 | Design and integration |

Routing per .claude/config/context-injection-rules.json, se, local migration.

## Commands and results

- python -B scripts/sales_migration/rehearse.py produced six plans, one track and two users after synthetic signup fixture insertion. This initial smoke preceded the final launch digest and listening-only changes.
- python -B scripts/sales_migration/test_rehearse.py -v passed three scenario tests twice. The final run took 80.581 seconds after canonicalizing the snapshot hashes. The first full projection includes 15 refusal subcases plus queue and same-length file drift. Source counts 77/88 survived, target counts reset to 0/0, actual like totals both 1. Reinitialization refused after new activity, including totals equal to the old values. SQL check failure rolled back all inserted content and receipt. Interruption after commit left the reserved state and withheld the final receipt. Both paths refused replay.

## Boundaries and rollback

Local synthetic proof only. The approval digest and reviewed catalog are test inputs from the fixture. Files are placeholder bytes, not media playback evidence. Closure, provider retirement, exclusion of writers and prior protected review are assumed inputs. Same-host files model the independent journal protocol but do not establish durable external custody, backup restoration, physical isolation, live erasure or disaster recovery. The source must remain frozen. An interruption requires inspection, not a second launch. Discard only the temporary instance on exit, never restore a pre-erasure source onto sales. No operational access, credentials, schedules, billing or deployment.
