# PC15 NHN trial readiness · 2026-12-25 KST

**HOLD.** The MA saw no registered payment method on the NHN Cloud billing page. The dashboard prompted organization and project creation. The account holder can use the [registration guide](../../output/pdf/ATStudio_NHN_Cloud_결제수단_등록_안내.pdf). Recheck billing and the intended organization, project and Email service after registration. Their readiness remains unconfirmed.

[REQ006](REQ-20261225-ATS-006.md) covers preparation only. The proposed trial limits are one designated consenting adult, one individual STANDARD monthly KRW 9,900 Toss TEST purchase (one issuance and one approval), one verification and one receipt to the same inbox, and zero additional KRW. No renewal, general signup, commercial sales, LIVE or first or repeat original downloads. Preserve B2 and backups.

## Approval checks still required

| Fields | Evidence and open checks |
| --- | --- |
| `scope`, `release`, `reviewed` | The limits above and `ats-pc-15-20261220` identify the proposal. The [WI019](../agent/WI-20261225-ATS-019-evidence-pack.md) candidate still measures `eeed14aa9595ff7a6bf3c52f6b54054ffe309091d780de1448c55ebb648e6a63`. Review and measure final bytes again before approval. |
| `day`, `exclusive`, `disposition_approved` | Confirm the actual KST day, participant consent, exclusive trial use, retention and disposal terms. Actual disposal requires separate confirmation. |
| `billing_verified`, `sender_verified`, `binding`, `incremental_krw` | Verify billing, sender authentication, the TRIAL route and zero additional cost. |
| `history_reconciled`, `provider_usage_verified`, `plan`, `provider_used`, `free_remaining` | Reconcile monthly history, rates, budget and allocations. Provider usage must equal outside use plus all route spending. Free units must cover the full remaining ceiling. TRIAL requires two allocated and zero spent. |
| `ledger_id`, `ledger_digest` | Verify the original unused monthly ledger and its identity and digest. No December 2026 ledger was found at the expected location. |
| `recipient_pin`, `client_pin`, `secret_pin`, `credentials_digest` | Three pin files exist. Their contents and the intended Gmail inbox and TEST merchant remain unverified. Both protected trial copies were absent. |

The [launcher](../../scripts/nhn_mail/PC-LAUNCHER.md) lacks an independently trusted approval digest. Separate approval and execution authority remain pending. Stop on any mismatch, timeout, day change or uncertain result. Preserve records and claims for reconciliation without retry.
