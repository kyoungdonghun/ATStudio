# Evidence Pack · WI-20261213-ATS-011

2026-12-13 KST · re · local Windows, main at 0d2299e with existing unrelated changes. [Assignment](WI-20261213-ATS-011-handoff.md) · [REQ003](../user/REQ-20261213-ATS-003.md) · [Summary](../user/WI-20261213-ATS-011-summary.md).

## Scope and inputs

- [x] Implement isolated role binding and fail-closed preflight for the WI045 library. Exercise fresh imports, rejection, unknown results and no retry. No authority creation, deployment, production action or Git write.
- Tier 0 core-principles, development-standards, documentation-standards and glossary under docs/standards. Tier 1 security-policy and quality-gates under docs/policies. Injection context for re from .claude/config/context-injection-rules.json.
- Tier 2 pointers in the handoff. Primary inputs were docs/index.md, December 13 REQ002–003, WI004–008, December 12 WI036–037 and WI045 records, daily_native/install.py and manage.py, b1_final/package.py, final_job.py and final_policy.py. The historical operator stages and arms a different seven-night package. It must not be used to launch the final job.

## Changed files and SHA-256

Under [b1_transition](../../scripts/deployment/backup/b1_transition/).

| Path | Purpose | SHA-256 |
|---|---|---|
| adapter.py | Pinned source tree and worker/cache entry-point binding | 67c535ed6428d7ae3b8dab2aef9e173d3874ab1f82c72ba7cc7466e96981f0b9 |
| preflight.py | Read-only offline producer and consumer checks | ae9e88794749179190d9d1dfe4093aeccaccc730e524fc001baa650d61f57d00 |
| test_adapter.py | Offline adversarial and positive checks | 56b7322503446b819207de323b9b7baa6ec974e55d40eaf9a47644eb62c40702 |

## Reproduction and results

Run from repository root with Python 3.14.3 using the previously saved build archives.

    python -I -B -S scripts/deployment/backup/b1_transition/preflight.py
    python -I -B -S scripts/deployment/backup/b1_transition/test_adapter.py -v

The independent archive check reported OFFLINE_ARCHIVES_MATCH 22 MEMBERS NATIVE_HOLD. The parser compares _claim, original, approved and inventory in the WI036, WI045, WI047/03 b1_cutover modules after pinning all ZIP bytes. This checks syntax trees only. The 23:00 schedule uses a different check_attempt function. WI045 already exercised synthetic producer and consumer interoperability.

The first test run had six fixture errors due to missing mock Path data and inconsistent module isolation. Added an explicit fixture path and scoped cleanup of newly loaded capsule names. Worker import alone passed, then 17 of 17 passed. The run imported both actual modules in disposable directories under build/WI-20261213-ATS-011, with socket and process creation blocked. Dispatch used doubles. The suite did not run native worker code, create operational approvals or verify Linux ownership.

## Limits and rollback

No executable provisioning or CLI. The owner must authenticate this adapter, the interpreter, dependency paths and external approval digest before use. Isolated Python with site disabled requires a separately validated import path for boto3 and botocore. The pinned extracted tree must be accessible to both roles. The worker needs an exclusive one-time invocation and the cache observer needs its exact cgroup memory.reclaim descriptor. Unit files, effective confinement, host identity, current ledger, inventory, terms, cost, release and independent restoration remain unverified. Preserve existing scheduled references and locks. Only a confirmed result can reach REVIEW_REQUIRED, which still needs independent review. On any HOLD or uncertainty reconcile existing evidence without retrying. For local rollback omit this adapter and retain prior artifacts unchanged.
