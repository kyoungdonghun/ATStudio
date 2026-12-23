# Evidence Pack: WI-20261213-ATS-025

## Summary
DocOps assembled six reviewed public PNGs in a single Korean offline gallery on 2026-12-13 KST.

## Scope / DoD Check
- [x] Original home, search and detail captures for PC and simulated mobile. No account or checkout screens.
- [x] Local test data, fallback fonts, scroll position, simulated viewport, limitations and pre-delivery checks are visible in the gallery.
- [x] Byte identity, offline controls and negative checks passed. No external delivery, application change or production interaction.

## Reference Documents (Tier 0-2)
[Handoff](WI-20261213-ATS-025-handoff.md) · [REQ](../user/REQ-20261213-ATS-004.md). DocOps documentation task under `.claude/config/context-injection-rules.json`, required tier 0. MA supplied references by path.

| Tier | Context | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope and document rules |
| 1 | `docs/policies/{security-policy,quality-gates}.md` | Public-only review and checks |
| 2 | REQ above, WI021–022 captures below, remaining contextual pointers in the handoff | Source selection and limits |

## Evidence Pointers
- Base checkout `main` at `0d2299ed1b01ac0d4d7aba5405c46a35eb94fc81` with concurrent local changes. The six PNG hashes identify the actual inputs.
- Under `build/WI-20261213-ATS-`, use `021/public-preview/{desktop,mobile}-home.png` and `022/local-20261213-012710/{desktop,mobile}-{search,seek}.png`. The latter set uses a separate restored synthetic tone. All six were visually inspected before inclusion.
- Added [gallery · public summary](../../docs/registry/git-checkpoint-20261223.md#b2-proposal-and-previews) and [summary](../user/WI-20261213-ATS-025-summary.md) alongside this record. HTML is 530,179 bytes, SHA-256 `1E2C499E8B26D1ABC1831619AAC8875FF8D8B0DD5787CE44C6A115E1F64B3D3A`.
- Local scratch `build/WI-20261213-ATS-025/` holds `gallery.html`, `check.cjs` (input pins and checks), and reviewed `{desktop,mobile}.png` gallery views.

## Commands & Outputs / Tests
- Python Playwright was unavailable. Used cached Node Playwright and installed Chrome 158.0.8127.108 without installation. Initial creation used `node build/WI-20261213-ATS-025/check.cjs --write` with exclusive file creation. Omit `--write` to recheck existing HTML with the same local inputs.
- Offline file URL at 1440 × 900 and 390 × 844. Passed 12/12 selections including fit and native size where available, six original byte hashes per viewport, no page overflow, external requests or script errors. Missing, duplicate and corrupt in-memory inputs rejected 3/3. No failed gallery trials.

## Risks / Rollback
Static review only. No physical device, production acceptance or business evidence. Withdraw the gallery and its summary to roll back presentation. Preserve this record and source evidence. No downstream WI.
