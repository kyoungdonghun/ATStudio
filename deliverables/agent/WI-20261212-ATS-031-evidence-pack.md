# Evidence Pack · WI-20261212-ATS-031

2026-12-12 KST · qa · Windows Python 3.14.3 · main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with existing shared changes. [Handoff](WI-20261212-ATS-031-handoff.md) · [Approved scope](../user/REQ-20261212-ATS-006.md) · [Korean summary](../user/WI-20261212-ATS-031-summary.md).

## Summary and scope

The combined worker passed local synthetic validation. The new distribution is unarmed. No Linux commissioning, deployment, provider, production, existing database, real key, schedule, external delivery, spending or Git mutation was part of this review.

- [x] Rebuild into a separate WI031 directory. Verify byte identity, source pins, ZIP structure, custody, collision refusal and preservation of WI025.
- [x] Check positive and rejection paths, temporary fixture cleanup and focused regressions. Separate the MA cross-checks from these test counts.
- [x] Update the [worker README](../../scripts/deployment/backup/b2_native/README.md) and REQ006 completion. Preserve historical results, including earlier failed checks.

## Reference documents

Injected context from the handoff under .claude/config/context-injection-rules.json for qa, local backup integration.

| Tier | Pointers and purpose |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for scope, testing, evidence and terms |
| 1 | docs/policies/{security-policy,quality-gates}.md for data custody and quality |
| 2 | docs/index.md, REQ-20261212-ATS-006, WI-20261204-ATS-001 and WI-20261212-ATS-001/011/012/014/016/020–027 for earlier approvals, release, PC and restore work. scripts/deployment/backup, scripts/validation/synthetic-full-restore, scripts/deployment/b2_nginx.py and src/main/resources/schema.sql for implementation context |

## Evidence pointers

| Item | SHA-256 |
| --- | --- |
| [WI031 ZIP](../../build/WI-20261212-ATS-031/b2-daily.zip), 377,926 bytes | `4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b` |
| custody.json inside WI031 | `280c5c0e14b523f6ad3a140b0d5467339ff3a6374479a22b2c1bea25a4e33eb1` |
| [Separate signer](../../scripts/deployment/backup/b2_native/b2_witness.py) | `37a3d9f1548729c6470ea42c91ed47aa62d29d6982997b9d17d1c0afdf4d052b` |
| [Original WI025 ZIP](../../build/WI-20261212-ATS-025/b2-daily.zip), unchanged | `6aad3b67ddc18c174f1f90ef66b6bdb992c882d9ada24793a4726bd192c576af` |

- [Package checks and raw source pins](../../build/WI-20261212-ATS-031/package-check.log) cover 11 B2 Python files, 13 parent modules, three native source fragments and schema.sql. The SHA-256 of the compact sorted JSON map from repository-relative slash path to lowercase SHA-256 is `3184ff36f6e63cf01b6ef88486a471031a59f00b462085b6596b04e36dfb42ff`. The packager normalizes line endings and applies explicit transformations. Direct source hashes and packaged module hashes serve different checks.
- [Import and pin checks](../../build/WI-20261212-ATS-031/signer-import.log) verified all 11 checkout file hashes against [WI028](WI-20261212-ATS-028-evidence-pack.md), [WI029](WI-20261212-ATS-029-evidence-pack.md) and [WI030](WI-20261212-ATS-030-evidence-pack.md). A temporary tree contained only the ten signer sources listed in the README. A Python -I -S -B child imported b2_witness and confirmed each loaded module came from that tree. The tree was removed. No real signing material was used.
- WI028 covers the previous timer, approval, mount, stale witness and Java release discrepancies. WI029 covers pending cleanup, unfinished captures, constrained rates, the detached witness and disposable MySQL negative cases. WI030 covers re-signed packets, altered history, invocation drift and interrupted publication. Their focused results and earlier failures remain in those packs.

## Commands and outputs

From the repository root, use a new local output directory and leave existing results in place. The logs below used a private temporary directory under WI031 for TMP, TEMP and TMPDIR in the test process.

