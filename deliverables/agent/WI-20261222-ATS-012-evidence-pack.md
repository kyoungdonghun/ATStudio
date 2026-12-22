# Evidence Pack: WI-20261222-ATS-012

## Summary

Independent qa-integ review of the PC and TRIAL candidates on Windows, 2026-12-22 KST. Backup status and mail uncertainty remain observable separately. A damaged verification record blocks the TEST receipt.

## Scope / DoD Check

- [x] Reproduced silent pending alerts, blocked recovery and an unchecked receipt prerequisite in synthetic state before remediation.
- [x] Checked the original monitor, trial and SMTP call sites. Changed only the PC candidate, its tests, operating notes and this WI's outputs.
- [x] Ran the candidate against the shared WI010 distribution and reran the original PC mail regressions without listeners.

## Reference Documents (Tier 0-2)

The [handoff](WI-20261222-ATS-012-handoff.md) assigned qa-integ for [REQ-20261222-ATS-004](../user/REQ-20261222-ATS-004.md). The rule source is `.claude/config/context-injection-rules.json`. Required tiers are 0 and 1.

| Tier | Handoff pointers | Use |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md | Engineering and evidence conventions |
| 1 | docs/policies/security-policy.md, quality-gates.md, access-control-policy.md | Private inputs, local scope, regression checks |
| 2 | docs/index.md, docs/templates/eval-report-template.md | Decision context and evaluation |
| Task | [Design](../user/WI-20261222-ATS-003-summary.md), [Stage C](WI-20261222-ATS-009-evidence-pack.md), [worker contract](../../scripts/nhn_mail/README.md) | Existing boundaries and behavior |

## Evidence Pointers

- The original [monitor](../../scripts/deployment/b2_evening_live/pc_monitor.py#L343) skips notification when an alert claim exists. Its [status check](../../scripts/deployment/b2_evening_live/pc_monitor.py#L420) uses file presence. The [trial relay](../../scripts/validation/sales_pc/pc_mail.py#L93) checks a process flag and the presence of an acceptance file before the [SQL check](../../scripts/validation/sales_pc/pc_mail.py#L58). The approved release, consent, one-run directory and lifecycle remain launcher responsibilities in [pc_operator.py](../../scripts/validation/sales_pc/pc_operator.py#L264).
- The candidate uses [vps_smtp.parse_message](../../scripts/nhn_mail/vps_smtp.py#L53) with the trial origin and billing flag. The [original parser](../../deploy/single-vps/restricted-mail/relay.py#L79) stays intact. The mixed/related/HTML test reflects [EmailService](../../src/main/java/com/atstudio/atstudio/service/EmailService.java#L227). PC 22 goes directly through the worker.
- Before the fix, a simulated timeout followed by another observation returned only UNKNOWN. A zero-byte result caused a hold before any lookup. Truncating the verification result before feeding a valid receipt produced a second submit call. Separate backup dates also produced separate submits, which is intentional.
- [pc_candidate.py](../../scripts/nhn_mail/pc_candidate.py#L114) checks both approved and bridge recipient hashes before claims. Lines 152–250 guard the immutable attempt, recovery query and accumulated lookup identity. Lines 251–309 surface an AlertHold with backup_state and retain dated legacy acceptance. Lines 310 onward recheck verification and recorded delivery holds before SQL and before submitting the receipt.
- [test_pc_candidate.py](../../scripts/nhn_mail/test_pc_candidate.py#L74) covers real DPAPI files under disposable directories and an offline exchange. Lines 104–167 cover authenticated receipt classification and legacy claims. Lines 168–261 exercise interrupted writes, a concurrent claim, repeated query conflicts and a rejected status change. Lines 262–309 separate acceptance from a failed delivery and verify that SST2 resolves SST7 in either file order. Lines 310 onward cover midnight, address limits, trial loss, damaged verification and earlier regressions. [PC.md](../../scripts/nhn_mail/PC.md) records recovery and operating assumptions.

## Commands & Outputs / Tests

Windows, Python 3.14.3, repository main at `207627434fa350a8908f9d4eb02d1115a9ce9496` with existing uncommitted changes. The candidate is outside HEAD. Local SHA-256 values identify the reviewed bytes.

| File | SHA-256 |
|---|---|
| scripts/nhn_mail/pc_candidate.py | 0AAC91E0B4575C82851C1CF4D84BA1EF53C710ACEF4261CD8C859312899D2D83 |
| scripts/nhn_mail/test_pc_candidate.py | B63CEEFCF5A12C1E57B58C7FD3D794EB8A714759C7C9BD1055600352DDFE4DF8 |
| build/WI-20261222-ATS-010/dist/nhn-mail.jar | 6EEBDC7F39654F18C85F2B50976F781AB45E07062C56B7899BD40C71621E1BEB |

1. From the repository root run `python -B -m unittest -v scripts.validation.sales_pc.test_pc_mail`. PASS 8/8 in 0.164 seconds. Legacy routing reads target an empty temporary directory.
2. In scripts/nhn_mail run `python -B -m unittest -v test_pc_candidate`. PASS 24/24 in 19.846 seconds after adding delivery checks. The worker uses the four local WI010 JARs with the offline Java exchange. The initial eight candidate tests also passed with WI005 before switching builds.

## Risks / Rollback

No real settings, provider access, DNS, installation, listener, running service, order, billing, scheduler or operational state were inspected or changed. The tests simulate the channel, ticket, database verdict and provider responses. The original MAC checker, status classification and protected record I/O ran locally. The test does not verify production custody, live signing, SMTP operation, actual provider acceptance, inbox placement or recovery from total journal loss. A launcher must retain the exclusive lock, verify independent state and budget, and surface local holds per date. A missing attempt prevents automated lookup. A validated attempt can support a read-only lookup after result loss. A match never restores permission to submit.

A future launcher must call the live relay's `check_verification()` before authorizing a purchase. The candidate only controls mail. An UNKNOWN observation requires review even after a later match. The adapter bounds lookup history to 64 observations per event and holds a worker handoff delayed beyond five minutes after preparing its attempt.

Leave the candidate disabled. Retain old and new claims, outcomes and budget reservations, reconcile before any separately approved cutover, and never replay a consumed trial. No dependent WI. [User summary](../user/WI-20261222-ATS-012-summary.md).
