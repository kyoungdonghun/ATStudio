# WI-20261204-ATS-005 · Backup and restore source checkpoint

Parent: REQ-20261203-ATS-002. Depends on WI-20261204-ATS-004. The user approved selective local review, secret scanning, commit and push to the existing upstream. The first scheduled backup observation belongs to December 5 after 03:35 KST.

## Scope and acceptance

The release operator stages only the backup, recovery and monitor implementation, required tests and reviewed evidence. Check transitive dependencies against the candidate Git tree, distinguish source from private operational inputs, review mixed changes by hunk, and preserve unrelated local work. QA checks candidate content for secrets and personal data without printing values, runs focused local tests, and compares critical sources against the recorded artifacts. Record checks and exclusions in a short evidence pack and user summary. MA verifies the staged tree, commits, pushes without force and compares the upstream commit ID. No VPS or provider actions.

## Inputs

- Tier 0: `docs/standards/core-principles.md`, `docs/standards/development-standards.md`, `docs/standards/documentation-standards.md`, `docs/standards/glossary.md`.
- Tier 1: `docs/policies/security-policy.md` and `docs/policies/quality-gates.md`.
- Tier 2: `deliverables/user/REQ-20261203-ATS-002.md`, December 3 WI008–010, December 4 WI001–004 and their recorded source identities. Use aggregate validation records only.
