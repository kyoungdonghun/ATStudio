# Evidence Pack WI-20261225-ATS-014

## Summary

Added a Windows-only comparison seal and separate, confirmation-gated local disposition for REQ-20261225-ATS-004. WI015 owns launcher integration. There is no standalone entry point.

## Scope / DoD Check

- [x] Bind the two reconciled submissions to protected files, the exact stopped database and the two trial-specific encrypted approval and credential copies.
- [x] Require a separate confirmation after validation and check again under the exclusive lock. Hold mismatches and interruptions without retry.
- [x] Preserve consumption, a constant anonymous summary, shared routing pins and the separate allocation ledger.

## Reference Documents (Tier 0-2)

The MA supplied WI-20261225-ATS-014-handoff.md for the pg role under .claude/config/context-injection-rules.json.

| Tier | Injected context | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, evidence, language |
| 1 | docs/policies/{security-policy,quality-gates}.md | Privacy and synthetic tests |
| 2 | deliverables/user/REQ-20261225-ATS-004.md, scripts/nhn_mail/PC-LAUNCHER.md, pc_launcher.py, scripts/validation/sales_pc | Closure, replay prevention and marker contracts |

## Evidence Pointers

- scripts/nhn_mail/pc_disposition.py lines 22–81 validate private ownership, file sets, shutdown snapshot, receipt, attempts, provider identifiers and original enrollment digests. The caller supplies the rows already compared around participant acknowledgment. The DPAPI seal binds file contents for later review without fresh trial credentials or a current usage day.
- The same file from line 83 checks the exact phrase DISPOSE PC15 MATCHED, revalidates, writes an interruption marker and invokes pc_database.cleanup_database. Only the two trial-specific copies from pc_approval, the exact mail set, the seal and match marker are unlinked separately. Completion requires the expected remaining files and verified summary.
- scripts/nhn_mail/test_pc_disposition.py uses synthetic temporary directories, actual Windows CurrentUser DPAPI, file locks and snapshot checks. It substitutes ownership verification and a quota sentinel. WI015 owns integration with a real synthetic ledger, private ACL and disposable MySQL.

## Commands & Outputs / Tests

- Windows, Python 3.14.3. Ran "python -I -S -B scripts/nhn_mail/test_pc_disposition.py -v". First run had six passes and one test error because the harness did not expect the monitor's Hold exception on a hard link. Added the specific exception and trial copy checks. Final run passed 8 of 8 in 2.135 seconds.
- Get-FileHash SHA-256 for pc_disposition.py was 844655C2B1A08C2A217BB01BAFBFC886E4FF5695E1AD2CF5022EE28D74FF7B23 and for test_pc_disposition.py was E583B4EA83B72742EE2A81B28BEB1B981B937D7B6E05A0567F3237B02ED0BCB9.

## Risks / Rollback

File deletion is irreversible and spans multiple files. A failure after the disposing marker can leave partial local data. Preserve remaining evidence for manual review, never remove a claim or rerun. Assumes a trusted private Windows account and no competing writers outside the cooperative lock. Local deletion provides no secure-erasure guarantee or control over provider retention. No existing personal files, external service, paid action or actual trial were used. To withdraw this candidate, keep the entry closed and remove WI015 integration before withdrawing these two new source files. Keep all historical evidence and consumed markers.
