# WI-20261213-ATS-078 · B2 field completion · 2026-12-13 KST

[Assignment](WI-20261213-ATS-078-handoff.md) · [Original local review](WI-20261213-ATS-078-evidence-pack.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-078-summary.md)

The MA supplied the following observations from the iwinv VPS and Windows operator PC. The reviewer compared them with the approved sequence and local review. No field operation was repeated. The original failed attempts and local review stand.

## Sequence and outcome

| Time (KST) | Observation |
| --- | --- |
| Earlier attempt | The inline command length interrupted the original transport. The corrected transport reached the guarded B1 stop at 13:04:50. Java exit 143 halted this attempt before data copy, admission or stopping the sender. |
| 13:05:59 | B1 reopened. The catalog returned HTTP 200 and a playback range returned 206. |
| 13:12:43 | [WI076](WI-20261213-ATS-076-evidence-pack.md) cc42522a verified and archived 27 staging roots, including three empty databases. Five volatile unit files also received durable copies. Guards were released. The 15 B1 recovery points remained intact. |
| 13:13:52 | [WI077](WI-20261213-ATS-077-evidence-pack.md) operator ab44820b and receiver a5034b2a passed verification and began the replacement stop sequence. |
| 13:14:12–13:14:45 | Media step at 13:14:12, migration at 13:14:35, admission at 13:14:44, capture and binding at 13:14:45. |
| 13:23:22–13:24:05 | Owner replay claimed at 13:23:22, isolated replay completed at 13:23:59. The PC witnessed OPEN at epoch 1 at 13:24:05. |
| 13:24:25 | B2 reached active. The operator exited normally with code 0. |

## Storage and service checks

| Scope | Verified result |
| --- | --- |
| B1 | 15 snapshots, 639 objects, 10,334,516,835 bytes. All object keys, sizes and ETags matched the prior inventory. |
| B2 | Separate first snapshot with 587 objects and 10,407,950,725 ciphertext bytes. Separate erasure path with one 172-byte sealed record. Readback, isolated replay and PC witness completed. Retention review is due 2027-01-12. No deletion was performed. |
| VPS | B2 running, intermediate and replay instances stopped. Approximately 25.9 GiB free with the retained copies present. |
| Application | 52 tables, 212 tracks, 210 active, track 221 inactive, 423 public media files. Zero unfinished storage operations. Thirty previous grants await renewed consent. Payment orders and payments both zero. |
| PC and VPS probes | HTTP 200 at the root, trial terms and privacy documents with no-store, three policy digests verified, 20 catalog entries returned. Verification and reset reported REMOTE_SMTP. Public MP3 range on the VPS returned 206. |

## Remaining limits

The field result establishes B2 trial activation and the first verified recovery point. Automatic backup installation remains outstanding. Post-cutover signup, actual email receipt and TEST payment remain unverified. No LIVE transaction occurred. The staging archive remains preserved. Following admission, reconcile the authoritative state, PC witness and storage before recovery actions. Do not replay the original attempt or assume a pre-admission B1 return is available.
