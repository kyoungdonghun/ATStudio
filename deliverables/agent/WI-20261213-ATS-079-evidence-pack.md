# Evidence Pack · WI-20261213-ATS-079

[Handoff](WI-20261213-ATS-079-handoff.md) · [REQ007](../user/REQ-20261213-ATS-007.md) · [Summary](../user/WI-20261213-ATS-079-summary.md)

## Scope and result

On 2026-12-13 the SE ran eight local synthetic checks on Windows. The fixed retirement function admits only the initial sender, receiver, unpacked workspace and duplicate playback media in the isolated replay area. It preserves receipts, backup objects, the historical journal, live paths, prior data and the replay database. Operational verification belongs to the MA.

## References and controls

- Tier 0 in the handoff includes core principles, development standards, documentation standards and glossary. Preserve evidence, isolate changes and report validation limits.
- Tier 1 security and quality guidance applies to private inputs, constrained cleanup and synthetic tests.
- Tier 2 includes REQ007, [WI078 field observations](WI-20261213-ATS-078-field-addendum.md), WI058 catalog and object inventory, WI070 isolated media transfer, WI071 PC custody, AGENTS and the context injection rules. Role SE, operational cleanup implementation.

## Evidence pointers

- [cleanup.py](../../scripts/deployment/b2_evening_live/cleanup.py) checks the independent private receipt digest, prior inventory digest, new encrypted object ETags and sizes, history record, both ciphertext trees and reconstructed plaintext inventory. Active service identities, exact inode metadata, ownership, mount, ACL, unused-file and exclusive operations-lock checks guard admission.
- [test_cleanup.py](../../scripts/deployment/b2_evening_live/test_cleanup.py) supplies synthetic catalog and mocked Linux process and file controls.
- Run from the repository root with `python -I -B -S scripts/deployment/b2_evening_live/test_cleanup.py -v`. Eight passed. Negative cases included altered objects and history, unlisted paths, incorrect ownership, symlink and hardlink, reused claim, service drift, open files and swapped inode metadata. The dry-run model made no retirement call.

## Recovery and remaining limits

The caller provides a verified PC digest and a fresh protected read-only inventory callback on the approved host. Run verification first. Linux kernel inspection, native rename and actual reclamation were outside these local tests. Only the MA may record their results. An exclusive claim protects against duplicate execution. A failure after a claim requires inspection of preserved manifests, quarantine parts and progress markers. Never retry blindly. Removed duplicate bytes can only be reconstructed from the retained authorized recovery point under the independent erasure check.
