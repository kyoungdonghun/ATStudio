# WI-20261223-ATS-009 · Mixed reads across restart

On December 23, 2026, RE ran the archived WI135 pricing JAR twice against one disposable MySQL fixture on Windows. Four synthetic logins and 112 GETs matched expectations. The administrator received the six plans on all 16 requests. The regular member received 403 on all 16 requests to the same administrator endpoint. Public plans, track metadata, exact stream bytes and both profiles also matched.

| Observation | First boot | Second boot |
| --- | ---: | ---: |
| Time to listen | 25.939 s | 17.987 s |
| GET p95 across 56 calls | 169.33 ms | 225.85 ms |
| JVM peak working set at last sample | 834.66 MiB | 781.09 MiB |

Selected database fields, transaction counts, media and receipt checks remained stable. Cleanup passed. Eight offline tests also passed. This small local exercise leaves sustained capacity, concurrent sales writes, rollback to another release and validation of any newer build open. No real user, provider, deployment or backup operation was involved.

[Evidence and reproduction](../agent/WI-20261223-ATS-009-evidence-pack.md) · [Scope](REQ-20261223-ATS-001.md)
