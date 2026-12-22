[WI HEADER]
WI ID: WI-20261222-ATS-020
REQ: REQ-20261222-ATS-007
Agent: qa-fe
Depends On: -
Blocks: -
[WI SUMMARY]
Why: E-6 B2 web timeout is shorter than synchronous NHN relay window.
Scope (in/out): Local B2 web synchronous mail request timeouts and targeted tests only. Keep other modes and existing policies intact.
DoD: Reproduce failure, fix, verify.
Constraints/Forbidden: No real services, operational settings, schedules, git writes, real data, or delegation. No rewriting artifacts.
[ACCEPTANCE CRITERIA]
Functional: B2 affected requests wait for synchronous mail, no retries or route changes.
Performance: Bounded requests, unaffected defaults and PC test.
Quality: Vitest, typecheck and eslint via project skills.
[INPUT POINTERS]
Tier 0: docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1: docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2: docs/index.md, deliverables/user/REQ-20261222-ATS-007.md, deliverables/agent/WI-20261222-ATS-015-evidence-pack.md, .agents/skills/react-best-practices/AGENTS.md, docs/ui/index.md
Files: frontend/src/api/client.ts, frontend/src/api/auth.ts, scripts/nhn_mail/VPS.md, src/main/java/com/atstudio/atstudio/service/EmailService.java
[OUTPUT CONTRACT]
User-facing -> deliverables/user/WI-20261222-ATS-020-summary.md
Agent-facing -> deliverables/agent/WI-20261222-ATS-020-evidence-pack.md
Handoff Packet -> deliverables/agent/WI-20261222-ATS-020-handoff.md
[TRACEABILITY REQUIREMENTS]
Use create-wi-evidence-pack. Include files, commands, tests, references, risks and rollback.
