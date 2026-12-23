[WI HEADER]
WI ID: WI-20261220-ATS-025
REQ: REQ-20261220-ATS-009
Agent: qa-fe
Depends On: WI-20261220-ATS-023
Blocks: WI-20261220-ATS-027

[WI SUMMARY]
Why: Stage 11 design following WI023
Scope (in/out): Web and proxy release composition, route and capability contract, public playback and disabled originals, preservation of member/admin, changes from current proxy, caching and verification matrix.
DoD: An implementation-ready decision and test contract with code evidence and unresolved gates.
Constraints/Forbidden: Only assigned design docs. No operational access, credentials, data, external calls, code/config changes, scheduler actions, commits or further delegation.

[ACCEPTANCE CRITERIA]
Functional: Trace proposed behavior to actual code, preserve existing trial and review guards, distinguish TEST and LIVE, provide stop and rollback conditions.
Performance: Local static checks only. No runtime claims or capacity guesses.
Quality: Validate cross references and assumptions, report blockers and distinguish proposed state from observed state.

[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md, docs/standards/frontend-standards.md
Tier 1: docs/policies/quality-gates.md, docs/policies/security-policy.md, docs/policies/access-control-policy.md, docs/policies/versioning-policy.md
Tier 2: docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, docs/index.md
REQ/Context: deliverables/user/REQ-20261220-ATS-009.md and WI-20261220-ATS-023 summary and evidence pack
Files: frontend/, scripts/deployment/, docs/ui/index.md, docs/design/api-spec.md, WI-20261219-ATS-025/026 and WI-20261220-ATS-009

[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261220-ATS-025-summary.md in Korean
Agent-facing -> deliverables/agent/WI-20261220-ATS-025-evidence-pack.md in English using create-wi-evidence-pack
Handoff Packet -> deliverables/agent/WI-20261220-ATS-025-handoff.md

[TRACEABILITY REQUIREMENTS]
Date 2026-12-20 KST, local main 2076274 with uncommitted changes. Preserve historical records, cite exact source files and separate previous tests from new checks.
