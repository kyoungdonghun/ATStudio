# Evidence Pack — WI-20261213-ATS-001

2026-12-13 KST · pg · [REQ001](../user/REQ-20261213-ATS-001.md) · [Handoff](WI-20261213-ATS-001-handoff.md) · [Korean summary](../user/WI-20261213-ATS-001-summary.md)

## Summary and scope

- [x] Add an isolated Linux stdin/stdout signer bridge bound to the WI047/03 signer archive and a separately approved daily head, policy and ledger digest. Recheck the signed history before release.
- [x] Exercise missing, conflicting, interrupted, out-of-window and completed requests in synthetic data. Preserve consumed attempts.
- [x] Keep B1, historical ZIPs and operating environments unchanged. No real keys, external service, network, registration, persistent install, mail, payment or Git writes.

## Reference documents

Handoff inputs for the pg role, grouped by tier.

| Tier | Pointers |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates}.md |
| 2 | docs/index.md, REQ001, December 12 WI001, 020, 021, 024, 028–049, docs/standards/evidence-pack-standard.md, docs/policies/access-control-policy.md, docs/templates/eval-report-template.md |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b1_final,b2_evening,b2_evening_pc}, WI036 and WI041–043 builds. Direct dependencies include the [WI047/03 archives](WI-20261212-ATS-047-evidence-pack.md) and [WI049 harness](WI-20261212-ATS-049-evidence-pack.md) based on WI035. |

## Evidence pointers

Local main at `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with unrelated worktree changes. The individual SHA-256 values identify the actual inputs and changes.

| Path | SHA-256 |
| --- | --- |
| [Bridge](../../scripts/deployment/backup/b2_link/signer_bridge.py) | `a1a91ce7c321092407260d870cbf8f52335a5f67364998e8204b70a461ce0b06` |
| [Tests](../../scripts/deployment/backup/b2_link/test_signer_bridge.py) | `1315ebb82780fa2e669679b0643e4f1b01ef4688d9327ee65052559e67642b85` |
| [Contract](../../scripts/deployment/backup/b2_link/SIGNER.md) | `5d22e3dc75adf8b7f1edcc068379bbbad51927f4a298ea8e5bfc249a9f6ce41c` |
| [Signer](../../build/WI-20261212-ATS-047/03/b2-witness.zip) | `8a2cb23d20d8a37ce92d0aabc6d86f9a7bfd55f5e49e00af89d2406efac3b1cb` |
| [Worker](../../build/WI-20261212-ATS-047/03/b2-daily.zip) | `a3348a68091192c1f84d7e80eac0800fb3b2a929b547fd9c72f563eaa9f4a87a` |
| [Launcher](../../build/WI-20261213-ATS-001/check.py) | `adbc2322e429ac178a42d83a128d37a7aeab931a8e9bdc21658d5ebb8243bb97` |
| [Guest](../../build/WI-20261213-ATS-001/guest02.py) | `92f4aceda9f9621292d7762c02e51bb4bff8021203d78ddc7c8d8dbae2a1793a` |
| [Verifier](../../build/WI-20261213-ATS-001/verify.py) | `52e5ca3d440b3a672f17ad7e6e313f924a025a3516724855d28ff1fa0ce9ceea` |

## Commands and tests

The Python module uses unittest. No Java or frontend change. The VM launcher accepts only a fresh two-digit attempt directory. Use the verifier alone for the existing receipt.

```powershell
python -I -S -B -m unittest discover -s scripts/deployment/backup/b2_link -p test_signer_bridge.py -v
python -I -B build/WI-20261213-ATS-001/check.py 01
python -I -B build/WI-20261213-ATS-001/verify.py 01
```

Windows tests used temporary Ed25519 keys and a pinned OpenSSL with simulated time and POSIX ownership checks. [First run](../../build/WI-20261213-ATS-001/unit.log) passed 9 of 10. The missing pin correctly failed closed. The test expected FileNotFoundError, but the path-check stub led to WITNESS_FILE. The corrected assertion passed in isolation. [Second run](../../build/WI-20261213-ATS-001/unit02.log) passed 10 of 10 in 2.335 seconds, including stale approval, pinned rollback, changed mirror after claim, bad prior signature, incomplete archive, frame, replay, malformed dates and time bounds.

The offline Ubuntu guest [receipt](../../build/WI-20261213-ATS-001/01/result.json) has SHA-256 `3455114d8fe8112091fd5a5409f0870a62f9ab5625d6b73662f13285aa76eb75`. The verifier accepted seven ordered events and all eight pinned inputs. Guest Python 3.12.3 used a QEMU snapshot with no NIC and a synthetic December 29 clock. The guest checked worker and signer custody, rejected an unarmed worker, rejected missing and wrong daily approvals without issuing, then issued at 22:54 KST. The process output matched the archived pair exactly and the WI047 worker verified it. Repeat issuance, changed key pin and changed signature failed. The two roles shared one guest with synthetic identities.

The guest lifecycle took 209.9 seconds, exited 0 and powered off with zero QEMU stderr bytes and zero temporary files remaining before the receipt write. One console WARNING line matched cloud-init, schema, config and case-insensitive failed. No exact capitalized Failed marker occurred. This classifies a cloud-init configuration schema warning for this boot only. No exact field or link to earlier WI049 warnings can be established. Only fixed labels and a console digest were retained.

## Risks and rollback

The approvals, ledger, machine identity comparison and keys are synthetic. No real independent custodian, source freshness, protected Windows-to-Linux launcher, service schedule, deployment, capture, delivery or restore was established. The caller must reject partial output and nonzero exits and preserve consumed state. A stale external approval or coordinated rollback requires independent controls. Withhold this new bridge on any mismatch and retain receipts and claims. No operational rollback is required. No dependent WI is listed in the handoff.

