# WI-20261223-ATS-026 · Local read load and traffic estimates

On 2026-12-23 KST, the Windows pricing rehearsal passed 1,003 calls including two logins. After a ramp through 2, 5 and 8 workers, eight workers sharing two identities completed 896 GETs in 60.42 seconds in synchronized bursts four seconds apart. During that minute p95 was 51.47 ms and the slowest GET took 63.41 ms. All 64 regular-member requests to the administrator catalog in that minute were denied as expected. All 64 administrator reads succeeded.

**Measured** across the full trial including the ramp, GET bodies totaled 5,023,899 bytes. Audio ranges including forward and backward seeks contributed 4,576,000 bytes. Login bodies added 999 bytes. A balanced eight-worker round used 281,100 bytes. A million repetitions of one average seven-read journey at that mix would transfer 35.1375 decimal GB. The two-second synthetic clip and frequent administrator reads limit that extrapolation.

## Monthly planning examples

At the [encoder setting](../../src/main/java/com/atstudio/atstudio/service/audio/FfmpegAudioEncoder.java#L53) of 128 kbps, an uninterrupted three-minute track carries about 2.88 MB of audio. Count transferred seconds, including replays, buffering and seeks. Add website assets, API traffic, original downloads, protocol overhead and any other chargeable traffic separately. No real invoice or contractual allowance was verified.

| Three-minute equivalents per month | Audio GB | Excess over assumed 600 GB | Excess over assumed 1,000 GB |
| ---: | ---: | ---: | ---: |
| 100,000 | 288 | 0 | 0 |
| 250,000 | 720 | 120 | 0 |
| 400,000 | 1,152 | 552 | 152 |

The MA supplied public examples on 2026-12-23 from the [server listing](https://www.iwinv.kr/server/server) and [traffic guide](https://www.iwinv.kr/guide/traffic). The earlier [planning handoff · public summary](../../docs/registry/git-checkpoint-20261223.md#october-10-sizing-and-recovery) and public guide differ. Confirm the selected plan, region, units, rounding and allowance before budgeting. For illustrative domestic outbound traffic, apply 70, 60, 50 and 40 KRW per GB to successive 1,000 GB excess bands, then 30 KRW per GB, excluding VAT. At 100 GB excess, the first band gives 7,000 KRW or 7,700 KRW assuming 10% VAT. This excludes server and other charges. No paid services were accessed.

[Measurement details, tests and rollback](../agent/WI-20261223-ATS-026-evidence-pack.md) · [Approved scope](REQ-20261223-ATS-003.md)
