# NHN Email worker and local launcher (stage D)

This directory contains a standalone Java 17 worker and a one-shot Python launcher. The [VPS](VPS.md) and [PC](PC.md) candidates own the event checks, claims and reconciliation records. Stage D covers offline verification only. Keep deployment and live delivery disabled.

## Offline build and checks

From the repository root in PowerShell 7, use a local JDK 17 supporting jar --date (tested with 17.0.12). Set JAVA_HOME if needed and use the same JDK for java and javac on PATH. Build into the following directory on a fresh checkout. When it already contains the approved candidate, skip the build step and run the tests. Use an empty, separate directory for a second build.

```powershell
$dist = "build/WI-20261222-ATS-010/dist"
& ./scripts/nhn_mail/build.ps1 -OutDir $dist
& ./scripts/nhn_mail/test.ps1
python -B -m unittest discover -s scripts/nhn_mail -p test_nhn_bridge.py -v
```

The build checks SHA-256 for cached Jackson annotations 2.21 and core/databind 2.21.5. Override -Cache with the local Jackson Gradle cache root as needed. No dependency downloads occur. Retain the four JARs together. The classes folder is build output only. The launcher copies exactly the bytes verified against the four digests in nhn_bridge.py into an isolated classpath and invokes Main. Keep the older WI005 package separate. The new launcher refuses its worker hash.

OfflineBridge runs the actual pin checks and constructs the Java HTTP request without sending it. The fixture replaces the exchange with a synthetic response. The production entry point refuses synthetic credentials and .invalid recipients. Never send fixtures to an external endpoint.

## Windows launcher

Use a trusted, direct `<JDK 17>/bin/java.exe` for Bridge. The offline fixture takes an absolute JDK home from `JAVA_HOME`, defaulting to `C:\Program Files\Java\jdk-17` when unset. It also requires the matching `bin/javac.exe`. The launcher checks the JDK release, `bin/server/jvm.dll`, `bin/jli.dll` and the executables' Java Launcher Interface markers. A layout without these markers is unsupported. Verify the installation independently. These compatibility checks do not verify its provenance.

An Oracle `javapath` wrapper left a separate JVM holding stdout after the 20-second worker budget expired. The [WI045 exercise](../../deliverables/agent/WI-20261223-ATS-045-evidence-pack.md) measured this failure and the direct launcher correction. A timeout consumes the claim. Reconcile the stored attempt before any further action.

## Private process contract

One process consumes one flat UTF-8 JSON object up to 65,536 bytes followed by EOF. Duplicate keys, unknown fields, nested values, trailing objects and invalid UTF-8 are refused. Close stdin promptly. The launcher budgets 20 seconds including startup and pipe I/O and limits stdout to 2,048 bytes. It excludes JDK_JAVA_OPTIONS, JAVA_TOOL_OPTIONS and _JAVA_OPTIONS. It passes only the approved transport flags `-Djdk.httpclient.disableRetryConnect=true` and `-Djdk.httpclient.redirects.retrylimit=1`. The JDK 17 request builder checks both before dispatch. Prohibit HTTP logging, TLS debugging and unapproved JVM flags. Do not log inputs, pins, environment, raw provider outputs or URLs.

Verify the actual SMTP client timeout against the worker budget plus ledger and relay processing before deployment. If the caller times out after claiming an event, reconcile the stored attempt before taking any further action. Never automatically repeat the submission.

The trusted launcher independently authenticates the event, checks deployment/configuration version, verifies the route and approved sender, resolves the intended recipient and template, enforces limits, and records a durable attempt before SUBMIT. It must generate the following lowercase SHA-256 hexadecimal environment values outside the event. Never grant approval by hashing arbitrary incoming bytes. These bindings depend on an isolated trusted launcher. They cannot prevent replay or protect against a caller who controls the process environment.

