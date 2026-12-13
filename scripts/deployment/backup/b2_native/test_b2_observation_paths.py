"""Offline B2 path controls. Only temporary files and synthetic API responses."""
import base64
import datetime as dt
import os
from pathlib import Path
import stat
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch
import uuid

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import b2_observe as obs
from backup_protocol import GateError, encoded, digest
import online_scheduled_dispatch as schedule


FIRST = "2026-12-13"
NOW = obs.protocol.timestamp(FIRST+"T03:00:00+09:00")
IDS = [digest(encoded(i)) for i in range(17)]
LIMITS = dict(source_bytes=11_800_000_000, retrieval_bytes=11_990_000_000, dump_bytes=16*2**20,
              metadata_bytes=32*2**20, upload_kib=32768, download_kib=32768, max_entries=12000)


class LocalAdmission(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.root = Path(tmp.name)
        self.addCleanup(lambda: self.assertFalse(self.root.exists()))
        self.addCleanup(tmp.cleanup)
        for target in ("socket.socket", "subprocess.Popen"):
            block = patch(target, side_effect=AssertionError("external operation"))
            block.start()
            self.addCleanup(block.stop)

    def test_transfer_envelope(self):
        config = dict(limits=LIMITS, pilot_min_start_seconds=1650)
        seconds = obs.estimate_seconds(config, 175, 10**9)
        self.assertGreater(seconds, 574)
        for change in (dict(upload_kib=1), dict(download_kib=1),
                       dict(retrieval_bytes=10**9 + 16*2**20), dict(max_entries=176)):
            with self.assertRaisesRegex(GateError,"DAILY_ENVELOPE"):
                obs.estimate_seconds(dict(config,limits=dict(LIMITS,**change)), 175, 10**9)

    def test_grace(self):
        config = dict(b2_authority=dict(first_day=FIRST))
        with patch.dict(os.environ,ATSTUDIO_BACKUP_STARTED_MONOTONIC="100"), \
                patch.object(obs.time,"time") as clock, patch.object(obs.time,"monotonic") as elapsed:
            elapsed.return_value = 101
            for day in range(7):
                baseline = dict(completed_snapshots=IDS[:day])
                clock.return_value = NOW + 86400*day
                obs.storage_grace(config, baseline)
                for offset in (-1,60,86400):
                    clock.return_value = NOW + 86400*day + offset
                    with self.assertRaisesRegex(GateError,"B2_STORAGE_GRACE"):
                        obs.storage(config, self.root, baseline)
            clock.return_value = NOW
            elapsed.return_value = 160
            with self.assertRaisesRegex(GateError,"B2_STORAGE_GRACE"):
                obs.storage(config, self.root, dict(completed_snapshots=[]))

    def test_storage(self):
        class Error(Exception):
            def __init__(self, code, status):
                self.response = {"Error":{"Code":code}, "ResponseMetadata":{"HTTPStatusCode":status}}

        def acl(owner):
            return {"Owner":{"ID":owner}, "Grants":[{"Grantee":{"Type":"CanonicalUser", "ID":owner}}]}

        api, public = Mock(), Mock()
        api.get_bucket_acl.return_value = acl("synthetic")
        api.get_bucket_policy.side_effect = Error("NoSuchBucketPolicy",404)
        api.get_object_acl.return_value = acl("synthetic")
        public.head_object.side_effect = Error("Forbidden",403)
        keys = ["config", "data/xx/object"] + ["snapshots/"+x for x in IDS[:14]]
        page = dict(IsTruncated=False, Contents=[dict(Key=k,Size=1,ETag="opaque") for k in keys])
        api.get_paginator.return_value.paginate.return_value = [page]
        credentials = self.root/"synthetic"
        credentials.write_text("[default]\naws_access_key_id=synthetic\naws_secret_access_key=synthetic\n")
        good = dict(snapshot_id=IDS[13],repository_id=IDS[16])
        (self.root/"online-state.json").write_bytes(encoded(dict(last_good=good)))
        pinned = dict(original_snapshots=IDS[:14],prior_snapshot_id=IDS[13])
        config = dict(b2_baseline=pinned,b2_authority=dict(first_day=FIRST),
                      repository="s3:https://kridc.object.iwinv.kr/synthetic",s3_bucket_lookup="path",
                      region="local",aws_credentials_file=str(credentials),password_file="/unused",
                      state_dir=str(self.root), cache_dir="/unused",temp_dir="/unused",repository_id=IDS[16],
                      restic_binary="/unused",limits=dict(LIMITS,download_kib=12345))
        baseline = dict(pinned,completed_snapshots=[])
        inventory_id = IDS[13]
        modules = {"boto3":types.SimpleNamespace(client=lambda *a,**kw: public if
                   "aws_access_key_id" not in kw else api), "botocore":types.SimpleNamespace(UNSIGNED="unsigned"),
                   "botocore.config":types.SimpleNamespace(Config=Mock()), "botocore.exceptions":types.SimpleNamespace(ClientError=Error)}

        def read(c, argv, cap, env):
            self.assertEqual(argv[argv.index("--limit-download")+1],"12345")
            self.assertIn("--no-lock",argv)
            self.assertIn("s3.region=local",argv)
            if "cat" in argv:
                return encoded(dict(id=IDS[16],version=2))
            if "ls" in argv:
                self.assertEqual(cap,LIMITS["metadata_bytes"])
                return encoded(dict(struct_type="snapshot",id=inventory_id))+b"\n"+encoded(
                    dict(struct_type="node",type="file",size=3,path="/trial"))
            self.assertEqual((argv[-3:],cap),(["dump",IDS[13],"/trial"],3))
            return b"abc"
        with patch.dict(sys.modules,modules), patch.dict(os.environ,ATSTUDIO_BACKUP_STARTED_MONOTONIC="100"), \
                patch.object(obs.time,"time",return_value=NOW), patch.object(obs.time,"monotonic",return_value=101), \
                patch.object(obs.runtime,"checked_path",side_effect=lambda path,**kw: Path(path)), \
                patch.object(obs,"command",side_effect=read):
            self.assertEqual(obs.storage(config,self.root,baseline)[-1],IDS[13])
            self.assertEqual(public.head_object.call_count,2)
            inventory_id = IDS[14]
            with self.assertRaisesRegex(GateError,"SNAPSHOT_MISMATCH"):
                obs.storage(config,self.root,baseline)
            inventory_id = IDS[13]
            page["IsTruncated"] = True
            with self.assertRaisesRegex(GateError,"DAILY_STORAGE_INCOMPLETE"):
                obs.storage(config,self.root,baseline)
            page["IsTruncated"] = False
            api.get_object_acl.return_value = acl("different")
            with self.assertRaisesRegex(GateError,"DAILY_OBJECT_ACL"):
                obs.storage(config,self.root,baseline)
            api.get_object_acl.return_value = acl("synthetic")
            public.head_object.side_effect = None
            with self.assertRaisesRegex(GateError,"DAILY_OBJECT_EXPOSED"):
                obs.storage(config,self.root,baseline)

    def test_mailbox_and_continuity(self):
        root = self.root
        app = dict(uid=41,gid=43)
        for name in ("requests","responses","claims","captures"):
            (root/name).mkdir()
        policy = schedule.make_daily_policy("ats-pilot-20261213",FIRST,
                dict(online={},cost_model=schedule.online.DAILY_COST_MODEL),{})
        owner = types.SimpleNamespace(st_mode=stat.S_IFDIR|0o700,st_uid=41,st_gid=43)
        def write_state(cid, phase, pins=""):
            body = f"ATS-CONTINUITY-1\n{cid}\n{phase}\n{pins}".encode()
            (root/"capture.state").write_bytes(body+b"SHA256:"+digest(body).encode()+b"\nEND\n")
        def packet(cid, action, status, **kwargs):
            rid = cid if action == "FREEZE" else str(uuid.uuid4())
            base = dict(version=1,protocol=obs.PROTOCOL,request_id=rid)
            raw = encoded(dict(base,action=action,**({} if rid==cid else dict(capture_id=cid)),**kwargs))
            for directory in ("requests","claims"):
                (root/directory/(rid+".json")).write_bytes(raw)
            reply = dict(base,capture_id=cid,request_sha256=digest(raw),status=status,**kwargs)
            (root/"responses"/(rid+".json")).write_bytes(encoded(reply))
        with patch.object(obs.runtime,"checked_path",return_value=Mock(stat=lambda: owner)):
            self.assertTrue(obs.mailbox_history(root,app))
            write_state("-","EMPTY")
            self.assertTrue(obs.check_continuity(root))
            for i in range(7):
                run, _, _ = schedule.window(policy,NOW+i*86400)
                cid = str(uuid.UUID(run))
                cap = root/"captures"/cid
                cap.mkdir()
                write_state(cid,"FROZEN")
                obs.check_continuity(root,"FROZEN",cid)
                packet(cid,"FREEZE","FROZEN")
                (cap/"manifest.json").write_bytes(b"{}")
                with self.assertRaisesRegex(GateError,"DAILY_ACTIVE_CAPTURE"):
                    obs.mailbox_history(root,app)
                released = i != 6
                if released:
                    packet(cid,"SEAL","PINNED")
                    refs = [dict(root="PUBLIC",present=True,key="music",required=True)]
                    write_state(cid,"PINNED","PUBLIC:"+base64.urlsafe_b64encode(b"music").decode().rstrip("=")+"\n")
                    obs.check_continuity(root,"PINNED",cid,refs)
                    with self.assertRaisesRegex(GateError,"B2_CONTINUITY_PINS"):
                        obs.check_continuity(root,"PINNED",cid,[])
                    (cap/"seal.json").write_bytes(encoded(dict(capture_id=cid,manifest_sha256=digest(b"{}"),dump_sha256=IDS[1])))
                command, status, file = ("RELEASE","RELEASED","verified") if released else ("ABORT","ABORTED","abandon")
                receipt = encoded(dict(version=1,protocol=obs.PROTOCOL,capture_id=cid,helpers_ended=True,
                        status="VERIFIED" if released else "ABANDONED", manifest_sha256=digest(b"{}"),
                        dump_sha256=IDS[1],inventory_verified=True,content_verified=True,restore_verified=False,readers_ended=True))
                (cap/(file+"-receipt.json")).write_bytes(receipt)
                packet(cid,command,status,receipt_sha256=digest(receipt))
                (cap/(command.lower()+".json")).write_bytes(encoded(dict(capture_id=cid,receipt_sha256=digest(receipt))))
                write_state("-","EMPTY")
                self.assertTrue(obs.mailbox_history(root,app))
            (cap/"abandon-receipt.json").write_bytes(receipt+b" ")
            with self.assertRaisesRegex(GateError,"B2_MAILBOX_RECEIPT"):
                obs.mailbox_history(root,app)
            (root/"requests"/"pending").write_bytes(b"")
            with self.assertRaisesRegex(GateError,"DAILY_PENDING_COMMAND"):
                obs.mailbox_history(root,app)
