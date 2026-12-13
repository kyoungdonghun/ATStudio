# Evidence Pack · WI-20261213-ATS-082

[Handoff](WI-20261213-ATS-082-handoff.md) · [REQ007](../user/REQ-20261213-ATS-007.md) · [Summary](../user/WI-20261213-ATS-082-summary.md) · [MA field evidence](WI-20261213-ATS-082-field-addendum.md)

## Summary and scope

The CR reviewed the B2 evening backup, scoped retirement, PC monitor and transport on 2026-12-13 KST. All 42 final component checks and four additional local checks passed. The MA owns the field observations. The CR used synthetic material exclusively and performed no deployment, secret retrieval, external requests, email submission or repository operations.

## Reference documents

The handoff supplied the project's context injection rules for independent review.

| Tier | References | Use |
| --- | --- | --- |
| 0 | Core principles, development standards, documentation standards and glossary under docs/standards | Evidence preservation, bounded effects and terminology |
| 1 | Security, quality gates and access control in docs/policies | Ownership, restricted transport and failure boundaries |
| 2 | AGENTS.md, .claude/config/context-injection-rules.json, docs/index.md, ADR-20261212-001, REQ003–007 and WI029/032/033/038/078/079–083 per handoff | Trial scope, source identity and cross-layer comparison |

## Findings and evidence pointers

All reviewed scripts below are under [b2_evening_live](../../scripts/deployment/b2_evening_live). Identifiers are SHA-256 prefixes.

| Subject | Review |
| --- | --- |
| WI079 cleanup.py 9ffa1392a48f | Four fixed targets only, two Restic ciphertext trees, isolated extraction and replay public media. Independent initial receipt, full old listing, per-file checks, lock and service state, inode and open-reference checks precede retirement. The utility contains no remote write or pruning path. The claim and per-target receipts survive interruption. |
| WI083 route.py 2e67eced2450 and route_handler.py 9a7cd5049b79 | The pinned nginx site supplies the existing single-PC restriction. Ten exact routes use a Unix listener, dedicated authorization, time-limited status proofs and one exclusive signed ticket per date. Installation includes a prior-site exchange and rollback guard. |
| WI081 pc_monitor.py 744f9541f8ee and pc_install.ps1 cd985f7c74ee | Local DPAPI claim precedes ticket submission. Separate challenge and receipt MACs, ticket digest binding, never replay after unknown submission, up to eight receipt inspections and at most one alert claim per scheduled date. Seven 22:53 and 22:58 KST pairs, hourly polls from 23:35 and logon catch-up in an interactive limited task. |
| WI080 server.py d6f2494f3c0a and server_worker.py eb98c24c2a21 | Fixed December 13–19 23:00 KST timer, no missed-run replay, separate prefix, prior inventory pinning, one claim, 52-table validation, ledger comparison, 12 GB logical content bound and upload checks. The service requests 1 GiB memory, no swap, 100% CPU quota and 1,750 seconds runtime. |
| WI080 server_recovery.py f31a53cce8ed | Recovery needs the verified initial archive and the selected daily delta. Reassembly verifies input and output hashes and excludes removed media. The result remains quarantined. A later, independent and fresh exclusion witness and replay are still necessary before reopening. |

### Correction

The reviewed first worker 820393aa993d wrote plaintext SQL and exclusions into the staging directory and a success receipt before temporary directory teardown. A hard stop could leave plaintext files. A cleanup failure could yield success despite an abnormal worker exit. The WI080 owner moved both inputs to memory, capped the SQL stream at 16 MiB and moved completion and success receipts after teardown with a second guard. A synthetic post-publication teardown fault retained the claim and produced neither a done marker nor a successful receipt.

## Commands and results

The local Windows scratch area was build/WI-20261213-ATS-082. Run Python in isolated mode with site initialization and bytecode writes disabled. Put the script directory on sys.path, set tempfile.tempdir and server_test.SCRATCH to the scratch path, then run unittest via loadTestsFromModule for the listed modules.

| Local record | Evidence |
| --- | --- |
| checks.log | Initial 40/40 checks. The unchanged suites were test_cleanup 8, pc_test 13 and route_test 9. The original worker contributed 10 checks. |
| worker.log | After the correction, the old test fixture still supplied paths for SQL and ledger. Nine of ten passed. The stale fixture failed during the synthetic Restic write. |
| worker2.log | Updated server_test.py d981403316ad passed 12/12, superseding the original 10. Checks include real local Restic encryption and reassembly against a synthetic object store, JCE history append for two withdrawals, stale data rejection and dump size refusal. |
| extra.py and extra.log | python -I -S -B build/WI-20261213-ATS-082/extra.py passed 3/3. Java dry validation of all four alert reasons, empty and oversized dump refusal and one PC-to-route-to-worker roundtrip using synthetic Java Ed25519, OpenSSL, DPAPI and the actual HTTP parser. Linux-specific descriptor and ownership checks were simulated. |
| teardown.py and teardown.log | python -I -S -B build/WI-20261213-ATS-082/teardown.py passed the injected teardown failure test. Locking, source and storage interfaces were simulated. |

## Risk and rollback

The PC must be online and signed in during the signing window. A missed signing window cannot be made up later. An incomplete claim, storage mutation, busy media source or stale history can block future publication until evidence is reconciled. The monitor checks a dated result. It cannot certify unseen changes or safely authorize reopening by itself. The daily store depends on the preserved initial point, and the seven captures do not establish ongoing protection after December 19. Billing, actual first scheduled success, independent off-site recovery, alert acceptance and inbox delivery are outside these local checks.

If intervention is necessary, preserve claims, original recovery points, published objects and withdrawal records. Disable only the owned B2 timer and matching Windows task. Reconcile the protected journals with actual remote state before retrying a failed write. The prior site can be restored only after verifying both pinned copies and the socket state. Deleted scratch copies can be reconstructed only in an isolated, authorized restore.
