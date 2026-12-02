# WI-20261201-ATS-002 | Bounded sender rehearsal

On December 1, 2026 the delegated SE tested the shipped November 24 application transport with synthetic credentials and three fresh local messages on Windows. The SE made zero external submissions. The unrelated console smoke message belongs to WI001.

## Inputs and implementation

- Parent REQ-20261201-ATS-001 and WI-20261201-ATS-002-handoff.md. Tier 0 core principles, development, documentation and glossary; Tier 1 security policy.
- `scripts/validation/feature-trial/Invoke-SensTrial.ps1` checks the pinned application JAR, private input directory, stage claims, age and explicit operator command. The fixed claim folder under the Windows private reference directory persists across invocation failures. Preserve every claim.
- `scripts/validation/feature-trial/SensTrialSubmit.java` validates fixed message templates, subjects and loopback routes. The no-listener worker loads NcpMailTransport from the application JAR. Dry mode only instantiates the transport and resolves the submit method.

## Verification

1. In PowerShell 7, invoke the script with `-MessageDirectory` pointing to the isolated capture. Omitting `-OperatorSend` dry-runs each stage. Signup, resend and reset returned success.
2. A separate temporary directory exercised the same CreateNew reservation function twice against stage 1. The second reservation threw. Duplicate stage arguments also threw before loading any credentials.
3. The worker rejected a non-loopback link and a modified body using synthetic fields in dry mode.
4. The failed unrestricted web-listener launch remains a tool-policy denial. This record establishes no provider response to that attempt.

## Operator boundary and rollback

Only a human operating a private PowerShell 7 console may select `-OperatorSend` and enter SEND after checking the stage list. The fixed service ID and recipient are verified independently of message content. Previously accepted and indeterminate stages remain consumed. Preserve the claim folder; check provider records after any unknown result. No delivery, inbox use, provider authentication, remote deployment or production data changes were verified by the SE. Local capture expiration ends this input's validity.

## December 1 operational closeout

- At 19:49 KST the SENS console recorded success for one smoke message. The operator supplied an inbox screenshot for that message.
- The operator then confirmed SEND. The MA checked all three acceptance markers for signup, resend and reset. Each marker is written after the pinned application transport validates the provider's HTTP 202 response and request ID.
- The operator replied “완료” to the combined check for receipt of all three messages and successful use of the latest verification and password-reset links. Inbox receipt and link use are operator-reported. The MA independently checked the three API acceptance markers.
- Total external submissions were four of the approved five. After the finish signal the MA confirmed removal of the three temporary JSON files and closure of local listeners 19412 and 19413. No production deployment occurred. Final billing was not checked.
