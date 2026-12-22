# Evidence Pack: WI-20261222-ATS-009

## Summary

Local Windows alert and sales trial candidates use the stage B worker through the stage C bridge. Verified on Windows on 2026-12-22 KST by se for REQ-20261222-ATS-003.

## Scope / DoD Check

- [x] Independent PC kind 22 via the pinned monitor observe callback, simulated channel failure and existing date claim.
- [x] TRIAL kinds 1 and 10 via pinned PcRelay and paid SQL guard with a simulated verdict, using the shared candidate MIME parser.
- [x] Pre-submit CurrentUser DPAPI records, immutable outcome and lookup records, replay holds and prior controls.

## Reference Documents (Tier 0-2)

Handoff [WI009](WI-20261222-ATS-009-handoff.md), se, local integration. Rule source .claude/config/context-injection-rules.json. Agent required tier 0.

| Tier | Handoff pointers | Purpose |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md | Scope and engineering conventions |
| 1 | docs/policies/security-policy.md | Sensitive inputs |
| 2 | docs/index.md, docs/templates/eval-report-template.md | Evidence context |
| Task | REQ-20261222-ATS-003, WI-20261222-ATS-003 summary, WI-20261222-ATS-002 evidence, scripts/nhn_mail/README.md | Scope and prior behavior |

## Evidence Pointers

- [pc_candidate.py](../../scripts/nhn_mail/pc_candidate.py) lines 100–162 cover budget, attempts and queries. Lines 163 onward wire the monitor and sales callbacks.
- [test_pc_candidate.py](../../scripts/nhn_mail/test_pc_candidate.py) contains the worker, restart, loss, stale approval, eligibility and separate synthetic enrollment cases. [PC.md](../../scripts/nhn_mail/PC.md) records launcher boundaries.
- Prior modules remain unchanged. See scripts/deployment/b2_evening_live/pc_monitor.py observe and scripts/validation/sales_pc/pc_mail.py paid and PcRelay.
- [User summary](../user/WI-20261222-ATS-009-summary.md)

## Commands & Outputs / Tests

- In scripts/nhn_mail with build/WI-20261222-ATS-005/dist, run `python -B -m unittest -v test_pc_candidate`. PASS 8/8 in 17.206 seconds. Synthetic Exchange drove Java submissions and MATCHED queries for 22, 1 and 10. Timeout, interruption without result, old claims, changed project or recipient, malformed acceptance, midnight, invalid SQL verdict and mismatched enrollment did not permit an extra submission.
- At repository root run `python -B -m unittest scripts.validation.sales_pc.test_pc_mail`. PASS 8/8. Legacy fixture redirects routing pin reads to a temporary directory.

## Risks / Rollback

- No live account, delivery, network listener, database, order, scheduler, installer, production custody or restore test. The SQL callback simulated the one-bit result. No provider budget is inferred. An authenticated launcher must allocate exclusive units and reconcile protected state before handing in approvals. Signed receipt verification was retained, not independently exercised here.
- The default expired calendar remains unchanged. This candidate adds a conservative 24-hour mail window after each scheduled check and tests a separately injected synthetic enrollment only.
- Leave this uninstalled. Preserve old and new claims, outcomes and budget reservations. Reconcile before separately authorizing any future route. No dependent WI.
