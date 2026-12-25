# Evidence Pack · WI-20261225-ATS-025

## Summary

On 2026-12-25, cr reviewed the Windows PC15 launcher, fixed three issues and verified the changes with synthetic inputs. External execution remains closed.

## Scope and DoD

- [x] Trace the direct operator, signup, billing, mail and retained claim checks.
- [x] Report findings to MA before changing the launcher. Limit changes to the three assigned Python files and this record.
- [x] Exercise refusal, missing replies, incompatible responses, claim replacement and ambiguous prior ledger state without opening ports or contacting providers.

## Reference documents

The [cr handoff](WI-20261225-ATS-025-handoff.md) supplies review context under `.claude/config/context-injection-rules.json`.

| Tier | Injected references | Purpose |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, engineering, traceability and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md | Private-data boundary and quality checks |
| 2 | docs/current-operations.md, [REQ009](../user/REQ-20261225-ATS-009.md), [WI022](WI-20261225-ATS-022-evidence-pack.md) | Approved offline work and prior implementation |
| 2 | [Launcher guide](../../scripts/nhn_mail/PC-LAUNCHER.md), scripts/nhn_mail, scripts/validation/sales_pc | Reproduction and contracts |

## Findings and evidence pointers

1. **Repeat signup forwarding.** Before correction, invoking the guarded handler's `_send_upstream` twice with a mock connection for the same signup produced two calls to `conn.request`. The application already has a separate registration guard in `src/salesRelease/java/com/atstudio/atstudio/config/SalesPcAccess.java` lines 211–234. The observed count concerns gateway forwarding only. [CheckoutWindow and guarded_handler](../../scripts/nhn_mail/pc_launcher.py#L155) lines 155–223 now claim signup under the shared send lock before forwarding. Billing requires a 201 response with the designated email digest, user ID 3, individual account and USER role. An absent, malformed or conflicting response cannot authorize a second signup or billing. The existing token check, SQL comparison, ordered billing guard and mail claims still apply. The response follows `UserController.java` lines 23–31 and `UserService.java` lines 585–602. The pinned JAR digest matched and its controller and DTO class files contained the expected response markers.
2. **Original claim checked too late at startup.** The earlier copy and child checks tested the consumed marker alone. The full claim check ran after startup. [current_review and application](../../scripts/nhn_mail/pc_launcher.py#L303) lines 303–355 now check the original claim and KST day before copying and launching. [once_operator](../../scripts/nhn_mail/pc_launcher.py#L437) and the shared session at line 484 pass the same claim instance. A byte-identical replacement has a different file identity and blocks startup.
3. **Orphaned ledger files.** Before correction, each of three temporary SQLite sidecars passed the direct-route exclusion check when the main ledger was absent. [unmixed](../../scripts/nhn_mail/pc_once.py#L30) lines 30–34 now also checks the selected month's WAL, shared-memory and journal files. Existing artifacts remain untouched.

## Commands and outputs

Windows, Python 3.14.3, local main working tree based on `7d43950e674e2e102cf665109a9c1bd790fe47d3`. The checkout already contained local changes. No staging or commit occurred. `git diff --check -- scripts/nhn_mail/pc_launcher.py` passed. All three files use LF.

| File in scripts/nhn_mail | SHA-256 at WI025 handoff |
| --- | --- |
| pc_once.py | `af6eae3a36ed92c6c6ef1f22fe2d54900e9096047ab21c6bb40d12290322131f` |
| pc_launcher.py | `9ad14c8be8bc05dd9f4249e6e7785752d16dd322da0d3e4df84139d459794a20` |
| test_pc_once.py | `6d431d31dec9da697df6057425a17c081fb1569830dc470f227f7b9cdd39a1da` |

## Tests

Run from the repository root with `$env:ATS_PC15_LOCAL_SYNTHETIC='0'`.

- `python -I -S -B scripts/nhn_mail/test_pc_once.py -v` passed 7 of 7 tests. [Direct tests](../../scripts/nhn_mail/test_pc_once.py#L103) cover all three orphan types, missing claim, replacement after copying, successful response, timeout, refusal, wrong status, missing user and different address. Subcases count once per test method.
- `python -I -S -B scripts/nhn_mail/test_pc_launcher.py -v LauncherTest.test_signup_rechecks_session_without_prior_verification LauncherTest.test_final_check_follows_caps_and_blocks_late_confirm_or_replay LauncherTest.test_unknown_confirmation_cannot_repeat LauncherTest.test_participant_exit_and_interruption_close_window LauncherTest.test_current_approval_before_copy_and_before_process LauncherTest.test_midnight_during_local_checks_stops_the_next_claim LauncherTest.test_smtp_rechecks_claim_within_original_deadline_after_payment` passed 7 of 7 tests. These are a subset of WI027's launcher suite. Count them only once across the REQ.

## Risks and rollback

The tests use mocks for HTTP, launch and provider operations. They do not establish provider acceptance, available quota, participant consent or delivery. WI027 owns the final aggregate and Chrome/MySQL rehearsal. The direct route depends on the declared signup response shape. A contract change requires renewed validation. If withdrawal is required, keep the launcher closed, revert only this WI's code changes and coordinate the dependent WI027 test fixture. Preserve all consumed markers, original claims and ambiguous results. Never clear trial state to rerun.
