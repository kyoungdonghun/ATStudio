# Evidence Pack for WI-20261213-ATS-016

13 December 2026 KST, Windows, working tree main at 0d2299e. Independent CR review under [handoff](WI-20261213-ATS-016-handoff.md) and [REQ003](../user/REQ-20261213-ATS-003.md). [Summary](../user/WI-20261213-ATS-016-summary.md)

## Scope and references

- [x] Reviewed additive monitor routing, pilot enrollment and B1 worker entry. Checked WI009 owner, WI010 DB workload and WI015 phase supervision. The MA authorized the narrow WI010 interface check correction and repin during review.
- [x] Local fault injection, tests and synthetic MySQL replay. No server execution, installation, real authority, mail, payment or production enrollment.
- Tier 0 per handoff, docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md. Tier 1 security-policy and quality-gates. Tier 2 docs/index.md, WI035 of 20261212, WI009–015, WI017–018 of 20261213 and their pinned inputs. Routing follows .claude/config/context-injection-rules.json, cr. Test and evidence skills applied.

## Findings and changes

1. [WI035](WI-20261212-ATS-035-evidence-pack.md#L107) observed exit 1 for an empty list-unit-files match on Ubuntu. WI015 Role.stage had the same single-match query with subprocess check enabled. On the original phases.py (8cf3e31906d8374b8bba3939ebaadfa492a9f0799a0cc02e30ddc9d489ad7816), the modeled no-match raised RuntimeError before staging. The new test test_stage_requires_known_static_unit_alone now accepts only a known static basic.target as the sole response. Empty, extra and altered results fail before write. Service identity, lock, role ordering, shared private network, cgroup limits, no autonomous startup and teardown checks remain in place.
2. The split DB and app services allow AF_INET and AF_UNIX only. Avoid depending on the socket family used by libc interface enumeration. WI010's require_loopback reads the calling process view /proc/self/net/dev, not a global proc entry. It requires one lo interface with 16 counters. Mocked tests disallow if_nameindex, require the precise self path, and reject missing, duplicate, unrelated or incomplete interfaces and unreadable input. WI015 pins the corrected input. This is a compatibility precaution. No native interface failure was observed in this WI. Validate the actual view under ProcSubset=pid on Linux before acceptance.
3. Reviewed WI012 exact additive routes and pinned inputs, WI014 sorted independent roster and day, claim, transaction and post-read checks, and WI017 separately bound entry, worker and cache controls. No code change in these three. WI018 independently exercised the same unchanged WI014 callable using Spring Data JPA and temporary MySQL. This review did not repeat that JPA suite.

## Commands and results

From repository root, prefix each command below with python -I -B -S. Suites on Windows, zero skips, 111 cases across seven commands, including overlaps with other WIs.

| Arguments | Passed |
|---|---:|
| scripts/deployment/backup/b2_field_db/test_db.py | 12 |
| scripts/deployment/backup/b2_field_host/test_phases.py | 14 |
| scripts/deployment/backup/b1_transition/test_units.py | 15 |
| -m unittest discover -s scripts/deployment -p 'test_b2*nginx.py' | 15 |
| scripts/deployment/b2_enrollment/test_offline.py | 17 |
| scripts/deployment/backup/b2_field_host/test_owner.py | 20 |
| scripts/deployment/backup/b1_transition/test_adapter.py | 18 |

Additional scripts/deployment/backup/b2_field_db/replay.py passed FRESH_IMPORT_52_8, POST_JAVA_52_8_STREAM_200_206x3_416_DENIALS_9_HASHES_9 and WINDOWS_CLEANUP_OK. This uses the sealed synthetic ZIP and a fresh local database. It does not run the Linux supervisor. Transient test directories were managed by existing fixtures. No previous release or report was replaced.

## SHA-256 after review

Under scripts/deployment/backup. These four files supersede the corresponding WI010/013/015 inputs.

- b2_field_host/phases.py E328B95114FD37F1B7D5A8E34AA185EF989401F1CCF6150A5642F0A065B8EF18
- b2_field_host/test_phases.py 081BCE42E7178AD6A8E1045FAC6EC054C47F2A945B2CFA6465AC943CCA830BB6
- b2_field_db/db_smoke.py 674B94FD7D839FEEB859BD115F66158D6E3B8390AD529CE4C6CA479E61BE8C8B
- b2_field_db/test_db.py 56DFD96ADAA5F7AE53913570FEDC54FB8D8C4CA214F689FA51D46ABC4008CEB4

## Risks and rollback

Withhold the entire pair on drift and preserve prior evidence. Native unit resolution, system dependencies and effective network and process isolation, host resource and clock gates, approval pins and release of all trial resources need field confirmation. Monitor route rendering does not provision credentials or schedule execution. A successful worker result still requires separate inventory, release and recoverability checks before any transition. Keep B1 unchanged on uncertainty. Never retry a disputed enrollment, claim or backup.
