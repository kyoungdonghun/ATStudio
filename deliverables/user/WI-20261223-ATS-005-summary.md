# WI-20261223-ATS-005 · Trial closure and sales migration

2026-12-23 KST · [REQ-001](REQ-20261223-ATS-001.md) ⑰ · [Evidence and tests](../agent/WI-20261223-ATS-005-evidence-pack.md)

**The local rehearsal passed. Real trial closure and sales migration remain on hold.**

The rehearsal now checks financial records before the Java service can erase them. It refused 26 cases, including missing confirmation, mismatched payment references, wrong ownership, remaining billing keys and settlement records. The database checksums, next IDs, independent ledger and source files stayed unchanged on each refusal.

In the successful run, Java removed two generated trial users. The source retained an administrator with a finalized refund and expired subscription. The destination kept the administrator, six plans and two audio files. All 48 excluded tables remained empty before commit and on readback. A token inserted during transfer triggered rollback. A recording changed after commit blocked the receipt and replay.

The Java closure drill and ten Python tests passed using disposable local MySQL data. The B2 application did not change. The shared projection helper changed, so the PC trial needs a fresh independent review. The historical isolation package already used an older helper hash. Both review records remain untouched. Real retention decisions, settlement reconciliation, approvals and provider checks remain outstanding.
