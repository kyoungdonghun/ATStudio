[WI HEADER]
WI ID: WI-20261222-ATS-023
REQ: REQ-20261222-ATS-008
Agent: qa-fe
Depends On: -
Blocks: -
[WI SUMMARY]
Why: Select NHN-only changes.
Scope: Port ONLY WI020 B2 web fixes and tests to clean HEAD, run focused tests via existing dependencies.
DoD: Verify against clean HEAD and record limits.
Constraints/Forbidden: Edit only separate worktree $env:TEMP/ats-nhn-20261222-008. No git writes, external, operational actions or further delegation.
[ACCEPTANCE CRITERIA]
Functional: No unrelated changes. Performance: bounded local checks. Quality: targeted tests.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2: docs/index.md, deliverables/user/REQ-20261222-ATS-008.md, deliverables/agent/WI-20261222-ATS-020-evidence-pack.md
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261222-ATS-023-summary.md
Agent-facing -> deliverables/agent/WI-20261222-ATS-023-evidence-pack.md
[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack, files, tests, limitations and rollback.
