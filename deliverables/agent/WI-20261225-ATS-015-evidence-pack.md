# Evidence Pack · WI-20261225-ATS-015

## Summary

2026-12-25 KST · qa-integ · Windows PC · Python 3.14.3. Connected protected approval review and separately confirmed local disposition to the PC15 candidate. External execution remains closed.

## Scope / DoD

- [x] Include both new modules in measurement. Hold before private reads without independent trust.
- [x] Check merchant identity before reservation and again at process startup.
- [x] Compare accepted rows after shutdown, seal the evidence and retain the one-shot claim through separately confirmed synthetic disposal.

## Reference documents

The [handoff](WI-20261225-ATS-015-handoff.md) injects the qa-integ scope for [REQ004](../user/REQ-20261225-ATS-004.md). Context follows .claude/config/context-injection-rules.json.

| Tier | Reference | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,documentation-standards,development-standards,glossary}.md | Scope, traceability and code boundaries |
| 1 | docs/policies/{security-policy,quality-gates}.md | Private records and local verification |
| 2 | docs/current-operations.md, REQ004, WI008, WI012, [WI013](WI-20261225-ATS-013-evidence-pack.md), [WI014](WI-20261225-ATS-014-evidence-pack.md), scripts/validation/sales_pc | Candidate history and integration contracts |

## Evidence pointers

- [Launcher](../../scripts/nhn_mail/pc_launcher.py) FILES and modules include both readers. Lines 220–253 pass the verified submissions through reconciliation and use an absent trust source. Lines 254–332 bind both merchant keys. The shared session from line 333 seals comparison evidence under lock after database shutdown. Neither operator nor session calls dispose.
- [Launcher tests](../../scripts/nhn_mail/test_pc_launcher.py) line 54 checks synthetic CurrentUser DPAPI provisioning against the measured set with ownership mocked and the network command disabled. The session is intercepted. Bad merchant pins stop before claim. WI013 covers ACLs. Lines 352 and 380 exercise the separate opt-in cases below.
- [Local guide](../../scripts/nhn_mail/PC-LAUNCHER.md) describes prerequisites, test commands, separate approval pin and operator boundaries.

## Commands and tests

- git status --short --branch and git rev-parse HEAD showed main at afb433e34ebea67ddfdf62ff10001be7868d4d8e with local changes. The fingerprint measures working bytes, including the staged WI008 JAR at 54bb69d5a4046e73866f8fef63b98394c7851bdae4ce39eedef0011ab78cf14b.
- `python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint` before and after returned 68d092a2508f446d47bc51be2f98846aedf66b1cfed68df1b9ca5f233b90aa41. On those closed bytes only, --run returned PC15 NHN HOLD and exit 2. Never probe an enabled candidate this way.
- With the two opt-in environment settings in the guide and exclusive loopback ports 19125, 19412 and 19413, `python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v` ran 18 checks in 141.567 seconds. All passed with no skips, exit 0.
- The Chrome rehearsal used disposable MySQL, synthetic Toss, one issuance, one charge, one receipt marker and offline Java exchanges POST 1 and POST 10. It checked retained status before a separate simulated confirmation. The two trial copies were inert DPAPI fixtures. The private ACL, ledger and deletion checks ran locally. Only the test database, mail records and trial copies were targeted. Summary and completion remained with consumed state and reservation replay still refused. A separate staged JAR check with inert keys found zero orders, agreements, verification tokens or notices. Both cases checked closed ports.

## Risks / rollback

No provider, inbox, real enrollment, independent approval or production behavior was tested. A later change needs independent review and an authenticated non-executable pin source outside the measured files. Require separately authorized human disposition and review any interruption without retry. To withdraw, keep the external gate closed and retire only the WI013–015 candidate changes together. Preserve original approvals, reservations, historical evidence and all uncertain outcomes. No successor WI is blocked in REQ004.
