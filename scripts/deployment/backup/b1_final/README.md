# Single B1 capture preparation

[WI045 evidence](../../../../deliverables/agent/WI-20261212-ATS-045-evidence-pack.md) identifies the corrected local candidate. The [WI043 evidence](../../../../deliverables/agent/WI-20261212-ATS-043-evidence-pack.md) and earlier ZIP remain available for comparison. This folder is a local build and test workspace. None of the bundled Python files accepts a CLI launch.

From the repository root, use the following checks with the pinned WI006 (December 6), WI036, WI041 and WI047 archives in their respective build directories.

```powershell
python -I -B scripts/deployment/backup/b1_final/test_final.py -v
python -I -B scripts/deployment/backup/b1_final/package.py --check
```

The second command compares the saved archive with a deterministic rebuild in memory. For a clean build with no prior WI045 output, omit `--check` once. The builder creates the new file exclusively and checks it before reporting its size and two digests. The tests extract the saved ZIP after a byte comparison, or the in-memory candidate during development. They use a temporary directory, an in-memory repository, synthetic SQL and a mailbox peer. Run in its own process to keep the temporary module path isolated.

The following regression checks deliberately run against the pinned WI043 ZIP. Expect failures on the preparation reference, lock continuity, both lock substitutions and release drift. All scratch paths stay under WI045.

```powershell
python -I -B scripts/deployment/backup/b1_final/test_final.py --original -v FinalTests.test_preparation_is_not_capture_authority FinalTests.test_entry_continuous_gate_and_single_claim FinalTests.test_entry_lock_replaced_before_capture FinalTests.test_entry_lock_replaced_during_post_read FinalTests.test_entry_release_drift_during_post_read
```

## External contract for later review

- A separately reviewed Linux launcher would need to pin the archive, extracted tree, isolated interpreter and imports **before import**. It would independently authenticate the digest for `final_job.run_once`, prevent overlapping invocations and map errors to fixed redacted hold codes. No launcher, approval, secrets, private inputs, service units, timer or B2 authority are included.
- [Policy](final_policy.py) requires an explicit, fresh, single-attempt approval including freeze impact, cost estimate and terms, exact host, boot, original configuration, service units, source baseline, repository, previous causal ledger record and state. The estimate uses 12 billion new bytes for a 30-day reference under the specified internal transfer assumption. Provider terms, actual retention and spending require independent review. The library does not establish that approval or those terms.
- The previous B1 generation, its lock and recovery ledger must remain intact. A dedicated worker requires separately verified endpoint restrictions and an unprivileged cache watcher. The future owner must supply fresh protected runtime directories, independently approved terms and the full 14-ID list, using canonical JSON for private control records. Only digests of canonical bytes can be compared. The historical set uses sorted full lowercase IDs encoded as a compact JSON array without a newline.
- The earliest eligible REQ date is December 13, 2026. The December 12 documents authorize preparation only. A syntactically valid reference needs independently authenticated authority before any real execution.
- [Job](final_job.py) gates entry with a fixed attempt directory and keeps the same ledger guard and operations lock from the first 14-member check through readback of both handoff files. Only the observed listing digest and four proof descriptors may change during assembly. The job verifies the ledger, release and verified bytes again after checking all 15 storage members. The private baseline and B1 pins still require independent review before B2 acceptance. A released capture followed by an inconclusive storage read remains unresolved for handoff.
- Preserve partial files, holds, claims, locks and original history. After any uncertain outcome reconcile the existing attempt separately. Never repeat the write, clear the attempt directory or prune to obtain a clean test. The recovery exercise covers a synthetic pre-seal abort. Native host confinement, provider reads, signatures, transfers, post-write reconciliation and restoration remain unverified here.
