# WI-20261223-ATS-028 · Independent review of the local load trial

On December 23, 2026 KST, an independent reviewer repeated the [WI026 trial](WI-20261223-ATS-026-summary.md) on Windows using the same pinned application package and a fresh synthetic database. All 1,003 calls completed as expected. The runner now rejects ambiguous response lengths, duplicate JSON fields and changes to the planned request count. All 19 offline tests passed.

Eight workers shared two accounts during 16 rounds. The 896 GETs took 60.383 seconds including pacing. The 95th percentile was 34.24 ms and the slowest response took 44.43 ms. This single sample cannot establish a speed improvement or production capacity.

Including the ramp, GET bodies totaled **5,023,899 bytes**, matching WI026. Audio accounted for 4,576,000 bytes. The two login bodies added 999 bytes. All 72 member requests for the administrator catalog received the expected denial and 71 administrator requests succeeded.

## Planning assumptions

At 128 kbps, transferring three minutes of audio uses about 2.88 decimal MB. The following estimates use WI026's illustrative 70 KRW per excess GB for the first 1,000 excess GB. They exclude tax, fixed charges and non-audio traffic.

| Monthly three-minute equivalents | Audio GB | Excess charge with 600 GB included | Excess charge with 1,000 GB included |
| ---: | ---: | ---: | ---: |
| 100,000 | 288 | 0 KRW | 0 KRW |
| 250,000 | 720 | 8,400 KRW | 0 KRW |
| 400,000 | 1,152 | 38,640 KRW | 10,640 KRW |

No provider terms or bills were checked. Actual costs depend on chargeable traffic, units and the selected plan. This local review leaves commercial access and download restrictions unchanged.

[Evidence and reproduction](../agent/WI-20261223-ATS-028-evidence-pack.md) · [Approved scope](REQ-20261223-ATS-003.md)
