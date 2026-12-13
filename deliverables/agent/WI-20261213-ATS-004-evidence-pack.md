# Evidence Pack — WI-20261213-ATS-004

2026-12-13 KST · pg · [REQ002](../user/REQ-20261213-ATS-002.md) · [Handoff](WI-20261213-ATS-004-handoff.md) · [Summary](../user/WI-20261213-ATS-004-summary.md)

## Summary and scope

- [x] Reproduced and corrected cross-date issuance, ambiguous missing slots and identical TLS peer credentials.
- [x] Exercised positive, replay, interrupted and conflicting outcomes. Coordinated the transport pin with WI005.
- [x] Preserved B1 and older evidence. The MA requested one additional isolated guest in this WI. No remote traffic, operational input, activation, installation, payment, real mail or Git write.

## Reference documents

Handoff inputs under .claude/config/context-injection-rules.json for pg, independent review.

| Tier | Pointers |
| --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | docs/index.md, REQ002, docs/standards/evidence-pack-standard.md, docs/templates/eval-report-template.md, December 12 WI001, 020, 021, 024, 028–049 handoff pointers and December 13 [signer](WI-20261213-ATS-001-evidence-pack.md), [transport](WI-20261213-ATS-002-evidence-pack.md) and [runner](WI-20261213-ATS-003-evidence-pack.md) |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native,b1_final,b2_evening,b2_evening_pc,b2_link} and WI036, WI041–043 build references. The exercised dependencies are WI035, WI046, WI047/03 and the WI001 guest harness. |

## Evidence pointers

Local main at 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus shared untracked work. SHA-256 identifies the actual files under scripts/deployment/backup/b2_link and build/WI-20261213-ATS-004.

| File | SHA-256 |
| --- | --- |
| signer_bridge.py | 060cde556ad349e729931c9c5ffd49f112d76d8d1b698f8b8919f6690b272d3d |
| test_signer_bridge.py | e8f34a1956884e8755a90ff76f6e2ec0fb44816beb80220fc48aa0a92606beff |
| SIGNER.md | 75724d96196b2d6e03e897e68f69bc723849dfd5454c4c09ad3859786ecf985c |
| secure_link.py | e678c2c681f9f91c15e490f2c1b8e424f4d3f362a3040cdc8fe7c329b31d44a4 |
| test_secure_link.py | 0aeed63e09debfad55dd3c890f69fd2a08a6ced6290e364b725d0958a7b698a0 |
| TRANSPORT.md | 361cae658f081fd570c370df839658b17cda8a3148dbf8379d86b6c1864de324 |
| baseline.py | 91ad2c1954d9eeb825902719322b9dd4019e34f4af1743a26d35df0a81f4c99e |
| check.py | 31a39d4867f5bce8b75938753411f123cb82c0615d7eeda6e084840bd2fb8006 |
| guest02.py | 3362046c08be451856fb3350249995f0c00992192c6c8d26894721143c406a39 |
| tls.py | 1887e715ee92cf1a8122b7a67186c8311d4b198e503f64a62e83592131260d78 |
| verify.py | c04bb130a316bce958e6d2087d61697512b3a0e5e7e6eaa5c0bcfe2b867f45e4 |

## Commands and tests

Windows Python 3.14, isolated unittest processes and temporary synthetic material. No Java or frontend change.

```powershell
python -I -S -B -m unittest discover -s scripts/deployment/backup/b2_link -p test_signer_bridge.py -v
python -I -S -B build/WI-20261213-ATS-004/baseline.py
python -I -S -B scripts/deployment/backup/b2_link/test_secure_link.py
```

The [clock regression](../../build/WI-20261213-ATS-004/signer-before.log) moved the signer's date one day backward after approval. WI001 returned no frame but created both files on the unapproved date. A guarded WI047 clock now checks each sample against the request day and start time. The focused case passed and [11/11 passed](../../build/WI-20261213-ATS-004/signer-after.log) in 2.438 s, zero skips.

