# WI-20261213-ATS-073 | Host verification and single TEST activation

[Assignment](WI-20261213-ATS-073-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-073-summary.md)

## Summary and scope

2026-12-13 KST. SA, local Windows only. Joined the independently pinned B1 and TEST artifacts, host checks, WI074 operator and the existing single-use WI070 controller. The local tests established the checks below. Only the MA may operate the live host.

- [x] Receive the fixed WI074 root and an exact boolean. Before either mode, check root isolation, deadline, private umask, core limits, no-new-privileges, the existing lock identity, the pinned B1 final state, immutable binary digests, the single manifest and receipt, and adequate free space.
- [x] Require the original B1 services, TEST pins, local probes, disabled trial, unchanged configuration, vacant destinations and ports, pinned DB profile, 210 tracks visible by both rules and 30 independently matched rights with their current usage. Only fixed SELECTs run inside read-only transactions. Re-read the rights after the complete service fence.
- [x] Compare 423 files and 10,332,046,007 bytes, the private service route, 15 prior points and 639 prior objects. Verify fresh prefixes and ACL protections. The target preflight uses the private temporary workspace for its local claim only. The test block for the history service uses an isolated synthetic domain and makes no object writes.
- [x] Verification exits before confirmation and WI070. Execution repeats verification, requires WI074's private peer comparison and first WI071 frame, then checks the original unit identities and existing lock again. The private verification result contains route and prior bindings for the authenticated PC peer only. Diagnostic output carries a KST time and fixed stage or numeric failure location. The post-activation result carries a receipt commitment and epoch only.

## WI070 correction requested by WI075

This is an addendum to [WI070](WI-20261213-ATS-070-evidence-pack.md). Its first simulation substituted the private-root copy, leaving the owner marker discrepancy undetected. WI063's replay startup has a disconnected storage guard. Its private working directory must be empty. The original B2 marker remains both in the live tree and in the authenticated restored archive. The revised controller verifies the sole restored marker's bytes, identity, owner, type, mode, link count and ACL. It verifies the separate replay private root stays empty before and after copying the public files and again after the helper returns. A different private entry holds the operation. No Java helper, application guard or existing backup was changed.

## Artifacts and reproduction

Relative to scripts/deployment/b2_cutover_host. Hashes identify this iteration and are distinct from the earlier WI070 test record.

| File | SHA-256 |
|---|---|
| field_host.py | 2590306dfb79e18a1a3cb94c6e1f6df07505ae0f6fc673de98f33d5065489771 |
| test_field_host.py | 359b7a0db596b14d1f444fb6e317f3935c99d3e65f21040e55f308e61042a9c3 |
| cutover.py | 9e6dfdf016428a6d9d28c19c1d57613427f5fc84decd904cc62abcfbbf5302f2 |
| test_cutover.py | 54059f764bc6d7f4bd767deefa9a67fa232c2e50d730e53d2e8eb1ea52a8444a |

~~~powershell
python -I -S -B scripts/deployment/b2_cutover_host/test_field_host.py
python -I -S -B scripts/deployment/b2_cutover_host/test_cutover.py
~~~

Local checkout with WI046 release fixtures, WI063 helper, original B1 DDL, WI074 receiver, Java and javac. No Git changes by the test runner. The first WI073 12 tests passed. Two added tests first rejected a Windows separator in the model and a WI067 fixture with the destination port already in use. The tests now use a POSIX fixture path and explicitly reject the already-used port before testing the vacant port. Both passed in isolation. Final WI073 passed 14/14 in 5.201 s. The AES case uses the actual Java class with verified bytecode and synthetic key material, replacing credential access and object transport. Other tests cover altered receipts, stale rights, wrong database identity, preexisting work, rejected confirmation, uncertain outcome, log scrubbing and no retry. The revised WI070 passed 15/15 in 4.506 s, including the private-root regression using real temporary files with simulated Linux metadata. Local logs are build/WI-20261213-ATS-073/{initial,checked}.log and build/WI-20261213-ATS-070/wi075-binding.log.

## Risk, verification boundary and rollback

No VPS, actual member records, production credentials, real mail, payment, storage request or activation was used by this author. Actual Linux package import, database sources, media, service health, route and peer checks must succeed on the host. The two timestamps restrict signature coverage. The 30-day review remains mandatory. A successful verify response does not authorize an independent rerun or prove activation. Preserve claim files, the private PC receipt and owner journal on interruption. A failed execution can restore B1 only through WI070's confirmed untouched pre-admission path. After admission or ambiguous observation, reconcile before any service restart. Replacing code does not rewind a ledger, publication or database. Keep previous evidence and do not retry writes on transport uncertainty.

## Context

Injected via .claude/config/context-injection-rules.json for SA. Tier 0 core principles, documentation and development standards, glossary. Tier 1 security, quality and access policies. Tier 2 AGENTS, docs/index, React guidance, ADR-20261212-001, REQ003–006, WI029, WI032–033, WI038, WI065–072 and the WI073 operator input reference. WI074 owns the private receiver and PC binding. WI075 owns independent verification.
