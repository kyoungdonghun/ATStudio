# WI-20261220-ATS-043 · Independent packaging review

2026-12-20 KST · Windows, Python 3.14 · main 2076274 plus working files · qa-integ. [REQ](../user/REQ-20261220-ATS-014.md) · [Handoff](WI-20261220-ATS-043-handoff.md) · [Summary](../user/WI-20261220-ATS-043-summary.md)

## Scope and result

- [x] Review archive naming, reproducibility and release-byte preservation. Exercise the final WI041 and WI042 inputs together.
- [x] Retain [12A](WI-20261220-ATS-038-evidence-pack.md) at SHA-256 `5fb897a66e69c3ff4f75fdb7ac511e2b49d80968199fa72cc8cf9b32e88ad95b`. The 11C app, web, proxy, manifests and five SQL members remain byte-identical.
- [x] New [12B ZIP](../../build/sales-isolation/ats-local-11c-20261220-12b.zip) · 71,052,312 bytes · SHA-256 `bf0945cf023d9f6dfa33ec9cdcf9f5bd39eebdf65def73ebe1e45ce0fbbd2f66`. Keep this digest outside the extraction directory and verify it before unpacking.

## Reference documents

Injected via the handoff under .claude/config/context-injection-rules.json for qa-integ. Tier 0 comprises the core, development, documentation, glossary and frontend standards in docs/standards. Tier 1 comprises security, access control, quality gates and versioning in docs/policies. Tier 2 includes docs/index.md, docs/templates/eval-report-template.md, .agents/skills/react-best-practices/AGENTS.md, approved REQ-014 and the local [fixture](WI-20261220-ATS-039-evidence-pack.md) and [probe](WI-20261220-ATS-040-evidence-pack.md) baselines.

## Findings and changes

- The previous ZIP and source pins matched locally. In the previous archive, fixture.py had 52 CRLF pairs and project.py had 275. An LF checkout under .gitattributes changed both digests. [pack.py](../../scripts/sales_isolation/pack.py) now normalizes CRLF to LF only for the four named rehearsal helpers including README before checking the pinned bytes. Bare CR fails. Release and SQL bytes keep their original exact checks.
- With synthetic inputs, the previous encoder accepted parent paths, reserved inventory names and names silently rewritten by ZipInfo on Windows. The pinned 12A payload contained none. The new encoder refuses aliases, collisions and unsafe members before serialization. The source tree walk also propagates unreadable subdirectory errors. A simulated read failure exercises the empty logs directory case.
- WI041 and WI042 confirmed their final revisions before publication. Changed ZIP members relative to 12A are README.md, fixture.py, preflight.py, project.py (line endings only) and SHA256SUMS.

## Commands and tests

1. `python -B scripts/sales_isolation/test_pack.py -v` passed 10/10 on the final pins. [Tests](../../scripts/sales_isolation/test_pack.py) include archive modes, extraction, mutation, drift, immutable publication, credential markers and the cases above.
2. Before creation, verify refused the absent 12B destination. `python -B scripts/sales_isolation/pack.py assemble`, then `python -B scripts/sales_isolation/pack.py verify`, then repeat assemble. All three reported the same 12B digest. Verification compares the full reconstructed bytes and checks CRC.
3. Independently compare both ZIP member lists and bytes with Python ZipFile. Parse each Python member using ast.parse with feature_version=(3,10). Extract with Windows System32/tar.exe -xf to a fresh temporary directory and run Git for Windows usr/bin/sha256sum.exe --strict --check SHA256SUMS there. All 18 payloads plus the local preflight.verify_files check passed. The archive also carries the checksum file and an empty bundle/logs/ directory.

## Joint acceptance supplied by MA

2026-12-20 KST · Windows · final 12B digest above. MA independently checked extraction, ZIP and nested JAR CRC, byte equality against the 11C application, web, nginx and SQL, targeted secret markers and rejection after a file change. `python -B -m unittest discover -s scripts/sales_isolation -v` passed 29/29 in 18.916 seconds. The ten packaging tests are included in this total.

MA exercised the extracted fixture's provision() with the disposable Windows rehearse.isolated adapter, then started the extracted JAR using JDK 17 and `--restricted-local`. The listener on 127.0.0.1:18083 belonged to this child process. The following checks went directly to the app.

- Capabilities returned 200 with TEST and RESTRICTED.
- Three MP3 requests returned 206 and audio/mpeg. Content-Range and bytes matched 0–15, 16530–16545 and 33045–33060 of the 33061-byte stream.
- Both synthetic roles logged in and retrieved their own profiles with 200. IDs and email addresses matched. Only the current user had a refresh token and none remained after each 204 logout. Both original requests returned 403 directly from the app. The nginx denial is a separate check.
- The listener was released and the temporary workspace disposed. The Windows adapter does not verify the Linux database startup code or native proxy.

## Limits and rollback

This covers local packaging and file verification. The syntax check does not exercise Linux or Python 3.10 runtime behavior. Actual private Linux startup, resource limits and native HTTP behavior remain separate. The targeted marker scan does not cover arbitrary secrets or nested third-party JARs. No remote systems, backup jobs, credentials or operational data were used. Stop on any discrepancy. Withhold the 12B file and retain the original evidence. No deployed rollback applies.
