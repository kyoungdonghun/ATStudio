# Evidence Pack — WI-20261213-ATS-085

## Summary

QA-FE reproduced a stale player after the checkout route reached subscription management, then verified the WI084 correction in the local working tree on 2026-12-13 KST.

## Scope and DoD

- [x] Real checkout and PlayerBar under the same MemoryRouter with a synthetic HTTP client.
- [x] Successful confirmation refreshes a mounted player without another charge request.
- [x] A failed card redirect with an unresolved order grants no download action.

## Reference documents

The [handoff](WI-20261213-ATS-085-handoff.md) lists Tier 0 project, development, documentation and glossary standards, Tier 1 security, quality and access policies, and Tier 2 frontend and B2 trial references under the project context-injection rules. [REQ008](../user/REQ-20261213-ATS-008.md) defines the local-only boundary.

## Evidence and reproduction

The [integration fixture](../../frontend/src/test/b2CheckoutPlayer.integration.test.tsx#L28) controls initial rejection and delayed confirmation. The [success case](../../frontend/src/test/b2CheckoutPlayer.integration.test.tsx#L117) checks slider identity, one billing confirmation and three subscription reads including the post-commit refresh. The [failure case](../../frontend/src/test/b2CheckoutPlayer.integration.test.tsx#L131) checks a pending outcome and zero mutations.

From frontend on Windows, main 0d2299e plus working changes, Vitest 4.1.4:

```powershell
.\node_modules\.bin\vitest.cmd run src/test/b2CheckoutPlayer.integration.test.tsx
.\node_modules\.bin\eslint.cmd src/test/b2CheckoutPlayer.integration.test.tsx
```

The first fixture used a generic rejection and both cases failed to detect the inactive state. Modeling the API's 403 NO_ACTIVE_SUBSCRIPTION response fixed the fixture. Before WI084, one of two cases failed because the download control stayed unavailable after navigation. Both passed after WI084 and again with explicit request-count checks. ESLint completed without diagnostics. Prettier formatted only the new test.

## Risks and rollback

This covers synthetic component integration. No real browser, external provider, deployment, billing, or independent review was performed by WI085. To revert test coverage, remove only this new test file. No other work item depends on WI085 in REQ008.
