# Evidence Pack: WI-20261213-ATS-030

## Summary

Windows synthetic anonymous playback and database regression with the WI029 JAR and identical WI020 frontend, 2026-12-13 KST. qa-integ on main at 0d2299e with pre-existing changes. The candidate byte identities below determine this result.

## Scope / DoD check

- [x] Verify original WI007 archive, both manifests, frontend, socket guard and separate candidate directory. Reject missing and stale JARs.
- [x] Exercise the actual new JAR against a dedicated ephemeral loopback MySQL and compare DB contents, media, denials and cleanup.
- [x] Exercise two anonymous user journeys on Chrome using only the synthetic restored media.

## Reference documents

- [Handoff with complete injection pointers](WI-20261213-ATS-030-handoff.md) and [REQ](../user/REQ-20261213-ATS-004.md). Role qa-integ under `.claude/config/context-injection-rules.json`.
- Tier 0 under `docs/standards/` covers core principles, documentation, development and glossary. Tier 1 under `docs/policies/` covers security, quality and access. Tier 2 includes `docs/index.md`, frontend standards, [previous playback](WI-20261213-ATS-022-evidence-pack.md), [candidate](WI-20261213-ATS-029-evidence-pack.md), [Windows SQL replay](WI-20261213-ATS-010-evidence-pack.md).
- No edits to earlier files, packaging tools, production or historical evidence.

## Evidence pointers

Local workspace `build/WI-20261213-ATS-030/` holds `run.py` (38847668130a3a1eed3f650452dbb9c24c9bad11a709d8e9702e796983de06ec) and the byte-for-byte WI022 `journey.cjs` (23a1e7a1e94a20615ffb9823a7bcfdf5ec37c8f163e8c1fe525d6e014455e347). Browser JSON and synthetic public captures under `local-20261213-014307/` use desktop and mobile prefixes. Documentation changes include this pack and [summary](../user/WI-20261213-ATS-030-summary.md).

- SHA-256 of WI029 SHA256SUMS 6c576385fe333a59d43a96a49856732e620c1b41d1fa0f596c06b0393fb661f1. New JAR bb81652fbfc09fecc6a142a6bc54742f1b8786a5f8506254b22c24e209eb42f2.
- WI020 SHA256SUMS 91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6. Each candidate manifest was verified against 153 files. The frontend inventory of 152 files matches exactly.
- WI007 ZIP 4d0ed79adc25f7bc9397d36ea81021d5a857630265a85865de8335f9eb86a92d. The original seal validated the entire archive and extracted input tree before creating the second scratch tree. Eight identical files were copied with the new independently pinned JAR. Both tree inventories were rechecked after the exercise and the original ZIP verified again. The unmodified WI010 guard and short Java socket path from WI022 remained in place.

## Commands and tests

Run `python -I -B -S build/WI-20261213-ATS-030/run.py` at root on Windows using previously installed MySQL, Java 17, Node, Playwright and Chrome. No new installs.

- The first WI030 exercise passed. Both negative file cases rejected the missing and prior JAR. The original WI022 startup failures remain documented in its pack.
- The native SQL comparison confirmed 52 tables and eight rows before and after. The MP3 matched for full retrieval, three distinct 256-byte 206 ranges and an invalid 416 request. WI010's nine denials passed. Public data returned the expected artist, title, tag and cover.
- Chrome 158.0.8127.108 passed 2/2. Each header search found one result and each directly loaded detail had a visible instrument after scroll. Desktop 1440×900 sought to 1.136s and resumed to 1.359s, mobile emulation 390×844 sought to 1.138s and resumed to 1.338s. Each stream returned 206. Inactive detail and stream each returned 404 and anonymous original download returned 401 on both viewports. Third-party font requests were blocked.
- Final outputs POST_JAVA_52_8_STREAM_200_206x3_416_DENIALS_9_HASHES_9x2, BOTH_MANIFESTS_153_SAME_UI_152_NEW_JAR_OK, WINDOWS_CLEANUP_OK PUBLIC_REPLAY_PASS. Exit 0.

## Risks / rollback

The two-second synthetic tone checks the browser playback clock. Physical device sound, long unbuffered seeks, account renewal, Linux deployment, VPS restoration, mail and payment are outside this rehearsal. It did not reseal WI007 or create a deployable archive. Disposable DB, JVM, Chrome and local scratch directories were closed. Retain isolated receipts. No live rollback is needed.