The first slot test patched Path.stat, which does not intercept Path.lstat on this interpreter. See link-before.log and link-after.log. The corrected focused case passed in link-focused.log. The final fixture masks exists on an actual partial file and raises PermissionError on lstat. Baseline.py reconstructs WI002 in memory and verifies its original digest before running. [Two methods failed as expected](../../build/WI-20261213-ATS-004/link-confirmed-before.log), including both same-certificate factory subtests. The corrected receiver checks both paths before 404 and both factories require distinct single leaves. [12/12 passed](../../build/WI-20261213-ATS-004/link-confirmed-after.log) in 0.258 s, zero skips. Windows uses a simulated private-path check and signature callback.

## Single offline guest

The launcher ran once via `python -I -B build/WI-20261213-ATS-004/check.py 01`. Use `python -I -S -B build/WI-20261213-ATS-004/verify.py` for read-only verification. The [receipt](../../build/WI-20261213-ATS-004/01/result.json) SHA-256 is c132c5aa834b2071c879b9881b2d5254ef3dae33cbda447f787888808b170d22. The verifier checked all 21 input pins and nine ordered events. QEMU exited 0 after 243.5 seconds, powered down and left zero temporary files and zero stderr bytes.

Ubuntu Python 3.12.3 ran with no NIC, synthetic December 29 time and one guest hosting both roles. WI047/03 rejected missing and conflicting approvals, then signed at 22:54 KST. A separate process loaded WI046 and exercised mutual TLS on ephemeral IPv4 loopback with only TCP destination substitution. The Linux store verified Ed25519 using the synthetic public key, returned absence then matching bytes, rejected replay and preserved root-owned mode 0600 files. The worker verified the pair and rejected a modified key pin and signature. The unarmed worker held.

**Separate schema failure.** The guest ran cloud-init schema against its own synthetic user-data. Exit 1 matched ssh_genkeytypes, short and invalid. The inherited WI035 seed explicitly sets ssh_genkeytypes to an empty list. This boot completed the tested path with SSH service and socket masked. Actual host key generation was not measured. Keep the seed out of deployment and resolve the setting before a future guest run. No second guest, raw console, schema text or earlier evidence edits.

## Follow-up guest 02

The MA authorized one additional local boot to resolve the schema failure. Attempt 01, its code and the old seed recipe remain unchanged. The new launcher kept the same 21 pinned inputs except for the revised guest script. It omitted ssh_genkeytypes and selected only write_files, set_hostname and update_hostname as init modules. This kept the NoCloud fixture files and hostname guard while excluding the SSH module. The isolated snapshot still had no NIC and kernel masks for ssh.service and ssh.socket.

Ran `python -I -B build/WI-20261213-ATS-004/check_clean.py 02` once. Read-only `python -I -S -B build/WI-20261213-ATS-004/verify_clean.py` returned OFFLINE_CHAIN_SCHEMA_SSH_VERIFIED. The [second receipt](../../build/WI-20261213-ATS-004/02/result.json) has SHA-256 e15ebd2fece6b20efbf9457bcc5cda52e94fddb81f71f5c13bbfe1828f34c191. The launcher and guest hashes are in its harness section. The verifier SHA-256 is 35573acb629f55caed8219cb5a932549b7b16d80380e1d7b80d9904a2e2c0cab.

All ten events passed, including issuance, TLS, replay rejection and verification by the worker. Schema returned 0. There were no recorded warning or failure markers. The guest checked its init module list, absence of the cloud-init config_ssh marker and host key files, and both SSH units masked and inactive. QEMU powered off after 224.8 seconds, exit 0, zero stderr and zero temporary files. The first verifier again returned the historical schema failure separately. No claim about the VPS follows from either boot.

## Risks and rollback

Keep one isolated process per issuance and one protected writer. Distinct certificates do not establish independent key custody. Stable approvals, independent clocks, protected launchers, ingress and rollback detection still require external controls. This work establishes no live backup, restore or readiness. Withhold the changed modules and dependent caller together on discrepancy and retain all consumed claims and partial files. No operational reversal or dependent WI in this handoff.
