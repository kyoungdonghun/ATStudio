---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: PG
category: evidence-pack
status: confirmed
dependencies:
  - path: WI-20261223-ATS-033-handoff.md
    reason: Local source review and publication boundaries
  - path: ../user/REQ-20261223-ATS-004.md
    reason: Approved selective preservation
---

# Evidence Pack for WI-20261223-ATS-033

## Summary

On 2026-12-23 KST, PG reviewed 14 local candidates on Windows at main
`30fc8957da2533c6a9b759e7342f92ea89b1ac6c`. The selection includes 13
source and test files plus a new public summary in place of one private
runbook. A separate source dependency needs its mixed line endings preserved.
See the [user summary](../user/WI-20261223-ATS-033-summary.md).

## Scope and acceptance

- [x] Inspect content, published references, dependency pins and Git filters.
- [x] Keep local originals intact. Omit personal recovery history, private
  enrollment data, recipient values and recipient digests.
- [x] Exercise synthetic backup and host checks without scheduling, service
  management, private storage, real messages or provider access.
- [x] Supply a reproducible source selection for independent checkout review.

## Reference documents

The [handoff](WI-20261223-ATS-033-handoff.md) uses
`.claude/config/context-injection-rules.json` for PG, security review, tiers 0 and 1.

| Tier | Inputs | Purpose |
|---|---|---|
| 0 | `docs/standards/core-principles.md`, `development-standards.md`, `documentation-standards.md`, `glossary.md` | Scope, evidence, language and terminology |
| 1 | `docs/policies/security-policy.md`, `docs/policies/quality-gates.md`, `docs/architecture/system-design.md` | Privacy, local checks and delegation |
| 2 | [Current entry](../../docs/index.md#current-decision-entry), [earlier checkpoint](../../docs/registry/git-checkpoint-20261117.md), [recent acceptance](../user/WI-20261223-ATS-032-summary.md), [request](../user/REQ-20261223-ATS-004.md) | Historical evidence and present limits |
| 2 | [Server](WI-20261223-ATS-019-evidence-pack.md), [PC](WI-20261223-ATS-020-evidence-pack.md), [route](WI-20261223-ATS-021-evidence-pack.md), [review](WI-20261223-ATS-022-evidence-pack.md), [schedule receipt](WI-20261223-ATS-023-evidence-pack.md) | Prior identities and one-date scheduling scope |

React references were conditional. This review contains no UI changes.

## Evidence pointers and exact selection

| Directory | Selected files | Review outcome |
|---|---|---|
| `scripts/deployment/b2_evening_live/` | `continue_pc.ps1`, `continue_pc.py`, `continue_route.py`, `continue_server.py`, `test_continue_pc.py`, `test_continue_route.py`, `test_continue_server.py` | All seven are LF. All four operational source digests match WI022. Six direct file pins match, including the PowerShell entry, PC monitor, route helper and handler, server helper and worker. |
| `deploy/single-vps/operator-mail/` | `OperationalMailSubmit.java`, `README.md`, `atstudio-operator-mail.service`, `control.sh`, `operator.py`, `operator_mail.py` | Keep Git LF handling. The package references already versioned relay, Java and operator helpers. Recipient and service data come from protected runtime inputs. No bundle was built. |
| `deploy/single-vps/runbooks/` | [host-hardening-public.md](../../deploy/single-vps/runbooks/host-hardening-public.md) | Preserve the original locally. The new summary retains verification sections, the bounded MySQL checks and the journal correction. The earlier [exclusion](WI-20261106-ATS-005-evidence-pack.md) still applies to the original. Historical fingerprints stay with their owners. |

Two dependencies were reconciled with MA. The [host contract test](../../scripts/deployment/host-hardening/test_candidates.py#L52)
reads the public summary with the original assertions intact. The root
`.gitattributes` now exempts only `scripts/validation/backup-admin-monitor/monitor.py`
from text conversion in this change. The file on disk was never edited.
Keep its existing bytes in the selected tree together with that attribute.

Source review found no literal recipient addresses, personal recipient pins,
private keys or local user paths among the 13 sources. The IP literals were
loopback and test fixtures. The route fixture reuses a public address from
the existing synthetic test. No connection was attempted. Long digest literals
are checks on source, generated or installed files and the restricted-mail JAR.
This inspection cannot establish the current contents of deployed files.

## Commands and results

Run the following offline commands from the repository root with Python 3.14.3.
On Windows the server, PC and route groups passed **9, 8 and 13 tests**
respectively with the original files. They use synthetic journals, generated
receipts, mocked transport, simulated timers and disposable files.

```text
python -I -S -B scripts/deployment/b2_evening_live/test_continue_server.py -v
python -I -S -B scripts/deployment/b2_evening_live/test_continue_pc.py -v
python -I -S -B scripts/deployment/b2_evening_live/test_continue_route.py -v
python -I -S -B -m unittest discover -s scripts/deployment/host-hardening -p "test_*.py"
```

The last command passed **30 tests** after the path change. The six original
candidate tests passed before the change and overlap this group. The
PowerShell parser accepted the scheduler source without invoking it.

For a clean checkout, pipe this snippet to `python -I -S -B -` at the root.
It imports the definitions without starting the monitor.

```python
import hashlib, pathlib, sys
sys.path.insert(0, str(pathlib.Path("scripts/deployment/b2_evening_live").resolve()))
from continue_pc import m
pins = m.PINS | m.ALERT_PINS
assert len(pins) == 13
assert all(hashlib.sha256(path.read_bytes()).hexdigest() == pin for path, pin in pins.items())
```

The working files passed all 13 checks. Comparing each file with
`git show HEAD:<path>` exposed one failure at the base commit. A single
CRLF in the alert helper had become LF. Replacing just that CRLF in memory
reproduced the original Git blob and broke its required digest. After the
attribute change, `git hash-object --path <path> <path>` matched
`git hash-object --no-filters <path>` for all 13 inputs. Neither command
writes objects. The final candidate must include the original helper bytes
even if a cached status omits the path. WI036 owns the checkout check.

For mail, compare the original files and temporary LF copies. Parse both
Python modules with `ast.parse`, compile the three embedded Python blocks
without executing them, and use Git for Windows `sh -n control.sh` on the
LF copy. All passed. The three shell, service and worker payloads matched
the LF normalization in `operator.py`. Compile the following sources to
separate temporary directories for the two inputs.

```text
javac --release 17 -encoding UTF-8 -proc:none -d <temporary-output> scripts/validation/feature-trial/SalesMailSubmit.java scripts/validation/feature-trial/SensTrialSubmit.java <operator-mail-directory>/OperationalMailSubmit.java
```

JDK 17 produced three byte-identical class files across the two builds.
No application or mail entry point was invoked. A case-insensitive Git
search of scripts, deployment sources and agent evidence found no raw or
normalized mail source hashes pinned at the base commit.

The initial IP screen stopped on the public synthetic fixture. A follow-up
reader used the wrong Windows text encoding. Explicit UTF-8 and comparison
with the existing route test resolved both diagnostics. The separate
line-ending failure above remains a finding against the base commit.

## Risks, rollback and follow-up

WI036 and WI037 own clean reproduction and independent review. To withdraw
this selection before publication, omit the related paths together and keep
the local originals. Keep the public summary and its test reference paired,
and keep the attribute and alert helper paired. Never replay a ticket, alert
or probe for a source check. This work performed no Git write, deployment,
schedule inspection or change, real backup, restore, mail submission,
payment, account access or change to download controls.
