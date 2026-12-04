# WI-20261204-ATS-002 · Prepare an isolated full restore beside the friends pilot

REQ-20261203-ATS-002. Depends on WI-20261203-ATS-010 and WI-20261204-ATS-001. The Dec 4 user instruction authorizes sizing, isolation configuration and synthetic verification. A real snapshot restore is a later decision.

## Scope and owners

- SA measures logical input, simultaneous working space, memory, reserves and schedule constraints against the recorded snapshot and VPS observations. Own the evidence pack and user summary.
- SE prepares an executable/safely inspectable isolation configuration for a full-size same-host rehearsal and validates it with synthetic data. Reuse the existing strict restore utility where applicable. Preserve its original safety gates. Own deployment/backup configuration and focused tests under a dedicated new path.
- RE independently exercises the application, a database and media using synthetic data with private disposable local resources where available; examine effective isolation and identify native prerequisites. Own dedicated local validation scripts if needed. Coordinate interface and evidence with SE and SA.

## Acceptance and boundaries

Size data, database, staging, verification, logs, disk and RAM headroom independently; label measurements, allowances, unknowns and required fresh checks. Separate source/storage retrieval from isolated database/app execution. Prevent access to live credentials, live writable paths, live DB/socket, outbound mail/payment, public ingress and real schedules. Verify positive synthetic recovery and representative isolation, failure, cleanup and capacity cases. Identify which OS/runtime enforced each result. No reading/restoring actual object payloads, changes to the pilot, scheduler, ingress, or real providers. No cost, external transfer, deployment, real restoration, shutdown or repository push. Preserve unrelated work and use individually owned temporary targets.

## Context and outputs

Tier 0: docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md in the same directory. Tier 1: docs/policies/security-policy.md and quality-gates.md. Tier 2: parent REQ, WI010 full capture and WI001 timer evidence, deploy/single-vps/backup/ONLINE-RESTORE.md and scripts/deployment/backup/online_restore.py. Evidence owner writes both WI-20261204-ATS-002-evidence-pack.md and corresponding user summary with reproducible commands, actual results, holds and next decision.
