# WI-20261124-ATS-005 · Local UI and edge evidence

2026-11-24 KST, QA, main at `996d81b`. [Requirement](../user/REQ-20261124-ATS-002.md), [handoff and reference standards](WI-20261124-ATS-005-handoff.md), [results](../user/WI-20261124-ATS-005-summary.md).

## Reproduction

From the repository root in PowerShell, use the installed dependencies. The Vitest modes ran in independent processes.

```powershell
Push-Location frontend
$env:VITE_APP_MODE='selling'
.\node_modules\.bin\vitest.cmd run --maxWorkers=2 src/router/index.test.tsx src/router/SubscriberRoute.test.tsx src/pages/public/TrackDetailPage.test.tsx src/pages/public/TrackListPage.test.tsx src/pages/subscriber/LicenseDetailPage.test.tsx src/pages/subscriber/LicenseListPage.test.tsx src/pages/subscriber/DownloadHistoryPage.test.tsx
$env:VITE_APP_MODE='pilot'
.\node_modules\.bin\vitest.cmd run --maxWorkers=2 src/router/pilot.test.tsx src/router/pilotLibrary.test.tsx src/router/pilotPersonalPages.test.tsx src/api/pilotSession.test.ts src/pages/subscriber/LicenseDetailPage.pilot.test.tsx src/layouts/PlayerBar.drawer.test.tsx
Pop-Location
python -B deploy/single-vps/nginx/test_pilot_locations.py
```

Exit codes 0/0/0. Sales 82/82 in 7 files, 12.08 s. Pilot 26/26 in 6 files, 10.37 s. Python 2/2. Mode semantics follow [appMode](../../frontend/src/config/appMode.ts). Sales [subscription guard](../../frontend/src/router/SubscriberRoute.test.tsx) tests redirect, allow, timeout retry and stale outcomes. [Pilot personal pages](../../frontend/src/router/pilotPersonalPages.test.tsx) switch mocked owners and separate public read from credentialed file requests. [Pilot library](../../frontend/src/router/pilotLibrary.test.tsx) covers delayed state after account switch. No new tests were required for those UI cases.

## Boundaries and follow-up

The [proxy test](../../deploy/single-vps/nginx/test_pilot_locations.py) parses the pilot include. The [ordinary HTTPS template](../../deploy/single-vps/nginx/https.conf.template) includes restricted access, a general API proxy, and a SPA fallback. It was source-inspected only. No native nginx server, external services, real browser/device or provider was started; mocks do not prove media contents, persisted catalog filtering, UUID ownership or zero financial effects. Verify effective B2 route policy against the integrated local candidate once defined. Runtime unchanged; rollback unnecessary.
