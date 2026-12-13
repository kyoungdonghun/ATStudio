# WI-20261213-ATS-019 evidence pack

2026-12-13 KST, qa-integ. Windows local assembly at main 0d2299e with uncommitted preceding work. [Summary](../user/WI-20261213-ATS-019-summary.md) and [handoff](WI-20261213-ATS-019-handoff.md).

## Scope and references

The task was assembly and offline verification of the isolated lab inputs. No target address, live key, operator authority, invocation, service activation, receipt provision, production storage or customer material was supplied.

- Tier 0 core principles, documentation and development standards, glossary. Tier 1 security and quality gates. Injection rule source .claude/config/context-injection-rules.json, qa-integ. Tier 2 [REQ003](../user/REQ-20261213-ATS-003.md), docs/index.md, WI007 sealed input, WI008 envelope and its hash pins, WI010 guard, WI013 owner, WI015 host contract, WI016 reviewer-supplied corrections and the pointer set in the handoff. No frontend edits.
- [pack.py](../../scripts/deployment/backup/b2_field_pack/pack.py) SHA-256 f1e95a24dcba9bc8e6850031d067748f556e9c292a6cff01a158e687d2bbe9f4. See PINS for exact member paths, versions and hashes. WI016 supplied the new phases.py and db_smoke.py pins before assembly. Native operations and the probe remain dependencies with hashes enforced by the reviewed host modules.
- [test_pack.py](../../scripts/deployment/backup/b2_field_pack/test_pack.py) SHA-256 1cd28dc110112577744806857c1e2c71ffb813db25424dbc710e63be37696392.
- [lab.zip](../../build/WI-20261213-ATS-019/lab.zip) SHA-256 3ca35a8138ee5fc190c2a284c2247ecb38d05584d26f905ac8df366ce660fe0f, 71648958 bytes. Internal, ignored build output. No self-supplied signing or invocation authority. The 14 stored entries include the nine-member WI007 fixture, which already contains a pinned worker ZIP as opaque data. The program and JAR include application code and static constants. Treat this artifact as private.

## Reproduction and results

From the repository root with Windows Python 3.14. First build used --build with an absent output directory. Reuse --check, which does not overwrite existing artifacts.

```powershell
python -I -B -S scripts/deployment/backup/b2_field_pack/test_pack.py
python -I -B -S scripts/deployment/backup/b2_field_pack/pack.py --check
```

Seven tests passed. Valid inventory, missing entry, duplicate, unexpected entry, traversal, byte drift across all 14 entries, and superseding WI016 hashes. Initial build and independent readback both returned OFFLINE_ONLY FILES 14 UNITS_RENDERED 4 with the digest above. The check rebuilds the ZIP in memory and compares all bytes. Exclusive extraction used literal expected paths. Both before and after importing the extracted modules, the path set, file types, link counts and digests matched. The rehearsal created only in-memory unit definitions with a synthetic trial ID. It did not use a live clock admission check or invoke the supervisor.

A separate local zipfile inventory inspected 14 outer names, nine fixture names, 1035 JAR names and 23 worker names. No common key, certificate or log suffixes. No private-key header, Toss LIVE key prefix with payload or AWS access-key pattern in Python, SQL, YAML, XML, properties, text or JSON entries. This bounded screen does not scan all executable bytecode or nested framework libraries.

## Risks and rollback

Recheck the outer digest against this independent record and all reviewed source pins before any later use. A source change invalidates this archive. Keep the original evidence and prepare any revision separately. The archive alone cannot bootstrap trust in an interpreter, a target or a package. Before field use verify host, exclusive ownership, separate protected staging, four trusted executable identities, dependencies and mounts, memory, disk, cgroups, loopback isolation, work window and WI047/03 preconditions. The WI047/03 worker for the host check needs separate authorized placement. Confirm B1 identities before and after, full cleanup, actual DB import, media response and teardown. On uncertainty withhold use and reconcile. No remote rollback was needed.
