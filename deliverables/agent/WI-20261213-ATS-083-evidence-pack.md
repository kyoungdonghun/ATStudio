# Evidence Pack · WI-20261213-ATS-083

[Handoff](WI-20261213-ATS-083-handoff.md) · [REQ007](../user/REQ-20261213-ATS-007.md) · [Summary](../user/WI-20261213-ATS-083-summary.md)

## Result and scope

On 2026-12-13 the SE verified nine local synthetic cases on Windows. The seven KST dates are December 13–19. The PC offers its daily signed ticket between 22:51 inclusive and 23:00 exclusive. Each receipt and probe is bounded to January 12 inclusive for late inspection. The status route is available during the seven dates. No new TCP listener or SSH credential is used.

## References

- Tier 0 includes the handoff's core, development, documentation and glossary standards. Keep a separate evidence chain for field actions.
- Tier 1 includes the security and quality policies. Never include credential material or work-PC addresses.
- Tier 2 includes REQ007, [WI078](WI-20261213-ATS-078-field-addendum.md), WI080 and WI081 file and wire contracts, WI067 service renderer pins, B2 nginx renderer and successor plan. Apply AGENTS and the context injection rules for SE work.

## Evidence pointers and reproduction

- [route.py](../../scripts/deployment/b2_evening_live/route.py) pins the active site and both shared configs, derives the original B1 single-PC rule from the pinned body and renders only ten exact locations. It preserves old locations, tests the offline candidate, prepares a restricted local Unix listener, checks a local authenticated exchange and exchanges the site atomically. It checks Nginx syntax, reloads, probes permitted public application paths and a denied local request, and verifies original process identities.
- [route_handler.py](../../scripts/deployment/b2_evening_live/route_handler.py) restricts requests and dates, verifies Basic credentials and Ed25519 signatures, validates the live ledger chain and digest, records one ticket exclusively per date and authenticates receipts and PC challenges. The PC signing key remains outside the server.
- Run `python -I -B -S scripts/deployment/b2_evening_live/route_test.py -v` from the repository root. [Nine tests](../../scripts/deployment/b2_evening_live/route_test.py) passed, covering PC Java Ed25519 and Windows OpenSSL interoperability, RFC 8032, PC nonce and HMAC, access rules, malformed requests, altered signatures, time drift, duplicate tickets, corrupted ledger, and altered or early receipts. All signing material was synthetic. File and OS-specific boundaries used temporary files and mocks.

## Remaining risks and rollback

Local tests establish no native Linux service activation, listener usability, effective firewall path, authentic PC session or scheduled capture. The MA must verify these separately. Before enabling, compare the independent private auth enrollment and service source pins. After an installation failure, preserve staged evidence and inspect the site and listener. An exact post-swap failure requests an exchange back to the original and disables the new listener. The separate resume path accepts only an exact staged set with unchanged original service, inactive disabled socket and empty spools. No automatic replay is permitted after ambiguous writes. After the bounded trial, retire the new routes and socket under operator authority and preserve claims and receipts as required.
