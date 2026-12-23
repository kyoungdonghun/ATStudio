# Offline mail kits for WI-20261223-ATS-045

These are review archives. Their only entry point is package_runner.py with fixed synthetic inputs. No installer, scheduler, listener, live provisioning, DNS request, payment, legacy fallback or external exchange is part of the exercise.

Use Windows with Python 3.14 and a trusted JDK 17. The offline worker uses `JAVA_HOME` or, when unset, `C:\Program Files\Java\jdk-17`. See the [direct launcher requirements](README.md#windows-launcher). Supply the reviewed WI010 distribution described in [README](README.md). From the repository root run the following commands.

```powershell
python -B -m unittest discover -s scripts/nhn_mail -p 'test_package*.py' -v
python -ISB scripts/nhn_mail/package_kits.py
Get-FileHash build/WI-20261223-ATS-045/*.zip
```

Compare both archive hashes to the [WI045 record](../../deliverables/agent/WI-20261223-ATS-045-evidence-pack.md) before extracting each into a new private directory. Preserve the [WI018](../../deliverables/agent/WI-20261222-ATS-018-evidence-pack.md) and [WI015 archives](../../deliverables/agent/WI-20261222-ATS-015-evidence-pack.md) separately. The internal manifest is an inventory only. Keep the kits separate. Rebuilding refuses mismatching existing archives. Tests already exercise isolated extractions. To repeat the fixed simulation run `python -ISB scripts/nhn_mail/package_runner.py` from each verified extraction root. Never invoke another archived module directly. The old monitor and operator contain unrelated launcher functions and are included solely for the pinned observation and DPAPI functions. All journals here are disposable synthetic fixtures.

- VPS binds two relay objects to in-memory authenticated SMTP streams. The B2 overlay value is 45000 milliseconds. The operator fixture asserts 50000. B2 owns the VPS backup event because the existing producer identifies port 19125 in the fingerprint. Port 19437 handles the synthetic probe and refuses a new backup claim. The WI017 adapter supplies the original backup producer with a 45-second memory client. Repeating the window returns RESERVED_HOLD. No socket opens. The duplicate member message receives a replay acknowledgement.
- PC uses the original exclusive lock and Windows CurrentUser DPAPI in a temporary directory. The two historical simulated channel failures return UNKNOWN for backup. The Java fake exchange returns ACCEPTED for each alert. An AlertHold yields LOCAL_WARNING with the independent backup state. The loop continues and exits 2 after reporting warnings. A monitor fault outside alert handling remains a hard error.

## Allocation and replay

The illustrative KST monthly assignment reserves two B2, one operator, two independent PC and two trial units plus one unrelated unit, at a fictional 1000 milliwon each. No price or budget is authorized. The trial has its own journal outside both kits. Reserve both units for the reviewed release in a single transaction before starting the disposable trial. The current date determines the trial fixture month. Both packaged examples simulate December 2026.

Reconciled prior usage consumes each allocation. A SQLite immediate transaction reserves the required units and updates a separate total for that route. A missing history, mismatching total or replacement file during execution stops admission. Use one authoritative journal per assignment and the same independently reviewed plan across hosts. These checks cannot detect a complete stale snapshot at restart, consistent rewrites, copied journals or outside spending.

PC reserves when a new alert is requested. A healthy backup uses no mail quota. A quota failure still allows the monitor to report the backup result. VPS claims the message before reservation. A proven quota or time refusal records REFUSED. A separately authorized new event can follow the refusal review in [VPS](VPS.md). An uncertain submission remains held. After reservation the VPS adapter checks the original KST date, the worker's full 20-second window and the relay admission deadline. Never release, automatically retry or transfer consumed units. Provider processing time remains unverified.

## Before a separately approved activation

Keep all outbound paths disabled. Verify current terms, tax and account-wide costs, existing claims, permitted dates, operator assignment and recovery freshness from independent evidence. Confirm sender domain, privacy notice, route credentials, approved administrator and deployment hashes. A new reviewed launcher must replace disposable fixtures with protected canonical journals and verify the effective app and producer timeouts. The in-memory adapter leaves the legacy helper's 20-second default untouched. Stop both legacy writers before owner preparation. A new enrollment requires separate review. Never fall back automatically to SENS/NCP. Retain all claims and outcomes on rollback. See [VPS](VPS.md) and [PC](PC.md) for reconciliation and prior holds. Provider acceptance, delivery and inbox arrival require separate evidence.
