import json
import unittest
from datetime import datetime
from unittest.mock import patch

import plan
import runtime_probe


def raw(value):
    return json.dumps(value, sort_keys=True).encode()


class PreparationTests(unittest.TestCase):
    def test_room_and_exact_boundary(self):
        gib = plan.GIB
        ref = plan.Capacity(100*gib, 80*gib, 6*gib, 15000)
        expected = 2*plan.LOGICAL + 31*gib
        self.assertEqual(ref.required_free(), expected)
        plan.Capacity(100*gib, expected, 5*gib, 4*plan.FILE_COUNT+4096).validate()
        for d, m, i in [(expected-1, 6*gib, 15000), (expected, 5*gib-1, 15000),
                        (expected, 5*gib, 4*plan.FILE_COUNT+4095), (101*gib, 9*gib, 15000)]:
            with self.subTest(d=d,m=m,i=i), self.assertRaises(ValueError):
                plan.Capacity(100*gib,d,m,i).validate()

    def test_korea_window_holds_through_cleanup(self):
        for iso in ("2026-12-05T00:25:00+09:00","2026-12-04T17:59:00+00:00","2026-12-05T03:59:59+09:00"):
            with self.subTest(iso=iso), self.assertRaises(ValueError):
                plan.allowed_time(datetime.fromisoformat(iso))
        for iso in ("2026-12-04T23:59:00+09:00","2026-12-05T00:24:59+09:00","2026-12-04T19:00:00+00:00"):
            plan.allowed_time(datetime.fromisoformat(iso))

    def test_clone_services_share_only_lab_network_and_bounded_slice(self):
        trial = "a"*32
        configs = plan.units(trial)
        prefix = "atsrestore"+trial
        db = configs[prefix+"-db.service"]
        app = configs[prefix+"-app.service"]
        for service in (db, app):
            for line in ("PrivateNetwork=yes", "IPAddressDeny=any", "IPAddressAllow=127.0.0.1/32",
                         "NoNewPrivileges=yes", "CapabilityBoundingSet=", "ProtectSystem=strict",
                         "Restart=no","RuntimeMaxSec=5400",f"RootDirectory={plan.ROOT}/{trial}/rootfs",
                         f"Slice={prefix}.slice","ExecStartPre=/usr/bin/python3 -I -B /lab/plan.py check-window"):
                self.assertIn(line,service.splitlines())
            self.assertNotIn("EnvironmentFile=",service)
            self.assertNotIn("[Install]",service)
            for line in service.splitlines():
                if line.startswith(("BindPaths=", "BindReadOnlyPaths=")):
                    self.assertTrue(line.split("=")[1].startswith(f"{plan.ROOT}/{trial}/"))
        self.assertIn("JoinsNamespaceOf="+prefix+"-db.service",app)
        self.assertIn("User=atsrestoredb",db)
        self.assertIn("User=atsrestoreapp",app)
        for text in ("--no-defaults", "--event-scheduler=DISABLED", "--local-infile=0", "--skip-log-bin"):
            self.assertIn(text,db)
        for text in ("--app.background-tasks.enabled=false", "--app.mail.billing.dispatch-enabled=false",
                     "--app.storage.capture-control-enabled=false", "127.0.0.1:19306/atstudio_restore"):
            self.assertIn(text, app)
        self.assertNotIn("BindPaths=",app)
        self.assertIn("MemoryMax=3G",configs[prefix+".slice"])
        with self.assertRaises(ValueError):
            plan.units("../../atstudio")

    def test_clone_credentials_unique_and_without_external_settings(self):
        first, contents = plan.fresh_clone_credentials()
        second, other = plan.fresh_clone_credentials()
        self.assertNotEqual(first, second)
        self.assertNotEqual(contents, other)
        self.assertEqual(len(contents.splitlines()), 6)
        self.assertIn(first.encode(), contents)
        for unwanted in (b"TOSS", b"ncp", b"file:", b"spring.config.import"):
            self.assertNotIn(unwanted,contents)

    def test_bound_schema_is_preserved_inside_clone(self):
        original = {"online":{"schema":"audio_catalog","tables":["tracks","users"]}}
        config = json.dumps(original, sort_keys=True, separators=(",", ":")).encode()
        manifest = raw({"config_sha256":plan.sha(config)})
        schema,tables = plan.captured_schema(raw(original),manifest)
        app = next(v for k,v in plan.units("b"*32,schema).items() if k.endswith("-app.service"))
        self.assertIn("127.0.0.1:19306/audio_catalog?",app)
        self.assertEqual(plan.grants(schema,tables),
                         ["GRANT SELECT ON `audio_catalog`.`tracks` TO 'atsrestoreapp'@'127.0.0.1';",
                          "GRANT SELECT ON `audio_catalog`.`users` TO 'atsrestoreapp'@'127.0.0.1';"])
        modified = {"online":{**original["online"],"schema":"renamed"}}
        with self.assertRaises(ValueError):
            plan.captured_schema(raw(modified),manifest)
        for forbidden in ("mysql","AtStudio?profile=prod","`evil`","information_schema"):
            with self.assertRaises(ValueError):
                plan.units("b"*32,forbidden)

    def test_mount_and_listener_parser(self):
        self.assertEqual(runtime_probe.mount_mode(["1 5 0:0 / /lab/mysql rw,nodev - ext4 dev rw"],"/lab/mysql")[0],"rw")
        with self.assertRaises(ValueError):
            runtime_probe.mount_mode([], "/lab/public")
        self.assertEqual(runtime_probe.listener_addresses(["header"," 0: 0100007F:4C18 00000000:0000 0A"]),
                         {("127.0.0.1",19480)})

    def test_history_is_independent_of_mutable_latest(self):
        snapshot, repo, jar, run = "1"*64, "2"*64, "3"*64, "1"*32
        dump_sha, refs, cid = "4"*64,"5"*64,"fixture-capture"
        manifest = raw({"version":1,"protocol":"ats-online-v1","capture_id":cid,
                        "dump_sha256":dump_sha,"manifest_sha256":refs,"members":{
              "/opt/atstudio/releases/20261123-b1-library/app.jar":{"size":3,"sha256":jar,"type":"file"},
              f"/var/lib/atstudio-backup/wi010-retained/completed/{run}/database.sql":
                  {"size":9,"sha256":dump_sha,"type":"file"}}})
        receipt = {"run_id":run,"snapshot_id":snapshot,"repository_id":repo,"capture_id":cid,
                   "dump_sha256":dump_sha,"manifest_sha256":refs,"content_manifest_sha256":plan.sha(manifest),
                   "status":"VERIFIED","restore_verified":False,"helpers_ended":True,
                   "content_verified":True,"inventory_verified":True}
        receipt_bytes = raw(receipt)
        digest = plan.sha(receipt_bytes)
        release = raw({"capture_id":cid,"receipt_sha256":digest})
        completed = raw({"stage":"COMPLETE","run_id":run,"capture_id":cid,"last_good":receipt,"receipt_sha256":digest})
        after = raw({"state_sha256":plan.sha(completed)})
        disposition = raw({"run_id":run,"status":"DISPOSED","after_sha256":plan.sha(after)})
        args = [snapshot, repo, receipt_bytes, disposition, after, release, completed, manifest]
        with patch.multiple(plan, SNAPSHOT=snapshot, RECEIPT=digest, DISPOSITION=plan.sha(disposition),
                            JAR=jar, RUN=run, FILE_COUNT=3, LOGICAL=len(manifest)+12):
            for unrelated_latest in ("6"*64, "7"*64):
                self.assertEqual(plan.check_source(*args), snapshot)
                for i, bad in enumerate([unrelated_latest, "e"*64, b"{}", b"{}", b"{}",
                                         raw({"capture_id":"other","receipt_sha256":digest}),
                                         completed+b" ", manifest+b" "]):
                    with self.subTest(i=i), self.assertRaises((KeyError,ValueError)):
                        plan.check_source(*args[:i],bad,*args[i+1:])


if __name__ == "__main__":
    unittest.main()
