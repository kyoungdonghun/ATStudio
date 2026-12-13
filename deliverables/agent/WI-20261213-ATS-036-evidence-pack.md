---
version: 1.0
last_updated: 2026-12-13
project: ATS
owner: qa-integ
category: evidence-pack
status: stable
related_wi: WI-20261213-ATS-036
---

# WI-20261213-ATS-036 B1 service preparation

[REQ005](../user/REQ-20261213-ATS-005.md) · [Handoff](WI-20261213-ATS-036-handoff.md) · [Summary](../user/WI-20261213-ATS-036-summary.md)

## Summary and scope

2026-12-13 KST. Windows Python 3.14.3, main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with prior unrelated changes. Local scope only. MA owns every host action and the independent approval.

- [x] Bound the exact WI045 archive, entry, adapter, and corrected unit plan in a program for the existing authenticated operator. No new connection or credentials.
- [x] Tested staged admission, single-use dispatch, uncertain results, read-only status and withdrawal of the temporary approval digest with local fixtures. No production action, receipt, claim or purchase by the delegate.
- [x] Coordinated with WI037 for separate private approval preparation and post-run verification. WI038 review remains necessary.

## Reference documents

Injected via the handoff and `.claude/config/context-injection-rules.json`, qa-integ, offline testing. Full applicable pointers are retained in the handoff.

| Tier | Inputs and reason |
|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md for quality, traceability and scope |
| 1 | docs/policies/{security-policy,access-control-policy,quality-gates}.md for redaction and isolation |
| 2 | AGENTS.md, docs/index.md, evidence-pack-standard, REQ005, December 12 WI001 and WI045, December 13 WI011, WI016, WI017, WI034 and WI037 handoff for identity, service and evidence boundaries |
| 2 | WI001 audit_completed.py, WI045 b1-final.zip, scripts/deployment/backup/{daily_native,pilot_native,b1_transition,b1_final,b1_field_inputs} for owner restrictions, source and control layouts |

## Evidence pointers

Under [b1_field_service](../../scripts/deployment/backup/b1_field_service/).

| File | SHA-256 |
|---|---|
| pack.py | e6327c239277077e65169150cbe163d29d71bb80b1d173ad63dc2556598662ed |
| host.py | 71e467c1c806541ba38a260f9eba965cb1d67382818428bf369b1e94f4bf1185 |
| test_host.py | 4bb567726c44776797da1fea8f2fd5dfafb071cb72d775254e5cf300530a0a9b |
| pack.py stdout, 149772 bytes | 3c1f82c65d73b3c39b26f1c4ee85171bd35395ad14440f45765e12ba1ab644b7 |
| WI045 archive, 343486 bytes | c27c4d2a90c55b4618f60484d16116e59db8569020cedbdc4fae6276e09d428d |
| Original WI017 unit plan | b966a915276539802eb5c43a55f7af7f81112aa12b98c6e752e40b3fac5cae8d |
| In-memory plan for this field check | 566daff5d99bec83e5b685615ec627858e10a92be3c02d53e474faa5353de826 |

The original root assumption conflicts with the WI001 mailbox witness. MA confirmed the same audited parent for both the state directory and mailbox. The builder adjusts only that parent in memory and verifies the derived bytes before import. It preserves the earlier sources. The owner also requires the measured Python digest, old configuration, active app and database invocation IDs, old daily unit, current DNS and matching storage egress. Distribution metadata checks local package file integrity. The independently reviewed SHA-256 across filenames and bytes binds the private copy used by isolated Python. MA owns the distribution and standard library provenance check.

## Commands and results

Run from the repository root.

```powershell
python -I -B -S scripts/deployment/backup/b1_field_service/test_host.py -v
python -I -B -S scripts/deployment/backup/b1_transition/test_adapter.py
python -I -B -S scripts/deployment/backup/b1_transition/test_units.py
python -I -B -S scripts/deployment/backup/b1_final/package.py --check
```

All 47 tests passed, split 14, 18 and 15, zero skipped. WI045 reproduced with manifest 56f66dd84d148f8aae80d782de270110c650f382637ca588b6738bfcc5345c10. Initial 13-case owner run had one fixture error caused by an unset mock clock minute. The focused test passed after setting it. The full run passed and the added source and route case also passed. The new suite blocks native process creation and network access, substitutes host measurements and tests exclusive claim persistence in a temporary directory. No native service test was performed by this delegate. MA reported a separate read-only REVIEW_REQUIRED observation with 1857 dependency files. MA owns the exact probe receipt and any later target evidence.

