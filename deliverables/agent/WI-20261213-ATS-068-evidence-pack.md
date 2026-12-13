# WI-20261213-ATS-068 · Host adapters review

[Handoff](WI-20261213-ATS-068-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-068-summary.md)

## Scope and evidence

2026-12-13 KST. Independent local cr review of [WI065](WI-20261213-ATS-065-evidence-pack.md), [WI066](WI-20261213-ATS-066-evidence-pack.md), [WI067](WI-20261213-ATS-067-evidence-pack.md). Windows main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus working changes. Production module hashes agreed with these packs. No private inputs, SSH, real identities or Git writes by reviewer.

- [x] Compared the DB, service and archive contracts, receipts, protected credentials and replay inputs. A synthetic WI065 member login passed through WI067 environment and approval bytes to the actual WI056 launcher configuration. Verified DB fields, ledger, app and runtime pins and exclusion of both TEST keys from the environment file.
- [x] Independently reran isolated tests in scripts/deployment/b2_cutover_host using python -I -B -S with each filename below. No coordinator, service activation, remote writes or external delivery test was inferred.

| Script | Result |
|---|---|
| test_provision.py | Boot order verified and four negative cases rejected |
| test_database.py | Independent disposable four-MySQL run exited 0. Exact grants, unfenced refusal, migration, enrollment, point and replay |
| services_test.py | Nine passed, 4.033 s. Synthetic fencing, activation, previous service recovery, quarantine and ambiguous OPEN |
| point_owner_test.py | Three passed, 89.552 s. Sixteen frames, ten encrypted synthetic objects totaling 79,969,849 bytes plus one independent ledger object. Lost first acknowledgement, bad frames and damaged receipt refused |

Reproduce the additional pairing using services_test.Test's test_activated setup and fence, database._login for b2 with a synthetic 64-hex password, stage_activation, parse the modeled non-toss.env fields and approval.json minus storage, then invoke launcher.configuration with the TEST fixture's canonical envelope. Check the three DB fields, ledger argument and entry.PINS.

MA separately reported isolated Linux checks at 12:19, 12:22 and 12:26 KST including enrollment of 30 and replay to 29 after a synthetic withdrawal, PC enrollment verified UNBOUND at 12:29 and host owner, mode, authentication and region prechecks. These observations do not establish production recovery.

## Risks and rollback

The transport supervisor must enforce a continuous exclusive fence, separate site-enabled and no-site processes, distinct replay media, original source commitments, credentials and fresh external references. Complete WI066 while bound before Services.activate. The latter consumes its local claim before calling approved_open and that callback must verify an existing decision. No automatic replay or rollback after an unknown outcome. Keep claims and both generations isolated on uncertain enrollment or OPEN. Never resume B1 after possible sealing. Only independently proven pre-admission recovery is eligible. Confirm the actual service probes in order without generating real transactions. Further release work remains in REQ006.

## References

Injected .claude/config/context-injection-rules.json context for cr in the linked handoff. Tier 0 core principles, documentation and development standards, glossary. Tier 1 security, quality and access policies. Tier 2 AGENTS, docs/index, React guidance, ADR-20261212-001, REQ003–006, WI029, WI032–033, WI038, WI061, WI064–067, b2_cutover_host. Only this evidence, summary and REQ status edited by reviewer.
