# WI-20261201-ATS-006 | Account request acceptance

The operator can submit one signup, one replacement verification and one password-reset request against the dedicated sales app. Each step checks both the app response and provider acceptance before the next step can run. Redacted receipts prevent an uncertain request from being repeated.

Six local request tests and two existing loopback tests passed on 2026-12-01.

The deployment owner confirmed three automatic sends on the operating domain. The SENS console reported success for signup verification, replacement verification and password reset. The first receipt survived a relay restart. The recipient reported successful email verification, password reset and sign-in with the new password during this automatic trial.

The owner removed the trial route and stopped its application. Port 19412 closed, the trial URL returned HTTP 404 and the existing listening and login pages returned HTTP 200. Four operating services were active, the sender was enabled at boot and the ledger retained three accepted sends. The designated-recipient trial is complete. Public sales and general signup remain outside this release. [Operator execution and verification](../agent/WI-20261201-ATS-006-evidence-pack.md)
