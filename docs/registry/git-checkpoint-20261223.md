---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: MA-DOCOPS
category: registry
status: confirmed
dependencies:
  - path: git-checkpoint-20261117.md
    reason: Prior phase-one preservation scope
  - path: ../../deliverables/user/REQ-20261223-ATS-004.md
    reason: Selected source and documentation review
---

# Operations source and historical references — 2026-12-23

## What a checkout provides

| Task | Start here | Verification boundary |
| --- | --- | --- |
| Rebuild the application | [Development recovery](../../scripts/reconstruction/README.md) | Supply authorized private configuration and data separately. The source history cannot restore a database or media. |
| Review the December 23 backup | [Reservation](../../deliverables/user/WI-20261223-ATS-023-summary.md) and [field record](../../deliverables/agent/WI-20261223-ATS-023-evidence-pack.md) | The MA checked the VPS and Windows PC at 16:50–16:56 KST. One run was scheduled for 23:00 KST. A signed receipt and storage comparison are required to establish the outcome. Restore requires a separate test. |
| Inspect the dated backup changes | [Server](../../deliverables/agent/WI-20261223-ATS-019-evidence-pack.md), [PC](../../deliverables/agent/WI-20261223-ATS-020-evidence-pack.md), [route](../../deliverables/agent/WI-20261223-ATS-021-evidence-pack.md) and [independent review](../../deliverables/agent/WI-20261223-ATS-022-evidence-pack.md) | The component tests used simulated state. The scripts are date-bound. Do not replay an uncertain submission or reuse a consumed claim. |
| Review operator mail | [Relay source](../../deploy/single-vps/operator-mail/operator_mail.py) and [mail review](../../deliverables/agent/WI-20261222-ATS-011-evidence-pack.md) | A local test cannot establish external acceptance or inbox delivery. Actual contact details, enrollment and credentials stay private. |
| Review host and validation tools | [Host preparation](../../deploy/single-vps/runbooks/host-hardening-public.md) and [offline rehearsals](../../scripts/validation/offline-rehearsals.md) | Read each tool's environment and version limits before use. Historical procedures do not authorize host changes. |
| Check the sales boundary | [Local results](../../deliverables/user/WI-20261223-ATS-032-summary.md) and [readiness runbook](../../deploy/single-vps/runbooks/sales-readiness.md) | The 37 held operations remain restricted in the two tested sales modes. The pilot, original-file block and LIVE payment restrictions remain in place. |

## Reading the historical references

These sections summarize earlier records using the work IDs and dates of the
original observations. A link marked **summary** identifies a locally retained
document or artifact. It does not deliver that original or establish current
runtime health. Historic command, hash and page references in the referring
text describe the original. Client copies, screenshots, raw receipts, private
inputs and generated packages stay under local custody.

To inspect a referring document before the link repairs, run
`git show 30fc895:<repository-relative-path>` in a checkout with that commit.
For a byte comparison use the original Git blob, without shell text conversion.
The October 26 allowlist describes that release's files. Its hash values and the
[reconstruction register](development-history-recovery-20260909.md) remain unchanged.
The source commit does not contain the omitted private targets.

## Decision entries and template checks

On September 29, WI001 aligned seven entry documents and WI002 independently
reviewed them. On October 3, WI003 owned the offline template checks, WI004
confirmed both review findings were resolved and WI005 independently passed
30 regression cases. The [scope and outcome](../../deliverables/user/REQ-20261003-ATS-001.md)
cover local templates only.

## Server and console guides

October 3 WI007 produced a one-page cost and signup brief. October 10 WI001
covered console navigation and owner-only identity and card steps. Both PDFs
and the guide index are local. The examples describe the options considered at
the time and provide no current quote or purchase authority.

### Domain purchase guide 2026-10-10

WI002 covered two pages of domain instructions. The handoff, PDF, source
index, command notes, both rendered pages and validation receipt remain local.
The [review summary](../../deliverables/user/WI-20261010-ATS-002-summary.md)
records the visual checks. No purchase was performed.

## October 10 sizing and recovery

WI005 reviewed security and recovery. WI007 integrated the
[pre-purchase audit](../../deliverables/user/WI-20261010-ATS-007-summary.md).
Its P8 pricing inputs are dated planning assumptions. WI009 proposed private
encrypted off-host backups and WI010 integrated the
[recovery plan](../../deploy/single-vps/runbooks/restic-backup-plan.md).
Neither the audit nor the design measured production capacity or recovery time.

## October 10 deployment preparation

WI012 prepared local resource limits. WI014 reviewed the implementation and
WI015 integrated the documentation. WI020 reviewed the corrected host package
locally. WI025 prepared a one-use database bootstrap and WI027 reviewed that
specific version. Consult the [subsequent execution record](../../deliverables/agent/WI-20261010-ATS-028-evidence-pack.md)
for the distinction between preparation, review and observed execution.

## October 11 startup checks

WI023 reviewed a read-only inspector. REQ003 and WI024 scoped first startup.
WI026 corrected the log directory and WI027 conditionally reviewed the retry.
The [WI028 result](../../deliverables/user/WI-20261011-ATS-028-summary.md)
separates startup from unresolved cleanup. WI032 later prepared a diagnostic
candidate with 88 passing mock cases. These records confer no new permission.