## Operator contract and rollback

Only the designated MA may transport the exact binary stdout of `python -I -B -S scripts/deployment/backup/b1_field_service/pack.py` as source on stdin to `/usr/bin/python3 -I -B -S -` with these arguments. Verify length and SHA-256 first. Pin arguments are lowercase hexadecimal digests. Use a clean process each time.

| Arguments | Contract |
|---|---|
| `probe` | Review configuration, baseline, unit hashes and dependency manifest. Save the independent review digest R. |
| `provision R` | Exclusive staging of the two static fragments, verified code and offline dependencies. Verify syntax, reload manager and reconcile effective properties. No enablement or timer. |
| WI037 inspect, review, prepare | Compare both fragments and all source pins. Authenticate the private authority digest A separately. |
| `start R A` | Recompute measurements, check scope and at least 1725 seconds remaining, persist exclusive start request, publish temporary digest and submit one worker request. This is never proof of success. |
| `status` | Inspect both services and presence of durable evidence. Require separate WI037 verification of all evidence. |
| `seal R A` | After both successful exits and confirmed handoff, remove only the matching temporary digest. Claims, protected control files, static code and historical evidence remain. |

One command has a 15-second timeout and the operator process has a 120-second deadline. Worker and cache have separate limits of 1800 and 1810 seconds. Preserve all partial stages and every claim on HOLD, interruption, uncertain delivery or conflicting evidence. Reconcile existing state before any further action. Never repeat a disputed dispatch, remove recovery history or treat service exit as restoration. Native syntax, confinement, real dependency loading, capture, storage, release and recoverability require independent evidence. Withhold this local program on drift. No live rollback was performed here.

## WI038 review addendum for WI036/03

2026-12-13 KST, same Windows workspace and role. **Only the matching /03 set is a candidate for current review.** Preserve the previous operator and /02 intermediate outputs for audit. The WI038 review exposed an upward microsecond rounding mismatch in the historical WI045 job. A float immediately before a UTC microsecond produced a later serialized start than the original floating-point comparison. The synthetic historical job raised ONLINE_WINDOW after reserving its attempt directory, before the mock backup. This reproduction is a failed historical path.

The [successor builder](../../scripts/deployment/backup/b1_field_service/successor.py) checks the original archive, plan, entry, adapter, WI036 host and WI037 inputs before deriving the set. The only changed Python member inside the ZIP is final_job.py. It normalizes the assembly clock with `timestamp(inputs.stamp(time.time()))`. All original duration, expiry, remaining headroom, cost, launch and single-use gates remain. The manifest is regenerated. The adapter pins the new archive and custody, the owner pins the exact adapter before execution, the unit generator binds both owners and the WI037 copy replaces only the three corresponding pins. Caught exceptions in the owner and adapter print a fixed B1_HOLD marker and up to four approved module names with numeric line locations on stderr. They emit no exception text, input values or file paths.

| File or bound identity | SHA-256 |
|---|---|
| scripts/deployment/backup/b1_field_service/successor.py | 888af4cb36ba98db39c641f455df5614da87f9ead976426052ab5a1c58210558 |
| scripts/deployment/backup/b1_field_service/test_successor.py | e17f2b0a9d7666d6dbbc96c259379405f9de512d3230ffe64f439822a3149db0 |
| build/WI-20261213-ATS-036/03/b1-final.zip, 343511 bytes | 8514f824feffd8bd776ee000051982ffea2de4a4bd43653041a18ba4e4103ac2 |
| build/WI-20261213-ATS-036/03/host.py, 150600 bytes | b5c2b077ad599010936c1986d4159cba63d6ba247cdab252c7a2942ed0fef085 |
| build/WI-20261213-ATS-036/03/inputs.py, 21684 bytes | 02b0269df766f28fc022589b3616a8819f43789f312f007831a62767484bebca |
| custody.json | 1a55ff10a1d8a36951a8b8ea6b43fb1f173a2cc951a1d38a84e98f067879f9c0 |
| adapter.py | 2e8c2ce6fbb2f1ca2d2bed5c40f08125ef9ce60a90c21c8afb6df17bb0e27658 |
| entry.py | d646ae02b5c0d05c76e2974659501e22a6d831bddfb42666b26e44893009e264 |
| unit_plan.py | 7a427a199ac3ceba846c0bf649851508089b8b9220aad27a8c34037b673120cc |

