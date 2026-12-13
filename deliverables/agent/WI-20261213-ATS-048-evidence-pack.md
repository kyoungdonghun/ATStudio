# Evidence Pack for WI-20261213-ATS-048

2026-12-13 KST · PG · [Handoff](WI-20261213-ATS-048-handoff.md) · [REQ](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-048-summary.md)

## Summary and scope

- [x] Provide a fixed Windows console and target path for the previously approved TEST merchant, including read-only reconciliation and refusal to overwrite.
- [x] Exercise input, transport controls, failure and recovery logic using synthetic values and local test doubles.
- [ ] MA owns all real host, session, user input, installation and read-back decisions. No network, authentication, real key access, delivery, transaction, Git operation or service change by PG.

## Reference documents

PG security assignment under `.claude/config/context-injection-rules.json`. Inputs from WI048.

| Tier | Inputs |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md |
| 1 | docs/policies/{security-policy,quality-gates,access-control-policy}.md |
| 2 | AGENTS.md, docs/index.md, .agents/skills/react-best-practices/AGENTS.md, docs/adr/ADR-20261212-001-b2-trial-membership.md, REQ-20261213-ATS-{003,004,005,006} and WI-20261213-ATS-{029,032,033,038,041} |
| 2 | deploy/single-vps/restricted-mail/enroll.py, scripts/validation/vps-selling-web/operator.py, scripts/deployment/b2_release_check/runtime.py, MA's preflight statement in the handoff |

## Evidence pointers

New files under `scripts/deployment/b2_release_check/` only:

- `enroll_test.py` verifies LF-normalized SHA-256 of the operator and target code. The trusted operator's `ssh(forward=False)` pins the host and uses an existing agent, batch mode and no forwarding. Fixed remote command contains the target program only. The private frame and approved local digests cross stdin. No key or pin in the command line. Do not use the older merchant cache path. No browsers or vault writes.
- A check authenticates the target before any prompt. An existing matching credential returns without input. A mismatch, missing agent, failed preflight or unexpected output holds. A private Windows terminal is mandatory for enrollment. Matching client then secret values are compared to both local pins, format and role. The elapsed-time window is 420 seconds. A material wall-clock discrepancy, changed pin or failed fresh target check prevents sending the write. There is a fixed empty local lock to exclude simultaneous console enrollments.
- `credential_host.py` validates the exact request shape, sole claim, both role-specific TEST values and both expected SHA-256 digests before encryption. The server also requires matching root-owned local routing pins when present. MA observed no server-side pair, so the trust anchor in that case is the operator's existing approved local pins over authenticated SSH. The target enforces root-owned, non-writable-by-others path components, the existing host secret and 0700 target directory, disables core dumps for the target process, and passes data to and from systemd-creds over pipes. The target does not place plaintext in a file. After a successful decryption and pair check in memory, only encrypted bytes enter a 0600 staging inode. A hard link with no replacement and directory sync publishes the ciphertext. Unexpected files, link counts, owners, modes or decryption results never trigger removal.
- A fresh host check after enrollment validates the encrypted credential in place. Unexpected results trigger only a read-only reconciliation. The local status is an allow-listed aggregate without remote error text or returned values. The dedicated installation ID and file name are both `atstudio-b2-test`.

## Commands and results

```powershell
python -I -B -S scripts/deployment/b2_release_check/test_enroll_test.py
```

All 10 isolated tests passed in Windows. They cover pinned-code identity and command compilation, prompt suppression, roundtrip and recheck order, lost acknowledgment without a second write, an existing credential or competing write, stale/changed input, target role/type/digest mismatches and LIVE rejection, a fake encrypted roundtrip including corrupt and plaintext output rejection, stdin-only transport with silenced diagnostics and an actual temporary-file no-clobber hard link. The fake codec only exercises control flow. No real SSH, sudo, Linux host key, systemd encryption, live target decryption or service integration was exercised by this WI.

## Operator handoff

MA-only commands, not executed by PG. Start with the read-only action. Console input is required only for the second action on a confirmed absent credential.

```powershell
python -I -B -S scripts/deployment/b2_release_check/enroll_test.py check
python -I -B -S scripts/deployment/b2_release_check/enroll_test.py enroll
python -I -B -S scripts/deployment/b2_release_check/enroll_test.py check
```

| WI048 status | Exit | Action |
|---|---:|---|
| VERIFIED | 0 | Existing pair matched. No write needed. |
| INSTALLED | 0 | Installation and independent status returned success. |
| ABSENT | 3 | Successful no-write check found no file. |
| HELD | 4 | Check console, agent, host and input prerequisites privately. |
| UNKNOWN | 5 | Read-only check only. Reconcile before considering a further attempt. |

Native consumer setting for a future separately reviewed B2 systemd service:

```ini
LoadCredentialEncrypted=atstudio-b2-test:/etc/credstore.encrypted/atstudio-b2-test
```

Its in-unit launcher must read only that named file beneath the systemd-provided credentials directory in memory. Enforce canonical JSON with exactly `TOSS_CLIENT_KEY` and `TOSS_SECRET_KEY`, apply the approved digest and TEST-only checks in WI041, and never log or interpolate the values into an argument or persistent environment file. Do not attach the credential to B1 or other units.

## Risks and rollback

Host-bound encryption permits a privileged administrator of that host to decrypt. No assurance about swap, host-level recording or an untrusted OS is implied. The real host check and operational delivery remain separate from the local evidence. There is no automatic deletion, rotation or fallback to LIVE. Preserve an unexpected file and investigate. At the end of the trial, MA must detach the credential from its sole authorized consumer, remove only the verified trial ciphertext under the approved closure plan and confirm its absence. This local WI has nothing to revert on the server. WI047 reviews the candidate separately.