## WI066 isolated launcher

The [launcher history](../../deliverables/user/WI-20261011-ATS-066-summary.md)
keeps the original outcomes and distinguishes process cleanup from SQL shutdown.

### Current checkpoint attempt 4 host rejection

The local MySQL connection failed with host rejection. Zero of six transaction
cases ran. The proposed loopback-only bootstrap had yet to run at this checkpoint.

### Historical checkpoint attempt 2 HOLD

Java started but the old harness did not preserve the exact failure. No cases ran.

### Historical checkpoint attempt 1 HOLD

The launcher detected different monitor and server process IDs and stopped before JDBC.

### Exact next executable gate

Each new attempt required review of its exact inputs and a fresh single-use
authorization. The old command and authorization cannot be reused.

## WI071 listener review

The [security review](../../deliverables/user/WI-20261011-ATS-071-summary.md)
attributes local tests to the reviewer and host observations to the MA.

### Listener padding continuation 2026-10-18

The v3 repair addressed trailing display spaces. The MA later reported a
listener-only pass. The earlier rejection remains part of the record.

### Final v2 operator review 2026-10-18

The reviewed tools covered preservation, staging and a read-only listener check.
Further execution still depended on independent recovery and readiness checks.

### Listener v2 continuation 2026-10-17

The corrected runtime passed 214 local tests. Operator review was separate.

### Exact private producer review 2026-10-17

Review covered one fixed producer version. Its private inputs remain excluded.

### Exact PC delivery review 2026-10-17

PC staging review covered only the public portion of the delivery.

### Targeted MySQL login file review 2026-10-17

Two mock checks covered the child environment. They did not inspect credentials
or prove behavior on the target.

## October 24 to 30 operations

On October 24, WI006 reviewed local audio preparation, WI012 checked backup
preparation and WI015 covered read-only inspection. WI018 reconciled the MA
and human observations, including the failed first capture, later isolated
verification and separate audio retry. The [stage-one record](../../deliverables/agent/WI-20261024-ATS-019-evidence-pack.md)
retains the limits. October 25 WI009 checked the signup PDF visually and the
editable form structurally. Word page rendering remained unverified.

October 26 WI001 reviewed operating readiness against the earlier snapshot.
October 30 WI007 concerned a bounded restore and WI013 reviewed scheduling.
The [later review](../../deliverables/agent/WI-20261121-ATS-001-evidence-pack.md)
distinguishes that historical snapshot from current recovery and pilot readiness.

## Listening and taxonomy

November 5 WI002 used `f0c73d4` as the comparison base for the listening
frontend. The original candidate also included local work. November 7 WI019
covered the [listening deployment](git-checkpoint-20261107.md).
November 17 REQ002, WI006 and WI009 covered the
[taxonomy display](taxonomy-display-checkpoint-20261117.md). The design
reference alone does not establish a text search form in the restricted header.

## Stage B rollout 2026-11-21

The November 21 update to November 4 REQ002 separated an invitation-only B1
pilot from later B2 work. The [B1 scope](../../deliverables/user/WI-20261121-ATS-002-summary.md)
covered timed grants and individual records. The December 13 block below
supersedes earlier original-file availability.

## December 6 and 7 recovery inputs

December 6 WI006 bound an earlier release and recorded 422 files totalling
10,274,444,308 bytes. December 7 WI001 covered the reader procedure and WI005
supplied the earlier Ubuntu lab reference. The [December 12 calculation](../../deliverables/agent/WI-20261212-ATS-034-evidence-pack.md)
used that file inventory for estimation. Prior guest disks and private evidence
are excluded.

## B2 proposal and previews

December 12 WI004 distinguished existing work from additional acceptance items.
The Markdown and Word proposals, capture index and two home screenshots remain
local. December 13 WI025 reviewed an offline gallery of six synthetic home,
search and detail views. The [gallery review](../../deliverables/agent/WI-20261213-ATS-025-evidence-pack.md)
used desktop and emulated mobile views. The HTML and images are excluded.

## December 13 B2 restrictions

WI111 covered the B2 application. WI121 recorded one observed password-reset
receipt. REQ019 and WI130 subsequently blocked original and repeat downloads
while retaining playback. The [later assessment](../../deliverables/user/WI-20261219-ATS-020-summary.md)
keeps commercial decisions and external delivery separate.

## December 19 backup history

REQ001 and WI001 retained December 19 as the last date of the initial schedule.
December 13–15 and 19 were verified. December 16–18 stopped before transfer.
The MA corrected the access setting on the 19th. No December 20–22 runs were
added. The [December 23 reservation](../../deliverables/user/REQ-20261223-ATS-002.md)
covered one additional date only.

## December 19 cleanup

WI004 recorded removal of test track 221 and two files while retaining 211
other tracks and 423 files. Earlier recovery points may still include the test
asset. This historical record authorizes no further deletion.

## December 19 B2 request tests

WI007 observed one HTTP 429 among ten parallel requests from one address.
WI008 recorded 720 successful requests over 30 minutes. WI009 recorded 228
requests over two networks. These [bounded observations](../../deliverables/agent/WI-20261220-ATS-103-evidence-pack.md)
do not establish sustainable sales capacity.
