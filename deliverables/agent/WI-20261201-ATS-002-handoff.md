# WI-20261201-ATS-002 | Bounded mail provider verification
Parent REQ-20261201-ATS-001. SE and QA. User authorized mail trial up to five including one already sent, to the confirmed ID 1 inbox.
## Inputs
docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/policies/security-policy.md. See NcpMailTransport, WI-20261124-ATS-007 and today's WI001.
## Output contract
Prepare an operator-facing one-shot invocation of the actual shipped NcpMailTransport, reading verified local generated mail for this test only. Distinguish tool denial from authentication errors. No production keys on a web listener or inherited through environment, no provider call by subagent. Fixed origin/sender and single recipient from Windows-encrypted reference. Expose no credentials, tokens, email or request IDs to logs. Limit at most one send per stage (signup, resend, reset) including across retries; fail closed on unknown outcome; use explicit operator input if needed. Verify synthetic dry runs. Report invocation, handoff, evidence.
