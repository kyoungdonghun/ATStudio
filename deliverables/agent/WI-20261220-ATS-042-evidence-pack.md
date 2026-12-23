# WI-20261220-ATS-042 — Independent synthetic fixture review

2026-12-20 KST · re · Windows local · main 2076274 with uncommitted changes · [REQ](../user/REQ-20261220-ATS-014.md) · [handoff](WI-20261220-ATS-042-handoff.md) · [summary](../user/WI-20261220-ATS-042-summary.md)

## Scope and DoD

- [x] Review the previous fixture against actual source, pinned settings and Linux prerequisites.
- [x] Address false passes in shutdown, proxy checks, playback and identity checks. Exercise an isolated Windows database and negative cases.
- [x] Preserve 11C and leave operational services, backup scheduling and provider state unchanged.

## Reference documents

Tier injection from the handoff, per .claude/config/context-injection-rules.json, role re, focused synthetic reliability check.

- Tier 0 under docs/standards/ — core-principles, development-standards, documentation-standards, glossary, frontend-standards.
- Tier 1 under docs/policies/ — quality-gates, security-policy, access-control-policy, versioning-policy.
- Tier 2 — docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md. Previous evidence [038](WI-20261220-ATS-038-evidence-pack.md), [039](WI-20261220-ATS-039-evidence-pack.md), [040](WI-20261220-ATS-040-evidence-pack.md).

## Evidence pointers

- [Fixture](../../scripts/sales_isolation/fixture.py) managed, check_proxy, listeners, rehearse. Previously an early process exit, bad exit code or forced kill could pass. Require an observed live child through completion, successful requested shutdown (allow 143 on the JVM), no TCP listeners left, and treat timeout as failure even after cleanup. Kill only the owned foreground child if required. Check both nginx configurations including warnings before running RESTRICTED. Bound retries of the initial MySQL identity query by a monotonic deadline.
- Fixture smoke. Previously the first 16 MP3 bytes alone and a 404 status could suffice. Compare three portions including the last 16 bytes, response media type, positions and total size. Reject unexpected denial bodies, attachments and audio. Require both expected user identities and verify refresh state transitions for each session. Log out via HTTP 204. Access-token revocation is outside these assertions.
- Compared RestrictedSales, SalesRelease, TrackController.streamTrack, UserResponse and AuthService.logout to the two 11C nginx configurations and scripts/sales_migration/project.py. The 404 is a proxy result. Direct app denial is a separate result.
- [Tests](../../scripts/sales_isolation/test_fixture.py) cover unrequested exits, forced shutdown, malformed listener records, wrong socket owner, warning rejection, incorrect ranges or identity, mislabeled WAV bodies and retained sessions.

## Commands and outputs

- `git rev-parse --short HEAD` returned 2076274.
- `python -B scripts/sales_isolation/test_fixture.py -v -k full_smoke` passed the extended response matrix.
- `python -B scripts/sales_isolation/test_fixture.py -v` passed all 8 tests in 16.179 s after the final adjustment. The printed HOLD belongs to the intentionally rejected CLI. Real Windows disposable MySQL, JAR-provided BCrypt, FFmpeg, source DDL and seed produced two principals, one track and a receipt. Linux listeners, signals, native proxy and HTTP responses in this suite use test doubles. Fixture SHA-256 843d2dd42de4e9fb937660f5911c3fc8fb191c84d4efecf8aaca9852744e78e5.
- Separate observation reported by MA during this review, using the prior 12A extracted bundle on Windows. The javapath wrapper did not own the observed port. After cleanup a direct JDK 17 launch succeeded. Direct app responses matched all three ranges of a 33,061-byte MP3, both profiles, refresh-state changes and HTTP 403 for original download. This does not validate the Linux proxy or revised archive.

## Risks and rollback

Linux runtime execution remains pending. The private MySQL scratch path must be compatible with host confinement. A customized nginx error page or an unexpected shutdown yields HOLD requiring review. The disposable supervisor must also verify no remaining descendants and clean the guest after any interruption. Withhold the new archive on mismatch and preserve previous evidence. No operational rollback required.
