# Evidence Pack · WI-20261222-ATS-023

## Summary
qa-fe isolated the WI020 B2 mail timeout and replay changes against 207627434fa350a8908f9d4eb02d1115a9ce9496 on Windows, 2026-12-22 KST.

## Scope / DoD Check
- [x] Only frontend/src/api/auth.ts and frontend/src/api/authMailTimeout.test.ts changed under frontend.
- [x] Validate all three synchronous mail requests and ordinary defaults. No dependent WI.

## Reference Documents (Tier 0–2)
[Handoff](WI-20261222-ATS-023-handoff.md) under [REQ](../user/REQ-20261222-ATS-008.md) supplied the following pointers.

| Tier | Input | Role |
|---|---|---|
| 0 | docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md | Project standards |
| 1 | docs/policies/{security-policy,quality-gates}.md | Synthetic fixtures and checks |
| 2 | docs/index.md, REQ above, source workspace WI-20261222-ATS-020-evidence-pack.md | Scope and previous integrated test results |

## Evidence Pointers
[postWithMail](../../frontend/src/api/auth.ts#L112) uses the existing B2 predicate and Axios skipAuthReplay. [Tests](../../frontend/src/api/authMailTimeout.test.ts#L35) cover simulated delay, timeout, 401, caller limits and defaults. The base does not include PC sales mode, so the separate PC guard and PC budget case were omitted.

## Commands & Outputs / Tests
From frontend in the detached worktree, with an isolated copy of installed node_modules excluding Vite caches and junctions, run the binaries in node_modules/.bin.

- Vitest 4.1.4 passed 97/97 in seven files in 18.89 s with `vitest run src/api/authMailTimeout.test.ts src/api/authContracts.test.ts src/api/client.test.ts src/pages/auth/SignupPage.test.tsx src/pages/auth/EmailVerifyPage.test.tsx src/pages/auth/PasswordResetPage.test.tsx src/router/TrialSessionBoundary.test.tsx --maxWorkers=2 --reporter=dot`.
- `tsc --noEmit`, `eslint src/api/auth.ts src/api/authMailTimeout.test.ts --max-warnings 0`, `prettier --check src/api/auth.ts src/api/authMailTimeout.test.ts` and `git diff --check -- src/api/auth.ts` passed.

## Risks / Rollback
Mock adapter only. No provider, proxy, browser or deployment verification. Revert the helper, import and three call sites and remove the focused test to withdraw this port.