Use `--create` once in a clean build location with no /03 output. For the existing set run the following from the repository root.

```powershell
$dir = 'scripts/deployment/backup/b1_field_service'
python -I -B -S "$dir/successor.py" --check
python -I -B -S "$dir/test_successor.py" original
python -I -B -S "$dir/test_successor.py" final
python -I -B -S "$dir/test_successor.py" inputs
python -I -B -S "$dir/test_successor.py" adapter
python -I -B -S "$dir/test_successor.py" owner
```

[The harness](../../scripts/deployment/backup/b1_field_service/test_successor.py) verifies each earlier test source, substitutes the new paths and identities in memory, adds the WI033 consumer, and runs the isolated fixtures. The historical negative control reproduced as expected. The successor passed 68/68 cases, zero skipped, across final 23, inputs 12, adapter 18, owner 15. The same rounding input reached REVIEW_REQUIRED with one simulated backup, denied replay and accepted the exact synthetic 14+1 handoff across the current and five other consumers including WI033. Each rejected a modified result digest. The test also verified approved module and line output for a private exception.

The MA must submit the authenticated /03 host.py bytes for the contract above, with a fresh probe and new review digest. Pair them with /03 inputs.py. Do not mix generations or use the historical pack.py stdout. Prior review values cannot authorize this set. A static comparison found consistent source limits in WI009 pilot_native/prepare.py, generation and JAR identities, cache paths and deadlines. This does not measure host latency. The cache process waits about seven seconds for the announcement while the worker verifies its protected files and service properties. Any failure requires reconciliation. The new local tests do not establish actual activation, storage, release or restoration.

## WI036/04 continuation after the WI036/03 stage hold

The prior /03 contract remains historical. **Use only /04/host.py with the unchanged /03/inputs.py and /03/b1-final.zip for this interrupted stage.** The MA reported that /03 provisioning stopped at its isolated boto3 import with requests missing. The operator separately found the runtime directories empty and units, input directory, start request and attempt absent. No backup was started by that staging action. Preserve the already copied worker, owner and first vendor tree. Never re-run the original provision command.

The MA's host-side isolated dependency check added certifi, chardet, idna and requests. Its closed manifest contains 1939 files, SHA-256 6f821c529982bad456c107d0656750eb638e70d0b5aa92d987b8b151cb944cfd. The delegate did not open a host connection, install packages, read real configuration or launch a job. The host observation and its native import result belong to the MA.

| File | SHA-256 |
|---|---|
| scripts/deployment/backup/b1_field_service/resume.py | 0d2bdabffaa38ad16dcd388bf5e843a6657d34bb973b2ea28873a340ce78d2c6 |
| scripts/deployment/backup/b1_field_service/test_resume.py | 4724bd3d39c41071c64249f66e30a5712100618a755af9c31400919d2d991ae2 |
| build/WI-20261213-ATS-036/04/host.py, 152240 bytes | cffcaa92f95e66973dfe7a3aadbfa644ef63745e2d881495b4ac36be6dbdd34d |

Reproduce the program on stdout with `python -I -B -S scripts/deployment/backup/b1_field_service/resume.py`. Run `python -I -B -S scripts/deployment/backup/b1_field_service/test_resume.py -v` for the exact saved artifact comparison and tests. All 13 Windows tests passed on the initial run. The fixtures exercise synthetic manifests and verify interruption, altered inputs, occupied paths, both review values, exclusive creation, authority controls, bounded command timing, no repeated activation and withdrawal conditions. The launcher, capture entry, worker, unit renderer and their internal code digests remain byte-identical to /03. The service fragments and review value change because the vendor identity changes.

The existing authenticated operator can use `reconcile OLD` with the original /03 review digest to check the partial state and return a changed digest NEW. The new program contains no fresh provisioning path. Only after checking the exact old and new digests can the MA use `continue OLD NEW` once. It exclusively creates the new vendor tree and two previously absent fragments, then performs syntax and effective property checks. Require STAGED_INACTIVE before private control preparation. Subsequent `start NEW A`, `status` and `seal NEW A` retain the previous controls. Preserve all incomplete or disputed states for separate read-only reconciliation. This local recovery record does not assert that native continuation, backup or restore occurred.
