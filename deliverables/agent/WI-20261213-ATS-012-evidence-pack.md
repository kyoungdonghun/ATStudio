# WI-20261213-ATS-012 · Additive B2 receipt routes

2026-12-13 KST · Windows · qa-integ · main 0d2299e with existing changes

## Scope and references

- [x] Pinned B2 renderer inputs and Wi020 manifest, WI046 PC archive and WI047/03 worker. Added only the exact evening probe and seven dated files with inherited source restriction, separate policy password path, satisfy all, no-store and deny rule. The old eight locations remain byte-identical.
- [x] Used legacy fixture and offline contract tests. No live addresses, credentials, installation, network, deployment, Git writes or external effects.
- [ ] Effective server bytes, private ACL validity, deployment, Nginx syntax, protected receipt directory access and real results are unverified.

[Handoff](WI-20261213-ATS-012-handoff.md), [REQ003](../user/REQ-20261213-ATS-003.md), context-injection-rules.json for qa-integ. Tier 0 core principles, development, documentation, glossary. Tier 1 security and quality. Tier 2 handoff project index, December 12 WI005/020/046/047, December 13 WI005, evening PC prepare and transport, evening worker, frontend cache and gated proxy. No frontend edits.

## Files and reproduction

- [Renderer](../../scripts/deployment/b2_transition_nginx.py) SHA-256 D98903E20F27CB2CB7BB622729C66E1D5F64ADD6E0CF187CDD0D4599FAA9C49A
- [Tests](../../scripts/deployment/test_b2_transition_nginx.py) SHA-256 F5E0B15A7357C7BCE9EC5B15932581100195AA7D24BC7CE16F22BD198F3580C7
- python -I -B scripts/validation/verify_b2_wi020.py verified 153 files, 751 classes and 151 asset routes. Manifest 91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6.
- python -I -B -S -m unittest discover -s scripts/deployment -p 'test_b2*nginx.py' -v passed 15/15, including eight original tests. Synthetic tests override the pilot hash only inside fixtures, with a separate test for hard refusal. Checked year and leap day rollovers, input drift, ACL changes, exact methods, disjoint resources, date conflicts and absence of private signer routes. Nginx GET implicitly includes HEAD.

## Remaining conditions and rollback

Supply only independently authenticated schedule and monitor policy IDs, active site, main HTTP configuration and proxy bytes from protected sources. Preserve buffers on the target only. Verify on-target package identity, policy password file and directory permissions, source IP continuity and spool readability, test complete configuration with nginx -t, verify unauthenticated/off-origin denial and each permitted GET. No fallback to broad aliases, no signer route. Before switching, preserve the complete prior site and all matching B1 artifacts. After B2 state changes, follow WI020 reconciliation before any reversal. No live rollback was performed.
