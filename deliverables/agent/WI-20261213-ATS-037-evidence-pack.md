---
version: 1.0
last_updated: 2026-12-13
project: PRJ-ATS-001
owner: re
category: evidence-pack
status: stable
related_wi: WI-20261213-ATS-037
---

# WI-20261213-ATS-037 B1 private inputs and release evidence

[REQ005](../user/REQ-20261213-ATS-005.md) · [Handoff](WI-20261213-ATS-037-handoff.md) · [Summary](../user/WI-20261213-ATS-037-summary.md)

## Change summary and scope

2026-12-13 KST, re on Windows, main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 plus concurrent changes. Local work only by re. No real credentials, host contact, Git writes, service start, authority issuance or previous artifact edits by re.

- [x] Pre-stage source, account, mailbox and 14-member historical checks. Match the distinct seven archived receipts and seven original IDs.
- [x] Compare operator-supplied terms, assents, measured pins and a separately confirmed exact digest before exclusive input creation. Preserve partial writes.
- [x] Validate retained 14 and 15 member lists, prior and final ledger records, verified receipt, release request, claim, response, empty continuity and handoff. No restore claim.

## Reference documents

Handoff injection per .claude/config/context-injection-rules.json for re, testing. The handoff contains the complete context inventory.

| Tier | Input pointers | Use |
| --- | --- | --- |
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Scope, Python, language and evidence |
| 1 | docs/policies/{security-policy,access-control-policy,quality-gates}.md | Confidentiality and authority |
| 2 | AGENTS.md, docs/index.md, docs/standards/evidence-pack-standard.md, REQ-20261213-ATS-002 through 005, December 12 WI001 and WI045, December 13 WI011, WI017 and WI034 | Historical receipts, prior release and service contracts |
| 2 | build/WI-20261212-ATS-001/audit_completed.py, build/WI-20261212-ATS-045/b1-final.zip, scripts/deployment/backup/{b1_final,b1_transition,pilot_native,daily_native,b1_field_service} | Frozen input and release checks |

## Evidence pointers

| Path | SHA-256 |
| --- | --- |
| [inputs.py](../../scripts/deployment/backup/b1_field_inputs/inputs.py) | 8fc5f0cd4e9eed10914a1cbc927fdd717a1fb6b7005d8c5decc17ff1d266643a |
| [test_inputs.py](../../scripts/deployment/backup/b1_field_inputs/test_inputs.py) | baf61f56881608f250897277907faf9b0b0d7801db46a56e0c04ff8e55f09bbb |
| build/WI-20261213-ATS-037/first.log | 493c824f3afb2ad846f01926cf7f45711d6b4619e312e6fe8b0884a356f9976d |
| build/WI-20261213-ATS-037/expanded.log | 62917bc6b12e14b22ed1453c8fc3c8a17cc572b7a4021cfbac5a3228430d43dc |

## Reproduction and results

Run `python -I -B -S scripts/deployment/backup/b1_field_inputs/test_inputs.py -v` from the repository root. The first run passed 9 of 9 tests. The expanded run passed 12 of 12 in 0.236 seconds with zero skips. Pinned WI045 ZIP, synthetic local files, no network or process execution. Linux ownership, native services, SQL, timers and lock responses simulated. Checked the pinned WI006 daily loader separately with a synthetic configuration and temporary source tree.

The MA reported a successful VPS preview on December 13. The report gave 14 historical members, 628 files, 10,407,240,481 source bytes, a calculated 1,527 seconds and a successful read-only database probe. The MA owns these observations. Preview does not contact object storage or establish later backup, billing, release or recovery success.

## Operator contract and rollback

The MA pins the module bytes before loading with isolated Python 3.12 using `-I -B -S` in a fresh process for each call. Call `main(mode, payload)` through the approved operator. The 45-second process alarm and 8-second SQL tool timeouts do not grant a retry. Keep private files on the host.

- `preview` and post-stage `inspect` take an empty dictionary. Independently reconcile observed commitments and both WI036 unit hashes. Confirm internal storage membership and lock absence with the separate WI001 audit.
- `review` takes operator-provided `authority` and UTF-8 `terms`. Compare the returned private document digest independently. `prepare` additionally requires the confirmed `authority_sha256`. The module only substitutes the measured repository ID for its hash. The operator owns REQ005/WI038 consent, spending, timing and freeze decisions. Preserve at least 1,725 seconds for WI036 prestart.
- After a confirmed inactive pair, `verify` takes only `authority_sha256`. Check the two handoff hashes and reconcile fresh storage separately. The result covers retained worker evidence and current local release. The module never starts or retries a backup, prunes data, creates a schedule or runs restoration.

Withhold this local module on drift. Preserve any partial control, lock, claim, service or storage evidence for independent reconciliation. No runtime rollback applies to the delegate. WI038 owns independent review.
