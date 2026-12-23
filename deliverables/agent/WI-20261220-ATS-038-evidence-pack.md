# Evidence Pack: WI-20261220-ATS-038

2026-12-20 KST · Windows · Python 3.14.3 · se · main 2076274 with uncommitted changes. [REQ](../user/REQ-20261220-ATS-013.md) · [Handoff](WI-20261220-ATS-038-handoff.md) · [Summary](../user/WI-20261220-ATS-038-summary.md)

## Summary and scope

- [x] Prepare a deterministic, local, synthetic rehearsal archive. Preserve the [11C release](WI-20261220-ATS-037-evidence-pack.md) and both distinct TEST configurations unchanged.
- [x] Pin inputs, check the complete release trees, verify the serialized archive, extract a disposable test copy and check the file inventory. No server access, provider calls, backup actions, real records or activation.

## Reference documents

Injected by the handoff under .claude/config/context-injection-rules.json for se packaging, required Tier 0 and 1. Tier 0 includes core, development, documentation, glossary and frontend standards. Tier 1 covers security, access control, quality gates and versioning. Tier 2 includes docs/index.md, evaluation template, React guidance, the approved request and WI024–037 history. The baseline for byte comparisons is WI037.

## Evidence and reproduction

- [pack.py](../../scripts/sales_isolation/pack.py) checks the five WI037 pins and selects the web and SQL members from the pinned manifest. Four DDLs and the seed come from the byte-checked JAR. The seed must also match the repository copy. Additional pins bind the two synthetic rehearsal scripts, host probe and README. Extra release members, old logs, indirect files, drift and conflicting destination bytes stop assembly.
- [test_pack.py](../../scripts/sales_isolation/test_pack.py) covers canonical order and checksums, immutable publication, unknown members, linked files, changed pins, credential markers and full extraction with a mutation check.
- During development the inventory test refused an unset project.py pin as expected. After freezing the inputs, run from the repository root with the original local WI037 build directories present.
  1. `python -B scripts/sales_isolation/test_pack.py -v` passed 7/7. The extracted inventory check called WI040 verify_files only.
  2. `python -B scripts/sales_isolation/pack.py assemble` published `build/sales-isolation/ats-local-11c-20261220.zip`. 18 payloads, SHA256SUMS and one empty log directory. 71,046,958 bytes, SHA-256 `5fb897a66e69c3ff4f75fdb7ac511e2b49d80968199fa72cc8cf9b32e88ad95b`.
  3. `python -B scripts/sales_isolation/pack.py verify` rebuilt the expected bytes, compared the full stored ZIP and checked CRC. The digest matched.

## Risks and rollback

Exact byte pins include line endings. Preserve this build record independently and check the ZIP digest before extraction. SHA256SUMS only checks the extracted payload. Marker checks cover selected common credentials in non-JAR members and application classes/resources. These checks do not inspect nested dependency JARs or detect arbitrary secrets. No runtime configuration, operational credentials, user data or activation receipt were supplied to the packer. Linux admission, native proxy behavior and the isolated launch still require separate verification. On a discrepancy hold the archive, retain evidence and rebuild reviewed inputs separately. To withdraw the candidate, retire this local ZIP only. Neither the 11C source bundles nor any operational components need restoration.
