# WI007 sealed synthetic files

Use trusted [evidence pins](../../../../deliverables/agent/WI-20261213-ATS-007-evidence-pack.md). Keep the ignored build/WI-20261213-ATS-007/synthetic.zip paired with this exact seal. The ZIP has no encryption or signature. Its independent digest and member pins identify one synthetic dataset. Never accept replacement hashes from untrusted inputs.

## Windows checks

From the project root with the recorded Python and WI002 historical restic binary, run against the existing ZIP.

    $dir = 'scripts/deployment/backup/b2_field_payload'
    python -I -B -S "$dir/test_payload.py" -v
    python -I -B -S "$dir/replay.py"

The tests mock the lab subprocesses. Replay uses real Windows restic with a fresh temporary repository and substitutes fixed Windows paths and a pinned binary for the Linux identity and mount gate. Neither imports SQL. Temporary directories stay inside the WI007 output until disposal.

The original build.py requires an absent output directory, pinned WI020 JAR, WI023 fixture, WI047/03 ZIP, MySQL 8, ffmpeg and Windows restic. It synthesizes media, creates one loopback DB, validates the dump, archives nine explicit names, reads back the archive, performs an encrypted restic round trip, decodes restored public media and imports the restored dump into a second disposable database. Database times vary. A new build requires separate custody, review and new pins. Preserve prior evidence.

## Lab contract

WI008 owns dry-run integration. Require independent verification of separate root, read-only inputs and tools, private network, no IP, empty capabilities, resource ceilings, phase checks and cleanup custody. A fresh 2 GiB ext4 scratch volume must provide /work, /tmp and /var/tmp with exact roots and flags in roundtrip.py. Validate the interpreter and both scripts externally before invocation. Inner checks cannot prove host or runtime isolation.

The Linux checker treats SQL, JAR and worker ZIP as files. Only pinned restic is launched on local synthetic inputs. It requires a new repository, one full snapshot ID, successful verified restore and exact source, destination and archive checks. Each call has at most 60 seconds within a combined 150-second subprocess window. The host must separately cap the whole unit and output. Require exit 0 with SYNTHETIC_FILES_VERIFIED_9 and clean external evidence. HOLD, missing output or external failure prevents acceptance. Scratch files, including an ephemeral repository key, stay in private lab custody for the host to reconcile and dispose of. Never export the scratch tree. No deployment, scheduling, live database, mail, cloud or production restore is implemented here.
