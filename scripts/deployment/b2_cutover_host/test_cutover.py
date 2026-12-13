"""WI070, local synthetic service model and private temporary files. No field invocation."""
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import os
import stat
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/"b2_initial_db"
sys.path[:0] = [str(HERE),str(HERE.parent/"b2_data_transition"),str(BASE),str(BASE/"operator")]
import cutover as c
import services_test as fixture
import field_service

d,s,entry = c.d,c.s,c.entry
BUILD = HERE.parents[2]/"build"
DIGEST = "a"*64
EVENT = b"PILOT:"+b"b"*64
HEAD = c.sha(b"0"*64+b":"+EVENT)
SEALED = entry.FRESH+EVENT+b" "+HEAD.encode()+b"\n"
BODY = b"fixture\0audio"
MEMBERS = {"/srv/atstudio/public/a.mp3":dict(uid=999,gid=988,mode=0o600,size=len(BODY),
           sha256=c.sha(BODY),type="file")}
NEED = d.guard.Hold


class Unit(unittest.TestCase):
    def test_before_approval(self):
        with self.assertRaisesRegex(NEED,"APPROVAL"):
            c.run(approval=None,cfg=None,source_uuid=None,auth=None,private=None,helper=None,ddl=None,
                  migrations=None,roster=None,publish=None,authority=None,resume_ok=None,members=None)

    def test_paths(self):
        for name in ("/tmp/foreign","/srv/atstudio/public/../secret","/srv/atstudio/private/.continuity-owner"):
            with self.assertRaises(NEED):
                c._media({name:next(iter(MEMBERS.values()))})

    def test_space(self):
        media = {"public/music":(11040000000,DIGEST)}
        with patch.object(c,"Path",return_value=SimpleNamespace(stat=lambda:SimpleNamespace(st_dev=1))):
            with patch.object(c.shutil,"disk_usage",return_value=SimpleNamespace(free=62*c.GIB)):
                with self.assertRaisesRegex(NEED,"DISK"):
                    c._space(media)
            with patch.object(c.shutil,"disk_usage",return_value=SimpleNamespace(free=75*c.GIB)):
                c._space(media)

    def test_copy(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        src = root/"original"
        src.write_bytes(BODY)
        src.chmod(0o400)
        self.addCleanup(src.chmod,0o600)
        for k in ("O_NOFOLLOW","O_NONBLOCK"):
            self.enterContext(patch.object(os,k,getattr(os,k,0),create=True))
        for k in ("fchmod","fchown"):
            self.enterContext(patch.object(os,k,create=True))
        self.enterContext(patch.object(d,"_sync"))
        c._copy(src,root/"copy",len(BODY),c.sha(BODY),lambda:True)
        self.assertEqual((root/"copy").read_bytes(),BODY)
        self.assertFalse(src.samefile(root/"copy"))
        with self.assertRaisesRegex(NEED,"REPLAY_DRIFT"):
            c._copy(src,root/"changed",len(BODY),DIGEST,lambda:True)
        with self.assertRaisesRegex(NEED,"FENCE"):
            c._copy(src,root/"fence",len(BODY),c.sha(BODY),lambda:False)

    def test_isolated_binding(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        received = folder/"readback"
        src = received/"media/private"
        pub = received/"media/public"
        for part in (src,pub,received/"authority"):
            part.mkdir(parents=True)
        marker = b"owned\n"
        original = src/".continuity-owner"
        original.write_bytes(marker)
        before = d._id(original)
        (pub/"a.mp3").write_bytes(BODY)
        (received/"authority/exclusions.v1").write_bytes(SEALED)
        dest = folder/"temporary"
        dest.mkdir()
        paths = tuple(dest/name for name in ("ledger","public","private","claims","scratch"))
        for item in paths[1:]:
            item.mkdir()
        for k in ("O_NOFOLLOW","O_NONBLOCK"):
            self.enterContext(patch.object(os,k,getattr(os,k,0),create=True))
        self.enterContext(patch.object(os,"listxattr",return_value=[],create=True))
        self.enterContext(patch.object(entry,"_root",lambda p:None))
        self.enterContext(patch.object(entry,"_owned",lambda info,_:(info.st_dev,info.st_ino)))
        self.enterContext(patch.object(entry,"_paths",return_value=paths))
        self.enterContext(patch.object(entry,"_identities",return_value=None))
        # Model Linux owner attributes only, exercise real on-disk reads and detached roots.
        lstat = Path.lstat
        def info(p):
            result = lstat(p)
            if p!=original:
                return result
            return os.stat_result((stat.S_IFREG|0o600,result.st_ino,result.st_dev,result.st_nlink,0,0,
                                   result.st_size,result.st_atime,result.st_mtime,result.st_ctime))
        self.enterContext(patch.object(Path,"lstat",info))
        self.enterContext(patch.object(c,"_copy",lambda a,b,*rest:b.write_bytes(a.read_bytes())))
        confirm = c._isolate(received,c._media(MEMBERS),marker,SEALED,lambda:True)
        self.assertEqual((paths[1]/"a.mp3").read_bytes(),BODY)
        self.assertEqual((before,marker,[]),(d._id(original),original.read_bytes(),list(paths[2].iterdir())))
        self.assertTrue(confirm())
        with self.assertRaisesRegex(NEED,"REPLAY_MARKER"):
            c._binding_guard(src,paths[2],b"wrong\n",lambda:True)
        with patch.object(os,"listxattr",return_value=["system.posix_acl_access"]):
            with self.assertRaisesRegex(NEED,"REPLAY_MARKER"):
                confirm()
        extra = src/"unexpected"
        extra.touch()
        with self.assertRaisesRegex(NEED,"REPLAY_PRIVATE"):
            confirm()
        extra.unlink()
        unwanted = paths[2]/original.name
        unwanted.write_bytes(marker)
        with self.assertRaisesRegex(NEED,"REPLAY_PRIVATE"):
            confirm()
        unwanted.unlink()
        original.write_bytes(b"other\n")
        with self.assertRaisesRegex(NEED,"REPLAY_MARKER"):
            confirm()


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.Test.setUpClass()
        cls.helper = (BUILD/"WI-20261213-ATS-063"/("helper-"+entry.PINS[entry.HELPER]+".jar")).read_bytes()
        cls.ddl = (BUILD/"WI-20261124-ATS-012/gradle/resources/main/schema.sql").read_bytes().replace(b"\r\n",b"\n")
        cls.migrations = {k:(HERE.parents[1]/"database"/k).read_bytes() for k,_ in d.guard.STEPS}

    def setUp(self):
        model = fixture.Test()
        model.setUp()
        self.addCleanup(model.doCleanups)
        self.data = model
        self.host = service = model.runbook
        self.events = model.model.events
        self.failure = None
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.claims = self.root/"claims"
        self.claims.mkdir()
        self.roots = {k:self.root/"source"/k for k in ("db","ddl","release","authority","media/public","media/private")}
        for p in self.roots.values():
            p.mkdir(parents=True)
        self.back = self.root/"restored/db"
        self.back.mkdir(parents=True)

        def new(root,auth,**kwargs):
            service.approved_open = kwargs["approved_open"]
            return service
        def db(cfg,ident,authority,fence):
            def act(stage):
                self.events.append(stage)
                if stage==self.failure:
                    raise NEED(stage)
                return True
            def enroll(*args):
                (self.claims/"b2-pilot.claim").touch()
                act("enroll-claim")
                model.model.files[s.LEDGER] = SEALED
                act("sealed")
                return SEALED
            def capture(path,latest):
                self.assertEqual(latest(),(SEALED,HEAD))
                return DIGEST
            return SimpleNamespace(prepare=lambda r:True,provision=lambda r:True,
                   login=lambda role:(model.db,model.db_pins),transition=lambda *a:(act("transfer"),True),
                   enroll=enroll,capture=capture,replay=lambda *a:act("replay"),
                   stop=lambda r:act("stop-"+r),_check=lambda:True)
        for m,name,fn in ((s,"Services",new),(d,"Host",db),(c,"_space",lambda media:True),
                   (c,"_exclusive",lambda cfg,authority:nullcontext(authority)),(c,"_prepare",lambda *a:self.roots),
                   (c,"_isolate",lambda *a:lambda:True),(entry,"_code",lambda:True),(entry,"_owned",lambda *a:True),
                   (entry,"_root",lambda *a:True),(entry,"_paths",lambda mode:(None,None,None,self.claims,None)),
                   (entry,"_ledger",lambda p:model.model.files[s.LEDGER]),
                   (field_service,"inventory",lambda v:MEMBERS),
                   (field_service,"copy_media",lambda service,members:service.fenced()),
                   (field_service,"verify_media",lambda service,members:service.fenced())):
            self.enterContext(patch.object(m,name,fn))

    def publish(self,*,roots,db_digest,seal,live_read,fence,replay):
        self.assertEqual((roots,db_digest,seal,live_read(),fence()),(self.roots,DIGEST,HEAD,SEALED,True))
        if self.failure!="skip":
            self.assertTrue(replay(self.back,db_digest,lambda:(SEALED,HEAD)))
        if self.failure=="twice":
            replay(self.back,db_digest,lambda:(SEALED,HEAD))
        return dict(receipt="c"*64,db=db_digest,epoch=2 if self.failure=="epoch" else 1)

    def start(self,safe=True):
        return c.run(approval=c.APPROVE,cfg={},source_uuid=None,auth=self.host.a,private=self.data.private,
             helper=self.helper,ddl=self.ddl,migrations=self.migrations,roster=lambda:(),
             publish=self.publish,resume_ok=lambda:safe,authority=lambda:True,members=MEMBERS)

    def test_order(self):
        self.assertEqual(self.start()["db"],DIGEST)
        self.assertEqual(self.host.phase,"active")
        self.assertEqual(self.data.probes,["sender","app","nginx"])
        order = ["stage-claim","owner-prepared","stop-claim","fenced","transfer","enroll-claim",
                 "sealed","owner-captured","bound","replay","stop-replay","stop-mid","owner-witnessed",
                 "open-claim","open","active"]
        positions = [self.events.index(name) for name in order]
        self.assertEqual(positions,sorted(positions))

    def test_pre_claim(self):
        self.failure = "transfer"
        with self.assertRaisesRegex(NEED,"transfer"):
            self.start()
        self.assertEqual(self.host.phase,"recovered")
        self.assertEqual(self.data.probes,["previous-sender","previous-app","previous-nginx"])

    def test_missing_safety(self):
        self.failure = "transfer"
        with self.assertRaisesRegex(NEED,"transfer"):
            self.start(False)
        self.assertEqual(self.host.phase,"fenced")
        self.assertFalse(self.host.active)

    def reject(self,stage):
        self.failure = stage
        with self.assertRaises(NEED):
            self.start()
        self.assertFalse(self.host.active)
        self.assertFalse(self.data.probes)
        self.assertNotIn("recovery-claim",self.events)
        self.assertNotIn("open-claim",self.events)

    def test_post_claim(self):
        self.reject("enroll-claim")

    def test_after_seal(self):
        self.reject("sealed")

    def test_replay_failure(self):
        self.reject("replay")

    def test_skip(self):
        self.reject("skip")

    def test_double(self):
        self.reject("twice")

    def test_epoch(self):
        self.reject("epoch")

    def test_start_failure(self):
        self.data.mismatch = "app"
        with self.assertRaises(fixture.r.Hold):
            self.start()
        self.assertEqual(self.host.phase,"quarantined")
        self.assertFalse(self.host.active)
        self.assertNotIn("recovery-claim",self.events)


if __name__=="__main__":
    unittest.main(verbosity=2)
