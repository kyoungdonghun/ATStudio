# Evidence Pack · WI-20261223-ATS-060

## Summary and scope

2026-12-23 · se · main bf35a9a with existing local changes. REQ-20261223-ATS-009 covers #32–33 and the additional status-only update check. #34 remains held.

## Reference documents

Use the [handoff](WI-20261223-ATS-060-handoff.md) Tier 0 standards, Tier 1 security, quality and architecture pointers, and Tier 2 current decisions, REQ009, WI054, [WI057](../user/WI-20261223-ATS-057-summary.md) and sales inventory. The injection rules are in `.claude/config/context-injection-rules.json`.

## Evidence pointers

- [TrackEditPage](../../frontend/src/pages/creator/TrackEditPage.tsx) snapshots the loaded values. Ordinary and integrated editors reject mixed edits and send only isActive on a status change. Metadata-only saves omit stale status. Read-only sales, listening and B2 guards remain in place.
- [TrackService](../../src/main/java/com/atstudio/atstudio/service/TrackService.java) already guards activation and cancels pending replacement on deactivation. Only replaceTags=true replaces links. [TrackManagePage](../../frontend/src/pages/admin/TrackManagePage.tsx) hides deletion in both sales modes. Integrated PUT is already listed in src/salesRelease/resources/integrated-routes.txt. RestrictedSales blocks audio replacement.
- [Opt-in fixture](../../scripts/validation/held-track/fixture.gradle), [Spring test](../../scripts/validation/held-track/HeldTrackTest.java) and [Chrome driver](../../scripts/validation/held-track/screens.cjs) use H2, isolated storage, synthetic tones and inert payment and mail transports.

## Reproduction and results

Use installed Chrome, cached dependencies, local Playwright and a trusted local FFmpeg. Run from the repository root in PowerShell.

```powershell
$env:PLAYWRIGHT_MODULE=(Get-Item "$env:LOCALAPPDATA/npm-cache/_npx/*/node_modules/playwright/package.json" | Select-Object -First 1).DirectoryName
$env:HELD_FFMPEG=(Get-Item "$env:LOCALAPPDATA/ATStudio/tools/*/unpacked/*/bin/ffmpeg.exe" | Select-Object -First 1).FullName
$m=[Threading.Mutex]::new($false,'Local\ATStudioHeldBrowser')
$m.WaitOne()
try {
  .\gradlew.bat --offline --max-workers=1 --console=plain -I scripts/validation/held-track/fixture.gradle test
} finally { $m.ReleaseMutex(); $m.Dispose() }
Set-Location frontend
.\node_modules\.bin\vitest.cmd run src/pages/creator/TrackEditPage.test.tsx src/pages/creator/TrackUploadPage.test.tsx src/components/track/AudioProcessingStatus.test.tsx
```

- Vitest 53 passed, including [mixed edit and payload cases](../../frontend/src/pages/creator/TrackEditPage.test.tsx) in ordinary and integrated modes. Targeted Prettier and ESLint ran on the two changed TSX files.
- First Gradle attempt failed at the browser file selector after login. Preserved under build/wi060/first-attempt. The other 66 passed with zero skips, including 36 controller, 20 pipeline, 9 service and one replacement transaction case. Coverage includes actual configured FFmpeg conversions, duplicate retry rejection, stale completion and replacement fencing. Only the browser case was selected for diagnosis via `--tests '*.HeldTrackTest'`.
- The first focused run used the multiple-file input directly. It observed all six database checkpoints and a two-second restored stream, then failed when the harness expected EOF before the last stream report (build/wi060-focus.log). The driver now closes each stage only after the stream report.

- Final isolated browser test passed, Chrome 159.0.8154.108, six database checkpoints, zero unexpected writes or blocked requests. See build/wi060-final.log and build/wi060/test-results/test. Combined coverage is 66 previously passing Gradle tests plus this focused pass. The earlier failed runs remain failed.

## Scope and DoD checks

1. The ordinary UI runs in Chrome on loopback port 19460 against Spring on a random loopback port. A synthetic administrator submits a generated two-second mono WAV (201). A deliberately missing encoder triggers a retryable failure. The activation control is disabled and the public stream returns 404. Retry returns 202. The worker runs manually with the local FFmpeg binary while unrelated schedules stay off. The resulting track stays inactive until explicitly activated.
2. After retry, the test seeds six synthetic rows for a member and track. JDBC compares every column of likes, playlist_tracks, album_tracks, track_tags, licenses and track_downloads against the snapshot after each status update and while replacement is pending. The source bytes and stream key remain unchanged.
3. Each of activation, deactivation and reactivation sends one multipart field, isActive. A second WAV upload queues a replacement before deactivation. Deactivation cancels that replacement, clears the pending key and makes the public stream return 404. Chrome decodes two seconds from the stream both before deactivation and after reactivation. This uses the browser decoder, with no speaker or player-control check.

## Risks and rollback

- No real music, rights verification for commercial assets, production MySQL, provider calls, customer download, release artifact or sales-server trial. Verify distribution rights separately for each intended upload. Current sales registration, retry and delete holds remain unchanged. Never use deletion as a status toggle. Reactivation restores the existing stream and does not restart cancelled replacements. Reconcile unknown writes before retry.
- To roll back this WI, reverse only the changes to the two TrackEditPage files and remove the opt-in held-track fixture. Retain evidence. No database migration or operational setting was introduced. WI061 owns the combined report.
