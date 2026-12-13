# WI-20261213-ATS-075 · Independent field handoff review

[Handoff](WI-20261213-ATS-075-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-075-summary.md)

## Finding and scope

2026-12-13 KST, cr, Windows working tree on main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81. Review covered WI073 and WI074 together with their WI070 and WI071 call sites. It caught one reproducible post-admission blocker. The initial WI070 code copied the active storage owner's marker into the disconnected replay root. ReplayStorage.start initializes local storage with continuity disabled. The pinned JAR rejected this in bindRoots. Enrollment does not invoke this replay startup. The rejection would have occurred after the admission claim.

The WI070 owner corrected the boundary. The revised code preserves the marker in the live tree and restored source. Only the separate replay helper uses an empty private root. The readback marker and empty destination are checked before and after file copying and after replay. A second run of the pinned JAR and helper on temporary synthetic files confirmed plain startup, rejection of a deliberately introduced marker, intact original bytes, and rejection of an unexpected extra file. The probe invokes the storage entry point directly. It does not start a Spring service or query MySQL. POSIX identities, ACLs and ownership operations were modeled on Windows.

## Tested identities

| File | SHA-256 |
| --- | --- |
| WI044 application | 39825b9c50787f6874ab4a4e826f9c499e97d6f290b194d1cb2d133d036bb876 |
| WI063 helper | 421bc509c386ac136a1072d6915d73548c8569c371a1ec4edff52c8653ed24f2 |
| [WI070 cutover](../../scripts/deployment/b2_cutover_host/cutover.py) | 9e6dfdf016428a6d9d28c19c1d57613427f5fc84decd904cc62abcfbbf5302f2 |
| [WI073 host](../../scripts/deployment/b2_cutover_host/field_host.py) | 2590306dfb79e18a1a3cb94c6e1f6df07505ae0f6fc673de98f33d5065489771 |
| [WI074 receiver](../../scripts/deployment/b2_cutover_host/field_receiver.py) | 6f48f0f73581b4447187fc79b750464485e21aec83cd33d15483f272bec8a1ef |
| [WI074 operator](../../scripts/deployment/b2_cutover_host/field_pc.py) | 93d38ad2c6b64bc783aaef67d8b5f08b8cd5201383474586c1b24e70e07755bf |

## Reproduction and outcomes

The following review fixtures remain local under the ignored build path. Run from repository root with the current build inputs and the WI074 offline test fixture.

~~~powershell
python -I -S -B build/WI-20261213-ATS-075/isolateRun.py
python -I -S -B build/WI-20261213-ATS-075/syscheck.py
python -I -S -B build/WI-20261213-ATS-075/guard.py
python -I -S -B build/WI-20261213-ATS-075/probe.py
python -I -S -B build/WI-20261213-ATS-075/pair.py
~~~

- [x] WI070 copy and actual Java reflection probe returned WI070_COPY_OK, PLAIN_OK, MARKER_REJECTED_BIND_ROOTS, POST_VERIFY_OK and EXTRA_REJECTED.
- [x] Copied 33 pinned receiver sources into a temporary hierarchy. Import of field_host with only those project paths under an isolated no-site Python succeeded. Five peer-side files matched their pins.
- [x] Accepted 30 synthetic grants. Rejected missing, out-of-order, duplicate and excessive grants. Neither verify-only nor a peer refusal invoked the cutover.
- [x] Five modeled post-fence tests passed after correction. Connection loss on either side of replay, changed ledger and changed JAR prevented activation and B1 recovery. Proxy probe failure after OPEN led to quarantine.
- [x] Four two-pipe cases passed with actual WI074 compare and acceptance and the initial three WI071 frames. Successful receipt matched. Changed original listing, lost final response and boolean epoch held. The fixture replaces transport and subsequent custody and storage with test doubles. [WI071](WI-20261213-ATS-071-evidence-pack.md) covers the separate full synthetic custody path.

## Limits and rollback

No reviewer SSH, key access, external service, production mutation, live user, scheduler operation or Git write. Temporary trees and worker processes retired. Only the MA evaluates the real Linux conditions and service identity. Verify the same approved bytes, existing snapshots, free space, roster and health in the bounded check. Any unresolved post-admission outcome requires read-only comparison of the service journal, authoritative ledger, object readback and protected PC state. Preserve all claims. Do not repeat an uncertain write. Only the positively verified pristine pre-admission path can restart B1. A PC OPEN record alone does not establish availability.

Injected cr references per .claude/config/context-injection-rules.json include Tier 0 principles, documentation and development standards, glossary, Tier 1 security, quality and access policies, Tier 2 AGENTS, decision index, React guidance, ADR-20261212-001, REQ003 through REQ006, WI029, WI032, WI033, WI038, [WI072](WI-20261213-ATS-072-evidence-pack.md), [WI073](WI-20261213-ATS-073-handoff.md) and [WI074](WI-20261213-ATS-074-handoff.md). WI075 blocks no further assigned WI.
