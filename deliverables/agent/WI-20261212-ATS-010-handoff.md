# WI-20261212-ATS-010
REQ: REQ-20261212-ATS-001
Agent: qa-integ
Depends On: WI-20261212-ATS-004, WI-20261212-ATS-007, WI-20261212-ATS-008
Blocks: B2 deployment review

## WI summary
Verify present behavior against user decisions on trial retention, legacy grant expiry and reconfirmation of the trial terms. Provide requirements for implementation and acceptance, using read-only code and prior evidence. Do not implement or invoke data changes or external actions. No secrets or actual customer data.

## Acceptance criteria
- [ ] Identify the actual server-side gates for existing pilot users, sessions and downloads, consent checks and retention/withdrawal, including material gaps. Separate current facts from required behavior. Do not assert legal retention periods.
- [ ] Define a concise runnable acceptance matrix for trial vs regular members and administrators, withdrawal and end-of-trial, consent renewal, opt-out, original expiry, backup restoration and data minimization. Preserve the production catalog, links and admin identities. Explicitly distinguish existing and trial rights. No SQL deletes.
- [ ] No runtime changes or performance impact. Verify file/line pointers and distinguish passed, missing and not exercised.

## Input pointers
Tier 0 docs/standards/core-principles.md, docs/standards/documentation-standards.md, docs/standards/development-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-001.md, WI001/002/004/007/008 summaries, src/main/java/com/atstudio/atstudio/service/UserService.java, entity/User.java, config/ConsentPolicyProperties.java and active download and access control code.

## Output contract
Deliverables/user and agent in the existing lowercase paths deliverables/user/WI-20261212-ATS-010-summary.md and deliverables/agent/WI-20261212-ATS-010-evidence-pack.md. Keep the user-facing comparison short, include pointers, evidence, verification scope and rollback (no operational change).
