# WI-20261201-ATS-005 | Persistent mail-only credential enrollment

## Scope and inputs

Parent REQ-20261201-ATS-003, WI005 handoff and companion WI004. The SE reused the host pin and protected reference format from WI003. WI004 agreed on credential ID `provider.json` for `atstudio-restricted-mail.service`. Inputs include Tier 0 standards and the security policy listed in the handoff.

## Deployment prerequisites for the MA

- Install `deploy/single-vps/restricted-mail/enroll.py` as root at `/opt/atstudio/restricted-mail/enroll.py`, readable by atadmin. It and its ancestors must be root-owned, symlink-free and protected from group/other writes. Use the reviewed local file. The launcher checks its digest.
- Verify support for systemd encrypted credentials and the host's existing protected, nonempty `/var/lib/systemd/credential.secret`. Prepare the root-owned empty 0700 directory `/etc/credstore.encrypted/atstudio-restricted-mail`. Verify that atadmin's authorized SSH connection can run the exact helper using noninteractive sudo. Review WI004's service confinement and dedicated credential mount.
- Open an interactive private PowerShell 7 console. From the repo invoke `./scripts/validation/feature-trial/Install-SensMailCredential.ps1`. At READY the operator confirms persistent sender access with `ENROLL MAIL`. The service ID prompt accepts only the pinned project. The encrypted reference is opened after confirmation. The enrollment itself sends zero messages.
- The fixed helper passes JSON to `systemd-creds encrypt --with-key=host --name=provider.json` on stdin. Only ciphertext enters a mode-0600 staging file and a no-overwrite hard link at `/etc/credstore.encrypted/atstudio-restricted-mail/provider.json.cred`. A lost receipt requires checking that exact state before any further attempt. The general web app should have no credential mount. Host root remains trusted.

## Synthetic verification and boundaries

- Windows, December 1, 2026, delegated SE. `python -B scripts/validation/feature-trial/test_sens_enrollment.py` passed two grouped tests including invalid project, truncation, oversize, trailing data, failed encryption cleanup and refusal to replace the installed fixture. Windows does not support the Linux directory fsync call. The Windows test exercises the published-file/unknown-result state at this point.
- The PowerShell parser accepted the launcher. No real key retrieval, SSH enrollment, Linux host encryption or production dispatch by this verifier. WI004/MA retain operational verification.

## Removal and rotation

First stop the dedicated mail service, then remove the credential mount from its service configuration and the exact ciphertext file as a separately authorized operation. Revoke the old NCP sender key if decommissioning or compromise requires it. For rotation, coordinate provider key update with the owner, stop the sender, preserve a protected recovery copy as approved, clear the old credential from the target, and use the one-time process with the updated protected reference. Verify service startup and the bounded delivery before revoking the superseded key. Never remove the host-wide systemd secret as part of application rollback.
