# Evidence Pack WI-20261213-ATS-094

## Summary and scope

On 2026-12-13 the SE prepared four single-purpose static deployment inputs and exercised them locally with synthetic data.

- [x] Pin the WI090 source tree and merge the exact WI093 pass 2 build.
- [x] Preserve prior roots and previous asset names. Test rejection, switch and recovery paths.
- [x] Give the MA the four hashes. No external execution or Git operations by the SE.

## Reference documents

| Tier | Input | Use |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Scope and evidence |
| 1 | `docs/policies/{security-policy,quality-gates,access-control-policy}.md` | Boundaries |
| 2 | [Handoff and complete input list](WI-20261213-ATS-094-handoff.md), [REQ009](../user/REQ-20261213-ATS-009.md), [WI090](WI-20261213-ATS-090-evidence-pack.md), [WI092](WI-20261213-ATS-092-evidence-pack.md), [WI093](WI-20261213-ATS-093-evidence-pack.md) | Prior root and new candidate |

## Local reproduction and results

The ignored `build/WI-20261213-ATS-094/` workspace contains `body.py`, `render.py`, `synthetic.py` and four rendered inputs. The renderer uses the existing `scripts/deployment/b2_evening_live/route.py` helpers and `build/WI-20261213-ATS-093/pass2`. From that local workspace run `python -I -B render.py` followed by `python -I -B synthetic.py`. Rendering compiled all four inputs. Synthetic checks passed for source identity, merge, old asset retention, tamper rejection, config pin and reversal, staged verification, exchange, rollback and failed reload. The test exercised simulated service operations. No running test services are required.

| Input | SHA-256 |
| --- | --- |
| WI090 served tree | `dc5ef42546305aa5da4ac8918ff1d4038a7ef0b4418db9de1628ed5508ba697a` |
| WI093 pass 2 | `8d7e654492e9933b025e134c1c137116918b148ddd36a621b90b229f90e103db` |
| Merged 325 files | `03505c5e7dba843e1caf04109d452e514a894fd8452294488d4046789f9c46c9` |
| Entry HTML | `a3527780754c2a4812e09882e51e0e5cebc4e8d8fefea9ff858db6c78858d838` |
| check.py | `b33e56c53120732c121ee0a69a6f4571c5a4138ac3216b26ae7c936a13ce55f5` |
| apply.py | `ce79e4d6af658d77aaaa0c6bc57bed409fc90d4c5e36b82d57689a17cb059678` |
| status.py | `2f7cc7266f529a579355d2810369799a62178999a38030e45502bb144b7da4c2` |
| rollback.py | `84b77d8e7fbdb7a9bd429dc4c980134e3d8d1c29ef7d0ade6d9c924f4df85699` |

## Production observations supplied by MA

On 2026-12-13 at approximately 14:48 KST the MA reported PASS on check, apply and subsequent status. The original site configuration digest was `cc2d98283a3aad6797780be5eedbc5446c4ec666f64fe68ddaf031c76727764a`. Apply reported active site `5b9176c5088b021ebb3b4b040b379afe08ed0e12806c19e8fe8918fcbdfcedd1`, the entry HTML digest above and `ORIGINAL_PIN_OK`. Status reported `ROOT new STAGED True`.

The MA measured the authenticated production header in the in-app browser. Coordinates below are CSS pixels.

| Viewport width | Content width | Logout right edge after deployment |
| --- | --- | --- |
| 1024 | 1009 | 993 |
| 1139 | 1124 | 1108 |
| 1280 | 1265 | 1249 |
| 1366 | 1351 | 1323 |
| 1440 | 1425 | 1397 |

At 1139 the previous logout right edge was 1267, exceeding the available content width by 143. The new edge left 16 pixels free. At 1023, 768, 390 and 360 the menu button was visible with 16 pixels free. Control center hit tests passed. The MA navigated to Albums and back home using the mobile layout. These checks cover browser viewports only. Physical phone behavior remains unverified here.

## Rollback and boundaries

Check the actual state with the pinned status input after any uncertain outcome. The rollback path requires the new root to be active and the retained configuration to match. It tests the configuration before swapping back to WI090 and checking the reloaded service. The original backup release remains untouched. A future restore of that base release needs separate static overlay reapplication to reproduce this UI.
