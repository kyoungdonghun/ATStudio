# Sales recovery on a second MySQL instance

On December 23, 2026, the reliability engineer restored a synthetic sales database on a second local MySQL 8.0.45 instance. All 62 sales tables, the launch control table and four files matched their source. The pending order remained pending, and its table retained the next ID of 7111. The original database, files and launch proof passed the final comparison.

**The recovered copy remained blocked from launch.** Its control record still identified the original server. The Python admission check rejected the new server UUID. Separate tests on the original server rejected missing or inconsistent proof and the wrong release. Both temporary servers shut down and their directories were removed.

This covers one local recovery exercise for step ⑯. Recovery of keys on a different host, safe resumption of writes and application startup remain unverified. No operating schedule, customer data or external service was involved.

[Scope](REQ-20261223-ATS-001.md) · [Commands, limitations and evidence](../agent/WI-20261223-ATS-004-evidence-pack.md)
