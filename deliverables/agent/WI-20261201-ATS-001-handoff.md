# WI-20261201-ATS-001
REQ-20261201-ATS-001 | SE | isolated local mail flow
## Inputs
docs/standards/core-principles.md, development-standards.md, documentation-standards.md and glossary.md in the same folder. docs/policies/security-policy.md. See WI-20261124-ATS-007 and WI-20261124-ATS-012 evidence, EmailService, existing selling preview.
## Execution
Prepare real app localhost signup/resend/verify/reset trial with synthetic identity, local SMTP or mocked delivery capture only. No external calls, secret retrieval, original fixture edits, payments or admin data. Local links only. Protect captured messages. Start fixture and arrange preview serving local links. Provide redacted results and narrowly scoped operational instructions. Do not count mocked events as provider sends. Use separate fresh scratch location. Include reproduction, cleanup and user/evidence summaries.
