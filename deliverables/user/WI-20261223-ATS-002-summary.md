# WI-20261223-ATS-002 · Signup, withdrawal and trial closure

23 December 2026 KST · Local source review by pg · [Request](REQ-20261223-ATS-001.md) · [Evidence and test plan](../agent/WI-20261223-ATS-002-evidence-pack.md)

**Keep public enrollment, minor purchases and real migration on hold.** Two changes need local verification before the next review.

1. **Separate the sales age declaration from the trial checkbox.** The preview and synthetic journey still ask only whether the applicant is at least 14. The PC test separately requires a designated adult. For sales, reject applicants under 14. Ages 14–18 need guardian consent at signup and separately for purchase. Keep both steps closed for this group until the client chooses the method and evidence requirements. Adults aged 19 and above follow ordinary signup when enrollment opens. A declaration alone cannot establish age or prove guardian consent. Keep the current B2 flow unchanged.
2. **Reconcile before closing the trial.** The existing projection checks finalized charges on an already closed copy. Closure can remove a payment before those checks see it. Test an incomplete charge on an open synthetic copy and require refusal before any erasure or ledger change. Then exercise a resolved fixture and verify that billing instruments, tokens, trial records and paid rights stay out of the sales database.

Sales withdrawal already accepts a private request and blocks immediate deletion. The reviewer still needs to check unused time and possible refunds. Filing the request leaves renewal, payment, access and records unchanged. The client must decide how long to retain evidence and how to handle remaining rights, inquiries and attachments before actual disposal.

The local schema comparison found 62 destination tables, 12 copy candidates, two separately managed tables and 48 expected to remain empty at projection. These counts describe code. No database, provider, live schedule or customer record was accessed, and no runtime drill was performed in this review.
