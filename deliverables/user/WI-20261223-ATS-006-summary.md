# WI-20261223-ATS-006 | Sales signup

The local sales forms now ask participants to declare they are at least 19. Only a JSON boolean true in the separate adultConfirmed field meets the sales condition. A B2 age declaration alone fails before account creation and verification mail. Ordinary signup and the B2 threshold retain their existing behavior.

This is a self-declaration. It cannot establish someone's age or guardian consent and grants no purchase authority. Minor participation remains on hold. No birth date, guardian record or new stored proof was added.

On 2026-12-23 KST, se ran 126 local Java tests, 90 UI and journey tests, a TypeScript check and fixture syntax checks successfully. The PC form and access policy were tested with fixtures. No browser trial, packaged release, provider contact or real operation occurred. Updated sources and fixtures require independent review before any pinned run. See the [evidence](../agent/WI-20261223-ATS-006-evidence-pack.md).
