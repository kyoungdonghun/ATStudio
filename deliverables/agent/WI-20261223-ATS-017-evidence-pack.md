# Evidence Pack for WI-20261223-ATS-017

## Summary

QA found no blocking dependency or sensitive pattern in the sampled working tree on 2026-12-23. Final staged contents require a separate check.

## Scope / DoD Check

- [x] Compare eligible source paths with tracked helpers and excluded changes.
- [x] Triage pattern matches without printing input values or opening private files.
- [x] Preserve historical rehearsal assets and report boundaries to MA.

## Reference Documents (Tier 0-2)

Context supplied by [the handoff](WI-20261223-ATS-017-handoff.md) under `.claude/config/context-injection-rules.json` for qa, required tier [0], local candidate review.

| Tier | Document pointers | Reason |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Standards and terminology |
| 1 | docs/policies/{security-policy,quality-gates}.md and docs/architecture/system-design.md | Local review limits |
| 2 | docs/index.md#current-decision-entry, deliverables/user/REQ-20261223-ATS-001.md, REQ-20261220-ATS-031.md and WI-20261220-ATS-121-summary.md | Current scope and historical trial |
| 2 | .agents/skills/react-best-practices/AGENTS.md, docs/standards/frontend-standards.md | Frontend context only, no UI edits |

## Evidence Pointers

- Only this pack and [the summary](../user/WI-20261223-ATS-017-summary.md) belong to this review.
- `scripts/sales_isolation/pack.py:17-30,105` requires `project.py.12c1`. Its SHA-256 matched the project pin. Preserve the raw file rule in `.gitattributes`.
- `scripts/validation/sales_pc/pc_operator.py:26-41` lists mail, Java and release inputs. Git already tracks pc_mail.py, relay.py and both Java submit helpers. The operator_mail reference resolves to pc_mail.py:240. Historical archives and web bundles stay outside Git.
- `scripts/nhn_mail/trial.py:24,109` matched the raw and LF-normalized SHA-256 of sales_pc/browser.cjs. The historical operator review does not attest to rebuilt binaries. See sales_pc/test_pc_review.py:37.

## Commands & Outputs

1. `git branch --show-current`, `git rev-parse HEAD` returned main at 93a907c9adf8717fa0069bf7ed4865b1f6ad8fbf. Union `git ls-files --modified`, `git ls-files --others --exclude-standard` and `git diff --cached --name-only`.
2. Select existing src and frontend changes excluding FixedTrack221, build.gradle, .gitattributes, scripts/sales_migration, scripts/sales_isolation, deployment README and sales scripts/tests, validation sales scripts/tests including sales_pc, sales-order-mysql, feature-trial and synthetic-full-restore with rehearse_b2_erasure and its test, and scripts/nhn_mail/trial.py. Include 20261219 REQ 008-016 and WI 017-045 plus 20261220 and 20261223 deliverables. The snapshot contained 920 paths including 605 Markdown files before this pair.
3. Compare literal source paths and module names against excluded changes in memory using Python, parse 52 Python files with ast.parse and verify helpers via `git ls-files --stage`. No missing direct dependency identified. Verify pins via Get-FileHash and hashlib, check browser attributes via `git check-attr text eol -- scripts/validation/sales_pc/browser.cjs`.
4. Inspect paths and line numbers for provider key prefixes, private key headers, JWT-like values, URL credentials, Windows home paths and email-like strings. Long key-like hits were fixture or stub literals. The header in scripts/sales_isolation/test_pack.py:93 exercises rejection. Address-like hits fit placeholders and test conventions. No verified personal data or operational secret surfaced.
5. Initial rg wildcard directory arguments failed on Windows. Retried with directory roots and glob filters. An initial in-memory selector had an unmatched parenthesis and failed before scanning. Corrected and reran the inventory.

## Tests

`git diff --check -- src frontend scripts/deployment/README.md scripts/nhn_mail/trial.py build.gradle .gitattributes` exited 0 for tracked unstaged changes. No runtime tests, provider access, deployment or Git writes.

## Risks / Rollback

Static matching cannot prove dynamic resolution, secret absence or release readiness. MA should check the final staged paths and contents separately. To withdraw this review remove only the two named documents. No runtime rollback applies.