```powershell
$out = 'build/WI-20261212-ATS-031'
if (-not (Test-Path -LiteralPath $out)) { New-Item -ItemType Directory -Path $out }
python -I -B scripts/deployment/backup/b2_native/package.py "$out/b2-daily.zip"
python -I -B scripts/deployment/backup/b2_native/package.py "$out/b2-daily-duplicate.zip"
python -I -B -m unittest discover -s scripts/deployment/backup/b2_native -p 'test_b2_*.py' -v
Push-Location scripts/deployment/backup
try {
    python -B -m unittest test_online_capture test_online_scheduled_dispatch test_daily_attached test_daily_windows test_live_service_capture test_online_monitor_evidence test_online_restore test_guarded_backup
} finally { Pop-Location }
```

The two disk archives and a fresh in-memory package.package() were byte-identical. ZipFile.testzip() returned None. The sorted member list matched exactly 21 Python files and custody.json without duplicates, signer, keys or test modules. Every Python member compiled and matched its recorded SHA-256. Modes were regular 0644 except online_capture.py at 0755. A temporary conflicting output containing different bytes produced OUTPUT_COLLISION and retained its original content. The collision fixture was removed. The WI025 hash matched before and after.

## Tests

Python unittest results applying the project test reporting convention.

| Suite | Passed | Failed | Skipped | Seconds |
| --- | ---: | ---: | ---: | ---: |
| [B2 discovery](../../build/WI-20261212-ATS-031/tests.log) | 50 | 0 | 0 | 52.894 |
| [Eight existing backup modules](../../build/WI-20261212-ATS-031/legacy.log) | 143 | 0 | 0 | 7.969 |

The 50 include one isolated distribution wrapper, 13 observation tests and 36 receipt tests. The wrapper requires all 20 child cases to pass. Do not add those children or earlier component runs again. Child tests substitute Linux services, owner metadata, clocks, storage and source observations. Disposable Ed25519 keys exercised OpenSSL locally. The receipt tests use synthetic ledgers and an in-memory PC journal. The temporary root had zero remaining entries after both suites. No permanent database or external service participated.

### MA observations, separate from the qa logs

The MA reported passing 16 successor and 10 synthetic restore unit tests. The following Windows loopback check was observed in the MA terminal at 19:06 KST with no saved run log. It used the WI031 archive above and the [WI023 harness](../../scripts/validation/synthetic-full-restore/b2_media_roundtrip.py) with SHA-256 `97bd78406c0ba80b43f449577d7bf9a7538816306c7fa06f423cceb958c531d6`.

- The MA extracted the ZIP into a temporary directory and imported b2_job and online_capture.Mailbox first. Around the harness main call, a wrapper observed real Java request replies and used the packaged continuity checks for FROZEN, PINNED and EMPTY. It checked the seal and release bindings, inspected the staged SQL dump using fixture ledger bytes and checked cold Java mailbox history with POSIX directory owner and mode substituted.
- An isolated MySQL import recovered the first synthetic snapshot with 52 tables and eight rows. Two Java runs exercised cold and frozen startup, three ABORTED_EMPTY results, six pinned file references and RELEASED_EMPTY. The second local restic snapshot passed readback. There was no second database import. Its synthetic dump SHA-256 was `c1839d1f5b9798440642c79a577475edcaf504ee1bcc6c047480f67158f9095d`.
- The 33,061-byte MP3 passed beginning, middle and end HTTP 206 checks. An invalid range returned 416. Inactive and private files were denied. Both Java processes exited cleanly, the temporary database stopped and the work directories were removed. This protocol exercise did not run a native Linux backup service.

## Risks and rollback

Use the README commissioning checklist. The previous dates expired. The [planning preview](../../scripts/deployment/backup/successor/plan.py#L159) targets the old service and arm path. The B2 worker requires the three dedicated b2_units.render files, fresh independent approval, isolated signer, protected mirror, private inputs and seals, a matched PC and proxy policy, stable 52-table source and a quiet window. Any non-DONE storage mutation, even FAILED, can block the day. Reconcile such records separately.

Real systemd properties, ownership, POSIX locking, egress, cgroups, timing, repository state, pricing, witness delivery, power-loss durability, PC monitoring, alerts and operational restore remain unverified. A signed release still has restore_verified=false. Logical limits and cost estimates cannot cap the provider bill. Withhold this candidate on drift. Preserve older artifacts and all claims, inputs, private records, seals and signed receipts. Reconcile uncertain outcomes before any further scheduling. No retry, record deletion, restore or deployment is authorized by this pack. WI031 has no successor in REQ006.
