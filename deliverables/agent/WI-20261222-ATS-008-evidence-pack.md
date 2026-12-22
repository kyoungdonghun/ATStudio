# Evidence Pack: WI-20261222-ATS-008

## Summary

Local B2 and OPERATOR successors preserve SMTP routing and legacy counters while recording NHN claims and outcomes.

## Scope / DoD Check

- [x] Reuse the existing requests identity and limits with route-checked atomic SQLite reservations and results.
- [x] Test raw MIME, in-memory authenticated SMTP, Java fake exchange, lookup, restart and contention.
- [x] Preserve installed services, historical artifacts, private configuration and schedules.

## Reference Documents (Tier 0-2)

[Handoff](WI-20261222-ATS-008-handoff.md) for se under [REQ](../user/REQ-20261222-ATS-003.md).

| Tier | Documents | Reason |
|---|---|---|
| 0 | docs/standards/core-principles.md, development-standards.md, documentation-standards.md, glossary.md | Scope, implementation and reporting |
| 1 | docs/policies/security-policy.md | Protected state |
| 2 | docs/index.md, docs/templates/eval-report-template.md | Evidence and checks |

[Investigation](WI-20261222-ATS-002-evidence-pack.md), [design](../user/WI-20261222-ATS-003-summary.md) and [worker contract](../../scripts/nhn_mail/README.md) define the baseline.

## Evidence Pointers

- [vps_smtp.py](../../scripts/nhn_mail/vps_smtp.py) adapts the restricted relay SMTP and MIME functions without legacy module startup. Includes template checks before reservation.
- [vps.py](../../scripts/nhn_mail/vps.py) enforces the release_046.py and operator_mail.py route limits. See Relay.reserve, deliver, lookup and wire.
- [test_vps.py](../../scripts/nhn_mail/test_vps.py) and [VPS.md](../../scripts/nhn_mail/VPS.md) cover fixtures and caller prerequisites.
- [User report](../user/WI-20261222-ATS-008-summary.md).

## Commands & Outputs / Tests

2026-12-22 KST, se, Windows local, scripts/nhn_mail, WI005 dist. Ran python -B -m unittest test_vps. All 17 tests passed in 15.157 seconds. The Java subprocess used OfflineBridge for B2 kinds 1 and 22 and OPERATOR kind 26 with synthetic lookup. Other tests exercised fake responses, a SQLite abort trigger, legacy accepted and held rows, parallel duplicate requests, KST rollover, template and recipient restrictions, marker mismatch and stale status handling. No service, external API, real credential, payment or user data was accessed.

## Risks / Rollback

No live delivery, installation, release assembly, external restore attestation or cross-route arbitration verified. Reconciliation readiness and event ownership are supplied by the caller. Withdraw these local candidates without altering historical artifacts. Preserve any later operational ledger and hold dispatch until independently reconciled. No downstream WI in this handoff.
