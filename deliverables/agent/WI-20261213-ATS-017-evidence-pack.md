# Evidence Pack · WI-20261213-ATS-017

2026-12-13 KST · re · Windows on main 0d2299e with pre-existing concurrent changes. [REQ003](../user/REQ-20261213-ATS-003.md) · [Handoff](WI-20261213-ATS-017-handoff.md) · [Summary](../user/WI-20261213-ATS-017-summary.md).

## Scope and references

- [x] Generate final B1 worker and cache fragments in memory, bind separate entry roles, test fail-closed paths locally. MA additionally requested an entry matching both units. No provisioning, native process or service invocation, DNS, host changes or attestation creation.
- Tier 0 docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md. Tier 1 docs/policies/{security-policy,quality-gates}.md. Handoff context for re under .claude/config/context-injection-rules.json.
- Tier 2 pointers in handoff. Main inputs were WI011, the adapter correction confirmed by WI013, WI045 archived final_job, final_scope and daily_watch, daily_native/install.py units, phase_b_trial.py and pilot_native/prepare.py. The protected source layout follows those historic paths and needs field confirmation.

## Evidence pointers

In [b1_transition](../../scripts/deployment/backup/b1_transition/).

| File | SHA-256 |
|---|---|
| unit_plan.py | B966A915276539802EB5C43A55F7AF7F81112AA12B98C6E752E40B3FAC5CAE8D |
| entry.py | 50EF8C30A913953920F0B2FE2B88F83CF65C50C7DD1BDE41D2F7D5512FAE40D6 |
| test_units.py | 8D022A29C2D60D2DA6CC6D261AE8697BC522DD8F6EF3F6C499DDBE4622241A8D |
| adapter.py, reviewed input | 585B5C2D774A6FFD38CE3FAE4A2E75A68FE98CB244034F804C366D5A3A3A56F4 |

From repository root run `python -I -B -S scripts/deployment/backup/b1_transition/test_units.py -v`. Windows Python 3.14.3. First 11, then 15 expanded scenarios passed. A combined PowerShell command failed to parse during file hash reporting before invocation. Running with a wildcard succeeded. The final 15 cover archived role names, boundaries, no timer, private cache handoff, PID, CIDR, paths, pins, altered fragments, runtime drift, missing independent evidence and dependency identity. Network and process creation are blocked in the fixtures. The entry tests substitute the verified reader and adapter call. The vendor-tree test uses synthetic files under build/WI-20261213-ATS-017 and substitutes Linux ownership checks.

## Host contract and limits

The owner must independently authenticate all release and operator inputs before staging anything. Check prior pinned configuration for exact state, mailbox, lock, private file paths, app and DB PIDs, effective Python digest, externally established internal endpoint routes and local DNS. Only two fragments are rendered. Require unit_plan.reconcile to match the exact bytes of both files, the separately authorized hashes and a fresh runtime measurement. No caller inputs from an untrusted directory or command. Confirm native unit syntax, actual runtime properties, DNS and egress enforcement, memory controls, claim freshness and cache descriptor independently. Service fragment checks alone do not establish those facts.

The immutable entry directory under /usr/local/lib/atstudio-backup/b1-owner uses entry.py's digest for its name and contains the pinned adapter.py. The worker needs an independently verified distribution of Python 3.12 and its standard library and a separate root-owned vendor directory under b1-deps named by the SHA-256 of a compact sorted JSON object of relative POSIX filenames to lowercase SHA-256. Vendor includes boto3, botocore and transitive imports. No automatic pip, loose import fallback or unverified site directory. Imports with a real dependency set remain untested. The closed WI045 code tree is separate. Before the process starts, an independent privileged operator must authenticate the external approval digest and provision precisely 64 lowercase hex bytes at /run/atstudio-b1-owner/authority.sha256 with root private 0400 and parent 0700. Permission checks alone cannot authenticate approval. This work contains no such input. The cache service receives no approval. Neither unit contains the digest of its own approval, avoiding circular binding.

No deployment occurred. For local rollback omit the new files. Preserve all live claims, evidence and ledgers after any uncertain outcome. A confirmed worker result still requires a separate release, inventory, integrity and restoration review before transition.
