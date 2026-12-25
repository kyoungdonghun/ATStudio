# Evidence Pack: WI-20261225-ATS-022

## Summary

The PC15 candidate reuses the original consumed state and guarded session for a directly confirmed two-message TEST. External entry remains closed.

## Scope / DoD Check

- [x] One adult, individual Standard monthly TEST at KRW 9,900 once, verification and receipt once each, zero incremental cost confirmed by the operator.
- [x] Recheck the KST day, artifact measurement, recipient and merchant bindings. Retain the anonymous two-unit claim on failure or cleanup.
- [x] Require separate explicit disposition after a match. Preserve legacy operation and block mixing with existing trial resources.

## Reference Documents (Tier 0-2)

Injected by [the handoff](WI-20261225-ATS-022-handoff.md) for se implementation under [REQ-008](../user/REQ-20261225-ATS-008.md).

| Tier | References | Purpose |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md | Scope, engineering and evidence conventions |
| 1 | docs/policies/security-policy.md, quality-gates.md | Secret handling and bounded tests |
| 2 | docs/current-operations.md, deliverables/user/REQ-20261225-ATS-004.md, WI-20261225-ATS-019-evidence-pack.md | Existing operational limits |
| 2 | scripts/nhn_mail/pc_approval.py, pc_disposition.py, PC-LAUNCHER.md, pc_launcher.py, scripts/validation/sales_pc | Legacy review, session and cleanup contracts |

## Evidence Pointers

- [pc_launcher.py](../../scripts/nhn_mail/pc_launcher.py) `trusted_once`, `once_operator`, `current_review`, `_session`. An independently reviewed public digest in the fixed module directory is required before checkout imports. No digest is installed. The original approval flow remains separate.
- [pc_once.py](../../scripts/nhn_mail/pc_once.py) `confirm`, `provision`, `check_pins`, `Claim`, `snapshot`. The KST day, release, reviewed digest and two units are sealed using exclusive creation under the original state lock. Sender identity, project selection and available free capacity depend on the operator's live console checks.
- [test_pc_once.py](../../scripts/nhn_mail/test_pc_once.py) uses temporary state and synthetic inputs. It intercepts the operator session before dispatch.

## Commands & Outputs / Tests

Local Windows checks on 2026-12-25 by se from the repository root.

- `python -I -S -B scripts/nhn_mail/test_pc_once.py -v` passed 5 tests covering missing/wrong review, confirmation, midnight, duplicate or replaced claims, routing drift and conflicting resources.
- `python -I -S -B scripts/nhn_mail/pc_launcher.py --fingerprint` succeeded. WI-024 owns the final integrated measurement and Chrome/MySQL checks.
- With the fixed public review file absent, the isolated launcher returned HOLD and exit 2 for both `--once` and `--dispose-once`. Do not probe those switches on an activated checkout.
- `git diff --check -- scripts/nhn_mail/pc_launcher.py` passed. All three source files use LF.

## Risks / Rollback

No real keys, addresses, provider requests, quota measurements or payment results were used. A missing or uncertain outcome remains consumed. Keep entry closed, preserve all existing run evidence and revert only the WI source delta together with its dependent integrations if withdrawal is required. Never remove run state to allow a retry.
