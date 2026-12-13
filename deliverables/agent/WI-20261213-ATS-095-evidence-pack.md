# Evidence Pack: WI-20261213-ATS-095

## Summary
Prepared a local B2 source candidate and preserved byte-sensitive input files for the approved release.

## Scope / DoD Check
- [x] Identified the active B2 code, tests, operational tooling and supporting records.
- [x] Separated one-off maintenance, client captures, private artifacts and historical work.
- [x] Verified the Git clean filter preserves 13 inputs whose SHA-256 values appear in the B2 scripts.

## Reference Documents (Tier 0-2)
The WI095 handoff supplies Tier 0 core principles, development and documentation standards and glossary. Tier 1 covers security, quality and access policies. Tier 2 includes REQ-20261213-ATS-009, the trial membership ADR and the linked implementation and validation work items. The qa-integ review follows the project context injection rules.

## Evidence Pointers
- Local candidate list in `build/WI-20261213-ATS-095/files.txt`, UTF-8 with one relative path per line. Later evidence and privacy review may change the final staged set.
- Include the storage journal and callback fixes used in the B2 app, the billing and browser journey tests, and the operator dependency pinned in `scripts/deployment/b2_cutover_host/field_pc.py` and `scripts/deployment/b2_evening_live/pc_monitor.py`.
- Exclude the fixed-track maintenance action, unrelated mixed-load experiments, unrelated historical reports, client assets, local outputs and private inputs.

## Commands, Outputs and Tests
On 2026-12-13 KST at local baseline 0d2299e, inventory used `git status --porcelain -uall -z`, source references and hashes. For each exact path in the B2 section of `.gitattributes`, compare `git hash-object --no-filters -- <path>` against `git hash-object -- <path>`. All 13 matched after the scoped attributes. Six previously clean tracked inputs matched HEAD exactly after CRLF to LF normalization. Other paths retain the repository defaults.

## Risks / Rollback
The release owner must verify staged blobs against the original bytes, including stat-cached tracked inputs, and complete the independent privacy check. No live access, staging or commit in this review. Removing the scoped attributes reintroduces the risk of byte mismatch on checkout.
