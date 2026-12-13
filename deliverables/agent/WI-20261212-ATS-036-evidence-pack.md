# Evidence Pack — WI-20261212-ATS-036

2026-12-12 KST · se · Windows Python 3.14.3 · main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus shared local changes. [Approved scope](../user/REQ-20261212-ATS-008.md) · [Handoff](WI-20261212-ATS-036-handoff.md) · [Summary](../user/WI-20261212-ATS-036-summary.md)

## Summary and DoD

- [x] Built a new unarmed ZIP from the exact preserved WI031 ZIP. Keep the historical 14-point approval separate from the verified final B1 attachment and its COMPLETE state.
- [x] Rechecked full inventory and storage evidence against replayed B2 history through day seven. A bare list of 15, stale or conflicting evidence, failed first capture and a consumed attempt block further progress.
- [x] Ran synthetic tests and retained logs. No host access, provider operation, real data, install, schedule, enrollment, external delivery, charge or Git mutation.

## Reference documents

Handoff context under .claude/config/context-injection-rules.json for se, local deployment tooling.

| Tier | Pointers | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, script style, terminology and evidence |
| 1 | docs/policies/{security-policy,quality-gates}.md | Redaction, negative controls and independent review |
| 2 | docs/index.md, REQ008, December 12 WI001, 020, 021, 024 and 028–035 evidence | Prior finite schedule and observations, release, package history and rehearsal boundaries |
| 2 | scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, WI031 ZIP | Approved paths and pins. Frontend pointers in the handoff do not apply to this change. |

## Evidence pointers

The [builder](../../scripts/deployment/backup/b2_cutover/package.py#L41) verifies both the WI031 ZIP and custody, changes b2_job, b2_checks, b2_observe and b2_receipt in memory, adds one guarded module and regenerates custody. The other 17 module bodies are byte-identical. [Reproduction and input requirements](../../scripts/deployment/backup/b2_cutover/README.md) identify the new private fields and the existing B1 outputs. No operational input record is supplied.

| Artifact | SHA-256 |
| --- | --- |
| [WI031 input, unchanged](../../build/WI-20261212-ATS-031/b2-daily.zip) | 4e85baae1a2bb4514bae14b449ce04f913b3986e8440e51611f5469004be472b |
| WI031 custody.json | 280c5c0e14b523f6ad3a140b0d5467339ff3a6374479a22b2c1bea25a4e33eb1 |
| b2_cutover/package.py | ab4c09d6be3c6eff7a5157c13a1c584731ae1b1c6fd272116961409f3e7ec63b |
| b2_cutover/b1_cutover.py | 44631e9952dca94284f088dc0c9b8909c0ddddb39708280fd97db61f487b97e1 |
| b2_cutover/test_cutover.py | 1908b43a92f41cbe09e8a9235f1db7685320272bf3f8d097c5551e01e3e4add9 |
| [WI036 ZIP, 385,271 bytes](../../build/WI-20261212-ATS-036/b2-daily.zip) | 4e77edeeb526595852f04a57c2a695a18a208262dc4769a7219adc49aced1cb4 |
| WI036 custody.json | f6f1542f269ccf14e00734505c74940b92f98269f24f288fbe2b53b39107078c |

[Initial checks](../../scripts/deployment/backup/b2_cutover/b1_cutover.py#L37) validate the 15 distinct full IDs, final B1 receipt, release, configuration hash, V2 claim and successful result. The independently reviewed authority binds the sorted historical ID set, observation time, exact B1 state and result. The worker requires a new approval. The original budgets, owner, source, witness, release and signature checks remain in force.

[Daily checks](../../scripts/deployment/backup/b2_cutover/b1_cutover.py#L84) compare the complete live ID set to 15 through 21 expected entries, require the exact prior read, and replay the retained internal inventory and ACL links at publication and on later days. A second guard immediately before dispatch checks the current state and signed history. The capture checks the KST day, previous private release IDs and uniqueness of the new full ID. The 22nd ID is the final simulated result. A fresh post-run provider listing remains separate.

## Commands and tests

Run from repository root, with TMP, TEMP and TMPDIR set to the local WI036 output directory for historical regression fixtures.

```powershell
python -I -S -B scripts/deployment/backup/b2_cutover/package.py
python -I -S -B scripts/deployment/backup/b2_cutover/test_cutover.py
python -I -S -B -m unittest discover -s scripts/deployment/backup/b2_native -p 'test_b2_*.py' -v
```

Two package invocations produced the same bytes. [Final log](../../build/WI-20261212-ATS-036/final.log) records **2/2** outer tests in 34.202 s, including **28/28** isolated capsule tests in 32.375 s, zero failures or skips. All 22 module entry points refused the unexpected execution argument. Wrong input and custody pins and an output collision were rejected. [Historical regression](../../build/WI-20261212-ATS-036/wi031-regression.log) passed **50/50** in 38.378 s. Counts overlap with the original integrated tests and are reported separately. The [earlier candidate run](../../build/WI-20261212-ATS-036/candidate.log) passed 27 inner cases before extending the tests. An earlier memory-only variant passed the initial set before the pre-dispatch guard was moved later and per-day receipt IDs were rechecked. No failed test runs occurred in WI036. Prior WI025 findings remain recorded in WI028–030.

The [B1 fixture](../../scripts/deployment/backup/b2_cutover/test_cutover.py#L22) used the existing attach_v2 and OnlineCapture.run implementations, local ledger files, simulated SQL, storage and Java responses. It checked canonical state, result and verified receipt bytes. The [adapter](../../scripts/deployment/backup/b2_cutover/test_cutover.py#L95) verifies the historical test source before substituting synthetic inputs in memory. The 20 inherited tests and eight [new cases](../../scripts/deployment/backup/b2_cutover/test_cutover.py#L135) covered the unsigned list, independently changed approval pins, rehashed conflicts, duplicated or missing IDs, both ends of the seven-day sequence, mutated seals and signed packets, first-day failure, drift during admission and rejection of this local authorization. Temporary test roots were removed. No material was copied from a private environment.

## Risks, rollback and chain

Keep the unarmed local ZIP withheld on any mismatch. Preserve evidence, the original worker, claims, state, ledger, scheduled history and all snapshots. No service rollback is needed. Real B1 custody, independent historical observation, new pricing and cost approval, systemd behavior, production timing, post-capture inventory, witness delivery, PC enrollment, mail and restore remain outside this local test. A valid pin cannot grant approval. [WI039](../user/REQ-20261212-ATS-008.md) follows WI036–038 for independent review.
