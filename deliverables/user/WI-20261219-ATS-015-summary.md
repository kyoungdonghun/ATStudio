# B2 automatic recovery rehearsal

2026-12-19 KST. Local checks verified policy generation, isolation settings and rejection of altered service properties. Early runs exposed a coordinated app restart following DB failure and a race when counting short-lived process starts. The checks now verify an active dependent app and count both start attempts and matching exits.

At approximately 20:31 KST, the VPS rehearsal passed. Systemd restarted the app stand-in in 5.262 s, the DB stand-in in 5.263 s and real isolated nginx in 5.666 s. It respected deliberate stops and exit 78, blocked a fifth start after four failed starts, and the runner cleaned up the temporary units. These measurements do not predict how long the production app or database will take to become ready. See [evidence](../agent/WI-20261219-ATS-015-evidence-pack.md).
