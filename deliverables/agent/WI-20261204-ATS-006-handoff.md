# WI-20261204-ATS-006 · Required sales checkout acknowledgments

Parent: REQ-20261124-ATS-006, extended by the user's December 4 instruction. SE owns checkout and unit integration; QA owns the local browser exercise and two-set verification records. No dependent deployment.

## Acceptance

Render the five Korean prepayment acknowledgments from the final AT.M terms, page 13, in the subscription purchase flow. Display the expected renewal date using actual billing semantics and the genuine cancellation navigation. Require all five for any new subscription provider handoff. Exercise monthly and yearly orders on desktop and mobile, removing each consent and verifying a mock provider receives only the permitted handoff. Preserve card replacement, callback and unrelated flows. Use synthetic local inputs and do not contact the provider or VPS.

## Inputs

Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md. Tier 1: docs/policies/quality-gates.md. Tier 2: .agents/skills/react-best-practices/AGENTS.md, final terms page 13, frontend subscription checkout, actual billing scheduler, and scripts/validation/feature-trial/checkout-notices.cjs. Record source pointers, tests and local-only boundaries in the evidence pack and user summary.
