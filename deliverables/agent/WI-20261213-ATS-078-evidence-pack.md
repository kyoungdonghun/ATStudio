# WI-20261213-ATS-078 · Independent review of the interrupted attempt and replacement

[Handoff](WI-20261213-ATS-078-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-078-summary.md)

## Scope and historical boundary

2026-12-13 KST. Local Windows review by cr on main 0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81 with concurrent changes. The MA reported that the earlier stop ended at Java 143 before copying, admission or stopping the sender. The original B1 app and nginx were recovered, with catalog 200 and range 206 at 13:05:59. The MA observed exit code type 1 and systemd result exit-code. The prior evidence does not establish every property required for a new controlled stop. The MA also reported an archive preflight and 30 of 30 enrollment checks. Neither an archive move nor a B2 activation follows from those observations.

## Review and tested identities

- [x] [WI076](WI-20261213-ATS-076-evidence-pack.md) stage_archive.py cc42522ace48ea3e9abc50692400d897e732ae93b228816a93608dbd3d1f8ec3. A regular file returned a device/inode pair where the archive expected a pair and child evidence. This could have stopped the move after stopping the three staging databases. The owner corrected the shape before field release. The model exercised the corrected _home, _verified and _archive with all 27 sources and five permanent copies of volatile units. A seven-entry stop-claim journal and no admission are required for this specific recovery. Unexpected contents block a move. The original journal and failed attempt must remain preserved.
- [x] [WI077](WI-20261213-ATS-077-evidence-pack.md) service, Linux and host hashes matched the linked evidence. The revised field_pc.py ab44820b7abfa500aaef35713d044905bff62e5a01686bf05a63cef5b420ac60 pins field_receiver.py a5034b2ac740011bca20dda861c0cdf1fc1a564e33d6fc2cd36a4dd33d923b9c. Reviewed stop_b1, reconcile_java, _observe and _progress. The exit check applies only within the explicit guarded stop window after nginx has stopped, before the sender stops and before artifact switches. The original process, invocation, timestamps, unit, guards, ports and residual processes are checked before clearing the failed state for this one unit. New starts bind new invocation identities.
- [x] Traced service rendering, TEST inputs, credentials, drop-ins, activation probes and WI070 restoration and custody sequencing. [WI075](WI-20261213-ATS-075-evidence-pack.md) covers the pinned application and helper storage probe. The check for this WI covers the replacement transport and service code. Full JVM startup, the field roster, durable remote point, closed-loop replay, PC state and service health still require MA field evidence.

## Reproduction

Run from the Windows checkout with the local WI074 offline fixture and ignored review files. No live material is required.

~~~powershell
python -I -S -B build/WI-20261213-ATS-078/archive78.py
python -I -S -B build/WI-20261213-ATS-078/fence78.py
python -I -S -B build/WI-20261213-ATS-078/sys78.py
python -I -S -B build/WI-20261213-ATS-078/pair78.py
~~~

1. Archive model passed 27 moves, five volatile copies, and twelve unexpected residual checks across three synthetic offline homes. It used real disposable Windows files and simulated Linux metadata, system entries, no-replace rename and sync. The probe does not establish physical MySQL shutdown behavior or persistence through power loss.
2. Service model passed eight cases using the actual reconciliation path and simulated systemd. These exercise controlled exit followed by activation, clean pre-admission B1 return, wrong PID, wrong status, changed invocation, invalid exit time, surviving listener and pre-stop drift. An initial fixture returned a string PID instead of Linux.live's integer. Correcting only this fixture allowed the two positive cases to reach the intended path.
3. Thirty-three host sources and five local sources matched expected hashes. Import of field_host from the staged hierarchy with only nine project search directories succeeded in an isolated interpreter. The generated verification command measured 921 characters.
4. Four paired OS-pipe tests passed. The peer checked the exact receiver bytes, original listing and initial three custody protocol frames. Success returned a matching receipt. Listing drift, lost completion and a boolean epoch were rejected. The subsequent storage and PC custody actions were replaced by a synthetic response.

## Limits and recovery

No reviewer SSH, private key or account access, deployment, service operation, network, Git write or production change. Temporary trees and pipe workers retired. Reviewer changes are this evidence, its summary, one REQ status line and ignored fixtures. An unexpected stop, move, custody or activation outcome requires state comparison before further writes. Preserve the staged archive and claims. Only the verified pristine pre-admission path permits a B1 return. A new point or PC OPEN alone cannot prove service availability. No additional blocker was demonstrated locally.

Injected references under .claude/config/context-injection-rules.json for cr include Tier 0 principles, development and documentation standards and glossary, Tier 1 security, quality and access policies, Tier 2 AGENTS, current decision index, React guidance, ADR-20261212-001, REQ003 through REQ006 and WI029, WI032, WI033, WI038, WI070, WI074 through WI077 as listed in the handoff. WI078 has no downstream WI assigned.
