# WI-20261201-ATS-007 · Mail delivery and durable notice contract

REQ: REQ-20261201-ATS-004 (approved 2026-12-01). Assignee: se. Depends on: approved request. Blocks: 010 review.

## Scope and acceptance

Implement opt-in local billing notice storage/dispatch, dedicated typed templates and safe SENS channel as needed. No provider IO in a payment transaction. Scope recipient, failed/uncertain send dedup, operator routing. Coordinate contract with 008. Local tests incl. restart and identities.

Use the existing sales application, account delivery, payment state, and verified trial infrastructure. Keep host/deployment, live transactions, member campaigns and unrelated work untouched. Record exact tests, failures, limitations and rollback. No credential material in evidence.

## Inputs

- docs/standards/core-principles.md
- docs/standards/development-standards.md
- docs/standards/documentation-standards.md
- docs/standards/glossary.md
- docs/policies/security-policy.md
- deliverables/user/REQ-20261201-ATS-004.md
- deliverables/user/WI-20261201-ATS-004-summary.md
- deliverables/user/WI-20261201-ATS-006-summary.md

## Outputs

deliverables/user/WI-20261201-ATS-007-summary.md and deliverables/agent/WI-20261201-ATS-007-evidence-pack.md. Include reproducibility, residual risk, scope and evidence owner.
