# WI-20261204-ATS-003 · Native synthetic restore workspace and resource monitoring

REQ-20261203-ATS-002. Depends on WI-20261204-ATS-001 and WI-20261204-ATS-002. The user's December 4 instruction authorizes a small synthetic isolation exercise on the same VPS while the live service and daily timer continue.

## Roles and acceptance

- Ops owns the sole SSH connection and installation/teardown, records fresh capacity, live service and timer identities before/after, verifies no overlap, imposes a strictly bounded workspace, execution deadline and independent resource watchdog. Run the agreed candidate against synthetic inputs only. Record two-set evidence and exact remaining state.
- SE owns native synthetic workspace implementation and package under the existing full_restore_prep path. Reuse the reviewed plan, test it locally and coordinate a single interface with ops; explicitly size filesystem, RAM, CPU, tasks and time. No privileged clone services. Use only verified runtime inputs.
- RE owns the synthetic app/DB fixture and independent checks for access denial and resource limits using inert canaries and bounded workload in the trial group, ordinary HTTP/DB behavior, resource metrics, and cleanup. Communicate required integration and review the bundle before execution.

Use Tier 0 docs/standards/core-principles.md, documentation-standards.md, development-standards.md and glossary.md, Tier 1 docs/policies/security-policy.md and quality-gates.md, Tier 2 WI001 and WI002 evidence packs, scripts/deployment/backup/full_restore_prep and scripts/validation/synthetic-full-restore. Report exactly which checks ran where. Never retrieve actual backup payloads, change live DB/app/backup timer/firewall, involve external mail/payment, or use production private credentials as fixtures. Preserve failed attempts and all unrelated assets. Separate stage/inspection from any start, scope cleanup to exclusive trial paths and identities, use prior handoff and evidence-pack format.
