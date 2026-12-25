# Evidence Pack: WI-20261225-ATS-013

## Summary

On 2026-12-25 se verified the PC15 protected reader on Windows with disposable synthetic records. External entry remains closed.

## Scope / DoD Check

- [x] Reject missing trust before private directory access and compare the independent approval ciphertext digest before DPAPI decryption.
- [x] Bind an immutable enrollment to the reviewed release, KST day, designated recipient, merchant pins, sender and billing assertions, one adult individual STANDARD monthly KRW 9,900 TEST purchase and two TRIAL units.
- [x] Revalidate before decrypting the separate credentials and returning a Bridge and an existing book. Require a pristine original ledger before provision. After consumption only recheck the exact two-unit event and retained marker.

## Reference Documents (Tier 0-2)

The se handoff [WI013](WI-20261225-ATS-013-handoff.md) supplies the context under .claude/config/context-injection-rules.json.

| Tier | Document | Reason |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Custody and quality |
| 2 | docs/current-operations.md, deliverables/user/REQ-20261225-ATS-004.md, deliverables/agent/WI-20261225-ATS-008-evidence-pack.md | Authorization and historical limits |
| 2 | scripts/nhn_mail/{PC-LAUNCHER.md,pc_launcher.py}, scripts/validation/sales_pc | Reader and operator contract |

## Evidence Pointers

Local additions on main at afb433e34ebea67ddfdf62ff10001be7868d4d8e. SHA-256 at test time follows.

- scripts/nhn_mail/pc_approval.py, _ledger, _read, review — b9edc00db33f3b972bde7c0daa966f07a269ef1d58780f26a2e94f7c3648b4fe
- scripts/nhn_mail/test_pc_approval.py, fixture, ProtectedApproval — dbf538873ae3ccec9dabe8d78797e5be25b5aad6d763da9c7611153c4ee4beb4

## Commands & Outputs / Tests

From the repository root run `python -I -S -B scripts/nhn_mail/test_pc_approval.py -v` with Python 3.14.3 on Windows. Initial run had three errors while the two new Enrollment fields were pending in WI015. After integration supplied the fields, a focused synthetic _read succeeded, then all five tests passed in 20.709 seconds.

Tests substitute the public fingerprint, use CurrentUser DPAPI and cover real operator ACL checks in the claim lifecycle. Focused negative cases stub owner checks. Cases cover absent trust, ciphertext mismatch, scope and type drift, changed merchant pin, inconsistent route binding, missing ledger, claim retention, repeated review and refusal to reprovision. No external request, real input, port, charge or Git write.

## Risks / Rollback

- Separate trust must be established outside the measured aggregate. The reviewed record asserts same-day provider usage, available free units, exclusive allocation, history and prior disposition approval. No live provider observation or independent proof against an entire environment rollback exists. Plan.other represents consumed outside usage in this contract. Reconcile all other commitments before any real enrollment.
- The new nhn-pc15-approval.dpapi and nhn-pc15-credentials.dpapi records require separately authorized disposition bound to both ciphertext digests. Preserve existing shared routing pins, monthly ledger, backup history and consumed state. Only synthetic temporary files were disposed here.
- Revert the WI015 connection and withdraw these two modules together if necessary. Leave the external gate closed. Never clear or replay a claim.

## Follow-ups

WI015 owns launcher integration, aggregate measurement and reporting. Independent review and any real enrollment remain separate.
