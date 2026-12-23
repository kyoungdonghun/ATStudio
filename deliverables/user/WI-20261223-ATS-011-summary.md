# WI-20261223-ATS-011 · Independent migration and restore review

On December 23, 2026 KST, the reviewer completed an isolated Windows rehearsal with generated data. [Evidence and commands](../agent/WI-20261223-ATS-011-evidence-pack.md) · [Approved scope](REQ-20261223-ATS-001.md)

| Finding | Correction and observed result |
| --- | --- |
| Incomplete registration and conflicting payment evidence could reach closure. | The checks now validate the local registration reference, confirmation, owner, currency and reviewed payment records. Each of 35 rejected fixtures preserved table checksums, ID generators, files and the independent ledger. |
| An administrator refund marker could change without altering ownership. | The rehearsal now compares all fields in the four retained financial records. Changing the refund marker stopped projection. |
| Changes immediately after COMMIT could still produce a receipt. | All 62 destination tables and the launch record are checked before COMMIT and again before the receipt. Separate changes to a title, counter, recording or server identity withheld the receipt and preserved the claim. |
| Broad text replacement could hide changed table comments. | The restore drill now compares SQL tokens. It preserved quoted differences and matched all 63 tables and four files across two isolated MySQL instances. All eight damaged copies were detected. Admission remained blocked on the second server. |

The valid Java closure removed two generated members and retained one administrator and six plans. All 14 migration and 12 restore tests passed across the recorded runs.

**The production boundary is unchanged.** External reconciliation, client authorization for retention and erasure, replacement-server admission and real migration remain open. No actual charge, refund, provider call, live backup or schedule change was involved.
