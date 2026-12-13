# Evidence Pack: WI-20261213-ATS-022

## Summary
Windows local synthetic browser journeys, 2026-12-13 KST, qa-integ. Main 0d2299e with pre-existing working changes. Actual candidate bytes were verified separately.

## Scope / DoD
- [x] Anonymous search, direct detail, playback, pause, seek and resume on two Chrome viewports.
- [x] Cross-check the inactive selection and private resources. Synthetic loopback only. No installed service, account, mail, payment, client catalog or VPS access.
- [x] Preserve earlier attempts. Refuse unverified release, re-used workspace, outbound requests or SQL changes.

## Reference documents
- [Handoff and pointer inventory](WI-20261213-ATS-022-handoff.md) and [REQ](../user/REQ-20261213-ATS-004.md), role qa-integ under `.claude/config/context-injection-rules.json`.
- Tier 0 under `docs/standards/` includes core principles, documentation, development and glossary. Tier 1 under `docs/policies/` covers security, quality and access. Tier 2 includes `docs/index.md`, UI and frontend standards, WI020 candidate, WI007 synthetic ZIP and [WI010 Windows restore](WI-20261213-ATS-010-evidence-pack.md).
- Source pointers include `scripts/deployment/backup/b2_field_db/{replay,db_smoke}.py`, `frontend/src/pages/public/TrackDetailPage.tsx` and `frontend/src/store/playerStore.ts:444` (progress follows media timeupdate).

## Evidence pointers
Local output root `build/WI-20261213-ATS-022/` contains the only harness changes, `run.py`, `journey.cjs` and a standalone `LocalHttp.java` reproducer. This pack and [summary](../user/WI-20261213-ATS-022-summary.md) are the documentation changes. No application or historical artifact edits.
- WI020 manifest SHA-256 91476bd94b8a05fd8c316bb750471700864e3741b8bff4f665e8ba8d499930d6. Candidate JAR ba55fa39ef11404673ce8e7d9067e807206e58d029fd10c8efde86ad8d8e9f75. 153 files, 751 classes, 151 asset matches.
- Synthetic archive 4d0ed79adc25f7bc9397d36ea81021d5a857630265a85865de8335f9eb86a92d. Unmodified guard ff3823f7b4493f95be4064fc62c91dc56413917f90d809fa3eac6c13c838eadd.
- Each success directory has desktop/mobile JSON and public PNGs. The screenshot prefix is desktop or mobile. Only synthetic titles, artwork and non-member notices appear.

## Commands and tests
`python -I -B -S build/WI-20261213-ATS-022/run.py` from project root with preinstalled WI010 dependencies, Node, Playwright and Chrome. B2 was started from the sealed copy with a dedicated ephemeral MySQL and the unmodified Java network policy. HTTP reads were proxied locally, with Chrome external routes blocked (jsDelivr font request declined).
- 01:23:05 and 01:24:19 failed during JVM startup after successful SQL import. The diagnostic showed a denied socket in the mail transport's HttpClient constructor. A JDK 17 `javac LocalHttp.java` and `java ... LocalHttp` probe reproduced the same guarded listen rejection in PipeImpl for the nested long temporary path and succeeded with a short dedicated `jdk.net.unixdomain.tmpdir` under WI022. No extension of network permissions.
- `local-20261213-012535` Chrome 158.0.8127.108, 2/2. Both header searches for rehearsal returned one backed result with expected title, API artist and instrument. Direct track URL returned the matching heading and instrument. User playback, pause, seek and resume yielded HTTP 206 and elapsed time advanced from 1.136 to 1.346 seconds on 1440×900, 1.138 to 1.357 on emulated 390×844. Inactive detail and stream returned 404. Anonymous original download returned 401. No horizontal page overflow. The player overlaps the tag in the stitched full-page mobile screenshot.
- `local-20261213-012710` added an instrument-label hit test after mobile scroll and paused-position screenshot. Both viewports passed. See `mobile-instrument.png` and `mobile-seek.png`. Desktop resumed at 1.352 seconds and mobile at 1.356.
- Both passing runs printed POST_JAVA_52_8_STREAM_200_206x3_416_DENIALS_9_HASHES_9, WINDOWS_CLEANUP_OK and PUBLIC_REPLAY_PASS. The full two-second MP3 and beginning, middle and end ranges match fixture bytes. Unsatisfiable range is 416. SQL compares before and after, with 52 tables and eight rows. All nine sealed files remained identical.

## Risks / Rollback
These captures show synthetic data, API artist metadata and browser time progression. They do not certify artist rendering on B2, physical speakers, a physical phone, unbuffered long tracks, live proxy policy, paid entitlements, desktop fonts or production readiness. Fixture startup uses a short socket directory on Windows. All test processes and disposable database trees closed. Retain evidence under WI022. No operational rollback.

