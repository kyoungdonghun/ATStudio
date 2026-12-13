# Evidence Pack — WI-20261213-ATS-002

2026-12-13 KST · se · Windows local Python 3.14 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with shared changes.

## Summary and scope

- [x] Added explicit mutually authenticated transport and an inactive loopback receiver factory for the WI046 store.
- [x] Tested actual synthetic TLS, missing slots, conflicts, failed authentication and a lost reply after durable writes.
- [x] Preserved existing evidence, ZIPs and B1. No external traffic, operational key, activation, billing, mail or Git mutation.

## Reference documents

[Handoff](WI-20261213-ATS-002-handoff.md) injection under .claude/config/context-injection-rules.json for se, implementation and verification.

| Tier | Inputs |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | docs/index.md, [REQ001](../user/REQ-20261213-ATS-001.md), docs/standards/evidence-pack-standard.md, docs/templates/eval-report-template.md, December 12 WI001, 020, 021, 024, 028–049 pointers in the handoff, especially [WI046](WI-20261212-ATS-046-evidence-pack.md) and [WI047](WI-20261212-ATS-047-evidence-pack.md) |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b1_final,b2_evening,b2_evening_pc} and WI036, WI041–043 build references. No frontend scope. |

## Evidence pointers

| Input or changed output | SHA-256 |
|---|---|
| [WI046 PC ZIP](../../build/WI-20261212-ATS-046/b2-evening-pc.zip) | 2253473e9fbfc42e5c489957ab6950a1e3e8a4e3ccdd882779fed68c29f3e734 |
| Git for Windows OpenSSL executable | 21c43808ddc48b9b2133ed4fe9f4f90d77305568ef3bb8291dd05d271e29a54b |
| [Transport](../../scripts/deployment/backup/b2_link/secure_link.py) | e8d0357d09b4ee37e135094e65833b74ba512ca6ecd2cfd93344b58d5cf75ff6 |
| [Tests](../../scripts/deployment/backup/b2_link/test_secure_link.py) | 966af0c0735dcb001c7f8107b81f08a7a599dbd817aaf6d16b937d2d6e1c8593 |
| [Log](../../build/WI-20261213-ATS-002/test.log) | c7448decafe5a5f182bc8508b4c3963b63d23d4627eee87ba8621c2b4ba45d72 |

[Transport contract](../../scripts/deployment/backup/b2_link/TRANSPORT.md) and [Korean summary](../user/WI-20261213-ATS-002-summary.md) document boundaries.

## Commands and tests

From repository root run `python -I -S -B scripts/deployment/backup/b2_link/test_secure_link.py`.
Initial and hardened suites passed 7/7. Expanded suite passed **10/10 in 0.269 s**, zero skips and zero failures. Existing OpenSSL generated ephemeral EC identities. Python TLS used loopback only with patched TCP destination. A lost 201 left a readable pair and exactly one deposit. Invalid framing, missing or different certificates, incorrect SNI, conflicting writes, late delivery, malformed pairs and partial storage failed closed. Redirect and timeout cases use injected responses or exceptions.

## Risks and rollback

The test replaces Linux path custody and Ed25519 verification with fixtures. WI003 owns combined execution. No real Linux ACL, public ingress, issuance, live authority, service availability or backup restoration conclusion follows. Withhold the adapter on any discrepancy. Retain all claims and partial files. No deployed change needs reversal. Handoff lists no blocked WI.
