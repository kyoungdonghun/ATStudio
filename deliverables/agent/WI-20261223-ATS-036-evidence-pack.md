---
version: 1.0
last_updated: 2026-12-23
project: ATS
owner: qa
category: evidence-pack
status: confirmed
dependencies:
  - path: WI-20261223-ATS-036-handoff.md
    reason: Clean checkout verification scope
  - path: ../user/REQ-20261223-ATS-004.md
    reason: Selective recovery approval
---

# Evidence Pack for WI-20261223-ATS-036

## Summary and acceptance

On 2026-12-23 KST, QA verified the selected runtime sources in an isolated
Windows 11 checkout. See the [summary](../user/WI-20261223-ATS-036-summary.md).

- [x] Rebuild ordinary and B2 TEST archives and compile Java tests offline.
- [x] Compare all 13 backup dependencies to the tracked bytes and expected hashes.
- [x] Compile operator mail sources and exercise synthetic backup, host and validation checks.
- [x] Separate the MA frontend receipt, local build evidence and operational exclusions.

## Reference documents

The [handoff](WI-20261223-ATS-036-handoff.md) applies
`.claude/config/context-injection-rules.json` for QA testing, required tier 0.

| Tier | Inputs | Use |
|---|---|---|
| 0 | `docs/standards/core-principles.md`, `development-standards.md`, `documentation-standards.md`, `glossary.md` | Scope, build and evidence rules |
| 1 | `docs/policies/security-policy.md`, `docs/policies/quality-gates.md`, `docs/architecture/system-design.md` | Protected inputs, delegation and limits |
| 2 | [Current entry](../../docs/index.md#current-decision-entry), [checkpoint](../../docs/registry/git-checkpoint-20261117.md), [prior acceptance](../user/WI-20261223-ATS-032-summary.md), [request](../user/REQ-20261223-ATS-004.md), [reconstruction](../../scripts/reconstruction/README.md) | Source recovery boundaries |
| 2 | [WI033](WI-20261223-ATS-033-evidence-pack.md), [WI034](WI-20261223-ATS-034-evidence-pack.md), [WI035 scope](WI-20261223-ATS-035-handoff.md) | Candidate inputs, offline commands and separate documentation review |

React-specific guidance was conditional. QA changed no frontend sources.
Only this evidence pack and its summary were added by QA in the primary repository.

## Checkout and attribution

The MA supplied a temporary Git checkout at commit
`71c3a3d3fd7e1e477b7ef99deeed0c42dccd3ef7`, tree
`999357fe4c8626325875a66c79f1c9e139b3bcd6`, parent
`30fc8957da2533c6a9b759e7342f92ea89b1ac6c`. QA checked
`git rev-parse HEAD "HEAD^{tree}" HEAD^`, `git diff --name-status 30fc895 HEAD`
and `git --no-optional-locks status --porcelain`. Status was clean before and
after QA. The checkout used local tool caches and generated ignored outputs.
The temporary commit is a local test identifier. It may be unavailable in a
published clone. Compare these objects with `git ls-tree HEAD -- <path>`.

| Path | Tested object |
|---|---|
| `.gitattributes` | `9640b12f1efb7502c95f74d6370c1cd1d2d4435c` |
| `.gitignore` | `b7e21cf3775192a64f7665aa4a5022ae4325cdc1` |
| `build.gradle` | `f0699ea7a219a3a0846447399c8706dd62dc6a67` |
| `src` | `74905372b6552a1a837ccf4472724ed7043d8e8e` |
| `frontend` | `2642f64bbe6ebb0a898f0776b1e80e291f71b1a0` |
| `deploy/single-vps/operator-mail` | `16e87944845a502f8ad2609f9ab09e97f3930db1` |
| `deploy/single-vps/runbooks/host-hardening-public.md` | `0dcae0e31de6ff7a0254568f739d7699beefe714` |
| `scripts/deployment/b2_evening_live` | `76939f33537563e7ddd6a3b747db0bbcd2811ac0` |
| `scripts/deployment/host-hardening` | `49e060cf0c59c73b852fb8602fd3333d11fc1750` |
| `scripts/validation` | `b02d33a79b5e56e687392115ddc498ae38621a68` |

The 39 changed files comprise 16 REQ-002 and WI019–023 records, two
Git rules files, six operator mail files, the public host guide, seven dated
continuation files, the host test, the monitor and five validation files.
Later documentation and final publication remain separate MA checks.

The MA reported that the initial temporary commit lacked a Git identity.
The MA used a per-command placeholder identity in the QA clone only.
The MA ran `npm ci --offline --ignore-scripts` and `npm run build` in
`frontend`. The first build exited 0, but displaying a check mark caused a
console encoding error. The UTF-8 rerun exited 0. QA confirmed
`frontend/dist/index.html` existed and `git diff --exit-code 30fc895 HEAD -- frontend`
returned 0. No frontend runtime trial was performed.

## Commands and outputs

From the checkout root, use a cached Gradle 9.3.0 distribution and dependencies,
JDK 17.0.12, Python 3.14.3 and Node 24.14.0. The optional home JDK directory
was absent. The wrapper confirmed Java 17 from the installed system JDK.

```powershell
.\gradlew.bat --offline --no-daemon --max-workers=2 -Pb2Test=true compileJava compileTestJava bootJar -x test
.\gradlew.bat --offline --no-daemon --max-workers=2 compileJava compileTestJava bootJar -x test
```

Both builds exited 0. The B2 run executed five tasks in 51 seconds.
The ordinary run executed the archive task in 11 seconds with four tasks
up to date. Test compilation reported deprecated API use in
`AppConfigMultipartBoundaryTest.java` and unchecked operations. No JUnit,
coverage or sales release build was run.

| Output in `build/libs` | Bytes | SHA-256 |
|---|---:|---|
| `ATStudio-0.0.1-SNAPSHOT-b2-test.jar` | 70,671,772 | `651e6003d6f5d05cdf399a2e0d32e3880dcb1e1542fb01c78aa237531c6e8600` |
| `ATStudio-0.0.1-SNAPSHOT.jar` | 70,671,569 | `c8fb4984bdbcd6969ba7363098bc460cab94b7c6f1fe7b71c329293cee04414c` |

QA inspected ZIP entry names with Python `zipfile.ZipFile.namelist()`.
Only B2 contained `BOOT-INF/classes/atstudio-b2-test`, once. B2 also
contained one each of `B2TestRelease.class` and `OperationalMailSender.class`
at their expected package paths. Neither archive contained a
`BOOT-INF/classes/atstudio-sales-*` marker, `/FixedTrack221*` entry or
`/OperationalMailSubmit.class`. The one-off maintenance sources were absent
from this checkout. This run did not inject them to challenge the build guard.

## Tests

```powershell
python -I -S -B scripts/deployment/b2_evening_live/test_continue_server.py
python -I -S -B scripts/deployment/b2_evening_live/test_continue_pc.py
python -I -S -B scripts/deployment/b2_evening_live/test_continue_route.py
python -I -S -B -m unittest discover -s scripts/deployment/host-hardening -p "test_*.py"
node scripts/validation/feature-trial/local-mixed-audio-controls.cjs
python -I -B scripts/validation/vps-selling-web/test_operator.py
python -B -m unittest discover -s scripts/validation -p test_sales_load.py
```

All 75 Python cases passed. The server, PC and route contributed 9, 8 and
13 cases, the host suite 30 including the six candidate checks, the operator
6 and the sales suite 9. The separate audio controls check passed. The
operator readiness and remote start messages came from mocks. See the
[offline guide](../../scripts/validation/offline-rehearsals.md).

The following input to `python -I -S -B -` passed for all 13 paths.
`git ls-files --eol scripts/validation/backup-admin-monitor/monitor.py`
reported mixed endings on both sides with `-text`.

```python
import hashlib, pathlib, subprocess, sys
root = pathlib.Path.cwd()
sys.path.insert(0, str(root / "scripts/deployment/b2_evening_live"))
from continue_pc import m
pins = m.PINS | m.ALERT_PINS
assert len(pins) == 13
for path, pin in pins.items():
    blob = subprocess.check_output(["git", "show", "HEAD:" + path.relative_to(root).as_posix()])
    assert path.read_bytes() == blob and hashlib.sha256(blob).hexdigest() == pin
```

### Operator mail and syntax checks

```powershell
javac --release 17 -encoding UTF-8 -proc:none -d build/qa36-mail scripts/validation/feature-trial/SalesMailSubmit.java scripts/validation/feature-trial/SensTrialSubmit.java deploy/single-vps/operator-mail/OperationalMailSubmit.java
& 'C:/Program Files/Git/bin/bash.exe' --noprofile --norc -n deploy/single-vps/operator-mail/control.sh
node --check scripts/validation/feature-trial/local-mixed-audio.cjs
```

Three Java classes compiled. Bash was absent from PATH, so QA used Git's
installed Bash directly. Both syntax checks passed. PowerShell
`Parser.ParseFile` accepted `continue_pc.ps1`. Python `compile` accepted
the bytes of both operator mail modules, the restricted mail relay, the
VPS selling web operator and the mixed load target. All six operator mail
files were tracked with LF. No private mail bundle was assembled.

## Risks, rollback and follow-up

QA did not access a database, live configuration, provider, host or scheduler.
The checks establish source recovery only. No mail delivery, backup result,
restore, service launch, real load, payment or download was exercised.
The pilot and original download restrictions remain unchanged.
The MA should compare the final selection with the tested objects and
repeat affected checks for changed inputs. To withdraw a failed candidate,
keep the original working files and omit the candidate from publication.
Preserve the monitor and its Git rule together. No live rollback is required.
