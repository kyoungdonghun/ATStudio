[WI HEADER]
WI ID: WI-20261220-ATS-045
REQ: REQ-20261220-ATS-015
Agent: qa-integ
Depends On: WI-20261220-ATS-041 through 043
Blocks: WI-20261220-ATS-046 final acceptance

[WI SUMMARY]
Why: Actual Linux rehearsal by MA
Scope (in/out): Implement one-use VPS supervisor locally in build/WI-20261220-ATS-045/host.py for MA execution. Own only this controller. Private Linux sandbox and bounded cleanup.
DoD: Reproduce issues locally where feasible, add regression evidence, disclose residual risks.
Constraints/Forbidden: Agents local only. MA runs VPS trial. No agent VPS, external services, actual Linux deployment, operating data, scheduler changes, costs, Git writes or delegation. Preserve previous artifacts.

[ACCEPTANCE CRITERIA]
Functional: Fail closed, preserve 11C TEST semantics and pinned artifacts.
Performance: Bounded offline local tests only.
Quality: Check exact assumptions and relevant negative cases. State limits of mocks.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md
REQ/Context: deliverables/user/REQ-20261220-ATS-015.md and WI-20261220-ATS-041 through 043 evidence
Files: Implement one-use VPS supervisor locally in build/WI-20261220-ATS-045/host.py for MA execution. Own only this controller. Private Linux sandbox and bounded cleanup.

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-045-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-045-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-045-handoff.md

[TRACEABILITY REQUIREMENTS]
2026-12-20 KST Windows main 2076274 plus working files. Record commands, findings, checks and limits.
