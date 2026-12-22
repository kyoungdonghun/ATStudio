[WI HEADER]
WI ID: WI-20261222-ATS-013
REQ: REQ-20261222-ATS-005
Agent: docops
Depends On: -
Blocks: -
[WI SUMMARY]
Why: Give the client a Korean account preparation sheet for AT.M.
Scope: Single A4 client PDF and local verification only. Preserve the October original.
DoD: Clear signup path and stop points, verified links and Korean rendering.
Constraints/Forbidden: No signup, secret handling, production or schedule access, external delivery, charges, changes to other files or Git writes.
[ACCEPTANCE CRITERIA]
Functional: Cover new and existing business accounts, steps, boundaries, a minimal reply.
Performance: One readable page on phone and print.
Quality: Render with Poppler. Check extracted text and all embedded links.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/documentation-standards.md, docs/standards/development-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2: docs/index.md, deliverables/user/REQ-20261222-ATS-005.md, deliverables/user/client/ATStudio_signup_guide.pdf, deliverables/user/WI-20261222-ATS-003-summary.md
Official: https://www.nhncloud.com/kr and https://docs.nhncloud.com/ko/quickstarts/ko/create-account/
[OUTPUT CONTRACT]
Client PDF -> output/pdf/ATStudio_NHN_Cloud_가입_요청_안내.pdf
User-facing -> deliverables/user/WI-20261222-ATS-013-summary.md
Agent-facing -> deliverables/agent/WI-20261222-ATS-013-evidence-pack.md
Handoff -> deliverables/agent/WI-20261222-ATS-013-handoff.md
[TRACEABILITY REQUIREMENTS]
List source references, visual checks, test commands and output hash. Roll back by withholding this new file.