| Pin | Input bytes |
|---|---|
| NHN_FRAME_SHA256 | Exact independently approved frame including any trailing whitespace |
| NHN_ROUTE_SHA256 | UTF-8 values v1, route, appKey and secretKey joined by LF with no final LF, pinned at provisioning |
| NHN_ADMIN_SHA256 | Exact UTF-8 administrator email for 17, 21, 22 and 26 |
| NHN_TRIAL_SHA256 | Exact UTF-8 designated recipient for TRIAL |

Real credentials and addresses enter through protected stdin only. The CLI requires noreply@atmusic.co.kr and AT.M. The package-private synthetic Policy seam allows isolated test identities. The launcher owns generation of independent random identifiers and must never encode sensitive data into them.

| Field | Contract |
|---|---|
| v, kind | JSON integers, version 1 and an allowed kind |
| action, route | SUBMIT or LOOKUP. B2 allows 1, 3 and 10–24. OPERATOR allows 22 and 26. PC allows 22. TRIAL allows 1 and 10. |
| attemptId, senderGroupingKey | 16–64 ASCII letters, digits, dash or underscore for the attempt. Separate random 32 alphanumeric characters for grouping. |
| appKey, secretKey | 8–128 ASCII letters, digits, dash or underscore for the project key. 16–256 visible ASCII characters for the secret. Validate provider compatibility before activation. |
| senderAddress, senderName, recipient | Pinned sender and a single authorized address with lowercase domain, at most 100 ASCII characters. B2 administrator and TRIAL targets use lowercase Gmail addresses. OPERATOR allows mixed case in a Gmail local part. PC requires the approved administrator pin. |
| SUBMIT only | Required title and body. Body limited to 32,768 UTF-8 bytes. Policy checks existing template hashes, escaped fields, link origins and route restrictions. |
| LOOKUP only | Required startRequestDate and endRequestDate in yyyy-MM-dd HH:mm:ss KST spanning at most one day. Optional requestId and integer mailSeq from 0 through 9223372036854775807. No title, body or authentication token. Resolve the recipient from an authorized source for comparison. |

Read exactly one JSON result. Check v and attemptId before processing any provider outcome. REFUSED has an empty attemptId and indicates failed preflight. ACCEPTED confirms submission only. The worker requires a successful header, a valid request ID and exactly one matching MRT0 recipient with resultCode 0. Only an explicit unsuccessful header with code -2001 or -2002 and no result data is classified as REJECTED. Other nonzero recipient codes are UNKNOWN. A valid requestId from an ambiguous response can help locate the record.

MATCHED identifies exactly one record with the expected sender, recipient, request time, sequence when known, and the original senderGroupingKey. Require that key even when searching by ID. If the provider omits the key or returns more than one candidate, hold the attempt. SST0, SST1, SST2, SST3 and SST7 describe provider processing. Keep the optional isReceived flag separate. Inbox delivery and link validity require independent evidence.

UNKNOWN, invalid output, mismatched IDs or missing results require reconciliation. No status authorizes automatic resubmission. Exit code alone establishes no outcome.

## Separate sales trial

The PC and VPS review kits run without the sales rehearsal. The PC kit pins
`scripts/validation/sales_pc/pc_mail.py` for its relay and receipt checks.
The NHN path does not invoke that module's legacy operator or SENS functions.

This checkout includes the sales sources used by `trial.py` and `trial_test.py`,
including [edge.py](../validation/sales_pc/edge.py) and
[rehearse.py](../validation/sales_pc/rehearse.py). A partial checkout can
skip tests if the modules are absent. The full offline rehearsal also needs
the release JAR and browser script matching the pins in `trial.py`, the
separately built WI-20261222-ATS-010 distribution, an isolated Windows
database fixture and available local ports. Keep provider access and external
delivery disabled.

For the nine isolated signup and payment mail scenarios, follow the [WI045 prerequisites and commands](../../deliverables/agent/WI-20261223-ATS-045-evidence-pack.md#environment-and-reproduction). `trial_faults.py` runs the PC fixture with an in-memory exchange only. Each case uses a new database and reservation. A healthy control cannot authorize a retry of an earlier case.
