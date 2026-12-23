# Evidence Pack · WI-20261223-ATS-068

## Summary

2026-12-23 KST · qa-fe · Windows on main at bf35a9a with existing local changes. Reviewed integrated sales recovery and corrected mismatched acknowledgements and replay.

## Scope / DoD Check

- [x] Checked admin page reachability, the status-only multipart PUT and unchanged sales route holds.
- [x] Reproduced mismatched details, missing or inconsistent successful responses, and login replay handling. Rechecked the marker and pricing routes with synthetic data.
- [x] Preserved earlier work, operating services, downloads and backup settings. No Gradle, real accounts or provider calls.

## Reference Documents (Tier 0–2)

[Handoff](WI-20261223-ATS-068-handoff.md) · [approved review](../user/REQ-20261223-ATS-012.md) · [previous implementation](WI-20261223-ATS-066-evidence-pack.md)

- Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md.
- Tier 1 AGENTS.md and docs/policies/quality-gates.md.
- Tier 2 docs/index.md, docs/current-operations.md, REQ-20261220-ATS-031, WI064–066, docs/standards/frontend-standards.md and .agents/skills/react-best-practices/AGENTS.md.

## Evidence Pointers

- [Editor](../../frontend/src/pages/creator/TrackEditPage.tsx#L69) checks route ID, processing owner, original, requested active flag, READY stream and restoration of at least two generation steps. Enqueue and cancellation consume one step each. The API controls the actual registered version. Unconfirmed saves require reconciliation.
- [Client](../../frontend/src/api/client.ts#L127) suppresses 401 replay only for integrated track status writes. Existing audio-file hold is intact. [Track API](../../frontend/src/api/tracks.ts#L185) uses PUT with FormData. [Controller](../../src/main/java/com/atstudio/atstudio/controller/TrackController.java#L194) returns admin track data. [Admin route](../../frontend/src/router/index.tsx#L288) and [list link](../../frontend/src/pages/admin/TrackManagePage.tsx#L445) inspected statically.
- [Editor fixture](../../frontend/src/pages/creator/TrackEditPage.test.tsx#L140) checks management navigation and uses a restorable generation. [Adapter cases](../../frontend/src/pages/creator/TrackEditPage.recovery.test.tsx) exercise React, pricing route inventory, API wrapper, Axios interceptors and fake terminal adapter. Router and refresh are mocked. The release ID, marker and environment match the pricing storefront in the final run.

## Commands & Outputs

From frontend, using installed tools only.

    .\node_modules\.bin\vitest.cmd run --maxWorkers=1 src/pages/creator/TrackEditPage.recovery.test.tsx src/pages/creator/TrackEditPage.test.tsx src/pages/admin/TrackManagePage.test.tsx src/components/track/AudioProcessingStatus.test.tsx src/api/client.test.ts src/salesRelease/integrated.test.ts src/api/domainApis.test.ts
    npm run typecheck

ESLint --max-warnings 0 and Prettier --check passed on the four changed TypeScript files. Typecheck passed. Repository root python -B scripts/validation/sales_held_workflows.py passed 37 holds.

## Tests

Local build/wi068-ui/red.log recorded 11 failures from 12 initial cases. focus.log then passed 12. redMore.log exposed four more discrepancies across 18 cases including blank keys and one-step versions. The final paired marker and route list passed 18 in storefront.log. verified.log at 23:20 KST shows all 163 across seven files including those 18. Earlier executions are excluded from the total.

## Risks / Rollback

The pricing trial disables replacement uploads. Synthetic cancellation and adapter responses cannot establish a real server edit, database lock, browser playback or service recovery across restart. No change to trial permissions. Revert only WI068 edits in the editor, related test and client, and remove the new recovery test to roll back. Retain WI064–066 work. WI069 follows WI067 and WI068.
