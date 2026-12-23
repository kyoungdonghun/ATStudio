# WI-20261223-ATS-025 · Restored sales application and rollback

On December 23, 2026, the reliability engineer restored synthetic data to a second local MySQL instance and started the pinned pricing application there. The 62 sales tables, launch table, four files, pending order and prior license matched. The original server's proof and a damaged attachment each blocked activation. Only a verified copy received a fresh launch record and matching proof files.

The owner saw the recorded rights and download history. Another account received 404 for the same license. A member received 403 for the administrator catalog, which the administrator could read. The rollback check held while a login change was present. After explicit logout, withdrawing the replacement receipt caused HTTP 503. The harness stopped the replacement, locked its account and verified the original instance with read-only catalog and audio requests. Source data, files and proof matched their initial values.

The final two-instance test took **88.802 seconds** including setup and cleanup. The restored application's listener started in 16.596 seconds and the original's in 17.459 seconds. A separate read-only test switched from the current JAR to the earlier WI135 JAR on a new synthetic fixture with disabled passwords. Both served the same public reads.

These results cover part of ⑯. They do not establish a recovery-time target, recovery on another host, restoration of real keys, reconciliation of new purchases or safe use of the older registration flow. No operational data, schedule, external delivery, payment or deployment was involved.

[Approved scope](REQ-20261223-ATS-003.md) · [Evidence and limitations](../agent/WI-20261223-ATS-025-evidence-pack.md)
