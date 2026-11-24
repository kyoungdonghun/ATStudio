# WI-20261124-ATS-002 · Operating mail and Toss integration gaps

## WI header

REQ-20261124-ATS-001 (approved local planning), agent SA, depends on none, blocks WI-20261124-ATS-003.

## Acceptance and boundaries

Trace the actual signup, mail transport, PG, callbacks, guards, schedulers, refund and benefit evidence. Check NCP adapter and Toss LIVE accept/reject behavior in code, wiring/config not just names, existing docs/tests and official public provider docs if necessary. Distinguish confirmed engineering defects/tasks, conditional implementation and external activation. Give concrete offline and later tests, owners and success criteria.
Use read-only repository evidence, keep TEST, accepted source and deployed evidence distinct. Changes are limited to this WI's two documents. No runtime, provider accounts, costs, private inputs, code changes, commits or deployment.

## Input pointers

- Tier 0 in order: docs/standards/core-principles.md, docs/standards/documentation-standards.md, docs/standards/development-standards.md, docs/standards/glossary.md
- Tier 1: docs/policies/security-policy.md and docs/policies/quality-gates.md
- Tier 2: docs/index.md (Current Decision Entry), deliverables/user/REQ-20261124-ATS-001.md and deliverables/user/REQ-20261104-ATS-002.md
- docs/payment/acceptance-test-checklist.md, docs/design/payment-refund-receipt-settlement-policy.md, deliverables/user/WI-20261026-ATS-003-summary.md, EmailService, NcpMailTransport, TossBillingProvider, runtime guards and tests.

## Output and traceability

Write deliverables/user/WI-20261124-ATS-002-summary.md in Korean and deliverables/agent/WI-20261124-ATS-002-evidence-pack.md with reproducible evidence, files, limits, observed vs proposed behavior and next WI. Use the project evidence-pack format. Verify relative links. Report the dated baseline to MA.
