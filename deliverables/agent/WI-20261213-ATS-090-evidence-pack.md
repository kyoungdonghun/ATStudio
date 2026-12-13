# Evidence Pack — WI-20261213-ATS-090

## Summary

On 2026-12-13 KST, the SE prepared a bounded B2 frontend switch for the [reviewed checkout and player](WI-20261213-ATS-089-evidence-pack.md). The MA owns all field execution and browser observations.

## Scope and references

The [handoff](WI-20261213-ATS-090-handoff.md) injects Tier 0 project, development, documentation and glossary standards, Tier 1 security, access and quality policies and Tier 2 B2 cutover materials following the project context injection rules. [REQ008](../user/REQ-20261213-ATS-008.md) limits this follow-up to the approved B2 TEST flow.

- [x] Preserve the exact 152-file WI045 tree. The [release assembler](../../scripts/deployment/b2_release_check/release_046.py#L117) substitutes the deployed UI hash into the backup worker. The [admission check](../../scripts/deployment/b2_initial/payload_058.py#L168) and [backup verification](../../scripts/deployment/backup/b2_native/b2_observe.py#L137) require this immutable release.
- [x] Build a sibling root with the validated WI089 pass2 shell and both generations of static assets. Only index.html differs at a shared path. The union contains 237 assets and the shell.
- [x] Reuse [WI083 trusted reads, file exchange and service checks](../../scripts/deployment/b2_evening_live/route.py#L203). Require the original site pin, a single root substitution, the existing operations lock, nginx candidate syntax check, atomic configuration exchange, graceful reload and local TLS readback. No app, database, mail or backup service restart is requested.

## Evidence pointers and synthetic tests

From the ignored operator folder `build/WI-20261213-ATS-090`, `python -I render.py` combines `body.py`, the referenced WI083 helpers and the exact WI089 pass2 files. `python -I -B synthetic.py` passed on Windows with the WI045 source and WI089 candidate. It checked the source, merged catalog, prior asset retention, tamper rejection, site pin and reversal, fresh staged tree and rejection of extra assets, simulated activation, rollback and automatic recovery after failed reload. The filesystem exchange, nginx and live health probes were mocked in this exercise. No field authority was delegated.

| Artifact | SHA-256 |
| --- | --- |
| Original frontend manifest | 1d3bddfcd688872504ca4dc0bb492b9624d1043922940c604b6c969e3f387494 |
| Reviewed frontend manifest | 4bcdc99f354d08aa993500c96d3734d0cb70fbcbef87fef7914a64f19a25b0c7 |
| Combined manifest | dc5ef42546305aa5da4ac8918ff1d4038a7ef0b4418db9de1628ed5508ba697a |
| New entry | 8114d472a564280ab0c8efd93fcf32c53a3d7e60447f6be2f0a366ca0d478c48 |
| check.py | 17f0f00e476b136abf271fa2c8a90dce1cc5e0ae83cfd1c768f4fad19fdc9166 |
| apply.py | 2c99a39685c39940867fbec9d1723e76b055f4c0845f251bd83de476c55d2296 |
| status.py | 0b9b8db32f8aab7cb60f5bdc9cad685ddcff816ade93c88442e35fd7ff62b488 |
| rollback.py | de8b0cab3cb26f28e5a0803ea0724f40f246dc8c28b0aaa3cb775776fd1b3157 |

## Risks and rollback

The MA confirmed the read-only preflight saw the original root and no staged tree. Use `status.py` to reconcile any ambiguous response. Only the matching active candidate and retained original configuration permit `rollback.py`. It exchanges the original root back, reloads nginx and checks the original shell and services. The sibling assets remain available on disk. The original backup still contains the original frontend. A full host restore must select the original nginx root or reprovision the reviewed sibling deployment before reopening. The operator folder is local and ignored by Git. A backup cycle, real payment approval and mail delivery cannot be inferred from these tool checks.

## Field results supplied by the MA

At 14:29 KST on 2026-12-13 the MA observed PASS apply with ORIGINAL_PIN_OK. The active site hash was cc2d98283a3aad6797780be5eedbc5446c4ec666f64fe68ddaf031c76727764a and the entry hash matched the reviewed entry above. Separate PASS status reported the new root and staged tree. The operator confirmed public HTTPS /subscriptions returned 200, no-cache and matching bytes, both index-xDAv5_L6.js and SubscriptionPaymentPage-CaSjbReS.js returned matching bytes with 200, and the catalog returned 200. These observations cover the static deployment only. The operator conducts the separate Toss TEST transaction and player evaluation.
