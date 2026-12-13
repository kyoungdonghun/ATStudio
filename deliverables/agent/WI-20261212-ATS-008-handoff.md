# WI-20261212-ATS-008
REQ: REQ-20261212-ATS-001
Agent: se
Depends On: WI-20261212-ATS-002, WI-20261212-ATS-003
Blocks: WI-20261212-ATS-004 final B2 acceptance

## WI summary
Align B2 signup with the client-supplied terms article 4.6 and privacy draft article 11.2. On B2, require an unchecked self-declaration of age 14+ before signup. Clearly label privacy collection and use separately from optional marketing. Make the same requirement apply server-side. No date of birth, no new storage, no claim of identity verification, no external effects.

## Acceptance criteria
- [ ] B2 browser and server reject omitted or false self-declarations before any account creation or mail. Valid declarations still require terms and collection/use. Marketing is separate and optional. Preserve the original modes and unrelated files.
- [ ] Check identity-provider path if applicable and block any unintended bypass on enabled B2 paths. Check policy version binding behavior. Test positive and negative paths and repeat relevant checks and packaged artifact verification. Track the superseding hashes. Coordinate updated browser journey with WI004.
- [ ] Local isolated data only. Preserve prior evidence. No new legal promises or policy publication, no production or external calls.
- [ ] Reflect the user's December 12 trial terms. Internal trial production and review only. No external posting, delivery or advertising without a regular license. Review plan FAQ, checkout, licenses, signup and list notices for inconsistent grants. Distinguish the regular subscription and trial.

## Input pointers
Tier 0 docs/standards/core-principles.md, docs/standards/development-standards.md, docs/standards/documentation-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-001.md, .agents/skills/react-best-practices/AGENTS.md, frontend/src/pages/auth/SignupPage.tsx, src/main/java/com/atstudio/atstudio/config/B2TestRelease.java, WI-20261212-ATS-002 and WI-20261212-ATS-003 evidence, prior outputs under build

## Output contract
Deliverables in deliverables/user/WI-20261212-ATS-008-summary.md and deliverables/agent/WI-20261212-ATS-008-evidence-pack.md with test results, limitations and rollback. No private contents.
