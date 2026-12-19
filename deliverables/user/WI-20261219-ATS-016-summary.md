# B2 coordinated recovery

On 2026-12-19 from 20:37 to 20:39 KST the final isolated VPS drill confirmed automatic recovery of the current Java application in 25.084 seconds and coordinated MySQL and application recovery in 31.658 seconds. Both recoveries passed the synthetic dataset, media hash, catalog and three range checks. The runner exited successfully and an independent check found no temporary units or files.

These timings describe the isolated trial. No production process was deliberately interrupted. The [evidence](../agent/WI-20261219-ATS-016-evidence-pack.md) includes the first two attempts, checker and cleanup corrections, and final results.
