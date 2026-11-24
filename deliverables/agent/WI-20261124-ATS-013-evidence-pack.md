# Selling UI and loopback reverse proxy

2026-11-24 KST · QA · WI-20261124-ATS-013 · [Handoff](WI-20261124-ATS-013-handoff.md) · [REQ](../user/REQ-20261124-ATS-005.md)

[selling-preview.mjs](../../scripts/validation/feature-trial/selling-preview.mjs) starts the installed Vite preview with this project's [existing API/uploads proxy and client identity handling](../../frontend/vite.config.ts). The test changes the upstream port and fixes the static build directory, loopback address and strict listener port. There is no external provider client in this runner.

## Reproduction

1. In `frontend`, set `VITE_APP_MODE=selling` and run `npm.cmd run build -- --outDir ../build/WI-20261124-ATS-013/ui`. TypeScript and Vite production build passed. Vite reported that its external output directory is not automatically emptied.
2. With the separate WI012 synthetic Spring app on 127.0.0.1:19412, run `node scripts/validation/feature-trial/selling-preview.mjs` from the repository root. It can also start before the backend. Press Enter on its dedicated stdin to stop. The server listens on 127.0.0.1:19413 only, verified with Get-NetTCPConnection.
3. Request the root, a generated JS file linked from the root, and /subscriptions/checkout/success. The asset returned HTTP 200 with text/javascript. Both document requests returned HTTP 200 with the same index HTML; nosniff was present.
4. Request /api/utils/public-capabilities through port 19413. HTTP 200 contained a signupPolicies.terms.version. Using the track ID published by the synthetic backend readiness file, request /api/tracks/{id}/stream with Range bytes=0-31. The response was HTTP 206, audio/mpeg, Content-Range bytes 0-31/2502 and exactly 32 bytes.

5. The first browser signup POST failed with HTTP 403 and the response body `Invalid CORS request`. The inherited development proxy rewrote the upstream Host port while the browser Origin retained the preview port. Keeping the browser Host on both upstream routes resolved this test-fixture mismatch. The same-origin POST with an empty JSON object then reached application validation and returned HTTP 400 with `INVALID_VALID`.

6. After WI014 confirmed both browser processes had completed and exited, the preview was stopped via its dedicated input. The process exited with code 0 and Windows reported no listener on port 19413.

## Boundaries

This checks a true HTTP reverse proxy, built SPA, forwarded API, SPA deep links, and range streaming. This host had no native nginx executable in the inspected PATH, repository or conventional local installation paths. The proxy is a local Vite fixture. Production nginx syntax, TLS, native admission limits, the production browser and physical phones require separate evidence. No production configuration was changed. WI014 owns the two Chrome journeys.
