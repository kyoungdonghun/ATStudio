# Evidence Pack: WI-20261213-ATS-096

## Summary
The local B2 candidate review identified no unresolved disclosures in 855 files on 2026-12-13 KST at base 0d2299e.

## Scope / DoD Check
- [x] Inspect WI095 candidate contents without staging or contacting production.
- [x] Review redacted matches and verify rejection of a synthetic provider key.
- [x] Hand off a repeatable local check for the release owner.

## Reference Documents (Tier 0-2)
WI096 handoff provides Tier 0 core principles, documentation and development standards and glossary, Tier 1 security, access and quality policies and Tier 2 REQ-20261213-ATS-009, trial membership ADR and related validation evidence. Privacy review follows the pg context injection rules in `.claude/config/context-injection-rules.json`.

## Evidence Pointers
- WI095 manifest in `build/WI-20261213-ATS-095/files.txt`. Working file digest 1dd8bf4d58d6d43e0568e4a4ee850df13c63fabe1fa0d80b9ffaf577c8683dbf covers ordered UTF-8 paths, a NUL after each path and the raw SHA-256 digest of each file.
- Local-only `build/WI-20261213-ATS-096/` contains the check, reviewed line digests and sanitized results. This WI adds only this evidence and the matching user summary to the release candidates.

## Commands and Test Results
1. Verify the Windows x64 archive against the official Gitleaks 8.24.3 release SHA-256 list. Scan the isolated candidate directory with `gitleaks dir --redact=100`. Five generic key alerts were two file checksums in field_pc and field_receiver, a duplicate error label in b2_observe and two payment test constants.
2. Run `scripts/reconstruction/scan_commit_candidates_wi004.py` occurrence checks with supplementary provider, URL and authorization patterns. Reviewed 129 hits across UI examples, tests, sender addresses, credential file paths, IP examples, versions and error codes. No unresolved hits. Only exact file, rule, line and line digest matches count as reviewed.
3. A synthetic provider marker in a separate manifest failed the gate with one unreviewed hit. The unchanged 855-file scan passed again. No candidate content was sent to a third party.
4. For final staged contents run `python -I build/WI-20261213-ATS-096/scan.py --index --manifest <final-list>` with a UTF-8 path per line from the repository root. Reconcile differences with WI095 before release.

## Risks / Rollback
These checks are bounded to the named snapshot and patterns. Later edits, additional records and staged normalization require a fresh check. No Git writes, live operations or service changes were performed. Withhold any newly flagged files pending review. Local tooling and receipts stay outside the release.
