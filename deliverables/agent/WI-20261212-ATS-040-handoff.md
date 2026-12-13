[WI HEADER]
WI ID: WI-20261212-ATS-040
REQ: REQ-20261212-ATS-008
Agent: re
Depends On: 036, 038 (039 in parallel for baseline review)
Blocks: -

[WI SUMMARY]
Supplementary to REQ008. The user can keep their PC on during B2 trial and asks whether 23:00 or midnight checks are preferable. Evaluate 23:00 KST locally only. Test a non-activatable isolated time shift of WI036 synthetic windows plus WI038 adapter, signer and dispatcher, incl fixed 22:51–23:00 signing, expiry and late offline checks. Compare with midnight recurrences and ensure stale morning results cannot substitute. Reuse WI036/WI038 test helpers and verify immutable source hashes, use mock fixtures with no live data. Do not change any actual timers, defaults, old validation sources, packages or operational settings. Keep experiments and scripts in build/WI-20261212-ATS-040 only. Record exact limits, conflicts with nightly jobs and PC availability needed. Inputs WI036-WI039 handoffs, scripts/deployment/backup/{b2_pc,b2_cutover,b2_native}, build/WI-20261212-ATS-036/b2-daily.zip and Spring scheduler config. Coordinate final REQ008 completion addendum with MA after WI039.
Constraints: Synthetic local work only for agents. MA alone may use the existing pinned read-only operator for the approved observations. No other remote or network access, private input, real mail, charge, installation, activation, Git writes or production mutation. No changes to historical ZIPs, evidence or live B1 code. Preserve others' changes.

[ACCEPTANCE CRITERIA]
- [ ] Test positive, missing, conflicting and failed cases. Preserve prior evidence. Hold on uncertainty.
- [ ] Redact all outputs. No data deletion or implicit authority. No new dependencies. Separate actual observations from synthetic checks.
- [ ] Include source and artifact identity and repeatable scoped results.

[INPUT POINTERS]
Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md
Tier 1 docs/policies/security-policy.md, docs/policies/quality-gates.md
Tier 2 docs/index.md, deliverables/user/REQ-20261212-ATS-008.md, deliverables/agent/WI-20261212-ATS-{001,020,021,024,028,029,030,031,032,033,034,035}-evidence-pack.md, scripts/deployment/backup/{b2_native,b2_rehearsal,successor,daily_native}, build/WI-20261212-ATS-031/b2-daily.zip


[OUTPUT CONTRACT]
Use create-wi-evidence-pack. Write deliverables/user/WI-20261212-ATS-040-summary.md in Korean and deliverables/agent/WI-20261212-ATS-040-evidence-pack.md in English. Handoff deliverables/agent/WI-20261212-ATS-040-handoff.md.

[TRACEABILITY REQUIREMENTS]
Identify changed paths, commands, test counts, previous failures, evidence, rollback and limits. Use only fresh build/WI-20261212-ATS-040 for local outputs.
