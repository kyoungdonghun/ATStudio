# Evidence Pack for WI-20261213-ATS-062

[REQ006](../user/REQ-20261213-ATS-006.md) · [Handoff](WI-20261213-ATS-062-handoff.md) · [Summary](../user/WI-20261213-ATS-062-summary.md) · [WI059](WI-20261213-ATS-059-evidence-pack.md)

## Summary and scope

On December 13, 2026 KST, pg verified Windows CurrentUser protection, exclusive control, independent signing, restart and fail-closed recovery using disposable synthetic material. The running application, WI044 JAR, WI059 files, operator storage and remote services were unchanged. No real credentials, operational addresses, private vault, external communication, Git mutation or actual enrollment.

- [x] [witness_windows.py](../../scripts/deployment/b2_history/witness_windows.py) calls the existing current-user DPAPI implementation in scripts/validation/vps-selling-web/operator.py. New keys, chain records and separate recovery references are protected. Only checksums, public verification material, retention metadata and secret signing material enter custody. No raw events or repository password. Session locking, consumed epochs, independent record digests, authenticated restart and status checks precede signing.
- [x] [witness_acl.ps1](../../scripts/deployment/b2_history/witness_acl.ps1) invokes the existing scripts/deployment/backup/private-custody.ps1 for the root and allowed immediate members. [WitnessKey.java](../../scripts/deployment/b2_history/WitnessKey.java) generates an Ed25519 pair for capture through a private pipe. The JDK 17 signer and verifier reuse unchanged HistoryCrypto.java.
- [x] [derive.py](../../scripts/deployment/b2_history/derive.py) specifies Linux-only protected input and one HKDF-SHA256 output for AES-256-GCM in the WI059 policy domain. Only the pure derivation and proof contract were exercised with synthetic data. No live input file, entropy inspection, Linux custody or proof of restic password survivability. The existing password must be a high-entropy secret. Rotation or loss can make historical objects unrecoverable.
- [x] [WINDOWS.md](../../scripts/deployment/b2_history/WINDOWS.md) gives the exact Windows and isolated source APIs. [test_witness_windows.py](../../scripts/deployment/b2_history/test_witness_windows.py) shows an executable integration example with locally simulated VPS callbacks. The real transport, physical source identity, live fence and independent latest reference are mandatory external inputs.

## Reproduction and evidence

Windows main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with prior and concurrent work. Python 3.14.3, Windows PowerShell 5.1, JDK 17.0.12. Run `python -I -S -B scripts/deployment/b2_history/test_witness_windows.py` from the repository root. Temporary test roots and processes closed at completion. No deployment or scheduled work. Ignored build/WI-20261213-ATS-062 outputs follow.

| Output | Result |
|---|---|
| initial.log | Two tests passed in 75.631 seconds. Actual Windows protection, file locking, enrollment, signing, deliberately damaged intermediate record, stale and concurrent sessions, derivation and recovery checks |
| reference.log | TestCustody.test_reference passed in 0.699 seconds. Protected reference round trip, wrong repository and truncation denial |
| restart.log | Three tests passed in 81.250 seconds. A new Python process decrypted the supplied protected reference, reopened the same test vault and refused signing in OPEN. The full test also rejected stale admission, incorrect nonce, wrong terminal state, unsupported files and a corrupted prior DPAPI record |
| limit.log | TestCustody.test_reference and TestCustody.test_separation passed in 0.934 seconds after limiting the last permitted epoch to 62. The test verified rejection of 63. The whole integration was not rerun after that boundary-only edit |

Reviewed final SHA-256 checksums for witness_windows.py 3b5e0b65b02b0f49fb6207b99bb2eaa1bdd9937b3a742013e9894294c8a21bb0, witness_acl.ps1 7a7c42dcdae861d52288047365ba7b815bf113281bc14e083f2a2c93381650cd, WitnessKey.java 3e689aa8c6adb9cf7738bd86909e8963a4a05357e78b51fbe797aabc3403b771 and derive.py d57fc576b6ff38a594d36bbb98ac74157a3c83b9863f7b5e74ad2bb36d530384. All six WI059 source, documentation and fixture hashes matched the prior review. WI062 changes limited to the six linked code and documentation files, report pair and ignored outputs.

## Risks and rollback

- Always persist and independently confirm the current encrypted reference outside the strictly enumerated key directory. Verify OPEN before any exposure. Stop on stale, missing or ambiguous state. Do not reset the trust root, remove an epoch or enroll again to recover from a failed operation. No PC or secret loss recovery was attempted. Simultaneous rollback of the journal and the chosen external reference cannot be detected from those two old copies alone. CurrentUser protection does not prevent misuse by code already running with that identity.
- The observed PC and simulated VPS share one machine. Actual source fencing, authenticated transport and independent key custody are still required. No synchronous confirmation in WI044. A source loss during OPEN precludes safe automatic restore. Preserve old copies and consumed steps, isolate all writers and require reconciliation. No traffic decision here. WI064 owns independent review.

## References

The WI062 handoff injected .claude/config/context-injection-rules.json for pg with required tiers 0 and 1. Tier 0 core-principles, development-standards, documentation-standards, glossary. Tier 1 security-policy, quality-gates, access-control-policy. Tier 2 AGENTS.md, docs/index.md, React guidance, ADR-20261212-001, REQ003–006, WI029/032/033/038, WI059, scripts/deployment/b2_history and scripts/deployment/backup/private-custody.ps1.
