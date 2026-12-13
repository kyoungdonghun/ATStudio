# Evidence Pack — WI-20261213-ATS-089

## Summary

On 2026-12-13 KST, QA integration passed 12 rendered checks on the local B2 build in headless Chrome 158.0.8127.108 with synthetic HTTP responses.

## Scope and DoD

- [x] Exercise the registered B2 checkout failure and success routes using the compiled app at 1440×900 and 390×844 with touch emulation in the latter.
- [x] Check the supported failure hint, untrusted message suppression and read-only recovery, including missing, malformed and conflicting order details.
- [x] Release a held success response after observing the inactive player's subscribe action. Verify the same player slider DOM node and the enabled download action on subscription management, with one document request.

## Reference documents

The [handoff](WI-20261213-ATS-089-handoff.md) records the Tier 0 core, engineering, documentation and glossary standards, Tier 1 security, quality and access policies and Tier 2 B2 acceptance, ADR, browser and UI references under the project context injection rules. [REQ008](../user/REQ-20261213-ATS-008.md) and the [prior integration check](WI-20261213-ATS-085-evidence-pack.md) define scope and the expected transition.

## Evidence and reproducibility

The working tree snapshot used these SHA-256 prefixes before and after building and after testing.

| Input | Prefix |
| --- | --- |
| [Checkout](../../frontend/src/pages/subscriber/SubscriptionPaymentPage.tsx) | 1074cbb473c6e5ca |
| [Player](../../frontend/src/layouts/PlayerBar.tsx) | 2fed6dbb7cb6521b |
| [Subscription notification](../../frontend/src/store/subscriptionInvalidation.ts) | 42d0f56569f6bd1a |

From `frontend`, set `VITE_APP_MODE=b2-test`, unset the public base URL, and run `.\node_modules\.bin\vite.cmd build --outDir ../build/WI-20261213-ATS-089/pass2` with a fresh output path. From the repository root, run `node build/WI-20261213-ATS-089/probe.cjs pass2` against that build. Use a different unused pass number for a new build. The local-only harness and log remain under the ignored WI directory. Their SHA-256 prefixes are `ccfb30a7843afa18` and `be42e501adaeeff4` for `probe.cjs` and `pass2.log`. The generated checkout chunk was `SubscriptionPaymentPage-CaSjbReS.js`, digest prefix `f62ca25762a536a7`.

Each case used a fresh Playwright context. The harness fulfilled requests in memory from local assets or fixtures, removed external font links from the HTML shell and blocked service workers and nonlocal requests. No local server was started. The app used its own router, session restore, Axios client and player hydration with a synthetic silent WAV and fixture member. No external requests, unknown API routes or uncaught page errors were observed in the final runs.

## Tests

| Scenario | Result on each viewport |
| --- | --- |
| Pending unsupported card | Fixed Korean guidance appeared. Status check raised the outcome GET count from one to two. Zero payment POSTs. |
| Missing order ID | Missing-order guidance and no retry. Zero outcome reads. The known card code can still show its fixed explanation. |
| Invalid purpose | No retry, card hint or outcome read. |
| Repeated order ID | No retry, card hint or outcome read. |
| DONE with a different purpose | One outcome read, no card hint or download action. |
| Delayed successful confirmation | One simulated payment POST and one outcome read. The callback credentials were removed from the address. The player switched from subscribe to enabled download without remounting the slider or reloading the page. |

Every failure case excluded the supplied raw message and issued zero payment POSTs. The mobile success check expanded the player before releasing the held response.

The earlier harness run expected a missing order ID to suppress the fixed card explanation. The documented safety condition here concerns the unavailable status lookup. The harness now checks the missing-order guidance and zero lookup or retry operations, and records the explanation above. An initial incomplete fixture also omitted the price-change list endpoint and supplied empty audio. The final fixture returns the API-shaped empty list and valid silent audio. No application changes were made by QA integration.

## Risks and rollback

Only the local harness, build output, evidence and [summary](../user/WI-20261213-ATS-089-summary.md) belong to this task. The browser and contexts were closed. The disposable output can be retired independently. Test doubles cannot verify actual payment, server authorization, downloads, mail, physical devices or deployment.
