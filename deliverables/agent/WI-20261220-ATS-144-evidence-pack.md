# Evidence Pack WI-20261220-ATS-144

## Summary and scope

Original ⑮, se, 2026-12-20 KST. Windows main 207627434fa350a8908f9d4eb02d1115a9ce9496 plus concurrent working tree. [WI131](WI-20261220-ATS-131-evidence-pack.md) and [WI140](WI-20261220-ATS-140-evidence-pack.md). Implemented retained private fixture and gated cleanup. Only synthetic test directories exercised.

## Evidence

- [pc_database.py](../../scripts/validation/sales_pc/pc_database.py#L26) checks the exact new per-user PC15 database directory, non-redirected path, Windows owner and private ACL. Reused directories fail even after interruption. No permission changes in the runtime. [Startup](../../scripts/validation/sales_pc/pc_database.py#L108) creates fresh isolated MySQL with no defaults, localhost only, no MySQL X or event scheduler. Verify live datadir, bind, port and UUID before setup. The existing [synthetic setup](../../scripts/sales_migration/rehearse.py#L100) and projection use the PC release identity.
- [Session](../../scripts/validation/sales_pc/pc_database.py#L176) returns temporary app credentials and a SELECT-only reader. Only the newly generated review password is sealed with Windows CurrentUser DPAPI while comparison is outstanding. No reusable root or app credential file. The private runner sets java.io.tmpdir to the database state directory. After an interrupted comparison stop the child, retain the trial and record the closed snapshot only after clean shutdown. No restart or reconnect operation provided here.
- [Cleanup](../../scripts/validation/sales_pc/pc_database.py#L222) requires the WI143 matched marker, both accepted mail claim pairs, original receipt, shutdown inventory hash, matching identity and owner, with no redirected or hard-linked files. Remove only that new database subtree. Preserve anonymous outer markers.

## Tests

python -B -m unittest -v scripts.validation.sales_pc.test_pc_database passed 2 [cases](../../scripts/validation/sales_pc/test_pc_database.py) in 19.23s. Temporary directory with an isolated test ACL, local disposable MySQL, generated data, DPAPI encryption of the trial-only reader, deliberate interruption, stopped reader refusal, missing match and receipt refusal, drift refusal, successful cleanup and unchanged sibling. Earlier preflight showed the conventional PowerShell 7 path absent and broad access inherited by default temporary folders. Use native Windows PowerShell and provision only the private test fixture in tests. No real private folder inspection, existing DB changes or operator run.

## Risks / rollback

Keep retained files on ambiguous or failed comparison, including a missing shutdown snapshot. Stop the runner instead of replaying the trial. File removal is ordinary filesystem removal. WI143 owns private comparison and invoking cleanup, WI139 independent review. Browser and operator integration with this retained lifecycle is a separate check. No deployment or ⑱ activity.

## Reference documents

[Handoff](WI-20261220-ATS-144-handoff.md) and [REQ-031](../user/REQ-20261220-ATS-031.md). MA injection per .claude/config/context-injection-rules.json, se implementation. Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md. Tier 1 docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md. Tier 2 docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md.
