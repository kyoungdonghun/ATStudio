# WI-20261213-ATS-074 · One-shot operator transport

2026-12-13 KST · se · [Handoff](WI-20261213-ATS-074-handoff.md) · [REQ006](../user/REQ-20261213-ATS-006.md) · [Summary](../user/WI-20261213-ATS-074-summary.md)

## Summary and acceptance

The PC owner prepares a closed list of WI073 artifacts, verifies the remote plan and requires independent explicit execution in the same process before a matching second admission.

- [x] No selectable SSH destination, remote command, executable input, SQL override, code evaluation from the byte stream, login prompt, or alternate CLI. The fixed receiver script and owner source have byte pins. The command includes its non-secret manifest digest.
- [x] Keep WI062 custody on Windows. Match the B1 repository and fifteen snapshot IDs, plan dates, challenge, WI071 commitment and initial peer frame before the WI073 handoff. Only final matching WI066 and WI073 receipts allow the active result.
- [x] Restrict output to progress codes and counts. Bound command, frame, package, host and operator time. Preserve all durable claims on an uncertain result.
- [x] Restrict SE testing to local disposable data. Operational review and any dispatch belong to MA.

## Injected references

The WI074 handoff identifies the SE role and injection rules in `.claude/config/context-injection-rules.json`.

| Tier | Inputs | Purpose |
|---|---|---|
| 0 | `docs/standards/{core-principles,documentation-standards,development-standards,glossary}.md` | Scope, engineering, language, evidence |
| 1 | `docs/policies/{security-policy,quality-gates,access-control-policy}.md` | Authority, confidential inputs, negative tests |
| 2 | `AGENTS.md`, injection rules, `docs/index.md`, `.agents/skills/react-best-practices/AGENTS.md`, ADR-20261212-001, 2026-12-13 REQs 003 through 006, WI029/032/033/038 and WI069 through WI073 | Release boundaries and process contracts |

## Files and SHA-256

| Artifact | Digest |
|---|---|
| [field_pc.py](../../scripts/deployment/b2_cutover_host/field_pc.py) | 93d38ad2c6b64bc783aaef67d8b5f08b8cd5201383474586c1b24e70e07755bf |
| [field_receiver.py](../../scripts/deployment/b2_cutover_host/field_receiver.py) | 6f48f0f73581b4447187fc79b750464485e21aec83cd33d15483f272bec8a1ef |
| `build/WI-20261213-ATS-074/tests.py` local synthetic fixture | 3b932d3b5c729bb2e464fb4592dec4a560267587397b88c3168c0b7c3bfee69d |

The receiver binds WI073 field_host.py at 2590306dfb79e18a1a3cb94c6e1f6df07505ae0f6fc673de98f33d5065489771 and the WI070 cutover.py revision at 9e6dfdf016428a6d9d28c19c1d57613427f5fc84decd904cc62abcfbbf5302f2. The signed work protocol requires the exact file bytes. Changes require renewed matching, inspection and tests.

## Input provenance and limits

MA reported its own Windows in-memory preparation of 54 entries successful at 12:57 KST. WI043 prepare.render, prepare.make and bind.bind supply the 2026-12-13 policy. The policy input fields are consent, manifest, policy_pins for the two HTML files in review.json, policy_sha256 from manifest.digest, contact, contact_sha256, service_sha256 and toss_pins from operator references. The private November pilot reader supplies thirty sorted digest values. The six DDL inputs follow payload_058.DDL and LF normalization. The original schema for MA came from WI-20261124-ATS-012 gradle/resources/main/schema.sql. SE confirmed the same normalized digest with the earlier WI-20261121-ATS-005 Gradle artifact used by the fixture. The MA-held current-user DPAPI signer seed contains the ATSTUDIO-B2-SIGNER-1 tag, DER public key in hexadecimal and unbound anchor. Seed material stays with that user. No private input was read by SE.

## Reproduction and results

The existing WI046 public artifacts, WI063 helper, original schema and pinned source files are prerequisites. The harness uses an in-memory synthetic roster, synthetic HTML, mocked host responses, no SSH client and a fresh local temporary directory.

~~~powershell
javac --release 17 -d build/WI-20261213-ATS-074/classes scripts/deployment/b2_history/HistoryCrypto.java
python -I -B -S build/WI-20261213-ATS-074/tests.py
~~~

Windows local, 12 of 12 groups passed in 0.826 s. See `build/WI-20261213-ATS-074/summary.txt`. Staged the real fixed 50 artifact bodies plus four synthetic data files, re-read their digests and imported the staged host graph in a separate isolated Python process. Checked command shape, redaction, framing and nonce, simulated both admissions and tested source and manifest drift, data corruption, unexpected keys, changed identities, missing approval, stale prior, inconsistent final receipt, reuse and unknown-outcome rejection. No temporary service or working tree remained in the test directory. No user session, network, SSH, host credential or persistent service was touched by SE.

## Handoff, risks and rollback

The fixed Windows run API defaults to verification. Explicit execution consumes the same-process matching approval within fifteen minutes and before dispatch. A verified plan is not a successful transition. The Linux owner requires an independent root-only workspace, no-new-privileges, disabled core files, isolated Python and fixed date. Only the transient package directory is eligible for automatic removal. The successful reply follows its cleanup. A lost session, timeout or other exception after dispatch requires independent reconciliation before further attempts. Preserve all local receipts, host markers and durable claims, apply WI070 recovery rules, and never re-enable a prior writer following uncertain exposure. This WI covers no actual runtime change, operator dispatch or end-user traffic. WI075 reviews the boundary independently.

## Corrective addendum · Windows transport

MA reported that the earlier long Git SSH argument was truncated before receiver startup. A benign length check passed at 7,600 characters and failed at 9,000 and 13,500 with unexpected EOF and exit 2. The original local suite checked command structure and package integrity but did not reproduce that operating-system transport limit. Preserve the earlier result as local evidence only.

The revised [field_pc.py](../../scripts/deployment/b2_cutover_host/field_pc.py) has SHA-256 024bed61fb69be5a163527dba0a317602324c5736b4da5c8ae01e78837498a02. Its literal bootstrap accepts the existing 13,637 receiver bytes at the beginning of the same binary stream. Both length and the original receiver digest are mandatory before a fixed module import. The loader supplies only that module's exact bytes and provides no filesystem or user-selected program source. Verification and execution commands measure 920 and 921 ASCII characters respectively, each bounded below 2,000. The underlying receiver and original package pins did not change.

The revised local `build/WI-20261213-ATS-074/tests.py` has SHA-256 06b4ec5e533c90c247c1d31860be50823b245a97ea829d4721713dcf48d66167. The same Python command passed 14 of 14 groups in 1.669 seconds, logged in `build/WI-20261213-ATS-074/summary-bootstrap.txt`. Unmodified bootstrap tests rejected empty, truncated and changed bytes with exit 77. The valid receiver reached the Linux-only guard on Windows and stopped with exit 78. A separate isolated Python child used the identical import prelude and the receiver's local staging function on the actual sender wire, verified all 54 fixture entries, and consumed the following marker exactly at the expected stream boundary. The Windows SE checks did not run Git SSH, read real operator data, or reach a VPS. Operational admission remains with MA.
