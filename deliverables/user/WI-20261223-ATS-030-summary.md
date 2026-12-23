# WI-20261223-ATS-030 · Independent recovery review

On December 23, 2026 KST, the reviewer reproduced two problems in the [WI025 test harness](WI-20261223-ATS-025-summary.md). A failed second check, startup or request could skip locking the temporary database account before disposal. The rights check also accepted a decimal for an integer recording generation. The reviewer corrected both and verified **39 passing offline tests**.

On a second local MySQL instance, an active login blocked rollback. After logout, withdrawing launch proof produced HTTP 503. The harness stopped the application and locked its account. The reviewer then simulated one revoked entitlement in the isolated replacement. Both license verification and rollback stopped. After reversing exactly that test change, the harness compared all sales rows, files and launch evidence again. The original instance served the expected catalog and audio range. **The full drill took 95.499 seconds** including setup and cleanup.

A separate **61.364-second** drill confirmed that the current and WI135 packages served the same three public reads on a sealed fixture. Both drills cleaned up their local processes. No operational service or schedule changed.

Stage ⑯ remains open. A separate host, real key recovery, reconciliation of new sales, operational recovery times and older-version writes remain unverified.

[Approved scope](REQ-20261223-ATS-003.md) · [Independent evidence](../agent/WI-20261223-ATS-030-evidence-pack.md)
