# WI-20261212-ATS-007
REQ: REQ-20261212-ATS-001
Agent: docops
Depends On: WI-20261212-ATS-002 and client-supplied files on 2026-12-12
Blocks: Public signup policy enrollment

## WI summary
Reconcile the two supplied HWP files with recorded decisions, current signup fields, versioned consent and TEST-only use. Keep the two originals and all historical evidence unchanged. Prepare Korean review drafts only in ignored build/WI-20261212-ATS-007/review/, with section anchors and clearly open decisions. Do not embed private data in versioned files or logs. No publication, remote actions, policy invention or legal assurance.

## Acceptance criteria
- [ ] Reparse the two files and compare prior copies, including the precise scope of clause 10.5. Preserve effective wording and unrelated terms. Keep internal notes and checkout acknowledgments separate.
- [ ] Prepare UTF-8 updated terms, privacy draft, distinct signup collection/use and optional marketing drafts. Separate rehearsal from future paid terms. Verify edited points and missing operator facts, ensure no public readiness claim. No new personal information.
- [ ] Leave unconfirmed facts explicitly open, record source identity, checks and non-public location. No payment or other effects.

## Input pointers
Tier 0 docs/standards/core-principles.md, docs/standards/documentation-standards.md, docs/standards/development-standards.md, docs/standards/glossary.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-001.md, deliverables/user/WI-20261201-ATS-008-summary.md, deliverables/user/WI-20261203-ATS-002-summary.md, deliverables/user/WI-20261025-ATS-010-summary.md, build/WI-20261025-ATS-010/extract_hwp.py (change output destination only in a private copy), src/main/resources/seed.sql, frontend/src/pages/auth/SignupPage.tsx, src/main/java/com/atstudio/atstudio/config/ConsentPolicyProperties.java

## Output contract
Non-sensitive pointers and findings in deliverables/user/WI-20261212-ATS-007-summary.md and deliverables/agent/WI-20261212-ATS-007-evidence-pack.md. Reproduction, limitations and custody.
