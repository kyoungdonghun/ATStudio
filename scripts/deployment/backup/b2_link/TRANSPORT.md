# B2 evening witness transport

WI-20261213-ATS-002 is a local candidate. Importing secure_link starts nothing.
The receipt reader in WI046 remains on its separate public HTTPS route.

## Wiring and custody

Both processes need the pinned WI046 PC ZIP and its verified support modules.
The sender passes client_context(certificate, key, server_cert, server_sha256)
to Client(first, context) and passes deposit and readback to WI046 Handoff.
On Linux the recipient supplies an independently enrolled WI046 ProtectedStore
with the private witnesses directory, approved policy, independent clock and
Ed25519 verifier. Pass server_context(certificate, key, client_cert, client_sha256)
and that store to listener(store, context, address). The factory binds only
IPv4 loopback. The trusted caller owns serving, shutdown and closure. Use a
single writer. No launcher, service, enrollment or private input is supplied.

Each peer trusts one externally pinned PEM leaf and checks the lowercase SHA-256
of the DER certificate at setup and after the TLS 1.3 handshake. Require a
dedicated server SAN, private keys usable without interactive prompts, exclusive
local access, independent fingerprint delivery, validity monitoring and
coordinated replacement. Do not reuse signing keys or modify enrolled contexts.
There is no online revocation lookup. Remove compromised trust out of band.

WI-20261213-ATS-004 requires a single local PEM leaf and rejects an
identical peer certificate in either role. Provision separate keys and
verify their ownership independently. Different leaf fingerprints alone
cannot establish that the keys or their custodians differ.

## Proposed ingress boundary

The fixed TCP destination is atmusic.co.kr port 443. The dedicated TLS SNI,
certificate SAN and HTTP Host are b2-link.atmusic.co.kr. This is a proposed
identity with no assertion of registration, availability or existing routing.
The current public nginx listener cannot share its bind with this receiver.
A separately reviewed ingress would need layer-4 ClientHello routing before
TLS termination. Pass only that exact SNI unchanged to a protected local
receiver port. All other names and absent SNI retain the existing public TLS
behavior without requesting client certificates from visitors. Do not terminate
the witness TLS stream at an HTTP proxy or inject forwarding headers.

Before any separately approved cutover, verify actual port ownership, ingress
capabilities, public fallback including existing receipt and browser flows,
source address handling, rate limits, firewall isolation, DNS destination,
certificate custody, rollback and capacity. This serial receiver requires
upstream connection limits. No DNS, nginx, firewall or listener setup was
applied. If isolation cannot be demonstrated, keep the route disabled.

## Exact HTTP profile

One connection carries one GET or PUT for
`/.well-known/atstudio-b2-link/ats-b2e-YYYYMMDD/YYYY-MM-DD`.
Only seven dates starting with the policy date are accepted. PUT carries the
canonical document (1–4096 bytes) followed immediately by its raw 64-byte
signature. GET returns the same bytes. The local signer separator stays local.
Both peers enforce the fixed HTTP/1.1 framing in _frame and _request, including
Content-Length, no-store and close. No redirects, cookies, retries or caching.
The socket timeout and receive budget are ten seconds each. Name resolution,
address selection and external verifier execution need independent supervision.

Only an exact empty 404 means absence. A 201 requires subsequent matching
readback under Handoff. A conflict, partial pair, lost acknowledgment, invalid
certificate or uncertain reply requires a hold. Preserve the journal and both
files. Use Handoff.compare only for read-only reconciliation. Never resubmit.
Before returning 404, the receiver checks both WI046 paths with lstat.
Only FileNotFoundError on both paths confirms absence. A metadata error
or unexpected entry produces a conflict even if Path.exists returned false.
ProtectedStore enforces issuance and delivery time and verifies the signature.
Readback alone proves neither policy validity nor backup success.
