# WI-20261213-ATS-076 | Preserve the pre-admission attempt

[Assignment](WI-20261213-ATS-076-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-076-summary.md)

## Summary and boundary

2026-12-13 KST. SA, local Windows. Added a private, one-shot reconciler with a separate read-only verification branch. The MA reported a Java stop status of 143 after nginx stopped, recovery of the original service set, three running empty staging DBs and a seven-entry journal ending at the stop claim. This assignment only covers those exact pre-admission artifacts. The author did not connect to the VPS, access private operational data or run a field action.

## Acceptance

- [x] Verify the original B1 identity, matching stage and database source pins, unchanged service units, sender and loopback health under the operations lock. Accept the old retired guards only when they match WI067 exactly. No stop or restart of a B1 unit is permitted.
- [x] Re-render the release, helper, original DDL and five migrations, policies, offline fragments and staged bridge. Match the bridge through both its owner marker and the offline launcher. The B1 bridge cannot serve as the staging target. Require an empty staged user area, no admission claim, the untouched header and the exact journal set.
- [x] Require distinct server UUIDs, the fixed three staging units, PID/cgroup/socket ownership, original grants, built-in and provisioned principals only, no other DB sessions and no tables, triggers, routines or events in the application schema. Check all physical entries, including the known MySQL system data inventory and metadata, before stopping any unit.
- [x] Revalidate each source immediately before its stop. Require stopped state, no listener, no socket residues and an independently inspected offline tree. Compare the regular files by content after the same-device, no-overwrite moves. Preserve the five volatile unit fragments on disk as well as moving each into the protected runtime archive. Retain the original journal and claims.

## Artifacts

| File under scripts/deployment/b2_cutover_host | SHA-256 |
|---|---|
| stage_archive.py | cc42522ace48ea3e9abc50692400d897e732ae93b228816a93608dbd3d1f8ec3 |
| test_stage_archive.py | 647fb1afc95cc0f43015054bcfea5f73d11152e6751823de35d0e6a56ac96a72 |

Only a supervised, pinned receiver can supply the WI074 payload root. The private entry is stage_archive.main(root, execute), with an exact boolean. Its false result is archive-verified and cannot assert a move. Its true result is archived only after the 27 bounded roots have been moved and verified and the three staging services have been unloaded, with B1 probes and no residual staging listeners. The temporary input scratch directory is managed by the caller. Release data, configuration contents, identifiers, credentials and private pins are excluded from the status stream.

## Tests and reproducibility

~~~powershell
python -I -S -B scripts/deployment/b2_cutover_host/test_stage_archive.py Structures.test_preserve Structures.test_shutdown_tree
python -I -S -B scripts/deployment/b2_cutover_host/test_stage_archive.py
~~~

Use the WI046 release fixtures, WI067 service model and WI074 import layout. The first run passed nine tests and failed the regular file relocation test. The leaf checker returned a bare inode pair where the move guard expected a pair plus child evidence. The corrected leaf returns an empty child tuple. The focused rerun passed with an additional synthetic post-shutdown database tree. All 11 final tests passed in 0.405 seconds. Logs are build/WI-20261213-ATS-076/initial.log and verified.log. These local tests use actual disposable files and mocked Linux ownership, service and SQL responses. They include wrong identity, non-empty DB, extra claims and files, marker mismatch, occupied destination, unconfirmed stop, duplicate invocation, controlled preservation and content change. Remote checks and execution belong to the MA. The original check-only validation on the target preceded the leaf correction.

## Failure reconciliation and rollback

The disk and runtime archives are exclusive directories named atstudio-b2-archive-WI076 under /var/lib and /run, respectively. Entries use part-NN in lexicographic order of the approved absolute source roots. The disk archive contains the one-shot claim, saved-NN checkpoints, persistent copies of runtime units and a completion marker only after the final checks. Retain both archives, including all transient claims, if any check fails. In particular, an unexpected MySQL shutdown layout must be inspected before continuing. Compare presence and identity on both sides of every move. Never retry a stop or move on an uncertain result. Any later restoration must verify absent original targets and preserve this historical attempt. A code rollback alone cannot reverse process state or file moves.

## References

SA injection via .claude/config/context-injection-rules.json. Tier 0 core principles, documentation and development standards, glossary. Tier 1 security, quality and access policies. Tier 2 AGENTS, docs/index, React guidance, ADR-20261212-001, REQ003–006, WI029, WI032–033, WI038, WI065, WI067, WI070 and WI073–075. WI077 owns the separate stop-status correction. WI078 owns the independent review.
