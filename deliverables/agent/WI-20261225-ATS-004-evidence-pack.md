# Evidence Pack for WI-20261225-ATS-004

## Summary

RE verified original stage ⑰ locally on 2026-12-25 KST. Two restores of a pre-withdrawal snapshot and two separate sales projections passed. Actual B2 closure, retention choices and transfer remain on hold.

## Scope and DoD

- [x] Check member removal, administrative and unrelated account preservation, orders, licenses, likes, counters, catalog links and retained files.
- [x] Restore older synthetic data after withdrawal and after closure. Check startup denial, replay and deleted attachments.
- [x] Check refusal on unresolved orders, altered files and repeated initialization. Dispose of isolated state.

Windows, Python 3.14.3, Java 17.0.12, loopback MySQL 8.0.45 with an OS-assigned port and verified private datadir, local restic 0.19.1. Runs started at 11:38 and 11:40 KST and finished by 11:42. Source was main at `7ab758e3d361ba9380b05c51128b60ada5eca813`. Existing unrelated work included untracked maintenance sources in the local build. No changes to the migration, B2 trial, restore or DDL paths were found. This verifies working-tree code and candidate DDL only. The projection used the [local pricing identity](../../src/salesRelease/java/com/atstudio/atstudio/config/SalesJourney.java#L48) `ats-local-18-20261220`. No deployed artifact was identified or started.

## Reference documents

[Handoff](WI-20261225-ATS-004-handoff.md) under `.claude/config/context-injection-rules.json`, RE, local synthetic integration, tiers 0 and 1.

| Tier | Context | Purpose |
| --- | --- | --- |
| 0 | `docs/standards/{core-principles,development-standards,documentation-standards,glossary}.md` | Approved boundaries, evidence and terminology |
| 1 | `docs/policies/{security-policy,quality-gates}.md` | Isolation and verification |
| 2 | [Current operations](../../docs/current-operations.md), [REQ001](../user/REQ-20261225-ATS-001.md), [WI069](../user/WI-20261223-ATS-069-summary.md), [WI032](../user/WI-20261223-ATS-032-summary.md), [migration scripts](../../scripts/sales_migration) | Roadmap, prior results and candidate |

## Evidence pointers and results

| Exercise | Observation |
| --- | --- |
| [Restore and exclusion replay](../../scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py#L116) | The fresh local repository passed a full data check. Restic restored identical SQL and six file fixtures twice. Restored copies initially contained the old data in isolation. Startup was denied. Stale authority was rejected. After applying the independent withdrawal record, the former trial account lost its license, likes, downloads, private inquiry attachment, private company document and personal playlist cover. Deferred file cleanup blocked startup until resolved. After closure the second restore erased two trial members and a repeated replay erased zero. Both closed copies matched the independent closing record and retained three identical files. |
| [Protected accounts and held orders](../../src/test/java/com/atstudio/atstudio/service/B2TrialErasureMysqlFixture.java#L398) | The administrator, paid user and unrelated user retained all profile fields. The paid license, subscription, track and album likes, two tracks, track tag, album link, shared cover and two media placeholders survived. A trial administrator entry, a substituted table and mixed sales data were rejected. Six ambiguous preparations stayed masked and held during replay. A separate pending confirmation also stayed held. Only explicit synthetic resolution released them. Provider cleanup used a test double. |
| [Initialization and rollback](../../scripts/validation/synthetic-full-restore/rehearse_b2_erasure.py#L241) | Injected failure retained the previous counters and zero claims. One isolated initialization reset both tracks from plays 9 and 3, downloads 1 and 1, to zero each. Track and album likes both became 1 and 0. The rollback copy kept its prior values. All 52 table fingerprints matched after applying the ten additional empty candidate tables. New activity restored the first track's old numbers. Repeat attempts on both copies were refused and the new download survived. This case tests additive DDL on a protected population. |
| [Separate closure and clean projection](../../scripts/sales_migration/check_closure.py#L181) | An unresolved order prevented closure before any ledger mutation. After reverting only this synthetic input, [Java closure](../../scripts/sales_migration/ClosureProjectionTest.java#L44) erased two signup users including one unverified user. Of three source orders, only the administrator's refunded order remained on the closed source. Target orders were zero. The fresh target retained one administrator with retired session, six plans, the recording and both media hashes. Plays and downloads changed from 77 and 88 to zero. Only the admin track like survived. Album likes became zero. Next user ID was 42. Repetition preserved three subsequent plays. |
| [Separate catalog projection](../../scripts/sales_migration/project.py#L225) | On a fresh closed fixture a same-size notice attachment substitution failed before reservation. After restoring the exact fixture bytes, five files matched by name, length and SHA-256 across the transfer. These were the original fixture, derived stream, track and album images and private notice attachment. One album-track-tag join and both admin likes survived. Plays and downloads were zero. The projector checks all 48 excluded destination tables inside the transaction and on readback. |

The additive schema test preserves unrelated paid users. The clean sales projection requires a closed administrator-only source. Neither authorizes discarding actual customers, rights or transactions. Media in the restic test were placeholder bytes. Both projections used two seconds of a pre-existing synthetic WAV identified by the WI013 manifest, plus a local MP3 transcode. All credentials were disposable fixture values. There was no access to providers, operational backups, customer data, download services or external mail.

## Commands and outputs

From the repository root, Python comparison tests passed 6/6 and 4/4. Both separate integration commands below exited 0. They used temporary Gradle output and project caches to preserve historical WI files. The second command substitutes only the local fixture input to FFmpeg. The original media checks, transaction code, Java closures and assertions ran unchanged.

~~~powershell
python -B -m unittest discover -s scripts/validation/synthetic-full-restore -p test_rehearse_b2_erasure.py -v
python -B -m unittest discover -s scripts/validation/synthetic-full-restore -p test_b2_ledger_roundtrip.py -v
~~~

<details>
<summary>Exact PowerShell commands for the isolated executions</summary>

~~~powershell
@'
import os,sys,shutil,tempfile,subprocess,pathlib
sys.path.insert(0,"scripts/validation/synthetic-full-restore")
import rehearse_b2_erasure as a
s=a.sandbox
s.require(os.name=="nt" and s.sha(s.RESTIC)==s.RESTIC_SHA and shutil.disk_usage(a.ROOT).free>2*1024**3,"preflight")
with tempfile.TemporaryDirectory(prefix="wi004-") as base:
    base=pathlib.Path(base).resolve()
    init=base/"isolated.gradle"
    init.write_text("""
allprojects {
    def dest = new File(gradle.startParameter.initScripts.first().parent, '.').canonicalFile
    layout.buildDirectory.set(new File(dest,"gradle"))
    afterEvaluate {
        tasks.register("erasureClasses") {
            dependsOn testClasses
            doLast { new File(dest,"cp.txt").text = sourceSets.test.runtimeClasspath.asPath }
        }
    }
}
""",encoding="ascii")
    run=subprocess.run([a.ROOT/"gradlew.bat","--offline","--no-build-cache","--no-daemon","--project-cache-dir",base/"cache","-I",init,"-Pb2Test=true","--max-workers=2","erasureClasses"],capture_output=True,timeout=240)
    if run.returncode:
        print((run.stdout+run.stderr).decode("utf8","replace")[-2000:])
        sys.exit(1)
    print("PASS offline isolated compile",flush=True)
    path=base/"WI-20261212-ATS-012"
    path.mkdir()
    with tempfile.TemporaryDirectory(prefix="erasure-",dir=path) as active:
        work=pathlib.Path(active).resolve()
        s.require(work.parent==path and work.name.startswith("erasure-"),"isolation")
        a.exercise((base/"cp.txt").read_text("utf8"),work,True)
    s.require(not work.exists(),"fixture disposal")
s.require(not base.exists(),"compile disposal")
print("PASS local fixture, repository, Gradle output disposed")
'@ | python -B -

@'
import pathlib,subprocess,shutil
from unittest.mock import patch
from scripts.sales_migration import check_closure as c, rehearse as r, project as p
fixture=r.ROOT/"build/WI013-audio-native/fixture.wav"
p.need(fixture.resolve()==fixture and p.file_hash(fixture)=="d7b1011a45c84eb0c0d0308cc744289aa277b8b43ff0a4b97d6c59a1254ffa13","fixture")
run=subprocess.run
def source(args,*a,**kw):
    if str(args[0])==str(p.FFMPEG) and "sine=frequency=440:duration=2" in args:
        args=[str(p.FFMPEG),"-nostdin","-v","error","-xerror","-i",fixture,"-t","2","-c:a","pcm_s16le",args[-1]]
    return run(args,*a,**kw)
with patch.object(p,"RELEASE",c.PRICING_ID):
    with r.isolated() as (sql,root,port):
        with patch.object(subprocess,"run",source):
            files=c.seed_open_source(sql,root)
        before=c.preserved_source(sql)
        query=c.preclose(sql,root,files)
        p.need(sql(f"USE {p.SOURCE}; SELECT COUNT(*) FROM payment_orders")=="3","orders")
        sql(f"USE {p.SOURCE}; UPDATE payment_orders SET status='PENDING_PROVIDER_CONFIRMATION' WHERE id=7")
        try:
            c.preclose(sql,root,files)
        except ValueError as e:
            p.need(str(e)=="pre-close reconciliation","preclose reason")
        else: raise AssertionError("pending order accepted")
        p.need((root/"independent.log").read_bytes()==c.HEADER and not (root/"reserved").exists(),"premature launch")
        print("PASS pending order rejected with unchanged authority",flush=True)
        sql(f"USE {p.SOURCE}; UPDATE payment_orders SET status='DONE' WHERE id=7")
        p.need(c.preserved_source(sql)==before,"protected rows")
        head=c.close(sql,root,port,files)
        print("PASS Java closure",flush=True)
        c.project_closed(sql,root,files,head,before)
        p.need(sql(f"USE {p.TARGET}; SELECT COUNT(*) FROM payment_orders")=="0","orders retained")
    p.need(not root.exists(),"disposal")
    print("PASS closure disposal",flush=True)
    with r.isolated() as (sql,root,port):
        with patch.object(subprocess,"run",source):
            proof=r.setup(sql,root,"non-login")
        src=root/"source"
        album=src/"public/albums/thumbnails/album.jpg"
        album.parent.mkdir(parents=True)
        shutil.copyfile(src/"public/tracks/thumbnail/demo.jpg",album)
        sql(f"USE {p.SOURCE}; UPDATE albums SET thumbnail='albums/thumbnails/album.jpg' WHERE id=1")
        proof.update(source=p.contents(sql,p.SOURCE,p.inventory(sql,p.SOURCE)),files=p.manifest(sql,src))
        keys=["tags","track_tags","album_tracks","notices","notice_attachments"]
        expected=p.contents(sql,p.SOURCE,keys)
        p.need(len(proof["files"])==5,"file count")
        note=src/"private/notices/attachments/a.txt"
        saved=note.read_bytes()
        note.write_bytes(b"wrong")
        try: p.transfer(sql,root,proof)
        except ValueError as e: p.need(str(e)=="file drift","reason")
        else: raise AssertionError("same size attachment substitution accepted")
        p.need(not (root/"reserved").exists(),"premature reservation")
        note.write_bytes(saved)
        launch=p.transfer(sql,root,proof)
        p.verify_launch(sql,root,launch)
        p.need(p.contents(sql,p.TARGET,keys)==expected and p.manifest(sql,root,p.TARGET)==proof["files"],"catalog")
        p.need(sql(f"USE {p.TARGET}; SELECT play_count,download_count,like_count FROM tracks")=="0\t0\t1","counters")
        p.need(sql(f"USE {p.TARGET}; SELECT like_count FROM albums")=="1","likes")
        p.need(sql(f"USE {p.TARGET}; SELECT COUNT(*) FROM albums a JOIN album_tracks x ON x.album_id=a.id JOIN tracks t ON t.id=x.track_id JOIN track_tags y ON y.track_id=t.id JOIN tags z ON z.id=y.tag_id")=="1","links")
        print("PASS same-size notice substitution rejected, five files preserved, one album-track-tag chain, counters 0/0, admin likes 1/1",flush=True)
    p.need(not root.exists(),"disposal")
    print("PASS catalog disposal",flush=True)
'@ | python -B -
~~~

</details>

| Input | SHA-256 |
| --- | --- |
| schema.sql | 582e467cb43f5bdc356eb7d4709facf6d5e81f2f6b1051a3aef97dcd71705eca |
| sales-order-evidence.sql | dcedad69265bc2712054dabb69d2ff990944300f03436c14003d3da7ffb5a9d4 |
| sales-license-evidence.sql | 2edda3a41dd79f7c7e0bdf4c9d1db7ffa0c59f033894cd5a83cf6c01d74aca0f |
| sales-refund.sql | fc2b177d8216737dc995015121c11053a690f98578a7d14fc183c3f76779d385 |
| restic | b0dd1fd21eea5d8fe1325f55f7118213c21f36de8a261e04c0624a5ab9fd7830 |

## Risks, rollback and follow-up

- Same host and test authority. No external transaction reconciliation, separate-host recovery, operational attachment delivery, access test through a live endpoint, actual erasure or client approval. A stale snapshot must remain isolated until the current independent exclusion record and cleanup are verified.
- All generated database roots, local repository, media copies and temporary build directories were disposed and their removal asserted. The only persistent WI change is this evidence file. No runtime rollback applies.
- Submit to WI006. [Before real closure](../../deploy/single-vps/runbooks/sales-readiness.md#L29), obtain client decisions on notice, timing, refunds, retention and deletion, reconcile transactions, rights, exclusions and media against the approved frozen inventory, and authorize the actual transfer separately.
