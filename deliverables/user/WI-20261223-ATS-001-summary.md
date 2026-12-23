# WI-20261223-ATS-001 · Sales route review

**All 37 deferred operations have server handlers. Keep all 37 closed for the limited TEST.** The pricing storefront lists 132 of 171 API operations. Two further exclusions are pilot-only consent and direct account withdrawal. The private withdrawal request is a separate process.

| Area | Held | What remains possible in the pricing rehearsal |
|---|---:|---|
| Payment and entitlement changes | 16 | Synthetic renewal cancellation and resumption, member price decisions and selected previews |
| Identity and messaging | 8 | Initial verification, no campaigns or recovery messages |
| Accounts and settings | 4 | Selected profile edits and settings reads |
| Business certification | 3 | Status lookup, no new applications or decisions |
| Track processing | 3 | Selected metadata changes, no new audio or removal |
| Channel registration and export | 3 | Channel records and existing history, no new registration request or CSV generation |

## Local corrections

1. Keep unsupported administrator actions out of the read-only preview. Its request guard already refuses the writes.
2. Clarify which plan benefits are examples. The pricing trial supports synthetic renewal controls. Business applications, plan changes, refunds and new channel requests remain on hold.
3. Explain that editing certain existing channels returns them to internal review. Preserve that behavior. CSV creation proves no external registration.
4. Treat billing agreement deletion as a separate future decision. The server handler can trigger provider key cleanup and no standalone SPA action was found. Renewal cancellation is available independently in the pricing trial.

The Windows file comparison on 2026-12-23 at 15:17 KST matched the previously reviewed pricing and PC packages. This was a source and artifact review by qa-integ. No new build, browser test, real transaction, provider enrollment, data transfer or deployment took place. Recheck changed builds separately.

[37-row inventory and reproduction](../agent/WI-20261223-ATS-001-evidence-pack.md#all-37-held-operations) · [Approved scope](REQ-20261223-ATS-001.md)
