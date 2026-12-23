# Evidence Pack for WI-20261220-ATS-070

## Summary

The existing React screens now enforce the isolated buyer and payment contract, recover a matching subscription through read-only lookups and expose the subscription link in the buyer's profile.

## Scope / DoD Check

Owner reviewweb15 (cr), 2026-12-20 KST on Windows, main 2076274 plus working files. [REQ-022](../user/REQ-20261220-ATS-022.md) and [WI-070 handoff](WI-20261220-ATS-070-handoff.md) define the scope. Report to WI-073. The previous UI evidence is [WI-066](WI-20261220-ATS-066-evidence-pack.md).

- [x] Independently review the buyer, other member, administrator and anonymous UI branches and the payment-return contract.
- [x] Correct presentation, pre-dispatch checks and read-back checks. Keep the synthetic individual Standard monthly order and local callback only.
- [x] Confirm the build marker, existing component suites, independent failure cases and mode isolation.
- [x] Leave live operation, schedules, databases, gateway credentials, mailboxes and Git history untouched.

## Reference Documents (Tier 0–2)

Handoff context under `.claude/config/context-injection-rules.json` for cr.

| Tier | Pointers | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary,frontend-standards}.md` | Project, UI and evidence standards |
| 1 | `docs/policies/{quality-gates,security-policy,access-control-policy,versioning-policy}.md` | Release, authority and testing boundaries |
| 2 | `docs/index.md`, `docs/templates/eval-report-template.md`, `.agents/skills/react-best-practices/AGENTS.md`, WI-057 through WI-069 | Sales rehearsal context and prior evidence |

## Evidence Pointers

Paths below are relative to `frontend/`.

- `vite.config.ts`, `vite.config.test.ts` and `src/config/storefront.ts` pair the dedicated output with `ats-local-15r-20261220`. The underlying synthetic capability contract is 14r. Other modes do not activate the controls.
- `src/pages/auth/{SignupPage,EmailVerifyPage}.tsx` disable the unsupported company selection and require one canonical synthetic verification token. The explicit click remains mandatory. The location is cleared on invalid inputs as well.
- `src/config/storefront.ts`, `src/api/client.ts` and `src/hooks/useAudioDownloadsPaused.ts` apply the local verified buyer predicate in UI and dispatch. Only track 1 is an eligible local original. The server remains authoritative for the active grant and actual file. The shared hook covers `src/components/track/TrackRow.tsx`, `src/layouts/PlayerBar.tsx`, `src/pages/public/TrackDetailPage.tsx`, and `src/pages/subscriber/{DownloadHistoryPage,LicenseListPage,PlaylistDetailPage,LikeListPage}.tsx`.
- `src/pages/public/SubscriptionPlanPage.tsx` and `src/pages/subscriber/SubscriptionPaymentPage.tsx` verify the buyer and plan before preparation. A malformed or unquoted callback cannot fall through to confirmation. The owner, cycle, active plan, service dates, identifiers, pending changes and agreement are checked on recovery. An inconclusive outcome stays unconfirmed and can be rechecked with reads. The order identity comes from the order-specific endpoint and prior single-use tab record. The response DTO does not contain a separate order ID.
- `src/salesRelease/{localBilling,storefrontOrder}.ts` require matching callback parameters and paths for the fixture, disallow embedded credentials and hashes and verify the mock amount, method and buyer key shape. Customer identity is compared to the order on the server. No new provider credentials are stored by the UI.
- `src/utils/loginReturn.ts` strips both mock authentication values before a signed-out callback becomes a login destination. A valid signed-in return through this path can only read the order. Noncanonical, repeated or partial local parameters are rejected.
- `src/pages/subscriber/{ProfilePage,SalesMemberNotice,SubscriptionManagePage}.tsx` restore access from the subscription tab, distinguish unsupported withdrawal, prevent change previews from URL parameters and withhold stale or inconsistent subscription data. The fixture does not offer cancellation, plan edits, renewal or refund.
- `src/salesRelease/storefrontAccess.test.tsx` covers stale and foreign subscriptions, six buyer-mismatch cases, direct request suppression, profile navigation, token and callback parsing, recovery without confirmation replay and sanitized login redirects.

## Commands & Outputs

From `frontend/` with local binaries on PATH.

```powershell
$env:ATS_SALES_RELEASE_ID='ats-local-15r-20261220'
vite build --mode sales-storefront
tsc -b
$files='vite.config.ts vite.config.test.ts src/config/storefront.ts src/salesRelease/localBilling.ts src/salesRelease/storefrontOrder.ts src/api/client.ts src/pages/public/SubscriptionPlanPage.tsx src/pages/subscriber/SubscriptionManagePage.tsx src/pages/subscriber/ProfilePage.tsx src/pages/subscriber/SalesMemberNotice.tsx src/pages/subscriber/SubscriptionPaymentPage.tsx src/pages/auth/EmailVerifyPage.tsx src/hooks/useAudioDownloadsPaused.ts src/components/track/TrackRow.tsx src/layouts/PlayerBar.tsx src/pages/public/TrackDetailPage.tsx src/pages/subscriber/LikeListPage.tsx src/pages/subscriber/PlaylistDetailPage.tsx src/pages/subscriber/LicenseListPage.tsx src/pages/subscriber/DownloadHistoryPage.tsx src/salesRelease/storefrontAccess.test.tsx src/utils/loginReturn.ts src/pages/auth/SignupPage.tsx'.Split(' ')
eslint @files
prettier --check @files
```

Vite, TypeScript, focused ESLint and Prettier passed. A first TypeScript check caught the pilot player's numeric capacity response in a union with the subscription DTO. An object guard resolved the conflict. The final output after the login-return fix contains 154 files and 1,238,739 bytes. The first review build had a different index digest beginning with C3BFC9A5 and was superseded.

| Final local artifact | SHA-256 |
| --- | --- |
| dist-sales-storefront/index.html | bc169e08940055823a91024d5baae8026d72ab2950bbe155055b7d811e6af6a4 |
| assets/main-Bg0SHBwi.js | 6258cd67ba4d094f859f31c03191ec552387ca885c1a7ac4d7439ba3d34e1830 |
| Compact sorted JSON mapping relative POSIX paths to lowercase SHA-256 | 3d00fbb6ccd91816f98eed23e24d45ce7ac2c877df471041564e62f102502057 |

No match for the Toss SDK host, Toss API host or old 15 release ID in the final storefront output. This static check does not establish live traffic behavior.

## Tests

- `vitest run vite.config.test.ts src/salesRelease src/test/salesQuoteJourney.integration.test.tsx src/test/salesCandidate.test.tsx src/test/b2CheckoutPlayer.integration.test.tsx src/router/TrialSessionBoundary.test.tsx src/api/downloads.test.ts src/pages/auth/EmailVerifyPage.test.tsx src/pages/auth/SignupPage.test.tsx src/pages/subscriber/SalesMemberNotice.test.tsx src/pages/subscriber/ProfilePage.test.tsx src/pages/subscriber/SubscriptionManagePage.test.tsx src/pages/subscriber/SubscriptionPaymentPage.test.tsx src/pages/subscriber/SubscriptionPaymentReplay.test.tsx src/pages/subscriber/SubscriptionSession.test.tsx src/pages/subscriber/DownloadHistoryPage.test.tsx src/pages/subscriber/LicenseListPage.test.tsx src/pages/subscriber/PlaylistDetailPage.test.tsx src/pages/subscriber/LikeListPage.test.tsx src/pages/public/SubscriptionPlanPage.test.tsx src/pages/public/TrackDetailPage.test.tsx src/pages/public/TrackListPage.test.tsx src/components/track/TrackRow.test.tsx src/layouts/PlayerBar.test.tsx src/api/client.test.ts --maxWorkers=3` passed 706 tests in 29 files on the first review build. The new storefront-access suite separately passed 26 tests.
- Adding the logged-out return test reproduced a defect. The login location carried both authentication parameters. A full run started before the correction also showed that single failure with 2,141 other tests passing. After the correction, `vitest run src/salesRelease/storefrontAccess.test.tsx -t "clears local"` passed.
- Final `vitest run --maxWorkers=4` at 19:17:56 KST passed all 2,142 tests in 144 files in 128.51 seconds, including 27 storefront-access regression cases. jsdom emitted one unsupported cross-document navigation warning. Browser navigation evidence is recorded independently in the packaged Chrome checks.
- Final `eslint src --ext .ts,.tsx --max-warnings 0` and `git diff --check -- frontend` passed. Git warned only about line ending normalization of the existing frontend ignore file.
- Vite's Node API `build({mode,build:{write:false},logLevel:'error'})` emitted in-memory outputs for sales-integrated with 13r (158 files), sales-journey with 14r (4), sales-release with the local 11c marker (4), and b2-test with VITE_APP_MODE=b2-test (154). The synthetic buyer address and inert mock authorization string were present only in 14r among those four. The B2 and integrated JS still contain the existing provider SDK URL. No provider or network request was exercised by this build comparison.

## Risks / Rollback

These are local UI and build checks. WI-071 owns application checks, WI-072 owns relay and browser checks and WI-073 owns the final cross-check. Real payment authorization, live mail, deployment, production data, real devices and operations were outside this work item. The supported order is the synthetic individual monthly Standard fixture. Stop serving the isolated reviewed bundle to withdraw it, retaining previous evidence. No production rollback is involved.
