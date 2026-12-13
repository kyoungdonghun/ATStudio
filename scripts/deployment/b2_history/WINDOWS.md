# WI062 independent operator contract

The [complete runnable synthetic example](test_witness_windows.py) uses temporary Windows folders, locally generated test keys, a mock S3 object API, synthetic ledger events and a separate Python restart. Run `python -I -S -B scripts/deployment/b2_history/test_witness_windows.py` on Windows with Python 3.14 and JDK 17. It imports the fake object client from test_history.py. No JAR, cloud credentials or network are needed for this example. Never install fixtures or use a synthetic fence callback on a live target.

Use the [WI059 operating order](README.md) with these substitutions. The Windows session replaces the plain IndependentJournal. The VPS derives the AES key from a protected, established high-entropy secret, using a new cryptographic domain for this history. The source secret stays on the VPS. The PC stores only the encrypted signing material and encrypted recovery checksums. No database dump, raw ledger, repository URI, member data, storage access keys or restic password belong in the PC records.

## Windows side

Pin the runtime, helper scripts, PowerShell ACL helper and existing DPAPI implementation in scripts/validation/vps-selling-web/operator.py. Compile only WitnessKey.java and HistoryCrypto.java with `javac --release 17 -d <private classes directory>` and the two source paths. Never run the key class manually or redirect raw output to a terminal or file. Use Windows PowerShell 5.1 with the existing script execution policy and a local NTFS parent under the authorized user. The directory for the signing key must be new. Use a **separate** protected directory for reference records. The caller must establish the trusted latest reference independently. Never select it by the last file visible in a restored directory.

In the following excerpts, `w` is witness_windows and `h` is history. Absolute paths are pathlib.Path objects supplied by the authorized operator. `repository` is the independently verified B1 root URI. The initial digest and pilot head come from the verified committed WI058 admission. `expiry` is an approved Unix timestamp. Do not print or dispatch any variables.

```python
public_der, enrollment = w.initialize(new_root, java, classes)
policy = h.Policy(repository, initial_sha256, pilot_head, public_der, expiry)
enrollment_reference = w.protect_reference(policy, enrollment)
```

The enrollment anchor is `(-1, key_ciphertext_sha256)`. Subsequent anchors are pairs of the epoch number and the encrypted state digest. Persist each reference with exclusive creation, file flush, fsync, verified ACL and authenticated readback before proceeding. A reference includes the public key, first ledger digest, first head, deadline, policy domain and anchor. Verify it using `w.load_reference(reference_bytes, repository)`. Record only a new encrypted reference, never the tuple or an unencrypted receipt. A missing reference, partial write or ambiguous outcome calls for a hold. Do not regenerate an enrollment, discard a consumed step or fall back to an older epoch.

```python
policy, anchor = w.load_reference(current_reference, repository)
with w.session(root, java, classes, policy, anchor) as pc:
    next_anchor = pc.fence(authenticated_vps_callback)
    next_reference = w.protect_reference(policy, next_anchor)
    # Persist, re-read and verify next_reference before permitting any release.
    state, domain, point = pc.current()
    # While still fenced, the authenticated restore client may send a challenge.
    signature = pc.respond(challenge)
```

The first fence is epoch 0 and can only certify the initial seal. For a later fence, the ongoing state must be OPEN. A real authorized connection must carry the 64-character random nonce and the prior checkpoint to the verified surviving source. It returns exactly the bytes produced below under one uninterrupted fence. Reconstruct the prior checkpoint with `h.Checkpoint(tuple(objects), ledger_sha256, head)` or use None on initial admission. Validate its authoritative source and current identity. Never accept an unauthenticated callback, an echo from an old backup, or a claimed stop without checking it. The nonce protects against unchanged old replies. The transport and actual fence are operator responsibilities.

```python
policy, anchor = w.load_reference(current_fenced_reference, repository)
with w.session(root, java, classes, policy, anchor) as pc:
    open_anchor = pc.open_before_exposure()
    open_reference = w.protect_reference(policy, open_anchor)
    # Independently persist and verify the OPEN reference before writers start.
```

An OPEN state has an odd epoch and never signs. No PC uptime is needed to remain OPEN. A successful signature is exactly 64 binary bytes in response to one fresh challenge. Keep the PC session and the independent exclusion of writers throughout recovery and disposition. Check the final state before any release. The journal accepts the initial seal and 31 complete OPEN and FENCED cycles. Epoch 62 is the last permitted state and another OPEN requires a reviewed migration.

## Source and isolated recovery side

Use a pinned Linux runtime with the existing backup dependencies. Compile only HistoryCrypto.java. The WI059 code, runtime modules and classes must match the reviewed identities. Use a current policy with identical fields and signer public DER. Keep the original high-entropy restic secret independently recoverable within its approved existing custody. An unavailable or rotated source requires explicit reconciliation. No fallback to a newly generated password.

```python
crypto = functools.partial(h.jce, java, classes)
key = derive.ledger_key(config, policy)
mirror = h.Mirror(policy, key, crypto, iwinv.connect(policy, config))
point = mirror.publish(read_fenced, prior, protected_claims)
reply = derive.fence_proof(nonce, mirror, point, live_read, confirm_fence, prior)
```

Each publication covers one entry. When catching up, follow the prefix and pending-claim procedures in README.md. Use the last independently fenced prior for the final proof and the latest complete live ledger for live_read. The public inputs to the proof callback are the nonce and prior checkpoint. Its output is canonical JSON bytes containing nonce, FENCED, policy domain, ordered encrypted object hashes, full ledger SHA-256 and terminal head. This contains no raw events. Only the authenticated source may supply that reply.

```python
raw, trusted_head = mirror.recover(point, authenticated_challenge_callback,
                                   required_until, read_fenced=live_read)
```

For a clean final fence followed by source loss only, an independently verified surviving reference, signing key, encryption source, approved recovery host and original artifacts are required. The optional live read can then be omitted. An OPEN source loss, lost PC, unknown current anchor, missing independent source secret or simultaneous rollback of both journal and reference precludes automatic restoration. WI044 still acknowledges local withdrawals independently. The program cannot guarantee a recoverable withdrawal history during an unexpected outage.
