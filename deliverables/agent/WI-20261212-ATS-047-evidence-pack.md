---
version: 1.0
last_updated: 2026-12-13
project: PRJ-ATS-001
owner: qa-integ
category: evidence-pack
status: stable
related_wi: WI-20261212-ATS-047
---

# Evidence Pack — WI-20261212-ATS-047

[Handoff](WI-20261212-ATS-047-handoff.md) · [Approved REQ010](../user/REQ-20261212-ATS-010.md) · [Korean summary](../user/WI-20261212-ATS-047-summary.md)

## Change summary and scope

2026-12-12 through 2026-12-13 KST · qa-integ · local Windows Python 3.14.3 · main `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with existing shared changes.

- [x] Independently reviewed the [WI041 baseline](WI-20261212-ATS-041-evidence-pack.md) and the [WI044 disabled Linux rehearsal](WI-20261212-ATS-044-evidence-pack.md). Preserved both, including the historical preflight.
- [x] Reproduced acceptance of preparation IDs, late signer completion, launch after elapsed grace and a lock replacement that still allowed a success packet. Validated corrections and failure paths in the separate 03 revision.
- [x] Preserved missing, conflicting and interrupted claims in the synthetic protocol. No host deployment, real credentials, actual data, remote calls, mail, billing, dependency installation, repository operation or Git mutation.

## Reference documents

Handoff injection under `.claude/config/context-injection-rules.json` for qa-integ. The MA added the intermediate REQ010 checkpoint and comparison with the WI045 lock fix to this assignment.

| Tier | References | Use |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, script conventions, evidence and terminology |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md | Synthetic scope, redaction and custody |
| 2 | docs/index.md, docs/standards/evidence-pack-standard.md, docs/templates/eval-report-template.md, REQ009 and REQ010 | Prior decisions and reporting |
| 2 | December 12 WI001, 020, 021, 024, 028–044 handoff pointers, especially WI028–031, 036, 041 and 044. WI045 and WI046 evidence, WI048–049 handoffs | Baseline identity, review findings and separate follow-up |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b2_cutover,b1_final,b2_evening,b2_evening_pc}, WI036 and WI041–044 build references | Source, candidate and integration boundaries. No application or frontend change. |

## Evidence pointers

Source additions under [b2_evening](../../scripts/deployment/backup/b2_evening/README.md) use the existing Python builder and unittest fixtures. The [README](../../scripts/deployment/backup/b2_evening/README.md) separates the review candidate from historical reproduction. [REQ010](../user/REQ-20261212-ATS-010.md) records the local checkpoint and follow-up scope.

| Input or output | SHA-256 |
|---|---|
| Original package.py | `9404ec1de4f7a22d70beeae0bfc620eb07ecb4c19e7ed84349965c68033fb1c7` |
| Original test_evening.py | `9f0e4939c95303148857ac70a11b16c66e3bfdc04cd7629b488537e81e1ee3d1` |
| WI041 worker | `4ef1e795b42f3cd3004352f4b7f3ccee143056e779c3f35e1a2cc93b55c72021` |
| WI041 signer | `8d8dc13a4344a523ba4e9510fc93c4b71ff36b7bba2d96c2a4c31d80bb841662` |
| WI041 evening_host_check.py | `5dd1d0707102417f4d81f042f2d27a8e75a9e8e07347c16afa3ccdf268ddabd3` |
| [review.py](../../scripts/deployment/backup/b2_evening/review.py) | `266382fde00440f639b0d5d08295b8ee67d6cac302aa0eb201ff5a2429393613` |
| [test_review.py](../../scripts/deployment/backup/b2_evening/test_review.py) | `5aa2a01b7bb0e0e0b1b78540520095043e19eb22a10561fc928fb537672dd5a5` |
| Windows OpenSSL | `21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b` |
| WI047 initial worker, superseded | `312641af98ad9bc198e4695a78e34e80dcac303f07ea5f3dd8179a9838ed1a55` |
| WI047/02 worker, superseded | `ffed2aa3d5219d8adda3e125912551707f9e9c8bd5d6f4816fea202fcf8fd4c3` |
| [03 worker, 387,216 bytes](../../build/WI-20261212-ATS-047/03/b2-daily.zip) | `a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a` |
| 03 worker custody, 22 modules | `ffdadf2d44e2c84686a2b01d6f1a1f4f49c2aad35548b5300abc679f1ad515dc` |
| [03 signer, 28,853 bytes](../../build/WI-20261212-ATS-047/03/b2-witness.zip) | `8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb` |
| 03 signer custody, six modules | `c438d71466f50f6c5c887c05200a7444d876133de55640f757b00002e3ac7285` |
| [03 preflight, 10,280 bytes](../../build/WI-20261212-ATS-047/03/evening_host_check.py) | `cf9a5ddd9fd49136ba574e9fd984797e3101e2135974d19977fe5da2cb123459` |
| [Windows test output](../../build/WI-20261212-ATS-047/03/worker-tests.log) | `10c251fda8cb0a4fbf798dc1fd150a530ba166b675e35715b9206efb20d0cff9` |

## Reproduction and results

Use the repository root and the existing pinned inputs. The first command creates only absent outputs and rejects conflicts. The second verifies every byte.

```powershell
$lab = 'scripts/deployment/backup/b2_evening'
python -I -S -B "$lab/review.py"
python -I -S -B "$lab/review.py" --check
python -I -S -B "$lab/test_review.py"
```

The December 13 final run returned 0. **4/4 outer tests in 90.657 s** include the isolated **42/42 worker cases in 78.759 s** with no skips. The latter include all 29 historical cases with revised synthetic dates and 13 new cases. The [harness](../../scripts/deployment/backup/b2_evening/test_review.py#L199) uses an extracted ZIP, the existing one-off B1 fixture and temporary child directories. No temporary directory remained. The real key exchange in this suite uses disposable keys and separate Windows processes. Worker capture tests simulate source and storage operations, Linux controls, clocks and witness lookup. WI048 owns the final PC packet comparison.

| Concern | Reproduction and correction |
|---|---|
| Authority | WI041 b2_checks.authorize accepted REQ010/WI047 and the signer issued a pair under that reference. [check_reference](../../scripts/deployment/backup/b2_evening/review.py#L58) enforces ordered real dates from December 13 and nonzero ASCII IDs in both packages. The worker bounds WI dates by issuance. The signer uses the first day. Eleven rejection inputs include bad dates, reversed dates, zero, Unicode and preparation references. The fixture now uses synthetic 999 references dated December 13. |
| Late signer | [signing_edges](../../scripts/deployment/backup/b2_evening/test_review.py#L230) completed OpenSSL verification at 23:00 after starting at 22:59:59. WI041 returned normally. The new signer rejects late completion, backward clock movement and policy drift and rechecks the public key. Partial output is retained and a duplicate cannot issue. Only confirmed completion permits a separate delivery decision. |
| Time boundaries | WI041 called the mock capture with elapsed time 61 s and wall time at +2 s after the witness check. The initial WI047 worker blocked that case but still entered after delaying the backend observation to +61 s. Revision 02 added checks on both sides of the durable capture-call marker. Revision 03 retains them. [ReviewCases](../../scripts/deployment/backup/b2_evening/test_review.py#L41) tests 59.99 s, 60 s, rollback, stale wall time and a post-entry finish after 60 s. The later freeze requires 1,650 s remaining inside 1,740 s. |
| Lock continuity | WI047/02 had zero locks during assembly. Renaming the synthetic operations file and writing a different inode allowed one capture and one public receipt. [keep_owner](../../scripts/deployment/backup/b2_evening/review.py#L73) retains the original guard and operations capability, verifies the unchanged configuration subject and permits only the four refreshed proof descriptors. A distinct inode during observation or assembly prevents entry. A replacement immediately before the final publication check suppresses the public link even after a completed capture. |
| Nested ownership | In 03 b2_job.execute acquires once. begin, dispatch_attached, live_service_capture.attach_v2 and online_capture.execute reuse the capability through outer.gate(config, owner). b2_receipt.export validates it again through publication. The synthetic single-owner case counts exactly one acquisition of each lock, rejects concurrent entry, and confirms both locks and the owner are released. Actual Linux lock behavior belongs to WI049. |
| Time conversion | The ZIP has seven 23:00 KST entries. The tests reject 03:00 launch and the previous 02:51 issuance, verify the 22:51–23:00 exclusive-end signing interval and check signatures through 23:30. No active morning schedule was found in the revised ZIP. The read-only preflight deliberately protects both the historical morning and evening quiet windows. The historical daily receipt helper has no active days. |

Several diagnostic probes selected only a subset of cases, so the inherited full-suite count guard returned 1 even when the selected cases passed. Those probe statuses are separate from the complete run. Historical source and outputs matched again, including the two earlier WI047 revisions. The review reproduces old revisions in memory without rewriting prior artifacts.

## Risks and rollback

The December 13 minimum excludes the preparation day. It establishes no execution date or operating permission. The effective source, approval provenance, active release, independently protected ledger and keys, exact preflight target, shared locks, service state, 60-second timing, recovery points, authorized costs, secure delivery, PC availability, alerts and restoration still need their respective evidence. The WI044 guest used the earlier release and remained unarmed with a readiness hold. No VPS conclusion follows from it.

Withhold the 03 set on a discrepancy. Preserve all releases, interrupted claims, partial signatures, receipts and private evidence for reconciliation. No production change needs reversal. The initial handoff listed no blocked WI. The MA subsequently assigned [WI048](WI-20261212-ATS-048-handoff.md) and [WI049](WI-20261212-ATS-049-handoff.md) with the 03 pins.
